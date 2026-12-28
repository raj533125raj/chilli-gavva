"""Product Council: Multi-stage debate pipeline between draft creation and approval queue.

Stages:
  1. Writer: Existing draft payload.
  2. Critic: Identifies concrete weaknesses with evidence from the draft.
  3. Buyer's Voice: Evaluates why a customer would pick this over a free template and rates conviction (0-10).
  4. Fixer: Rewrites only the weak parts of the draft.
  5. Judge: Compares before/after quality against checker score and learned rules (improver_loop) to decide PASS or RETRY (max 3 rounds).

Each stage uses llm_router with a rule-based fallback so execution never blocks.
All debate decisions are logged in SQLite database table `council_debates`.
Formats a 3-line summary for Telegram approval cards.
"""

import datetime
import json
import re
from typing import Dict, List, Any, Optional, Tuple

import brain_judges
import cubes
import draft_quality
import council_learning
import brain_trace
import guardrails
import improver_loop
import llm_router
import qa_checklist
import rest_window


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS council_debates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        approval_id INTEGER,
        round_num INTEGER,
        stage TEXT,
        verdict TEXT,
        reasons TEXT,
        conviction INTEGER,
        top_fix TEXT,
        ts TEXT
    )""")
    conn.commit()
    return conn


def log_debate(approval_id: Optional[int], round_num: int, stage: str, verdict: str,
               reasons: str, conviction: Optional[int] = None,
               top_fix: Optional[str] = None, db_path=None):
    if approval_id is None:
        return
    conn = connect(db_path)
    now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO council_debates (approval_id, round_num, stage, verdict, reasons, conviction, top_fix, ts) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (approval_id, round_num, stage, verdict, str(reasons or ""), conviction, top_fix, now_str)
    )
    conn.commit()
    conn.close()
    name = {'critic': 'critic', 'buyer_voice': 'why_us', 'fixer': 'writer', 'judge': 'last_gate'}.get(stage)
    if name:       # Y4 diary: did the piece of work pass this pair of eyes?
        ok = (conviction or 0) >= 6 if stage == 'buyer_voice' else verdict in ('OK', 'PASS', 'REWRITTEN', 'SKIPPED')
        brain_trace.note(name, ok, approval_id, reasons or 'score below', tries=round_num, db_path=db_path)
        import brain_board
        if name == 'writer':
            if verdict == 'REWRITTEN':
                asked = brain_board.open_for('writer', approval_id, db_path) or [('critic', str(reasons or 'the weak parts'))]
                for who, text in asked:          # everybody who said no gets his answer
                    brain_board.say('writer', who, approval_id, 'answer', 'Rewritten: ' + text, db_path)
        else:
            brain_board.checked(name, 'writer', approval_id, ok, reasons, db_path)


def _ask_stage(prompt: str, ctx=None, db_path=None) -> Optional[str]:
    if ctx and callable(ctx.get("llm")):
        try:
            return ctx["llm"](prompt, size="large")
        except Exception:
            try:
                return ctx["llm"](prompt)
            except Exception:
                return None
    try:
        return llm_router.chat(prompt, db_path=db_path, size="large")
    except Exception:
        return None


def _parse_json(text: str) -> Optional[Dict[str, Any]]:
    if not text or not isinstance(text, str):
        return None
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start:end + 1])
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return None


# --- Stage 2: Critic ---
CRITIC_PROMPT = """You are the Product Council Critic agent.
Identify concrete weaknesses in the given draft with direct evidence or quotes from the text.
Look for vague claims, missing features, missing target buyer, or unclear structure.
Check for a Start here guide, who-it-is-for line, three how-to steps and one filled example using the actual fields.

Topic: {topic}

Draft:
{draft}

