"""CUH-1: one-time importer of Cowork Pinterest texts (pins/pack-NN.md) into pin_texts.json.

    python3 tools/import_cowork_pins.py SOURCE_DIR [--out pin_texts.json]

Cowork text is UNTRUSTED: each title / description passes cowork_gate (garble, condition words, promises, money,
off-limits topics, private data) and titles pass title safety; failures are dropped and printed. Keys are the
store link codes (pack-NN), so no store account name is committed. The robot still claim-checks every text
against the pack's real files and the Pin checks before a Pin uses it (pin_designs.cowork_texts).
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cowork_gate  # noqa: E402


def parse(text):
    """{'titles': [...], 'descriptions': [...]} from the numbered lists under the two headings."""
    out, part = {"titles": [], "descriptions": []}, None
    for line in str(text).splitlines():
        low = line.lower()
        if low.startswith("## "):
            part = "titles" if "title" in low else "descriptions" if "description" in low else None
            continue
        match = re.match(r"\s*\d+\.\s+(.+)", line)
        if part and match:
            out[part].append(match.group(1).strip())
    return out


def gate(texts):
    kept = {"titles": [], "descriptions": []}
    report = []
    for title in texts["titles"]:
        bad = cowork_gate.title_problems(title)
        (report.append(f"title: {title[:50]} ({bad[0]})") if bad else kept["titles"].append(title[:100]))
    for text in texts["descriptions"]:
        clean, removed = cowork_gate.clean(text)
        if removed or clean != text:
            report.append(f"description: {text[:50]} ({removed[0][1] if removed else 'changed'})")
        else:
            kept["descriptions"].append(text[:500])
    return kept, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("--out", default=str(ROOT / "pin_texts.json"))
    args = parser.parse_args(argv)
    data = {}
    for path in sorted(Path(args.source).glob("pack-*.md")):
        kept, report = gate(parse(path.read_text(encoding="utf-8")))
        for line in report:
            print(f"{path.stem}: dropped {line}")
        if kept["titles"] or kept["descriptions"]:
            data[path.stem] = kept
    Path(args.out).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Imported pin texts for {len(data)} products")
    return 0


if __name__ == "__main__":
    sys.exit(main())
