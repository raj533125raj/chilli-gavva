"""tools/factory_rehearsal.py — CNA-1: the live 1-2 Dec build stall, rebuilt and run through the REAL build step.

Live evidence (Telegram 1-2 Dec): 29 approved Drafts, 20 packs, "Products built today: 0",
item #8 failing 7 times ("truth_or_build: Spec could not be read"), AI providers Groq + Gemini failing.

This tool makes a private temp database with that shape and runs product_pipeline.run_pending (the same
function the cloud build step calls) with every AI provider down. Nothing leaves the temp folder: no
network, no Telegram, no real database, no repo files.

    python3 tools/factory_rehearsal.py        # prints FACTORY REHEARSAL: PASS / FAIL
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DRAFT = """PRODUCT NAME: {name}
BUYER: {buyer}
PRICE: [amount]
PLATFORM: Gumroad
FILE FORMAT: {file_format}
PAGES: {count} {units}
ORIENTATION: Portrait
LICENSE: Personal use only
DELIVERY: Instant download
WHAT'S INSIDE: {inside}
HOW TO USE: Step 1 download the file. Step 2 open it in your usual app. Step 3 replace the sample rows with your own items and keep it open during the week.
LISTING TITLE: {name} Digital Download
LISTING DESCRIPTION: A calm, clean {kind} that keeps everything for one task in one place. It opens in common free apps, uses plain labels and comes with sample rows you can replace. Personal use only.
SEARCH TAGS: {tags}
"""

# Eight approved Drafts without files (live: 29 approved - 20 packs - #8 = 8).
NEW_DRAFTS = [
    ("Budget Sheets Agent", "Families Monthly Budget Spreadsheet", "people who want a simple monthly money overview",
     "spreadsheet", "Tab 1 Monthly Budget (Columns: Category, Planned, Actual, Difference), Tab 2 Bills (Columns: Bill, Due Date, Status)",
     "budget spreadsheet, monthly budget, expense tracker, bill tracker, money planner"),
    ("Freelancer Trackers Agent", "Freelancer Invoice Tracker", "freelancers who send invoices every month", "tracker",
     "Tab 1 Invoices (Columns: Client, Amount, Due Date, Status), Tab 2 Clients (Columns: Name, Email, Notes)",
     "invoice tracker, freelancer template, client tracker, payment log, small business"),
    ("ADHD Planners Agent", "Adults Gentle Focus Daily Planner", "adults who like short, visual daily plans",
     "printable planner", "Page 1 Daily Plan (top 3 tasks, time blocks), Page 2 Brain Dump, Page 3 Weekly Review",
     "daily planner, focus planner, printable planner, adhd planner, to do list"),
    ("2027 Planners Agent", "2027 Teacher Monthly Lesson Planner", "teachers who plan the school year on paper",
     "dated planner", "Year at a glance, 12 monthly calendar pages for 2027, class roster page, lesson notes page",
     "2027 planner, teacher planner, monthly planner, printable calendar, dated planner"),
    ("Resume Bundle Agent", "Jobseekers ATS Resume Template Bundle", "job seekers who want a clean single-column resume",
     "resume bundle", "Word resume with standard headings, Word cover letter, Excel job application tracker",
     "ats resume, resume template, cover letter, job tracker, word resume"),
    ("Budget Sheets Agent", "Renters Moving Cost Spreadsheet", "renters planning a move to a new home", "spreadsheet",
     "Tab 1 Moving Costs (Columns: Item, Planned, Actual, Difference), Tab 2 Moving Tasks (Columns: Task, Due Date, Status)",
     "moving budget, moving checklist, renters, cost tracker, spreadsheet"),
    ("Freelancer Trackers Agent", "Tutors Lesson Payment Log", "private tutors who track lesson payments", "tracker",
     "Tab 1 Lessons (Columns: Student, Amount, Due Date, Status), Tab 2 Students (Columns: Name, Subject, Notes)",
     "tutor tracker, lesson log, payment tracker, tutoring, spreadsheet"),
    ("ADHD Planners Agent", "Students Time Blindness Study Planner", "students who lose track of study time",
     "printable planner", "Page 1 Study Plan (top 3 tasks, time blocks), Page 2 Brain Dump, Page 3 Weekly Review",
     "study planner, time blindness, printable planner, adhd planner, student planner"),
]

# Item #8: an old approved Draft whose spec can never be made (here: a risky promise the rules block).
STUCK_DRAFT = DRAFT.format(name="Guaranteed Income Side Hustle Sheet", buyer="people who want extra income",
                           file_format="XLSX", count=2, units="sheets", kind="spreadsheet",
                           inside="Tab 1 Income (Columns: Source, Amount, Date)",
                           tags="side hustle, income, spreadsheet, money, tracker").replace(
    "LISTING DESCRIPTION: ", "LISTING DESCRIPTION: Guaranteed income in 30 days. ")


def _payload(name, buyer, kind, inside, tags):
    sheets = "Tab 1" in inside
    return DRAFT.format(name=name, buyer=buyer, kind=kind, inside=inside, tags=tags,
                        file_format="XLSX" if sheets else "DOCX" if "resume" in kind else "PDF",
                        count=2 if sheets else 4, units="sheets" if sheets else "pages")


def make_live_db(db, now=None):
    """29 approved Drafts: 20 READY packs, #8 failed 7 times, 8 approved without files. Returns ids."""
    import checker
    import guardrails
    import product_builder
    import product_pipeline
    now = now or dt.datetime(2026, 12, 2, 6, 0, tzinfo=dt.timezone.utc)
    review = checker.format_review(84, [], "pass")
    stamp = (now - dt.timedelta(days=4)).replace(tzinfo=None).isoformat()
    conn = guardrails.connect(db)
    product_pipeline.connect(db).close()
    product_builder.connect(db).close()
    ready, new = [], []
    for aid in range(1, 22):
        if aid == 8:
            conn.execute("INSERT INTO approvals (id, ts, kind, title, payload, review, status) VALUES (?,?,?,?,?,?,?)",
                         (8, stamp, "public_draft", "Draft: [Budget Sheets Agent] Guaranteed Income Side Hustle Sheet",
                          STUCK_DRAFT, review, "approved"))
            continue
        conn.execute("INSERT INTO approvals (id, ts, kind, title, payload, review, status) VALUES (?,?,?,?,?,?,?)",
                     (aid, stamp, "public_draft", f"Draft: [Budget Sheets Agent] Ready pack {aid}",
                      _payload(f"Ready Pack {aid}", "families", "spreadsheet", "Tab 1 Bills (Columns: Bill, Amount)",
                               "budget, bills, spreadsheet, family, money"), review, "approved"))
        conn.execute("INSERT INTO product_deliveries (approval_id, status, folder) VALUES (?, 'ready', ?)",
                     (aid, f"{aid}-ready-pack"))
        ready.append(aid)
    conn.execute("INSERT INTO product_deliveries (approval_id, status, reason, fails) VALUES (8, 'retry', ?, 7)",
                 ("Product #8: truth_or_build: Spec could not be read",))
    for agent, name, buyer, kind, inside, tags in NEW_DRAFTS:
        cur = conn.execute("INSERT INTO approvals (ts, kind, title, payload, review, status) VALUES (?,?,?,?,?,?)",
                           (stamp, "public_draft", f"Draft: [{agent}] {name}",
                            _payload(name, buyer, kind, inside, tags), review, "approved"))
        new.append(cur.lastrowid)
    conn.commit()
    conn.close()
    return {"ready": ready, "stuck": 8, "new": new}