Reply with ONLY this JSON object:
{{"weaknesses": ["weakness 1 with evidence", "weakness 2 with evidence"], "verdict": "FLAGGED" | "OK"}}"""


def critic_fallback(draft_text: str, topic: str = "") -> Dict[str, Any]:
    text = draft_text or ""
    lower = text.lower()
    weaknesses = draft_quality.validate(text)

    if len(text.strip()) < 300:
        weaknesses.append("Draft is too short and lacks detailed content")
    if "buyer" not in lower:
        weaknesses.append("Target buyer persona is not clearly defined")
    if "what's inside" not in lower and "whats inside" not in lower and "features" not in lower:
        weaknesses.append("Missing explicit product features or structure section")
    if "search tags" not in lower:
        weaknesses.append("Missing search tags section")

    verdict = "FLAGGED" if weaknesses else "OK"
    if not weaknesses:
        weaknesses = ["No critical weaknesses identified"]
    return {"weaknesses": weaknesses, "verdict": verdict, "fallback": True}


def run_critic(draft_text: str, topic: str = "", ctx=None, db_path=None, allow_ai: bool = True) -> Tuple[Dict[str, Any], int]:
    if not allow_ai:
        return critic_fallback(draft_text, topic), 0

    prompt = draft_quality.RULES + "\n" + CRITIC_PROMPT.format(topic=topic or "Digital Product", draft=(draft_text or "")[:5000])
    prompt += council_learning.prompt(topic, draft_text, db_path, 'critic')
    raw = _ask_stage(prompt, ctx=ctx, db_path=db_path)
    parsed = _parse_json(raw)
    if parsed and "weaknesses" in parsed:
        weaknesses = parsed.get("weaknesses") or []
        if not isinstance(weaknesses, list):
            weaknesses = [str(weaknesses)]
        verdict = str(parsed.get("verdict", "OK")).upper()
        if verdict not in ("FLAGGED", "OK"):
            verdict = "FLAGGED" if weaknesses else "OK"
        return {"weaknesses": [str(w).strip()[:150] for w in weaknesses], "verdict": verdict, "fallback": False}, 1

    return critic_fallback(draft_text, topic), (1 if raw is not None else 0)


# --- Stage 3: Buyer's Voice ---
BUYER_PROMPT = """You are the Buyer's Voice agent on the Product Council.
Answer: 'Why would a customer pick this over a free template?'
Rate your purchase conviction on an integer scale from 0 to 10.
Assess the actual buyer job and step-by-step workflow with a filled example; unsupported automation claims add no value.

Topic: {topic}

Draft:
{draft}

