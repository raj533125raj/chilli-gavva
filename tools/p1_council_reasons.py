"""P1-B-1: the Product Council's top reject reasons on 20 real-like Drafts (no AI; the council's own rules).

Drafts: one per proven spec (the robot's Draft format, draft_writer.compose) in two shapes -- as the rules
writer writes it, and as an AI writes it (bold labels, '#tags', two-sentence description; see
tools/p1_pack_stops.ai_like). Each goes through product_council.run_council with every AI answer missing,
so the critic, buyer's voice and judge use their fixed rules. The council's rules are not changed here.

Usage:  python tools/p1_council_reasons.py [--json] [--before]   (--before: AI Drafts as saved today)
"""
import collections
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


def writer(text, handoff=True):
    """What workforce saves for an AI Draft: draft_quality.clean (+ draft_labels.normalize after
    docs/P1-HANDOFF-draft-labels.patch) and with_format_line (+ draft_labels.add_guide_line after the same patch)."""
    import draft_labels
    return draft_labels.add_guide_line(text) if handoff else text


def drafts(limit=20, handoff=True):
    """[(label, topic, text)]: one Draft per proven spec, rules shape first, then the AI shape, up to limit."""
    import draft_writer
    import p1_pack_stops
    import proven_specs_p1
    proven_specs_p1.install(draft_writer)
    try:
        base = [(spec["job"], f"{spec['job']} for {spec['angles'][0][1]}", draft_writer.compose(spec, spec["angles"][0]))
                for spec in draft_writer.PROVEN]
    finally:
        proven_specs_p1.uninstall(draft_writer)
    out = [("rules: " + job, topic, text) for job, topic, text in base]
    out += [("ai: " + job, topic, writer(p1_pack_stops.ai_like(text), handoff)) for job, topic, text in base]
    picked = out[: limit // 2] + out[len(base): len(base) + limit - limit // 2]
    return picked[:limit]


def run(limit=20, handoff=True):
    import product_council
    import qa_checklist
    report = {"drafts": 0, "passed": 0, "reasons": collections.Counter(), "rows": []}
    patches = [mock.patch("guardrails.is_killed", return_value=False),
               mock.patch("rest_window.in_rest_window", return_value=False),
               mock.patch("guardrails.can_call_llm", return_value=True),
               mock.patch("product_council._budget_mode", return_value="normal")]
    for patch in patches:
        patch.start()
    try:
        with tempfile.TemporaryDirectory(prefix="p1-council-") as temp:
            db = os.path.join(temp, "council.db")
            for label, topic, text in drafts(limit, handoff):
                result = product_council.run_council(None, text, topic, ctx={"llm": lambda *_a, **_k: None},
                                                     db_path=db)
                report["drafts"] += 1
                ok = result.get("verdict") == "PASS"
                report["passed"] += int(ok)
                qa = qa_checklist.score(text)
                if not ok:
                    for reason in result.get("reasons") or []:
                        report["reasons"][re.sub(r"\d+", "N", str(reason))[:100]] += 1
                report["rows"].append({"draft": label, "verdict": result.get("verdict"), "qa": qa["score"],
                                       "qa_losses": [i[3] for i in qa["items"] if i[1] < i[2]],
                                       "reasons": result.get("reasons")})
    finally:
        for patch in reversed(patches):
            patch.stop()
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = run(handoff="--before" not in argv)
    if "--json" in argv:
        print(json.dumps(dict(report, reasons=dict(report["reasons"])), indent=1))
        return 0
    print(f"Council PASS {report['passed']}/{report['drafts']}")
    for reason, count in report["reasons"].most_common():
        print(f"{count:3d}  {reason}")
    for row in report["rows"]:
        print(f"{row['verdict']:9s} QA {row['qa']:3d}  {row['draft'][:50]:50s} {'; '.join(row['qa_losses'])[:80]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
