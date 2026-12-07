"""improver_loop.py — Autonomous self-improvement loop with owner approval.

Runs once a week (Sunday flow). Studies 30 days of database data:
  - Checker scores and reasons
  - Reject reasons
  - Truth check NEEDS FIX reasons
  - Retries
  - Failed task runs

Finds top 3 repeated problems, generates concrete proposed changes with evidence
(counts and example IDs only), and sends cards to Telegram with Approve / Reject buttons.

Approved proposals become active learned rules stored in the database.
They are injected into writer and checker prompts automatically.
Rejected proposals are stored so they are never proposed again.
The owner can list active rules with /rules and turn any rule off with an Off button.
Nothing changes code files at runtime.
"""

import datetime
import re
import sqlite3
import guardrails

REASON_TO_RULE = {
    "audience": ("writer", "Target audience is unclear", "Clearly specify the target buyer persona and their main use case in the BUYER section."),
    "beats_free": ("writer", "Value over free template unclear", "Explain why this product provides unique value beyond standard free templates."),
    "structure": ("writer", "Missing product features/structure", "Break down the product structure into concrete, labelled tabs, pages, or database fields under WHAT'S INSIDE."),
    "search_tags": ("writer", "Incorrect search tag count", "Provide exactly 5 buyer search tag phrases separated by commas under SEARCH TAGS."),
    "too generic": ("writer", "Draft is too generic", "Provide detailed, concrete listing descriptions without generic filler text."),
    "poor quality": ("writer", "Quality concerns reported", "Ensure draft content is detailed, well-formatted, and completely free of placeholders."),
    "bad niche": ("writer", "Niche alignment issues", "Focus strictly on practical, high-utility tools tailored to the target audience."),
    "price": ("writer", "Pricing formatting issues", "Include a clear pricing section matching standard digital product guidelines."),
    "no_formulas": ("builder", "Spreadsheet missing formulas", "Ensure spreadsheet templates include working formulas and calculated fields."),
    "broken_chars": ("builder", "Broken character encodings", "Use standard ASCII characters for quotes, dashes, and symbols."),
    "cut_off": ("builder", "Text cut off in layout", "Format text layout to avoid truncation on pages or listing images."),
    "draft_rewrite": ("writer", "Draft required QA rewrite", "Address QA Checker guidelines directly in the first draft pass to prevent rewrites."),
    "ai_unavailable": ("checker", "AI provider failure during checks", "Use concise prompt structures and graceful fallback rules when AI model responses delay."),
}