Reply with ONLY this JSON object:
{{"answer": "short statement explaining value over free template", "conviction": <0-10>}}"""


def buyer_fallback(draft_text: str, topic: str = "") -> Dict[str, Any]:
    text = draft_text or ""
    lower = text.lower()
    value_terms = ["automated", "dashboard", "formulas", "step-by-step", "ready-made", "tool", "workflow", "custom"]
    matches = sum(1 for term in value_terms if term in lower)
    conviction = min(10, max(1, 4 + matches))

    if matches >= 2:
        answer = "Provides structured workflows and automated tools beyond basic free templates."
    else:
        answer = "Offers a basic template layout; needs clearer unique value proposition."

    return {"answer": answer, "conviction": conviction, "fallback": True}


def run_buyer(draft_text: str, topic: str = "", ctx=None, db_path=None, allow_ai: bool = True) -> Tuple[Dict[str, Any], int]:
    if not allow_ai:
        return buyer_fallback(draft_text, topic), 0

    prompt = BUYER_PROMPT.format(topic=topic or "Digital Product", draft=(draft_text or "")[:5000])
    prompt += council_learning.prompt(topic, draft_text, db_path, 'why_us')
    raw = _ask_stage(prompt, ctx=ctx, db_path=db_path)
    parsed = _parse_json(raw)
    if parsed and "conviction" in parsed:
        conv = parsed.get("conviction")
        if isinstance(conv, (int, float)) and not isinstance(conv, bool):
            conv_int = max(0, min(10, int(round(conv))))
            ans = str(parsed.get("answer", "")).strip()[:200] or "Clear value proposition provided."
            return {"answer": ans, "conviction": conv_int, "fallback": False}, 1

    return buyer_fallback(draft_text, topic), (1 if raw is not None else 0)


# --- Stage 4: Fixer ---
FIXER_PROMPT = """You are the Fixer agent on the Product Council.
Rewrite ONLY the weak parts of the draft below based on Critic weaknesses and Buyer feedback.
Make buyer use concrete: Start here guide, who-it-is-for line, three numbered how-to steps and one filled example using actual named fields. Never invent automation or file features.
Keep existing strong content intact and preserve labelled sections (PRODUCT NAME, BUYER, WHAT'S INSIDE, HOW TO USE, LISTING TITLE, LISTING DESCRIPTION, SEARCH TAGS).

Topic: {topic}
Weaknesses:
{weaknesses}

Buyer Feedback:
{buyer_feedback}

Draft:
{draft}"""


def save_issues(candidate, approval_id, ctx, db_path):
    import draft_uniqueness
    import draft_titles
    return (draft_quality.validate(candidate)+draft_titles.validate(candidate)
            +draft_uniqueness.validate(candidate,db_path,(ctx or {}).get('products_dir'),approval_id))


def run_fixer(draft_text: str, topic: str, weaknesses: List[str], buyer_feedback: str,
              ctx=None, db_path=None, allow_ai: bool = True) -> Tuple[str, int]:
    if not allow_ai:
        return draft_text, 0

    weak_str = "\n".join(f"- {w}" for w in weaknesses) if weaknesses else "- Improve clarity and completeness"
    prompt = draft_quality.RULES + "\n" + FIXER_PROMPT.format(topic=topic or "Digital Product", weaknesses=weak_str,
                                  buyer_feedback=buyer_feedback or "N/A", draft=(draft_text or "")[:5000])
    prompt += council_learning.prompt(topic, draft_text, db_path, 'writer')
    raw = _ask_stage(prompt, ctx=ctx, db_path=db_path)
    if raw and len(raw.strip()) >= 200:
        cleaned = draft_quality.clean(raw)
        if not draft_quality.validate(cleaned):
            return cleaned, 1
        return draft_text, 1

    return draft_text, (1 if raw is not None else 0)


# --- Stage 5: Judge ---
JUDGE_PROMPT = """You are the Judge agent on the Product Council.
Compare the draft quality against QA score ({score}/100), Buyer conviction ({conviction}/10), and learned rules:
{learned_rules}

Topic: {topic}
Critic Weaknesses: {weaknesses}
Buyer Answer: {buyer_answer}

Current Draft:
{draft}

{six}
Decide PASS (none of the six, ready for human review) or RETRY (needs another round of fixes).
Reply with ONLY this JSON object:
{{"verdict": "PASS" | "RETRY", "weakness": "none" | one of the six names, "proof": "exact words from the Draft that show it", "reasons": ["short reason 1"], "top_fix": "short description of top fix made"}}"""


def judge_fallback(draft_text: str, topic: str, qa_score: int, conviction: int,
                   weaknesses: List[str], db_path=None) -> Dict[str, Any]:
    reasons = []
    if qa_score >= 70 and conviction >= 6:
        verdict = "PASS"
        reasons.append(f"QA score {qa_score}/100 and buyer conviction {conviction}/10 meet quality threshold")
        top_fix = "Improved structure and buyer value proposition"
    else:
        verdict = "RETRY"
        if qa_score < 70:
            reasons.append(f"QA score {qa_score}/100 below 70 threshold")
        if conviction < 6:
            reasons.append(f"Buyer conviction {conviction}/10 below 6 threshold")
        if weaknesses:
            reasons.extend(weaknesses[:2])
        top_fix = "Refined product details and target buyer alignment"

    return {"verdict": verdict, "reasons": reasons[:3], "top_fix": top_fix, "fallback": True}


def run_judge(draft_text: str, topic: str, qa_score: int, conviction: int,
              weaknesses: List[str], buyer_answer: str, ctx=None, db_path=None,
              allow_ai: bool = True) -> Tuple[Dict[str, Any], int]:
    learned_rules = improver_loop.get_active_rules_block("checker", db_path=db_path) or "Follow quality guidelines."
    if not allow_ai:
        return judge_fallback(draft_text, topic, qa_score, conviction, weaknesses, db_path=db_path), 0

    weak_str = "; ".join(weaknesses[:3]) if weaknesses else "None"
    prompt = JUDGE_PROMPT.format(score=qa_score, conviction=conviction, learned_rules=learned_rules,
                                  topic=topic or "Digital Product", weaknesses=weak_str,
                                  buyer_answer=buyer_answer or "N/A", draft=(draft_text or "")[:5000], six=brain_judges.SIX)
    prompt += council_learning.prompt(topic, draft_text, db_path, 'last_gate')
    raw = _ask_stage(prompt, ctx=ctx, db_path=db_path)
    parsed = _parse_json(raw)
    if parsed and "verdict" in parsed:
        verdict = str(parsed.get("verdict", "")).strip().upper()
        if verdict in ("PASS", "RETRY"):
            reasons = parsed.get("reasons") or []
            if not isinstance(reasons, list):
                reasons = [str(reasons)]
            top_fix = str(parsed.get("top_fix", "")).strip()[:100] or "Updated product details"
            named = brain_judges.answer(raw, draft_text) if parsed.get("weakness") else None
            if named and named[0]:                       # Y4: a weakness with its proof in the Draft is a no, whatever the verdict says
                verdict, reasons = "RETRY", [f"{named[0]}: {named[1]}"[:150], *reasons]
            return {"verdict": verdict, "reasons": [str(r).strip()[:150] for r in reasons if str(r).strip()][:3],
                    "top_fix": top_fix, "fallback": False}, 1

    return judge_fallback(draft_text, topic, qa_score, conviction, weaknesses, db_path=db_path), (1 if raw is not None else 0)


# --- Council Pipeline Execution ---
def _budget_mode() -> str:
    """normal|light|critical_only from current LLM caps. No env needed."""
    try:
        day_cap = guardrails.daily_cap()
        week_cap = guardrails.weekly_cap()
        used_day = guardrails.calls_today()
        used_week = guardrails.weekly_calls()
        day_ratio = (used_day / day_cap) if day_cap else 1.0
        week_ratio = (used_week / week_cap) if week_cap else 1.0
        worst = max(day_ratio, week_ratio)
        if worst >= 0.95:
            return "critical_only"
        if worst >= 0.80:
            return "light"
    except Exception:
        return "normal"
    return "normal"


def run_council(approval_id: Optional[int], draft_text: str, topic: str = "",
                ctx: Optional[Dict[str, Any]] = None, db_path: Optional[str] = None,
                max_rounds: int = 3, max_ai_calls: int = 8, require_ai: bool = False, rewrite: bool = True) -> Dict[str, Any]:
    if guardrails.is_killed() or rest_window.in_rest_window() or not cubes.is_kind_enabled("review", db_path=db_path) or not guardrails.can_call_llm(db_path):
        return {
            "status": "skipped",
            "reason": "daily_cap_or_killed_or_paused",
            "verdict": "SKIPPED",
            "draft_text": draft_text
        }

    mode = _budget_mode()
    if mode == "critical_only":
        max_rounds = 1
        max_ai_calls = min(max_ai_calls, 1)
        rewrite = False
    elif mode == "light":
        max_rounds = min(max_rounds, 2)
        max_ai_calls = min(max_ai_calls, 4)

    current_draft = draft_text or ""
    approval = guardrails.get_approval(approval_id, db_path) if approval_id else None
    may_rewrite = rewrite and (not approval or approval.get("status", "pending") == "pending")
    if approval and approval.get("status") == "approved":
        current_draft = approval.get("payload") or ""
    import draft_labels   # P1-B-1: '**WHAT'S INSIDE:**' is the same field as 'WHAT'S INSIDE:' (rules unchanged)
    current_draft = draft_labels.normalize(current_draft)
    ai_calls = 0
    passed = False
    final_round = 1
    last_conviction = 5
    last_top_fix = "Initial draft review"
    last_reasons = []
    refused_text = None                 # the text the last gate said no to

    for r in range(1, max_rounds + 1):
        final_round = r

        # 1. Critic
        with brain_trace.role('critic', approval_id):
            critic_res, c_calls = run_critic(current_draft, topic, ctx=ctx, db_path=db_path,
                                             allow_ai=(ai_calls < max_ai_calls))
        ai_calls += c_calls
        weaknesses = list(critic_res.get("weaknesses") or [])
        if refused_text is not None:    # Y4: the fixer hears what the last gate said no to, also when the critic finds nothing
            weaknesses = [w for w in last_reasons if w not in weaknesses][:3] + weaknesses
        log_debate(approval_id, r, "critic", critic_res.get("verdict", "OK"),
                   "; ".join(weaknesses[:3]), db_path=db_path)

        # 2. Buyer's Voice
        allow_buyer = ai_calls < max_ai_calls and mode != "critical_only"
        with brain_trace.role('why_us', approval_id):
            buyer_res, b_calls = run_buyer(current_draft, topic, ctx=ctx, db_path=db_path,
                                           allow_ai=allow_buyer)
        ai_calls += b_calls
        last_conviction = buyer_res.get("conviction", 5)
        buyer_answer = buyer_res.get("answer", "")
        log_debate(approval_id, r, "buyer_voice", f"RATED_{last_conviction}",
                   buyer_answer, conviction=last_conviction, db_path=db_path)

        # 3. Fixer
        needs_fix = (critic_res.get("verdict") == "FLAGGED" or last_conviction < 7 or len(weaknesses) > 0)
        if needs_fix and may_rewrite:
            with brain_trace.role('writer', approval_id):
                fixed_draft, f_calls = run_fixer(current_draft, topic, weaknesses, buyer_answer,
                                                 ctx=ctx, db_path=db_path, allow_ai=(ai_calls < max_ai_calls))
            ai_calls += f_calls
            if fixed_draft and fixed_draft.strip() != current_draft.strip():
                issues=save_issues(fixed_draft,approval_id,ctx,db_path)
                if issues:
                    weaknesses.extend(issues)
                    fixed_draft=current_draft
            if fixed_draft and fixed_draft.strip() != current_draft.strip():
                current_draft = fixed_draft
                rewritten = True
                if approval_id:
                    conn = guardrails.connect(db_path)
                    changed = conn.execute("UPDATE approvals SET payload = ? WHERE id = ? AND status = 'pending'",
                                           (current_draft, approval_id)).rowcount
                    conn.commit()
                    if not changed:
                        # An owner can approve while the fixer is working. Judge
                        # the saved text, never the now-unapproved local rewrite.
                        saved = conn.execute("SELECT payload FROM approvals WHERE id=?", (approval_id,)).fetchone()
                        if saved:
                            current_draft = saved[0] or ""
                        may_rewrite = False
                        rewritten = False
                    conn.close()
                log_debate(approval_id, r, "fixer", "REWRITTEN" if rewritten else "SKIPPED",
                           "Rewrote weak parts of draft" if rewritten else "Owner decision retained; saved draft reviewed",
                           db_path=db_path)
            else:
                log_debate(approval_id, r, "fixer", "UNCHANGED", "Draft unchanged", db_path=db_path)
        else:
            reason = "No major fixes required" if not needs_fix else "Owner-approved draft retained for review"
            log_debate(approval_id, r, "fixer", "SKIPPED", reason, db_path=db_path)

        # 4. Judge
        qa_res = qa_checklist.score(current_draft)
        qa_score = qa_res.get("score", 70)
        if may_rewrite and refused_text is not None and refused_text.strip() == current_draft.strip():
            break                       # Y4: the same text is not asked again until somebody says yes

        with brain_trace.role('last_gate', approval_id):
            judge_res, j_calls = run_judge(current_draft, topic, qa_score, last_conviction,
                                           weaknesses, buyer_answer, ctx=ctx, db_path=db_path,
                                           allow_ai=(ai_calls < max_ai_calls))
        ai_calls += j_calls

        if require_ai and any(result.get("fallback") for result in (critic_res, buyer_res, judge_res)):
            log_debate(approval_id, r, "council_summary", "WAITING_AI", "AI answer unavailable or invalid", db_path=db_path)
            return {"status": "waiting_ai", "verdict": "WAITING_AI", "draft_text": current_draft,
                    "reasons": ["AI answer unavailable or invalid"], "ai_calls": ai_calls}

        copy_issues = draft_quality.validate(current_draft)
        if judge_res.get("verdict") == "PASS" and not copy_issues:      # Y4: what the rules can prove (format, copy, empty contents, price)
            copy_issues = [f"{kind}: {proof}"[:150] for kind, proof in
                           brain_judges.rules(current_draft, topic)[:2]]
        if copy_issues:
            judge_res = dict(judge_res, verdict="RETRY", reasons=copy_issues)
        j_verdict = judge_res.get("verdict", "RETRY").upper()
        last_reasons = judge_res.get("reasons") or ["Quality evaluation complete"]
        if judge_res.get("top_fix"):
            last_top_fix = judge_res["top_fix"]

        log_debate(approval_id, r, "judge", j_verdict, "; ".join(last_reasons[:3]),
                   conviction=last_conviction, top_fix=last_top_fix, db_path=db_path)

        refused_text = current_draft if j_verdict != "PASS" else None
        if j_verdict != "PASS":
            council_learning.remember(topic, current_draft, last_reasons, db_path)
        if j_verdict == "PASS":
            passed = True
            break

    final_verdict = "PASS" if passed else "NEEDS YOU"
    log_debate(approval_id, final_round, "council_summary", final_verdict,
               "; ".join(last_reasons[:3]), conviction=last_conviction,
               top_fix=last_top_fix, db_path=db_path)

    return {
        "status": "completed",
        "verdict": final_verdict,
        "rounds": final_round,
        "conviction": last_conviction,
        "top_fix": last_top_fix,
        "reasons": last_reasons,
        "draft_text": current_draft,
        "ai_calls": ai_calls,
        "budget_mode": mode,
    }


RULES_COUNCIL_MIN_QA = 60


def precheck(draft_text: str, topic: str = "", approval_id: Optional[int] = None, db_path=None) -> List[str]:
    """CNB-2: the no-AI gate a Draft passes BEFORE it reaches the AI council.

    Copy rules, BIG-14 title rules, the critic's structure checks and the QA floor. A Draft that fails here
    would fail the council anyway; stopping it first keeps the council's AI calls for Drafts that can pass.
    Every outcome is recorded for the evening card (pre-check stops vs council pass rate).
    """
    import draft_labels
    import draft_titles
    text = draft_labels.normalize(draft_text or "")   # P1-B-1: styled labels read as the fixed labels
    reasons = list(draft_quality.validate(text)) + list(draft_titles.validate(text))
    critic = critic_fallback(text, topic)
    if critic["verdict"] != "OK":
        reasons += critic["weaknesses"]
    qa_score = int(qa_checklist.score(text).get("score", 0))
    if qa_score < RULES_COUNCIL_MIN_QA:
        reasons.append(f"QA score {qa_score}/100 below {RULES_COUNCIL_MIN_QA}")
    reasons = list(dict.fromkeys(str(r)[:150] for r in reasons))
    try:
        with connect(db_path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS council_prechecks (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, "
                         "approval_id INTEGER, ok INTEGER, reasons TEXT)")
            conn.execute("INSERT INTO council_prechecks (ts, approval_id, ok, reasons) VALUES (?, ?, ?, ?)",
                         (datetime.datetime.now(datetime.timezone.utc).isoformat(), approval_id, int(not reasons),
                          "; ".join(reasons[:3])))
    except Exception:
        pass   # reporting must never block the review
    return reasons


def precheck_counts(db_path=None, now=None):
    """(passed, stopped) pre-checks for the UTC day of now; latest outcome per Draft. None without data."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    day = (now.astimezone(datetime.timezone.utc) if now.tzinfo else now).date().isoformat()
    try:
        with connect(db_path) as conn:
            rows = conn.execute("SELECT ok FROM council_prechecks WHERE id IN (SELECT MAX(id) FROM council_prechecks "
                                "WHERE substr(ts,1,10)=? GROUP BY COALESCE(approval_id, -id))", (day,)).fetchall()
    except Exception:
        return None
    if not rows:
        return None
    passed = sum(1 for (ok,) in rows if ok)
    return passed, len(rows) - passed


def precheck_top_reason(db_path=None, now=None):
    """W6 add-on: (top_reason, drafts_stopped) for today's pre-check stops (latest outcome per Draft). Read-only.

    The top reason is the first reason each stopped Draft reports, the most common one wins (ties: alphabetical).
    None when no Draft was stopped today.
    """
    now = now or datetime.datetime.now(datetime.timezone.utc)
    day = (now.astimezone(datetime.timezone.utc) if now.tzinfo else now).date().isoformat()
    try:
        with connect(db_path) as conn:
            rows = conn.execute("SELECT reasons FROM council_prechecks WHERE ok=0 AND id IN (SELECT MAX(id) FROM "
                                "council_prechecks WHERE substr(ts,1,10)=? GROUP BY COALESCE(approval_id, -id))",
                                (day,)).fetchall()
    except Exception:
        return None
    firsts = [str(reason or "").split("; ")[0].strip() for (reason,) in rows if str(reason or "").strip()]
    if not firsts:
        return None
    counts = {}
    for reason in firsts:
        counts[reason] = counts.get(reason, 0) + 1
    best = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]
    return best, len(firsts)


