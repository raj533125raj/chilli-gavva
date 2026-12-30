"""stage_gate.py — maker + checker on every product pipeline stage (CUE-1, roadmap #48).

Stages, in order:  idea -> draft -> spec -> build -> truth -> kit -> list

Every stage already has a MAKER and a CHECKER in the robot; this module does not add new ones and
does not duplicate the council. It is the shared gate around them:

  idea   maker: Scout / niche agents        checker: product_pipeline.buildable (format registry)
  draft  maker: draft writer                checker: product council (AI or rules) + checker.review_passes
  spec   maker: product_builder spec (AI)   checker: product_builder.parse_spec (in launch_pack)
  build  maker: product_builder builders    checker: the build itself producing a folder
  truth  maker: the built files             checker: truth_check / launch_pack READY verdict
  kit    maker: prepare_upload              checker: upload kit inventory (product.zip + listing)
  list   maker: gumroad_autolist            checker: final_buyer_check + store read-back

A FAIL is fixed and retried (gate()), at most MAX_TRIES times per pack and stage over all runs;
then the pack is PARKED with the reason (never blocks the queue: the next pack goes on). Every
pass / fail is logged; /health shows each stage's pass rate over the last 7 days.
"""
from __future__ import annotations

import datetime as dt
import re

import brain_trace
import guardrails

STAGES = ("idea", "draft", "spec", "build", "truth", "kit", "list")
MAX_TRIES = 3
# Y4: whose work the stage checks (role ids of brain_roster; 'factory' = the file builders together)
DIARY = {"idea": "ranker", "draft": "writer", "spec": "spec", "build": "factory", "truth": "truth", "kit": "packer", "list": "lister"}
# Y4: who tells whom that this stage failed
TALK = {"idea": ("ranker", "niches"), "truth": ("truth", "pdf"), "build": ("layout_check", "layout"), "kit": ("pictures_check", "packer"), "list": ("lister", "title")}
# The pipeline's own stage names -> gate stages
ALIASES = {"feasibility": "idea", "niche": "idea", "title": "draft", "council": "draft", "checker": "draft",
           "truth_or_build": "truth", "upload": "kit", "listing": "list"}


def stage_of(name):
    name = str(name or "").lower()
    name = ALIASES.get(name, name)
    return name if name in STAGES else None


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS stage_gate_events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, "
                 "aid INTEGER, stage TEXT NOT NULL, ok INTEGER NOT NULL, reason TEXT NOT NULL DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS stage_gate_state (aid INTEGER NOT NULL, stage TEXT NOT NULL, "
                 "fails INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '', ts TEXT NOT NULL, "
                 "PRIMARY KEY(aid, stage))")
    return conn


def _ts(now=None):
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def record(aid, stage, ok, reason="", db_path=None, now=None):
    """Log one checker result. Returns the pack's stage state: 'pass', 'retry' or 'parked'."""
    stage = stage_of(stage)
    if stage is None:
        return None
    reason = " ".join(str(reason or "").split())[:200]
    ts = _ts(now)
    with connect(db_path) as conn:
        conn.execute("INSERT INTO stage_gate_events(ts,aid,stage,ok,reason) VALUES(?,?,?,?,?)",
                     (ts, aid, stage, int(bool(ok)), reason))
        conn.execute("DELETE FROM stage_gate_events WHERE id NOT IN (SELECT id FROM stage_gate_events ORDER BY id DESC LIMIT 5000)")
    brain_trace.note(DIARY[stage], ok, aid, reason, db_path=db_path, now=now)
    if stage in TALK:
        import brain_board
        brain_board.checked(*TALK[stage], aid, ok, reason, db_path, now)
    with connect(db_path) as conn:
        if aid is None:
            return "pass" if ok else "retry"
        row = conn.execute("SELECT fails FROM stage_gate_state WHERE aid=? AND stage=?", (aid, stage)).fetchone()
        fails = 0 if ok else (row[0] if row else 0) + 1
        state = "pass" if ok else ("parked" if fails >= MAX_TRIES else "retry")
        conn.execute("INSERT INTO stage_gate_state(aid,stage,fails,state,reason,ts) VALUES(?,?,?,?,?,?) "
                     "ON CONFLICT(aid,stage) DO UPDATE SET fails=excluded.fails, state=excluded.state, "
                     "reason=excluded.reason, ts=excluded.ts", (aid, stage, fails, state, "" if ok else reason, ts))
    return state


def parked(aid, db_path=None):
    """(stage, reason) when the pack is parked at a stage, else None."""
    with connect(db_path) as conn:
        row = conn.execute("SELECT stage, reason FROM stage_gate_state WHERE aid=? AND state='parked' "
                           "ORDER BY ts DESC LIMIT 1", (aid,)).fetchone()
    return (row[0], row[1]) if row else None