# CSD-1: a proposal reaches the owner only when it names ONE concrete change (file / rule / template), a
# before -> after example and the expected effect. Live #11-#13 ("Avoid issues causing rejection for '...'",
# "Handle operational exceptions and retries gracefully") named none; such problems now stay internal.
# field: the Draft line a real example is taken from for "before".
CONCRETE = {
    "audience": {"category": "writer", "title": "Buyer ki use clear ga ledu",
                 "target": "writer rule: BUYER line (draft_writer DRAFT RULES)", "field": "BUYER",
                 "before": "BUYER: families", "after": "BUYER: Families who plan monthly bills together and need one place for due dates",
                 "effect": "'Buyer ki use clear ga ledu' rejects takkuva",
                 "rule": "Write BUYER as one named buyer group plus their job, e.g. 'Families who plan monthly bills together', never just 'families' or 'people'."},
    "structure": {"category": "writer", "title": "Pack details saripoledu",
                  "target": "writer rule: WHAT'S INSIDE list (draft_writer DRAFT RULES)", "field": "WHAT'S INSIDE",
                  "before": "WHAT'S INSIDE: tabs and pages",
                  "after": "WHAT'S INSIDE: Tab 1 Bills (Columns: Bill, Due Date, Amount, Status); Tab 2 Spending Log; Tab 3 Monthly Summary",
                  "effect": "'Pack details improve cheyali' rejects takkuva; builder same tabs build chestundi",
                  "rule": "List WHAT'S INSIDE as 3+ named tabs or pages with their columns, e.g. 'Tab 1 Bills (Columns: Bill, Due Date, Amount, Status)'."},
    "unbuildable": {"category": "writer", "title": "Builder cheyaleni format (app/physical/course)",
                    "target": "format check before writing (draft_writer.plan_format)", "field": "PRODUCT NAME",
                    "before": "PRODUCT NAME: Budget Buddy Mobile App", "after": "PRODUCT NAME: Couples Shared Bills Budget Spreadsheet + FORMAT: sheets",
                    "effect": "'Format the builder cannot make' rejects 0",
                    "rule": "Only write products a registered builder makes (spreadsheet, printable PDF, Notion, Word); never an app, course or physical item."},
    "generic_title": {"category": "writer", "title": "Template filler title",
                      "target": "title rule (draft_writer.GENERIC_TITLE + draft_titles)", "field": "PRODUCT NAME",
                      "before": "Families Budget Spreadsheet Organizing Daily Records", "after": "Families Monthly Budget And Bills Spreadsheet",
                      "effect": "generic titles 0; buyer title chusi ardham chesukuntaru",
                      "rule": "Title = buyer + the job + the format, e.g. 'Families Monthly Budget And Bills Spreadsheet'; never 'Organizing Daily Records' or 'Bundle Pack'."},
    "beats_free": {"category": "writer", "title": "Free template kanna value clear ga ledu",
                   "target": "writer rule: LISTING DESCRIPTION first paragraph", "field": "LISTING DESCRIPTION",
                   "before": "LISTING DESCRIPTION: A simple tool.",
                   "after": "LISTING DESCRIPTION: Shared bills get confusing when two people pay from different accounts. Made for couples, instead of a blank free template.",
                   "effect": "checker 'beats a free template' score perugutundi",
                   "rule": "Open LISTING DESCRIPTION with the buyer's problem and say what it does that a blank free template does not."},
    "search_tags": {"category": "writer", "title": "Search tags count tappu",
                    "target": "writer rule: SEARCH TAGS line", "field": "SEARCH TAGS",
                    "before": "SEARCH TAGS: budget", "after": "SEARCH TAGS: couples budget, shared bills, joint budget, budget spreadsheet, google sheets budget",
                    "effect": "QA checklist '5 search tags' points full",
                    "rule": "Write exactly 5 buyer search phrases in SEARCH TAGS, separated by commas."},
    "duplicate": {"category": "writer", "title": "Idee lanti Pack already undi",
                  "target": "writer rule: new buyer angle (draft_writer.too_similar)", "field": "PRODUCT NAME",
                  "before": "Couples Shared Bills Budget Spreadsheet (second time)", "after": "Roommates Shared Bills Budget Spreadsheet",
                  "effect": "'similar' 24h rejects takkuva",
                  "rule": "Before writing, change the buyer group or the job when a Draft for the same buyer and job already exists."},
    "no_formulas": {"category": "builder", "title": "Spreadsheet lo formulas levu",
                    "target": "builder check: product_builder workbook totals", "field": "",
                    "before": "Monthly Summary tab with typed numbers", "after": "Monthly Summary tab with SUM formulas over each month",
                    "effect": "Truth check 'no formulas' NEEDS FIX takkuva",
                    "rule": "Every summary or total column in a spreadsheet uses a working formula."},
}
_CAUSES = (
    ("unbuildable", r"cannot make|app/physical/course|unbuildable"),
    ("generic_title", r"organizing daily records|template title|filler|generic|too generic"),
    ("duplicate", r"similar|lanti pack already|duplicate"),
    ("audience", r"buyer|audience"),
    ("structure", r"pack details|details|structure|contents|features"),
    ("beats_free", r"free template|beats"),
    ("search_tags", r"search tags|tags \("),
    ("no_formulas", r"formula"),
)
_INTERNAL = r"daily approval limit|owner time|checker problem|archived|auto-approved"