def rules_council(approval_id: Optional[int], draft_text: str, topic: str = "", db_path=None) -> Dict[str, Any]:
    """CNA-1: the no-AI council for an APPROVED draft while every AI provider is down.

    It uses only the council's own deterministic checks: copy rules (claims, meta text, template titles),
    the critic's structure checks (buyer, what's inside, search tags, enough detail) and the QA
    checklist. The keyword-based buyer conviction is not used (it can be gamed). The built files still
    pass the truth check and the pack quality bar before anything is READY.
    """
    import draft_labels
    text = draft_labels.normalize(draft_text or "")
    critic = critic_fallback(text, topic)
    issues = [] if critic["verdict"] == "OK" else list(critic["weaknesses"])
    qa_score = int(qa_checklist.score(text).get("score", 0))
    if qa_score < RULES_COUNCIL_MIN_QA:
        issues.append(f"QA score {qa_score}/100 below {RULES_COUNCIL_MIN_QA}")
    verdict = "NEEDS YOU" if issues else "PASS"
    reasons = issues[:3] or [f"Rules council (AI down): QA {qa_score}/100, copy and structure checks clean"]
    if approval_id:
        log_debate(approval_id, 1, "council_summary", verdict, "; ".join(reasons),
                   top_fix="rules_only", db_path=db_path)
    return {"status": "completed" if not issues else "waiting_ai", "verdict": verdict, "reasons": reasons,
            "rules_only": True, "qa_score": qa_score, "draft_text": text}


