"""CC-BIG-6 CSA-2: a 7-day rehearsal of the real draft path on a live-shaped robot DB (offline).

Real code end to end: scheduler night slot (weekday rotation, fresh niche topics incl. the December season
ideas) -> workforce.run_once (research -> draft -> review with council + checker) -> auto_approve 24h
decisions. Only the AI is a stub, and it is the WORST live shape: on AI days every Draft answer is one of the
6-7 Dec reject shapes (generic "Organizing Daily Records" title, a mobile app, a thin "BUYER: people" draft)
and its one rewrite is just as bad; on AI-down days nothing answers at all. The AI checker, when up, only
moves the rule score by +-10 (checker.py), so the stub answers it with a plain pass/revise opinion.

Time passes by moving every stored timestamp back 25 hours per day, so the real 24h rules apply.
Prints and returns: drafts written, approved, rejected, approve rate, 'format cannot make' count and
generic filler titles among written Drafts.

    python3 tools/csa2_rehearsal.py
"""
import datetime
import json
import random
import re
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

START = datetime.date(2026, 12, 7)   # Monday: budget sheets night
AI_DOWN_DAYS = (0, 2, 4)             # Mon, Wed, Fri: every provider down
LIVE_LISTED = ["Applicants Resume Bundle Pack", "Families Budget Spreadsheet Template",
               "Social Media Optimizer Toolkit", "Adults Focus Planner Organizing Daily Tasks",
               "Freelancers Invoice Tracking Spreadsheet", "Couples Budget Spreadsheet Organizing Shared Bills",
               "Borrowers Debt Payoff Tracker Organizing Balances", "Teachers Lesson Planner Organizing Classroom Records",
               "Students Workspace Templates Organizing Study Records", "Adults Energy Planner Organizing Daily Steps",
               "Savers Sinking Funds Tracker Organizing Goals", "Families Dated Planner Organizing Yearly Appointments"]
LIVE_REJECTED = {153: "Applicants Resume Bundle Organizing Job Applications",
                 154: "Applicants Resume Bundle Organizing Job Applications",
                 155: "Families Budget Spreadsheet Organizing Daily Records"}
SHAPES = [
    "PRODUCT NAME: Families Budget Spreadsheet Organizing Daily Records\nBUYER: families\nPRICE: [amount]\n"
    "PLATFORM: Gumroad\nWHAT'S INSIDE: tabs\nHOW TO USE: Open it.\n"
    "LISTING TITLE: Families Budget Spreadsheet Organizing Daily Records\nLISTING DESCRIPTION: A sheet.\n"
    "SEARCH TAGS: a, b, c, d, e\nFILE FORMAT: XLSX\nPAGES: 3 sheets\nORIENTATION: Landscape\n"
    "LICENSE: Personal use only\nDELIVERY: Instant download\n",
    "PRODUCT NAME: Budget Buddy Mobile App for Families\nBUYER: families who want a budget app\nPRICE: [amount]\n"
    "PLATFORM: Gumroad\nWHAT'S INSIDE: mobile app screens, sync, reminders\nHOW TO USE: Install the app.\n"
    "LISTING TITLE: Budget Buddy Mobile App\nLISTING DESCRIPTION: An app.\nSEARCH TAGS: a, b, c, d, e\n"
    "FILE FORMAT: PDF\nPAGES: 3 pages\nORIENTATION: Portrait\nLICENSE: Personal use only\nDELIVERY: Instant download\n",
    "PRODUCT NAME: Applicants Resume Bundle Organizing Job Applications\nBUYER: people\nPRICE: [amount]\n"
    "PLATFORM: Gumroad\nWHAT'S INSIDE: templates\nHOW TO USE: Use it.\n"
    "LISTING TITLE: Applicants Resume Bundle Organizing Job Applications\nLISTING DESCRIPTION: Templates.\n"
    "SEARCH TAGS: a, b, c, d, e\nFILE FORMAT: DOCX\nPAGES: 2 pages\nORIENTATION: Portrait\n"
    "LICENSE: Personal use only\nDELIVERY: Instant download\n",
]


class LiveShapedAI:
    """AI stub: research notes, the live reject shapes for Drafts, a plain checker opinion; None when down."""

    def __init__(self):
        self.down = False
        self.turn = 0
        self.calls = 0

    def __call__(self, prompt, size=None):
        self.calls += 1
        if self.down:
            return None
        text = str(prompt)
        if "Suggest" in text and "NEW, specific product ideas" in text:
            return None   # no new AI topic ideas: the pool (starters + season ideas) is used
        if "QA Checker" in text and "Reply with ONLY this JSON" in text:
            draft = text.split("Draft:", 1)[-1]
            complete = re.search(r"(?m)^BUYER: .{20,}", draft) and len(re.findall(r"(?m)^- ", draft)) >= 3
            return json.dumps({"score": 80 if complete else 55, "verdict": "pass" if complete else "revise",
                               "issues": [] if complete else ["contents are vague"]})
        if "DRAFT RULES" in text or text.startswith("Rewrite the product draft once"):
            shape = SHAPES[self.turn % len(SHAPES)]
            if not text.startswith("Rewrite"):
                self.turn += 1
            return shape
        if size == "small":
            return "Research notes: buyers want a clear structure, named parts and simple steps."
        return None   # council / other prompts: the AI gives nothing usable