def cause_of(text):
    """The concrete change a reject reason / review points to, or None (stays internal)."""
    low = str(text or "").lower()
    if not low or re.search(_INTERNAL, low):
        return None
    for cause, rx in _CAUSES:
        if re.search(rx, low):
            return cause
    return None


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS learned_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rule_text TEXT NOT NULL,
        category TEXT DEFAULT 'general',
        problem_key TEXT UNIQUE,
        status TEXT DEFAULT 'proposed',
        evidence TEXT,
        created_ts TEXT,
        decided_ts TEXT
    )""")
    conn.commit()
    return conn


def _cutoff_iso(days=30, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return (now - datetime.timedelta(days=days)).isoformat()


def analyze_database(db_path=None, days=30, now=None):
    """Study last 30 days of data and return candidate problem dicts sorted by count desc."""
    conn = connect(db_path)
    cutoff = _cutoff_iso(days=days, now=now)
    problems = {}  # problem_key -> {count, ids, key, title, category, rule_text}

    def add_problem(key, category, title, rule_text, example_id):
        if key not in problems:
            problems[key] = {
                "problem_key": key,
                "category": category,
                "title": title,
                "rule_text": rule_text,
                "count": 0,
                "example_ids": []
            }
        problems[key]["count"] += 1
        if example_id and example_id not in problems[key]["example_ids"]:
            problems[key]["example_ids"].append(example_id)

    # 1. Checker scores and reasons
    try:
        rows = conn.execute("SELECT id, review FROM approvals WHERE (ts >= ? OR ts IS NULL) AND review IS NOT NULL", (cutoff,)).fetchall()
        for app_id, review in rows:
            rev_lower = (review or "").lower()
            ex_id = f"Draft #{app_id}"
            if "audience" in rev_lower:
                cat, title, rule = REASON_TO_RULE["audience"]
                add_problem("checker:audience", cat, title, rule, ex_id)
            if "free template" in rev_lower or "beats" in rev_lower:
                cat, title, rule = REASON_TO_RULE["beats_free"]
                add_problem("checker:beats_free", cat, title, rule, ex_id)
            if "structure" in rev_lower or "missing:" in rev_lower or "features" in rev_lower:
                cat, title, rule = REASON_TO_RULE["structure"]
                add_problem("checker:structure", cat, title, rule, ex_id)
            if "search tags" in rev_lower or "tags (" in rev_lower:
                cat, title, rule = REASON_TO_RULE["search_tags"]
                add_problem("checker:search_tags", cat, title, rule, ex_id)
    except sqlite3.Error:
        pass

    # 2. Reject reasons
    try:
        rows = conn.execute("SELECT id, reason, review FROM approvals WHERE status = 'rejected' AND (decided_ts >= ? OR ts >= ?)", (cutoff, cutoff)).fetchall()
        for app_id, reason, review in rows:
            ex_id = f"Draft #{app_id}"
            reason_clean = (reason or "").strip().lower()
            cause = cause_of(reason_clean)
            if cause:   # CSD-1: one proposal per concrete change, every wording of the reason grouped
                spec = CONCRETE[cause]
                add_problem(f"cause:{cause}", spec["category"], spec["title"], spec["rule"], ex_id)
            elif reason_clean in REASON_TO_RULE:
                cat, title, rule = REASON_TO_RULE[reason_clean]
                add_problem(f"reject:{reason_clean}", cat, title, rule, ex_id)
            elif reason_clean:
                add_problem(f"reject:{reason_clean}", "writer", f"Rejected: {reason_clean}", f"Avoid issues causing rejection for '{reason_clean}'.", ex_id)
            else:
                add_problem("reject:quality", "writer", "Rejected for quality", "Ensure complete compliance with listing quality requirements.", ex_id)
    except sqlite3.Error:
        pass

    # 3. Truth Check NEEDS FIX reasons
    try:
        rows = conn.execute("SELECT approval_id, verdict FROM truth_checks WHERE verdict = 'needs_fix'", ()).fetchall()
        for app_id, verdict in rows:
            ex_id = f"Approval #{app_id}"
            add_problem("truth_fix:needs_fix", "builder", "Truth check reported NEEDS FIX", "Verify all listing promises are fully backed by generated files.", ex_id)
    except sqlite3.Error:
        pass

    try:
        rows = conn.execute("SELECT approval_id, note FROM product_builds WHERE status = 'needs_fix' AND (ts >= ? OR ts IS NULL)", (cutoff,)).fetchall()
        for app_id, note in rows:
            ex_id = f"Approval #{app_id}"
            note_lower = (note or "").lower()
            if "formula" in note_lower:
                cat, title, rule = REASON_TO_RULE["no_formulas"]
                add_problem("truth_fix:no_formulas", cat, title, rule, ex_id)
            elif "character" in note_lower or "broken" in note_lower:
                cat, title, rule = REASON_TO_RULE["broken_chars"]
                add_problem("truth_fix:broken_chars", cat, title, rule, ex_id)
            elif "cut off" in note_lower:
                cat, title, rule = REASON_TO_RULE["cut_off"]
                add_problem("truth_fix:cut_off", cat, title, rule, ex_id)
            else:
                add_problem("truth_fix:general", "builder", "Product build needs fix", "Ensure build scripts validate output files against specifications.", ex_id)
    except sqlite3.Error:
        pass

    # 4. Retries
    try:
        rows = conn.execute("SELECT id, kind, payload FROM tasks WHERE (kind = 'rewrite' OR attempts > 1) AND (finished_ts >= ? OR ts >= ?)", (cutoff, cutoff)).fetchall()
        for task_id, kind, payload in rows:
            ex_id = f"Task #{task_id}"
            cat, title, rule = REASON_TO_RULE["draft_rewrite"]
            add_problem("retry:draft_rewrite", cat, title, rule, ex_id)
    except sqlite3.Error:
        pass

    # 5. Failed runs
    try:
        rows = conn.execute("SELECT id, error FROM tasks WHERE status = 'failed' AND (finished_ts >= ? OR ts >= ?)", (cutoff, cutoff)).fetchall()
        for task_id, error in rows:
            ex_id = f"Task #{task_id}"
            err_str = (error or "").lower()
            if "aiunavailable" in err_str or "ai" in err_str:
                cat, title, rule = REASON_TO_RULE["ai_unavailable"]
                add_problem("failed:ai_unavailable", cat, title, rule, ex_id)
            else:
                add_problem("failed:task_error", "general", "Task execution failed", "Handle operational exceptions and retries gracefully.", ex_id)
    except sqlite3.Error:
        pass

    conn.close()

    candidates = list(problems.values())
    candidates.sort(key=lambda p: (p["count"], p["problem_key"]), reverse=True)
    return candidates


def _cause_key(candidate):
    key = candidate.get("problem_key", "")
    cause = key.split(":", 1)[1] if key.startswith("cause:") else _KEY_CAUSE.get(key)
    return f"cause:{cause}" if cause in CONCRETE else key


def group_candidates(candidates):
    """CSD-1: problems that point to the same concrete change become ONE candidate (counts and examples added)."""
    merged = {}
    for cand in candidates:
        key = _cause_key(cand)
        if key not in merged:
            merged[key] = dict(cand, problem_key=key, example_ids=list(cand["example_ids"]))
            if key.startswith("cause:"):
                spec = CONCRETE[key.split(":", 1)[1]]
                merged[key].update(title=spec["title"], category=spec["category"], rule_text=spec["rule"])
            continue
        row = merged[key]
        row["count"] += cand["count"]
        row["example_ids"] += [e for e in cand["example_ids"] if e not in row["example_ids"]]
    out = list(merged.values())
    out.sort(key=lambda p: (p["count"], p["problem_key"]), reverse=True)
    return out


def retire_vague(conn, now=None):
    """Waiting proposals that name no concrete change (live #11-#13) become internal; returns how many."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    rows = conn.execute("SELECT id, problem_key FROM learned_rules WHERE status='proposed'").fetchall()
    vague = [rid for rid, key in rows if not concrete_change({"problem_key": key or ""})]
    for rid in vague:
        conn.execute("UPDATE learned_rules SET status='internal', decided_ts=? WHERE id=? AND status='proposed'",
                     (now.isoformat(), rid))
    conn.commit()
    return len(vague)


def generate_proposals(db_path=None, days=30, limit=3, now=None):
    """Find top repeated problems not yet proposed/approved/rejected/off, and save proposals."""
    now_dt = now or datetime.datetime.now(datetime.timezone.utc)
    candidates = group_candidates(analyze_database(db_path=db_path, days=days, now=now_dt))
    conn = connect(db_path)
    retire_vague(conn, now_dt)

    existing_keys = {row[0] for row in conn.execute("SELECT problem_key FROM learned_rules").fetchall()}

    proposals = []
    for cand in candidates:
        if len(proposals) >= limit:
            break
        key = cand["problem_key"]
        if key in existing_keys:
            continue

        examples_str = ", ".join(cand["example_ids"][:5]) if cand["example_ids"] else "none"
        evidence_text = f"{cand['count']} occurrence(s) in last {days} days (Examples: {examples_str})"
        change = concrete_change(cand, conn)
        # CSD-1: no concrete change -> recorded as 'internal' (never sent, never proposed again).
        status = "proposed" if change else "internal"
        rule_text = change["rule"] if change else cand["rule_text"]
        cur = conn.execute(
            "INSERT INTO learned_rules (rule_text, category, problem_key, status, evidence, created_ts) VALUES (?, ?, ?, ?, ?, ?)",
            (rule_text, cand["category"], key, status, evidence_text, now_dt.isoformat())
        )
        rule_id = cur.lastrowid
        existing_keys.add(key)
        if not change:
            continue
        proposals.append({
            "id": rule_id,
            "rule_text": rule_text,
            "category": cand["category"],
            "problem_key": key,
            "title": cand["title"],
            "evidence": evidence_text,
            "change": change,
        })

    conn.commit()
    conn.close()
    return proposals


_KEY_CAUSE = {"checker:audience": "audience", "checker:beats_free": "beats_free", "checker:structure": "structure",
              "checker:search_tags": "search_tags", "reject:too generic": "generic_title",
              "truth_fix:no_formulas": "no_formulas"}


def concrete_change(candidate, conn=None):
    """The ONE concrete change for a problem: target, before -> after (a real Draft line when one exists),
    expected effect and the rule text; None when the problem names no concrete change."""
    key = candidate.get("problem_key", "")
    cause = key.split(":", 1)[1] if key.startswith("cause:") else _KEY_CAUSE.get(key)
    spec = CONCRETE.get(cause)
    if not spec:
        return None
    before = spec["before"]
    if spec["field"] and conn is not None:
        for ref in candidate.get("example_ids", [])[:5]:
            match = re.search(r"#(\d+)", ref)
            if not match or not ref.startswith("Draft"):
                continue
            row = conn.execute("SELECT payload FROM approvals WHERE id=?", (int(match.group(1)),)).fetchone()
            line = re.search(rf"(?im)^\s*{re.escape(spec['field'])}\s*:\s*(.+)$", (row[0] if row else "") or "")
            if line and len(line.group(1).strip()) >= 3:
                before = f"{spec['field']}: {line.group(1).strip()[:90]}"
                break
    return {"cause": cause, "target": spec["target"], "before": before, "after": spec["after"],
            "effect": spec["effect"], "rule": spec["rule"]}


def format_proposal_card(proposal):
    """Return (card_text, inline_buttons) for a proposed rule card in Telegram (only concrete proposals)."""
    proposal_id = proposal["id"]
    change = proposal.get("change") or {}
    lines = [f"💡 Self-Improvement Proposal #{proposal_id}: {proposal.get('title') or proposal['problem_key']} "
             f"({proposal['evidence']})"]
    if change:
        lines += [f"Marpu: {change['target']}",
                  f"Mundu: \"{change['before']}\" → Taruvata: \"{change['after']}\"",
                  f"Labham: {change['effect']}"]
    lines.append(f"Proposed Rule ({proposal['category']}): \"{proposal['rule_text']}\"")
    text = "\n".join(lines)
    buttons = [[("✅ Approve", f"imp:a:{proposal_id}"), ("❌ Reject", f"imp:r:{proposal_id}")]]
    return text, buttons


def decide_proposal(rule_id, approved, db_path=None, now=None):
    """Approve or reject a proposed rule."""
    now_dt = now or datetime.datetime.now(datetime.timezone.utc)
    conn = connect(db_path)
    new_status = "approved" if approved else "rejected"
    cur = conn.execute(
        "UPDATE learned_rules SET status = ?, decided_ts = ? WHERE id = ? AND status = 'proposed'",
        (new_status, now_dt.isoformat(), rule_id)
    )
    conn.commit()
    affected = cur.rowcount > 0
    conn.close()
    return affected


def turn_off_rule(rule_id, db_path=None, now=None):
    """Turn an approved rule off."""
    now_dt = now or datetime.datetime.now(datetime.timezone.utc)
    conn = connect(db_path)
    cur = conn.execute(
        "UPDATE learned_rules SET status = 'off', decided_ts = ? WHERE id = ? AND status = 'approved'",
        (now_dt.isoformat(), rule_id)
    )
    conn.commit()
    affected = cur.rowcount > 0
    conn.close()
    return affected


def get_active_rules(category=None, db_path=None):
    """Return list of active rule_text strings."""
    conn = connect(db_path)
    if category:
        rows = conn.execute(
            "SELECT rule_text FROM learned_rules WHERE status = 'approved' AND (category = ? OR category = 'general') ORDER BY id",
            (category,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT rule_text FROM learned_rules WHERE status = 'approved' ORDER BY id"
        ).fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_active_rules_block(category=None, db_path=None):
    """Return a formatted text block of active rules to inject into prompts, or empty string."""
    rules = get_active_rules(category=category, db_path=db_path)
    if not rules:
        return ""
    lines = ["\nLearned Rules (follow these strictly):"]
    lines.extend(f"- {r}" for r in rules)
    return "\n".join(lines)


def list_active_rules(db_path=None):
    """Return list of active rule dicts."""
    conn = connect(db_path)
    rows = conn.execute(
        "SELECT id, rule_text, category FROM learned_rules WHERE status = 'approved' ORDER BY id"
    ).fetchall()
    conn.close()
    return [{"id": r[0], "rule_text": r[1], "category": r[2]} for r in rows]


def format_rules_list(db_path=None):
    """Format the /rules output and inline Off buttons for Telegram."""
    rules = list_active_rules(db_path)
    if not rules:
        return "No active learned rules.", None

    lines = ["📜 Active Learned Rules:\n"]
    buttons = []
    for r in rules:
        lines.append(f"#{r['id']} [{r['category']}]: {r['rule_text']}")
        buttons.append([("Off #" + str(r['id']), f"imp:off:{r['id']}")])

    return "\n".join(lines), buttons


def handle_callback(data, db_path=None):
    """Handle Telegram callback for improver_loop (imp:a:ID, imp:r:ID, imp:off:ID)."""
    m = re.match(r"^imp:(a|r|off):(\d+)$", data or "")
    if not m:
        return None
    action, rule_id = m.group(1), int(m.group(2))
    conn = connect(db_path)
    row = conn.execute("SELECT id, rule_text, status FROM learned_rules WHERE id = ?", (rule_id,)).fetchone()
    conn.close()
    if not row:
        return f"Rule #{rule_id} not found."

    if action == "a":
        if decide_proposal(rule_id, True, db_path=db_path):
            return f"Approved rule #{rule_id}: \"{row[1]}\" is now active."
        return f"Rule #{rule_id} could not be approved (status: {row[2]})."
    elif action == "r":
        if decide_proposal(rule_id, False, db_path=db_path):
            return f"Rejected proposal #{rule_id}. It will not be proposed again."
        return f"Proposal #{rule_id} could not be rejected (status: {row[2]})."
    elif action == "off":
        if turn_off_rule(rule_id, db_path=db_path):
            return f"Switched off learned rule #{rule_id}."
        return f"Rule #{rule_id} could not be turned off (status: {row[2]})."
    return None


def maybe_run_weekly(send_fn, get_state_fn, set_state_fn, db_path=None, now=None):
    """Run improver loop on Sundays once a week."""
    if not guardrails.automation_allowed(db_path):
        return 0
    now_dt = now or datetime.datetime.now(datetime.timezone.utc)
    if now_dt.weekday() != 6:  # 6 is Sunday
        return 0

    today_str = now_dt.date().isoformat()
    if get_state_fn("improver_loop_last_day", None, db_path) == today_str:
        return 0

    proposals = generate_proposals(db_path=db_path, now=now_dt)
    import message_diet
    if proposals:
        rows=['Sunday Proposals:']
        for prop in proposals:
            text, buttons=format_proposal_card(prop)
            rows.append(text)
        message_diet.enqueue('\n'.join(rows),db_path,now_dt,group='proposal')
    set_state_fn("improver_loop_last_day", today_str, db_path)
    return len(proposals)
