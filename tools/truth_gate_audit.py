"""tools/truth_gate_audit.py — B12-U1: why does the truth gate hold packs? (live /health: "truth 10%").

Runs the SAME build path the cloud uses (launch_pack.build_launch_pack: builder -> listing from facts ->
truth_check -> deep QA) on
  * the 12 real-like packs: two AI-shaped spec replies per niche, written the way the free models answer
    (they copy the prompt's example shape: one page, one database row, short markdown, 5 tags, and they
    add the usual marketing words), read through product_builder.request_spec with a fake model;
  * every registered format (tools/sell_proof.py specs).
Prints one row per pack: pack, verdict, reason held. Nothing leaves a temp folder; no network.

    python3 tools/truth_gate_audit.py            # table
    python3 tools/truth_gate_audit.py --json
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

_DESC = ("A calm, practical {what} for {buyer}. Everything for one job sits in one place, with plain labels "
         "and example rows you can replace.\n\nOpen it, follow the short guide and keep it next to you during "
         "the week. Personal use only.")
# The marketing style the free models also write (live listings had "**", bullet lists and app names).
_DESC_AI = ("**Stay on top of it all!** This {what} is designed for {buyer} who want less stress.\n\n"
            "**What's inside:**\n- {part} tab with easy sections\n- Weekly Review page\n- Notes section\n\n"
            "**Why you'll love it:**\n- Works in Excel, Google Sheets, GoodNotes and Notion\n"
            "- Print as many times as you like\n- Instant digital download\n\nPersonal use only.")

# Two AI-shaped replies per niche. Each one copies the prompt example's shape like the free models do.
REAL_LIKE = [
    ("Budget Sheets Agent", "Monthly Bills Budget Spreadsheet",
     {"sheets": [{"name": "Monthly Budget", "columns": [{"name": "Category", "type": "text"},
                                                       {"name": "Planned", "type": "money"},
                                                       {"name": "Actual", "type": "money"}],
                  "rows": [["Rent", 1200, 1200]], "balance": {"in": "Planned", "out": "Actual"}}]},
     "budget spreadsheet"),
    ("Budget Sheets Agent", "Home Cleaning Schedule Sheets for Remote Workers",
     {"sheets": [{"name": "Weekly Cleaning", "columns": [{"name": "Task", "type": "text"},
                                                        {"name": "Day", "type": "text"},
                                                        {"name": "Status", "type": "text", "options": ["Done", "Open"]}],
                  "rows": [["Vacuum living room", "Monday", "Open"]]}]},
     "cleaning schedule spreadsheet"),
    ("Freelancer Trackers Agent", "Freelancer Invoice and Client Tracker",
     {"sheets": [{"name": "Invoices", "columns": [{"name": "Date", "type": "date"}, {"name": "Client", "type": "text"},
                                                 {"name": "Amount", "type": "money"},
                                                 {"name": "Status", "type": "text", "options": ["Paid", "Unpaid"]},
                                                 {"name": "Due Date", "type": "date"}],
                  "rows": [["2026-01-05", "Sample Client", 450, "Unpaid", "2026-01-20"]],
                  "overdue": {"due": "Due Date", "status": "Status", "done": "Paid"},
                  "balance": {"in": "Amount", "out": ""}}]},
     "invoice tracker"),
    ("Freelancer Trackers Agent", "Reference Request Kit for Job Seekers",
     {"sheets": [{"name": "References", "columns": [{"name": "Name", "type": "text"}, {"name": "Asked On", "type": "date"},
                                                   {"name": "Status", "type": "text", "options": ["Asked", "Agreed"]}],
                  "rows": [["Sample Reference", "2026-01-05", "Asked"]]}]},
     "reference tracker"),
    ("ADHD Planners Agent", "Energy-Based Daily Planner for Busy Adults",
     {"daily_page": True, "pages": [{"title": "Energy-Based Daily Plan", "subtitle": "Plan by energy, not by the clock",
                                     "sections": [{"heading": "Energy check", "type": "checklist", "items": ["High", "Medium", "Low"]},
                                                  {"heading": "Top 3 tasks", "type": "lines", "count": 3},
                                                  {"heading": "Time blocks", "type": "schedule",
                                                   "slots": ["Morning", "Midday", "Afternoon", "Evening"]}]}]},
     "printable daily planner"),
    ("ADHD Planners Agent", "Time-Block Planner for Freelancers",
     {"daily_page": True, "pages": [{"title": "Time Blocks", "subtitle": "One block at a time",
                                     "sections": [{"heading": "Blocks", "type": "schedule",
                                                   "slots": ["9:00", "11:00", "14:00", "16:00"]}]}]},
     "time block planner"),
    ("Notion Templates Agent", "Client Projects Notion Template",
     {"pages": [{"title": "Start Here", "markdown": "# Start Here\n\nHow to use this template..."}],
      "databases": [{"name": "Clients", "columns": ["Name", "Status", "Next Follow-up", "Notes"],
                     "rows": [["Sample Client", "Lead", "2026-01-10", "Sent intro email"]]}]},
     "notion template"),
    ("Notion Templates Agent", "Entry-Level Internship Bundle: Notion Job Hunt Board",
     {"pages": [{"title": "Start Here", "markdown": "# Start Here\n\nImport the files and add your applications."},
                {"title": "Weekly Review", "markdown": "# Weekly Review\n\nLook at open applications every Friday."}],
      "databases": [{"name": "Applications", "columns": ["Company", "Role", "Status", "Applied On"],
                     "rows": [["Sample Co", "Intern", "Applied", "2026-01-10"],
                              ["Example Ltd", "Assistant", "Interview", "2026-01-12"]]}]},
     "notion job tracker"),
    ("2027 Planners Agent", "2027 Monthly Wall Planner",
     {"calendar": "jan-dec", "pages": [{"title": "Goals", "subtitle": "Three goals for the year",
                                        "sections": [{"heading": "Goals", "type": "lines", "count": 3}]}]},
     "2027 planner"),
    ("2027 Planners Agent", "2027 Teacher Lesson Planner",
     {"calendar": "jan-dec", "pages": [{"title": "Class Roster", "subtitle": "One line per student",
                                        "sections": [{"heading": "Students", "type": "lines", "count": 12}]}]},
     "teacher planner 2027"),
    ("Resume Bundle Agent", "ATS Resume and Cover Letter Bundle",
     {"resume": {"sections": [{"heading": "Professional Summary", "bullets": ["[Two lines about you]"]},
                              {"heading": "Experience", "bullets": ["[Job Title], [Company], [Dates]",
                                                                    "[Result you achieved, with a number]"]}]},
      "cover_letter": {"paragraphs": ["Dear [Hiring Manager Name],", "[Why this role]", "Kind regards,", "[Your Name]"]}},
     "ats resume"),
    ("Resume Bundle Agent", "Career Change Resume Template",
     {"resume": {"sections": [{"heading": "Summary", "bullets": ["[Who you are]"]},
                              {"heading": "Skills", "bullets": ["[Skill 1]", "[Skill 2]"]},
                              {"heading": "Experience", "bullets": ["[Job Title], [Company], [Dates]"]}]},
      "cover_letter": {"paragraphs": ["Dear [Hiring Manager Name],", "[Why you are changing careers]",
                                      "Kind regards,", "[Your Name]"]}},
     "resume template"),
]


def ai_reply(niche, title, body, what, style="plain"):
    """The JSON a free model sends back for this draft (same shape as product_builder.spec_prompt's example)."""
    import product_builder
    info = product_builder.NICHES[niche]
    reply = {"name": title[:60], "short_name": product_builder._slug(title),
             "listing": {"title": title, "description": (_DESC if style == "plain" else _DESC_AI).format(
                             what=what, buyer=info["buyer"].split(",")[0].lower(), part=_first_part(body)),
                         "tags": [what, "digital download", "printable", "template", "organizer"],
                         "price_usd": info["price"], "buyer": info["buyer"], "platform": info["platform"]},
             "instructions": ["Download the files.", "Open the guide first.", "Replace the example rows."],
             "cover_image_idea": f"Clean cover for {title}", "kind": info["kind"]}
    reply.update(copy.deepcopy(body))
    return json.dumps(reply)


def _first_part(body):
    for key, field in (("sheets", "name"), ("pages", "title"), ("databases", "name")):
        if body.get(key):
            return body[key][0][field]
    return "Main"


def _draft(title, what):
    return (f"PRODUCT NAME: {title}\nBUYER: adults\nPRICE: [amount]\nPLATFORM: Gumroad\n"
            f"WHAT'S INSIDE: a {what}\nLISTING TITLE: {title}\n"
            f"LISTING DESCRIPTION: A calm {what} with plain labels. Personal use only.\n"
            f"SEARCH TAGS: {what}, template, organizer\n")


def _db(tmp):
    import guardrails
    import product_builder
    import product_pipeline
    db = os.path.join(tmp, "audit.db")
    guardrails.connect(db).close()
    product_pipeline.connect(db).close()
    product_builder.connect(db).close()
    return db


def _row(conn, aid, niche, title, payload):
    conn.execute("INSERT INTO approvals (id, ts, kind, title, payload, review, status) VALUES (?,?,?,?,?,?,?)",
                 (aid, "2026-12-10T00:00:00", "public_draft", f"Draft: [{niche}] {title}", payload, "", "approved"))


def _kit(folder, out):
    """The kit stage exactly as product_pipeline runs it: prepare_upload must not raise."""
    import product_pipeline
    try:
        product_pipeline.prepare_upload(folder, out)
        return "kit OK", ""
    except Exception as error:
        return "KIT FAIL", f"Upload kit: {type(error).__name__}: {error}"[:200]


def _result(name, built, out):
    reasons = [r for r in built.get("reasons", []) if not r.startswith("Complete upload-ready")]
    ok = built.get("status") == "ready"
    kit, why = _kit(built["folder"], out) if ok else ("-", "")
    return {"pack": name, "verdict": "truth OK" if ok else "HELD", "kit": kit,
            "quality": built.get("pack_quality"),
            "reasons": (reasons or ([built["reason"]] if built.get("reason") else [])) + ([why] if why else []),
            "folder": built.get("folder", "")}


def audit(keep=None):
    """Build every pack through launch_pack and return one row per pack."""
    os.environ.setdefault("CHILLI_TEST", "1")
    import guardrails
    import launch_pack
    import sell_proof
    rows = []
    tmp_ctx = tempfile.TemporaryDirectory(prefix="truth_audit_") if not keep else None
    tmp = keep or tmp_ctx.name
    os.makedirs(tmp, exist_ok=True)
    try:
        db, out = _db(tmp), os.path.join(tmp, "products")
        conn = guardrails.connect(db)
        for i, (niche, title, _body, what) in enumerate(REAL_LIKE):
            _row(conn, 1000 + i, niche, title, _draft(title, what))
        niche_for = {"sheets": "Budget Sheets Agent", "biz_sheets": "Freelancer Trackers Agent",
                     "notion": "Notion Templates Agent", "dated_planner": "2027 Planners Agent",
                     "resume": "Resume Bundle Agent"}
        for i, kind in enumerate(sell_proof.FORMAT_ORDER):
            _row(conn, 2000 + i, niche_for.get(kind, "ADHD Planners Agent"), kind, _draft(kind, kind))
        conn.commit()
        conn.close()
        with mock.patch.object(launch_pack, "is_eligible", return_value=True):
            for i, (niche, title, body, what) in enumerate(REAL_LIKE):
                reply = ai_reply(niche, title, body, what, style="plain" if i % 2 == 0 else "marketing")
                try:
                    built = launch_pack.build_launch_pack(1000 + i, db_path=db, out_dir=out, llm=lambda *a, **k: reply)
                except Exception as error:   # one broken pack must not hide the others
                    built = {"status": "error", "reason": f"{type(error).__name__}: {error}"[:200]}
                rows.append(dict(_result(f"real:{title[:34]}", built, out), group="real"))
            for i, kind in enumerate(sell_proof.FORMAT_ORDER):
                try:
                    built = launch_pack.build_launch_pack(2000 + i, db_path=db, out_dir=out,
                                                          spec=copy.deepcopy(sell_proof.spec_for(kind)))
                except Exception as error:
                    built = {"status": "error", "reason": f"{type(error).__name__}: {error}"[:200]}
                rows.append(dict(_result(f"format:{kind}", built, out), group="format"))
    finally:
        if tmp_ctx:
            tmp_ctx.cleanup()
    return rows


def table(rows):
    lines = [f"{'Pack':44} {'Verdict':9} {'Kit':8} Reason held", "-" * 110]
    for row in rows:
        lines.append(f"{row['pack'][:44]:44} {row['verdict']:9} {row['kit']:8} {'; '.join(row['reasons'])[:150] or '-'}")
    for group in ("real", "format"):
        part = [r for r in rows if r["group"] == group]
        ok = sum(r["verdict"] == "truth OK" and r["kit"] == "kit OK" for r in part)
        lines.append(f"{group}: {ok}/{len(part)} truth OK + kit OK ({ok * 100 // max(1, len(part))}%)")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--keep", help="keep the built packs in this folder (outside the repo)")
    args = parser.parse_args(argv)
    if args.keep and (ROOT in Path(args.keep).resolve().parents or Path(args.keep).resolve() == ROOT):
        parser.error("--keep must be outside the repo folder")
    rows = audit(args.keep)
    print(json.dumps(rows, indent=2) if args.json else table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
