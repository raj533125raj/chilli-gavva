"""P1-A-1: why packs stop. Real-like Drafts through pre-check, council, build and kit, with stop counts.

Every Draft is made by the robot's own writers from the six niche recipes' real topics (recipes/niche_*.yaml
plus the priority seeds). Two Draft styles are tried per topic:
  * "rules": draft_writer.write_rules_draft (what the robot writes when the AI is down), and
  * "ai-like": the same Draft as an AI writes it (markdown headings, bold labels, a price line, tags as a
    list) -- the shapes the live AI Drafts have.
Each Draft goes through product_council.precheck (no-AI pre-check), then is approved and built by
product_pipeline.run_pending with the AI down (rules council + deterministic spec), so the build and kit
stages run on real files. Everything happens in a temporary folder; nothing in the repo is written.

Usage:  python tools/p1_pack_stops.py [--no-build] [--json]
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


def recipe_topics():
    """The niche recipes' real topics (starter topics) plus the priority seeds, in recipe order."""
    import niche_topics
    agents = {
        "niche_adhd_planners": "ADHD Planners Agent", "niche_budget_sheets": "Budget Sheets Agent",
        "niche_freelancer_trackers": "Freelancer Trackers Agent", "niche_notion_templates": "Notion Templates Agent",
        "niche_planners_2027": "2027 Planners Agent", "niche_resume_bundle": "Resume Bundle Agent"}
    topics = []
    for path in sorted((ROOT / "recipes").glob("niche_*.yaml")):
        for line in path.read_text(encoding="utf-8").splitlines():
            found = re.match(r'\s*topic:\s*"(.*)"\s*$', line)
            if found:
                topics.append(found.group(1))
        agent = agents.get(path.stem)
        for seed in niche_topics.PRIORITY_SEEDS.get(path.stem, []):
            topics.append(f"[{agent}] {seed}, sold on Gumroad to global buyers")
    return topics


_LABEL = re.compile(r"^([A-Z][A-Z' ]{2,}):\s?(.*)$")


def ai_like(text):
    """The same Draft in the shape live AI Drafts have after the writer's own validation: bold labels
    ('**BUYER:** ...'), tags as '#tag' words, and a shorter two-sentence listing description."""
    out = []
    for line in (text or "").splitlines():
        found = _LABEL.match(line)
        if not found:
            out.append(line)
            continue
        label, rest = found.groups()
        if label == "SEARCH TAGS":
            rest = " ".join("#" + tag.strip().replace(" ", "") for tag in rest.split(",") if tag.strip())
        elif label == "LISTING DESCRIPTION":
            rest = " ".join(re.split(r"(?<=[.!?])\s+", rest.strip())[:2])
        out.append(f"**{label}:** {rest}".rstrip())
    return "\n".join(line for line in out if not line.startswith(("Inside you get", "Every part is"))) + "\n"


def _quiet_world(stack):
    for target, value in (("guardrails.is_killed", False), ("rest_window.in_rest_window", False),
                          ("guardrails.can_call_llm", False)):
        stack.append(mock.patch(target, return_value=value))
    for patch in stack:
        patch.start()


def run(build=True, styles=("rules", "ai-like")):
    """Return {'drafts': n, 'precheck': Counter, 'writer': Counter, 'build': Counter, 'rows': [...]}."""
    import draft_writer
    import guardrails
    import product_council
    report = {"drafts": 0, "writer": collections.Counter(), "precheck": collections.Counter(),
              "precheck_ok": 0, "build": collections.Counter(), "rows": []}
    patches = []
    _quiet_world(patches)
    try:
        with tempfile.TemporaryDirectory(prefix="p1-stops-") as temp:
            for style in styles:
                db = os.path.join(temp, f"{style}.db")
                out = os.path.join(temp, f"{style}-products")
                os.makedirs(out)
                approved = []
                for topic in recipe_topics():
                    text, why = draft_writer.write_rules_draft(topic, db, out)
                    if not text:
                        report["writer"][why] += 1
                        report["rows"].append({"style": style, "topic": topic[:70], "stage": "writer", "why": why})
                        continue
                    if style == "ai-like":
                        text = ai_like(text)
                    title = f"Draft: {topic[:60]} (v1, {style})"
                    aid = guardrails.request_approval("public_draft", title, text, db_path=db)
                    report["drafts"] += 1
                    reasons = product_council.precheck(text, topic, aid, db)
                    if reasons:
                        for reason in reasons:
                            report["precheck"][re.sub(r"\d+", "N", reason)[:90]] += 1
                        report["rows"].append({"style": style, "topic": topic[:70], "stage": "precheck",
                                               "why": reasons[0]})
                        continue
                    report["precheck_ok"] += 1
                    approved.append(aid)
                if build and approved:
                    import product_pipeline
                    for aid in approved:
                        guardrails.decide(aid, True, db, reason="owner")
                    results = product_pipeline.run_pending(db, out, llm=lambda *_a, **_k: None,
                                                           notify_fn=lambda _t: True, max_time_seconds=3600)
                    for item in results:
                        key = item.get("status", "?")
                        if key not in ("prepared", "ready"):
                            key += ": " + re.sub(r"#\d+", "#N", str(item.get("reason", "")))[:90]
                        report["build"][key] += 1
                        report["rows"].append({"style": style, "id": item.get("id"), "stage": "build",
                                               "why": key})
    finally:
        for patch in reversed(patches):
            patch.stop()
    return report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    report = run(build="--no-build" not in argv)
    if "--json" in argv:
        print(json.dumps({k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in report.items()},
                         indent=1))
        return 0
    print(f"Drafts made: {report['drafts']}; pre-check passed: {report['precheck_ok']}")
    for name in ("writer", "precheck", "build"):
        print(f"-- {name} --")
        for reason, count in report[name].most_common():
            print(f"{count:3d}  {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