def get_council_summary(approval_id: int, db_path=None) -> Optional[Dict[str, Any]]:
    if not approval_id:
        return None
    conn = connect(db_path)
    row = conn.execute(
        "SELECT verdict, round_num, conviction, top_fix, reasons FROM council_debates "
        "WHERE approval_id = ? AND stage = 'council_summary' ORDER BY id DESC LIMIT 1",
        (approval_id,)
    ).fetchone()
    conn.close()
    if not row:
        return None
    return {
        "verdict": row[0],
        "rounds": row[1],
        "conviction": row[2] if row[2] is not None else 0,
        "top_fix": row[3] or "none",
        "reasons": row[4] or ""
    }


def buyer_reason(reason):
    """Fixed buyer words; internal debate/provider text never enters rejection copy."""
    text = str(reason or '').lower()
    if 'instruction' in text:
        return 'Buyer instructions clear ga levu'
    if any(word in text for word in ('claim', 'promise', 'truth')):
        return 'Listing claims files tho match kaaledu'
    if any(word in text for word in ('feature', 'detail', 'structure', 'short')):
        return 'Pack lo useful details saripoledu'
    if any(word in text for word in ('duplicate', 'unique', 'free template')):
        return 'Existing template kanna use clear ga ledu'
    return 'Buyer ki use clear ga ledu; Pack details improve cheyali'