def run_build_step(db, out_dir, day="2026-12-02", max_time_seconds=600):
    """The real product_pipeline.run_pending with every AI provider down. Returns results + AI call count."""
    import product_pipeline
    calls = []

    def dead_ai(*args, **kwargs):   # Groq + Gemini failing: no answer at all
        calls.append(1)
        return ""

    with mock.patch.object(product_pipeline, "_allowed", return_value=True), \
            mock.patch("notify.send", return_value=True), \
            mock.patch("telegram_inbox.send_text", return_value=True), \
            mock.patch("product_repair.run_daily", return_value=None):
        results = product_pipeline.run_pending(db_path=db, out_dir=out_dir, llm=dead_ai, day=day,
                                               notify_fn=lambda text: None, max_time_seconds=max_time_seconds)
    return {"results": results, "ai_calls": len(calls),
            "built": [r["id"] for r in results if r["status"] == "prepared"]}


def main():
    os.environ.setdefault("CHILLI_TEST", "1")
    with tempfile.TemporaryDirectory(prefix="factory-rehearsal-") as tmp:
        db = os.path.join(tmp, "agent_data.db")
        ids = make_live_db(db)
        out = run_build_step(db, os.path.join(tmp, "products"))
        order = [r["id"] for r in out["results"]]
        ok = len(out["built"]) >= 4 and (8 not in order or order.index(8) == len(order) - 1)
        for r in out["results"]:
            print(f"  #{r['id']}: {r['status']} {r.get('folder') or r.get('reason') or ''}")
        print(f"Approved without files: {len(ids['new']) + 1}; built with AI down: {len(out['built'])}; "
              f"AI calls tried: {out['ai_calls']}")
        print("FACTORY REHEARSAL: " + ("PASS" if ok else "FAIL"))
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
