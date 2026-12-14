"""CUC-1: one-time importer of Cowork how-to articles into the robot's article drafts (site_articles/).

    python3 tools/import_cowork_articles.py SOURCE_DIR [--out site_articles]

Cowork text is UNTRUSTED: every sentence passes cowork_gate (garble, condition words, medical / income / job
promises, money amounts, off-limits topics, private data); the title passes title safety. An article whose
title fails, or that keeps fewer than 300 words, is not imported. Product links are kept as written: the robot
verifies them against its own live + visible products when it builds the page (site_articles.render), and
removes broken or hidden ones there. Each imported article still waits for the owner's approval in /list.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cowork_gate  # noqa: E402

MIN_WORDS = 300


def parse(text):
    """{'title', 'meta', 'body'} from a Cowork article (H1 title, '**Meta description:**' line, markdown body)."""
    title, meta, body = "", "", []
    for line in str(text).splitlines():
        if not title and line.startswith("# "):
            title = line[2:].strip()
            continue
        match = re.match(r"\*\*Meta description:\*\*\s*(.+)", line.strip())
        if match and not meta:
            meta = match.group(1).strip()
            continue
        body.append(line)
    return {"title": title, "meta": meta, "body": "\n".join(body).strip()}


def gate(article):
    """(clean article or None, report lines)."""
    report = []
    bad = cowork_gate.title_problems(article["title"])
    if not article["title"] or bad:
        return None, ["title: " + (bad[0] if bad else "missing")]
    meta, gone = cowork_gate.clean(article["meta"])
    report += ["meta: %s (%s)" % (s[:60], r) for s, r in gone]
    body, gone = cowork_gate.clean(article["body"])
    report += ["body: %s (%s)" % (s[:60], r) for s, r in gone]
    if len(re.findall(r"[A-Za-z']+", body)) < MIN_WORDS:
        return None, report + ["too short after the gate"]
    return {"title": article["title"], "meta": meta[:155].rsplit(" ", 1)[0] if len(meta) > 155 else meta,
            "body": body}, report


def neutral_links(text):
    """Store links become 'product:<code>' (the robot resolves them to its own verified product pages), so no
    store account name is committed."""
    text = re.sub(r"\(https?://[a-z0-9-]+\.gumroad\.com/l/([A-Za-z0-9_-]+)\)", r"(product:\1)", text)
    # Any other link (store home, outside pages) is not a product the robot can verify: drop that line.
    text = "\n".join(line for line in text.split("\n") if not re.search(r"\]\(https?://", line))
    return re.sub(r"(?m)^## [^\n]*\n\s*(?=^## |\Z)", "", text).strip()   # a heading left with no text


def render(article):
    article = dict(article, body=neutral_links(article["body"]))
    return "# " + article["title"] + "\n\n**Meta description:** " + article["meta"] + "\n\n" + article["body"] + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("--out", default=str(ROOT / "site_articles"))
    args = parser.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    imported = dropped = 0
    for path in sorted(Path(args.source).glob("*.md")):
        slug = re.sub(r"[^a-z0-9-]+", "-", path.stem.lower()).strip("-")[:70]
        article, report = gate(parse(path.read_text(encoding="utf-8")))
        if article is not None and "(product:" not in neutral_links(article["body"]):
            article, report = None, report + ["no product link (a related product card needs one)"]
        for line in report:
            print(f"{slug}: removed {line}")
        if article is None:
            dropped += 1
            print(f"{slug}: NOT imported")
            continue
        (out / (slug + ".md")).write_text(render(article), encoding="utf-8")
        imported += 1
    print(f"Imported {imported}, not imported {dropped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