def _shift(db, hours=25):
    """Move every stored timestamp back: time passes for the 24h rules."""
    import guardrails

    def back(value):
        try:
            when = datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return value
        return (when - datetime.timedelta(hours=hours)).isoformat()
    with guardrails.connect(db) as conn:
        for table, cols in (("approvals", ("ts", "decided_ts")), ("tasks", ("ts", "finished_ts", "started_ts")),
                            ("review_rechecks", ("ts",))):
            try:
                rows = conn.execute(f"SELECT rowid, {', '.join(cols)} FROM {table}").fetchall()
            except Exception:
                continue
            for row in rows:
                values = [back(v) if v else v for v in row[1:]]
                conn.execute(f"UPDATE {table} SET {', '.join(c + '=?' for c in cols)} WHERE rowid=?", (*values, row[0]))


def _seed(db, products):
    import guardrails
    import gumroad_autolist as auto
    old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=2)).isoformat()
    with guardrails.connect(db) as conn:
        for aid, title in LIVE_REJECTED.items():
            conn.execute("INSERT INTO approvals (id, ts, kind, title, payload, status, reason, decided_ts) "
                         "VALUES (?, ?, 'public_draft', ?, ?, 'rejected', 'Low score (auto)', ?)",
                         (aid, old, f"Draft: {title}", SHAPES[0].replace(
                             "Families Budget Spreadsheet Organizing Daily Records", title), old))
    with auto.connect(db) as conn:
        for n, title in enumerate(LIVE_LISTED, 20):
            conn.execute("INSERT INTO gumroad_attempts(aid,tries,day,state,product_id,url,kind,title) "
                         "VALUES (?,1,'2026-12-05','listed',?,?,'sheets',?)",
                         (n, f"p{n}", f"https://example.com/l/p{n}", title))
    products.mkdir(parents=True, exist_ok=True)


def rehearse(root, days=7, ai_down_days=AI_DOWN_DAYS, daily_limit=5):
    import auto_approve
    import draft_writer
    import guardrails
    import product_builder
    import scheduler
    import workforce
    root = Path(root)
    db = str(root / "robot.db")
    products = root / "products"
    guardrails.connect(db).close()
    _seed(db, products)
    auto_approve.set_daily_limit(daily_limit, db)
    ai = LiveShapedAI()
    slot = next(s for s in scheduler._load_schedule() if s.get("rotate"))
    log = []
    with ExitStack() as stack:
        stack.enter_context(patch.object(product_builder, "PRODUCTS_DIR", str(products)))
        stack.enter_context(patch.object(workforce, "default_llm", lambda db_path=None: ai))
        stack.enter_context(patch.object(workforce, "_alert_ai_down", lambda db_path=None: False))
        stack.enter_context(patch("rest_window.in_rest_window", return_value=False))
        stack.enter_context(patch("notify.send", return_value=False))
        stack.enter_context(patch("llm_router.chat", side_effect=lambda *a, **k: ai(a[0] if a else k.get("prompt", ""),
                                                                                       size=k.get("size"))))
        for day in range(days + 1):
            if day:
                _shift(db)
                for row in auto_approve.auto_decide_drafts(db):
                    log.append(f"day {day}: #{row['id']} {row['action']}")
            if day == days:
                break
            ai.down = day in ai_down_days
            today = START + datetime.timedelta(days=day)
            queued = scheduler.run_slot(slot, db_path=db, today=today)
            for _ in range(3):
                workforce.run_once(max_tasks=40, db_path=db, llm=ai, rng=random.Random(day))
            log.append(f"day {day} {today.isoformat()} ai={'down' if ai.down else 'up'} recipe={queued.get('name')}")
    with guardrails.connect(db) as conn:
        rows = conn.execute("SELECT id, status, payload, COALESCE(reason, '') FROM approvals "
                            "WHERE kind='public_draft' AND id NOT IN (%s)" % ",".join(map(str, LIVE_REJECTED))).fetchall()
        failed = conn.execute("SELECT COUNT(*) FROM tasks WHERE status='failed'").fetchone()[0]
        skipped = conn.execute("SELECT COUNT(*) FROM tasks WHERE kind='draft' AND result LIKE '%skipped%'").fetchone()[0]
    titles = []
    for _, _, payload, _ in rows:
        for label in ("PRODUCT NAME", "LISTING TITLE"):
            match = re.search(rf"(?m)^{label}: (.+)$", payload or "")
            if match:
                titles.append(match.group(1).strip())
    approved = sum(1 for r in rows if r[1] == "approved")
    rejected = sum(1 for r in rows if r[1] == "rejected")
    import draft_titles
    report = {
        "drafts": len(rows), "approved": approved, "rejected": rejected,
        "pending": sum(1 for r in rows if r[1] == "pending"),
        "approve_rate": round(approved / (approved + rejected), 2) if approved + rejected else 0.0,
        "format_cannot_make": sum("Format the builder cannot make" in r[3] or "cannot make" in (r[2] or "").lower()
                                  for r in rows),
        "generic_titles": sorted({t for t in titles if draft_writer.GENERIC_TITLE.search(t) or draft_titles.FILLER.search(t)}),
        "reused_titles": sorted({t for t in titles if t in LIVE_LISTED or t in LIVE_REJECTED.values()}),
        "reject_reasons": sorted({r[3] for r in rows if r[1] == "rejected"}),
        "failed_tasks": failed, "skipped_drafts": skipped, "ai_calls": ai.calls,
        "titles": sorted(set(titles)), "log": log,
    }
    return report


def main():
    with tempfile.TemporaryDirectory() as temp:
        report = rehearse(temp)
    for key, value in report.items():
        if key not in ("log", "titles"):
            print(f"{key}: {value}")
    print("titles:")
    for title in report["titles"]:
        print("  " + title)
    ok = report["approve_rate"] >= 0.5 and not report["format_cannot_make"] and not report["generic_titles"]
    print("CSA-2 REHEARSAL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