def get_council_card_lines(approval_id: int, db_path=None) -> List[str]:
    summary = get_council_summary(approval_id, db_path=db_path)
    if not summary:
        return []

    verdict = summary["verdict"]
    rounds = summary["rounds"]
    conviction = summary["conviction"]
    top_fix = summary["top_fix"]
    reasons = summary["reasons"]

    if verdict not in ('PASS', 'APPROVED'):
        return [f'Buyer checks: {buyer_reason(reasons)}',
                'Next: Draft lo buyer, contents, use details improve cheyandi.']
    line1 = f"Council: {verdict} after {rounds} round(s); buyer conviction {conviction}/10; top fix: {top_fix}"
    line2 = f"Buyer conviction: {conviction}/10 | Top fix: {top_fix}"
    line3 = f"Reasons: {reasons[:120]}" if reasons else "Reasons: checked against quality guidelines"

    return [line1, line2, line3]


MAX_APPROVED_REBUILDS = 3


def review_approved(approval_id, draft_text, topic, ctx=None, db_path=None):
    """Bounded, durable repairs with exact rejection reasons and owner-edit CAS.

    Three completed fixer replies at most. Provider outages retain the candidate.
    Repeated identical concerns after a repair stop early because it made no progress.
    """
    import secret_guard
    with connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS council_approved_reviews (approval_id INTEGER PRIMARY KEY, "
                     "original TEXT, candidate TEXT, status TEXT, reason TEXT, ts TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS council_rebuild_tries (approval_id INTEGER PRIMARY KEY, "
                     "original TEXT, tries INTEGER DEFAULT 0)")
        row = conn.execute("SELECT original,candidate,status,reason FROM council_approved_reviews WHERE approval_id=?",
                           (approval_id,)).fetchone()
        tries_row = conn.execute("SELECT original,tries FROM council_rebuild_tries WHERE approval_id=?",
                                 (approval_id,)).fetchone()
    same = row and row[0] == draft_text
    candidate = row[1] if same else ''
    attempts = tries_row[1] if tries_row and tries_row[0] == draft_text else int(bool(candidate))
    if same and row[2] == 'rejected':
        return {'status': 'rejected', 'verdict': 'NEEDS YOU', 'reason': row[3], 'reasons': [row[3]]}

    def unchanged():
        saved = guardrails.get_approval(approval_id, db_path)
        return bool(saved and saved['status'] == 'approved' and saved['payload'] == draft_text)

    def remember(status, reason, text=''):
        reason = secret_guard.scrub_text(reason)[:300]
        with connect(db_path) as conn:
            conn.execute("INSERT INTO council_approved_reviews VALUES(?,?,?,?,?,?) ON CONFLICT(approval_id) "
                         "DO UPDATE SET original=excluded.original,candidate=excluded.candidate,status=excluded.status,"
                         "reason=excluded.reason,ts=excluded.ts",
                         (approval_id, draft_text, text, status, reason,
                          datetime.datetime.now(datetime.timezone.utc).isoformat()))

    def reject(reasons):
        reason = '; '.join(reasons)[:250] or 'Council quality checks failed'
        reason = f'{attempts} rebuild tries; ' + reason
        remember('rejected', reason, candidate)
        return {'status': 'rejected', 'verdict': 'NEEDS YOU', 'reason': reason, 'reasons': reasons}

    def claim_reply():
        # Persist the limit across restarts and concurrent entry points.
        with connect(db_path) as conn:
            conn.execute('BEGIN IMMEDIATE')
            conn.execute("INSERT INTO council_rebuild_tries VALUES(?,?,?) ON CONFLICT(approval_id) "
                         "DO UPDATE SET original=excluded.original,tries=CASE WHEN original=excluded.original "
                         "THEN tries ELSE 0 END", (approval_id, draft_text, attempts))
            changed = conn.execute('UPDATE council_rebuild_tries SET tries=tries+1 WHERE approval_id=? AND tries<?',
                                   (approval_id, MAX_APPROVED_REBUILDS)).rowcount
            count = conn.execute('SELECT tries FROM council_rebuild_tries WHERE approval_id=?', (approval_id,)).fetchone()[0]
        return changed, count

    if not unchanged():
        return {'status': 'waiting_ai', 'verdict': 'WAITING_AI'}
    reasons = [row[3]] if same and row[3] else []
    # Recheck a durable candidate first; never rewrite again just because AI was down.
    if not candidate:
        result = run_council(approval_id, draft_text, topic, ctx=ctx, db_path=db_path,
                             max_rounds=1, max_ai_calls=3, require_ai=True)
        if not unchanged():
            return {'status': 'waiting_ai', 'verdict': 'WAITING_AI'}
        if result.get('verdict') in ('PASS', 'APPROVED'):
            return result
        if result.get('status') in ('skipped', 'waiting_ai'):
            remember('waiting_ai', 'AI kosam waiting; next run retry')
            return dict(result, status='waiting_ai')
        reasons = result.get('reasons') or ['Council quality checks']

    while True:
        if not unchanged():
            return {'status': 'waiting_ai', 'verdict': 'WAITING_AI'}
        if not candidate:
            if attempts >= MAX_APPROVED_REBUILDS:
                return reject(reasons)
            council_learning.remember(topic, draft_text, reasons, db_path)
            raw = _ask_stage(draft_quality.RULES + "\n" + FIXER_PROMPT.format(
                topic=topic, weaknesses='\n'.join(reasons),
                buyer_feedback='Address these exact council reasons; retain the approved buyer and file format',
                draft=draft_text), ctx, db_path)
            if not raw:
                remember('waiting_ai', '; '.join(reasons))
                return {'status': 'waiting_ai', 'verdict': 'WAITING_AI'}
            claimed, attempts = claim_reply()
            if not claimed:
                return reject(reasons)
            candidate = draft_quality.clean(secret_guard.clean_ai_text(raw.strip()))
            issues = (['Fixer reply too short'] if len(candidate) < 200 else
                      save_issues(candidate, approval_id, ctx, db_path))
            if issues:
                council_learning.remember(topic, candidate, issues, db_path)
                reasons, candidate = issues, ''
                remember('repairing', '; '.join(reasons))
                continue
            remember('improved', '; '.join(reasons), candidate)
        result = run_council(None, candidate, topic, ctx=ctx, db_path=db_path,
                             max_rounds=1, max_ai_calls=3, require_ai=True, rewrite=False)
        if not unchanged():
            return {'status': 'waiting_ai', 'verdict': 'WAITING_AI'}
        if result.get('status') in ('waiting_ai', 'skipped'):
            remember('improved', '; '.join(reasons), candidate)
            return dict(result, status='waiting_ai')
        if result.get('verdict') in ('PASS', 'APPROVED'):
            with guardrails.connect(db_path) as conn:
                changed = conn.execute("UPDATE approvals SET payload=?,review=NULL WHERE id=? AND status='approved' AND payload=?",
                                       (candidate, approval_id, draft_text)).rowcount
            if not changed:
                return {'status': 'waiting_ai', 'verdict': 'WAITING_AI'}
            remember('improved', f'{attempts} rebuild tries; passed real council recheck', candidate)
            log_debate(approval_id, attempts + 1, 'council_summary', 'PASS',
                       'Rebuilt candidate passed real AI recheck', db_path=db_path)
            return dict(result, draft_text=candidate)
        previous = reasons
        reasons = result.get('reasons') or ['Council quality checks failed']
        council_learning.remember(topic, candidate, reasons, db_path)
        if reasons == previous or attempts >= MAX_APPROVED_REBUILDS:
            return reject(reasons)
        candidate = ''
        remember('repairing', '; '.join(reasons))