def unpark(aid, db_path=None, stage=None):
    """One more try (the weekly retry or the owner): the stage gets one try before parking again."""
    with connect(db_path) as conn:
        conn.execute("UPDATE stage_gate_state SET fails=?, state='retry' WHERE aid=? AND state='parked'"
                     + (" AND stage=?" if stage else ""), (MAX_TRIES - 1, aid) + ((stage,) if stage else ()))


def _error_words(exc):
    """Our own gates (Listing gate, Truth gate, Pack gate) say why; any other error keeps only its type."""
    import secret_guard
    text = " ".join(str(exc).split())
    if isinstance(exc, ValueError) and re.match(r"(?:Listing|Truth|Pack) gate: \S", text):
        return secret_guard.scrub_text(text)[:200]
    return type(exc).__name__


def gate(aid, stage, maker, checker, fixer=None, db_path=None, now=None):
    """Run maker -> checker; on FAIL fixer(output, reasons) makes the next try. Stops at MAX_TRIES fails in
    total (earlier runs count) and parks the pack. Returns (output or None, state, reasons)."""
    stage = stage_of(stage)
    with connect(db_path) as conn:
        row = conn.execute("SELECT fails, state FROM stage_gate_state WHERE aid=? AND stage=?", (aid, stage)).fetchone()
    if row and row[1] == "parked":
        return None, "parked", [parked(aid, db_path)[1]]
    make = maker
    reasons = []
    while True:
        try:
            output = make()
            ok, reasons = checker(output)
        except Exception as exc:
            output, ok, reasons = None, False, [_error_words(exc)]
        reasons = [str(r) for r in (reasons or [])]
        state = record(aid, stage, ok, "; ".join(reasons[:2]), db_path, now)
        if ok:
            return output, state, []
        if state == "parked" or fixer is None:
            return None, state, reasons
        previous, why = output, reasons
        make = lambda previous=previous, why=why: fixer(previous, why)


def deep_enough(folder):
    """T1-A-2: (ok, reasons) from depth_gate for a NEW pack; packs that are live already are only reported."""
    import os
    import depth_gate
    if not os.path.isdir(folder):
        return True, []                 # no files: the kit step itself reports that
    ok, why = depth_gate.check(folder)
    return ok, ["Depth: " + "; ".join(why[:3])] if why else []


# Kinds whose builder of today always reaches the minimum of doc_depth; tests/test_y0_shop_door.py builds one of each and measures it.
DEEP_DOCUMENTS = dict({kind: "planner" for kind in ("planner", "adhd_planner", "baby_tracker", "event_planner", "fitness_planner", "habit_tracker",
                                                    "kids_chore_reward", "small_business_log", "study_planner", "teacher_planner")},
                      resume="resume", notion="notion")


def deep_pack(folder, kind):
    """(ok, reasons) for a FINISHED upload pack: spreadsheets by depth_gate, planners, resume kits and workspaces by doc_depth.

    Until 25 December only a new build was measured. Old finished kits went straight to the shop: a planner with 4 pages and a resume kit
    with one five-line letter stood beside packs of 40 pages."""
    from pathlib import Path
    import zipfile
    import doc_depth
    ok, why = deep_enough(folder)
    archive = Path(folder) / "product.zip"
    if not ok or kind not in DEEP_DOCUMENTS or not archive.is_file():
        return ok, why
    try:
        missing = doc_depth.problems(archive, DEEP_DOCUMENTS[kind])
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, UnicodeDecodeError) as error:
        return False, [f"Depth: pack cannot be measured ({type(error).__name__})"]
    return not missing, ["Depth: " + "; ".join(missing[:3])] if missing else []


def pass_rates(db_path=None, now=None, days=7):
    """{stage: (passed, checked)} over the last `days` days (stages without checks are left out)."""
    since = ((now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(days=days)).astimezone(dt.timezone.utc)
    with connect(db_path) as conn:
        rows = conn.execute("SELECT stage, SUM(ok), COUNT(*) FROM stage_gate_events WHERE ts>=? GROUP BY stage",
                            (since.isoformat(timespec="seconds"),)).fetchall()
    found = {stage: (int(p or 0), int(n)) for stage, p, n in rows}
    return {stage: found[stage] for stage in STAGES if stage in found}


def parked_count(db_path=None):
    with connect(db_path) as conn:
        return conn.execute("SELECT COUNT(DISTINCT aid) FROM stage_gate_state WHERE state='parked'").fetchone()[0]


def health_line(db_path=None, now=None):
    """'Stages 7d: idea 100% · draft 80% · ...; parked 1' (empty before the first check)."""
    rates = pass_rates(db_path, now)
    if not rates:
        return ""
    parts = [f"{stage} {p * 100 // n}%" for stage, (p, n) in rates.items()]
    parked_n = parked_count(db_path)
    return "Stages 7d: " + " · ".join(parts) + (f"; parked {parked_n}" if parked_n else "")
