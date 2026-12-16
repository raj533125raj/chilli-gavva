"""W6-E-1: one importer for the Cowork content the robot now uses itself (no owner copy-paste).

    python3 tools/import_cowork_content.py pins     SRC_PINS_DIR     [--hidden pack-12,pack-13] [--out pin_texts.json]
    python3 tools/import_cowork_content.py articles SRC_DIR [SRC_DIR ...] [--hidden ...] [--out site_articles]
    python3 tools/import_cowork_content.py channel  POSTS.md [TABLE.md ...] [--hidden ...] [--out cowork_content/channel_posts.json]
    python3 tools/import_cowork_content.py samples  SRC_SAMPLES_DIR [--hidden ...] [--out cowork_content/sample_texts.json]
    python3 tools/import_cowork_content.py site     SITE_LAUNCH.md [--out cowork_content/site_launch.json]

kinds (all Cowork text is UNTRUSTED and goes through cowork_gate first):
  pins      path-e pin files (### Pin N, Title / Description lines) -> pin_texts.json, the pin queue
            (merged by pack code; pin_designs.cowork_texts still claim-checks each text against the real files)
  articles  how-to articles, comparison pages, glossary, mini-guides -> site_articles/*.md, which the existing
            queue puts into /list as drafts (owner approves; 24 h rule unchanged)
  channel   Telegram channel posts (numbered post blocks or the day table) -> cowork_content/channel_posts.json,
            then cowork_channel.queue() puts them into /list as drafts. Nothing is posted by this tool.
  samples   free-sample listing texts (Title + 3-line description) -> cowork_content/sample_texts.json, used by
            the existing free sample build (cowork_samples.fit: the same truth check as every new listing)
  site      website launch text (home, about, privacy note, contact line, 5 FAQ) -> cowork_content/site_launch.json;
            store links become the {profile} placeholder (the real Gumroad profile is filled in at build time);
            lines marked [CHECK ...] are never published
Hidden / unlisted product codes (--hidden) are dropped (posts, pins) or unlinked (articles), and every drop is
printed. Product links are never kept as raw store URLs: codes only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import cowork_gate  # noqa: E402
import import_cowork_articles as articles_tool  # noqa: E402
import import_cowork_pins as pins_tool  # noqa: E402

CHANNEL_MAX = 280
LINK_RX = re.compile(r"https?://[a-z0-9-]+\.gumroad\.com/l/([A-Za-z0-9_-]+)", re.I)
TABLE_ROW = re.compile(r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|\s*([^|]*?)\s*\|\s*$")
POST_HEAD = re.compile(r"^\*\*Post\s+(\d+)\*\*\s*·\s*([^·]+?)\s*(?:·|$)")


def codes_hidden(codes, hidden):
    return [c for c in codes if c in hidden]


def parse_pin_file(text):
    """{'titles', 'descriptions'} from '- **Title** (63 chars): ...' and '- **Description** (...): ...' lines."""
    out = {"titles": [], "descriptions": []}
    for line in str(text).splitlines():
        match = re.match(r"\s*-\s+\*\*Title\*\*\s*(?:\([^)]*\))?\s*:\s*(.+)", line)
        if match:
            out["titles"].append(match.group(1).strip())
            continue
        match = re.match(r"\s*-\s+\*\*Description\*\*\s*(?:\([^)]*\))?\s*:\s*(.+)", line)
        if match:
            out["descriptions"].append(match.group(1).strip())
    return out


def import_pins(source, out_path, hidden=frozenset()):
    out_path = Path(out_path)
    data = json.loads(out_path.read_text(encoding="utf-8")) if out_path.is_file() else {}
    imported, dropped = 0, []
    for path in sorted(Path(source).glob("pack-*.md")):
        code = path.stem
        if code in hidden:
            dropped.append(f"{code}: hidden or unlisted product, pins not kept")
            continue
        kept, report = pins_tool.gate(parse_pin_file(path.read_text(encoding="utf-8")))
        dropped += [f"{code}: {line}" for line in report]
        if kept["titles"] or kept["descriptions"]:
            have = data.get(code, {"titles": [], "descriptions": []})   # union: earlier texts stay, new ones are added
            data[code] = {part: list(dict.fromkeys(list(have.get(part, [])) + kept[part]))
                          for part in ("titles", "descriptions")}
            imported += 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return imported, dropped


def _unlink_hidden(text, hidden):
    for code in hidden:
        text = re.sub(r"\[([^\]]+)\]\(product:" + re.escape(code) + r"\)", r"\1", text)
    return text


def import_articles(sources, out_dir, hidden=frozenset()):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    imported, dropped = 0, []
    for source in sources:
        for path in sorted(Path(source).glob("*.md")):
            if path.name.lower() == "readme.md":
                continue
            slug = re.sub(r"[^a-z0-9-]+", "-", path.stem.lower()).strip("-")[:70]
            article, report = articles_tool.gate(articles_tool.parse(path.read_text(encoding="utf-8")))
            dropped += [f"{slug}: removed {line}" for line in report]
            if article is None:
                dropped.append(f"{slug}: NOT imported")
                continue
            article = dict(article, body=_unlink_hidden(articles_tool.neutral_links(article["body"]), hidden))
            if "product:" not in article["body"]:
                dropped.append(f"{slug}: NOT imported (no verifiable product link)")
                continue
            target = out_dir / (slug + ".md")
            if target.exists():
                dropped.append(f"{slug}: NOT imported (an article with this name exists)")
                continue
            target.write_text("# " + article["title"] + "\n\n**Meta description:** " + article["meta"] + "\n\n"
                              + article["body"] + "\n", encoding="utf-8")
            imported += 1
    return imported, dropped


def _channel_text(raw):
    text = " ".join(str(raw or "").split())
    text = re.sub(r"\s*\((\d+)\)\s*$", "", text)          # the '(160)' count shown in the table
    text = re.sub(r"\s*·\s*\d+\s*chars\s*$", "", text)
    return text


def parse_channel(text):
    """[{'n', 'day', 'text', 'codes'}] from numbered post blocks or the | n | day | text | link | table."""
    posts, current = [], None
    for line in str(text).splitlines():
        head = POST_HEAD.match(line.strip())
        if head:
            current = {"n": int(head.group(1)), "day": head.group(2).strip(), "lines": []}
            posts.append(current)
            continue
        row = TABLE_ROW.match(line.strip())
        if row and row.group(1).isdigit():
            link = row.group(4).strip()
            codes = [link] if re.fullmatch(r"pack-[A-Za-z0-9_-]+", link) else []
            posts.append({"n": int(row.group(1)), "day": row.group(2).strip(), "text": _channel_text(row.group(3)),
                          "codes": codes, "lines": None})
            continue
        if line.startswith("#") or line.startswith("|"):
            current = None
            continue
        if current is not None and line.strip():
            current["lines"].append(line.strip())
    out = []
    for post in posts:
        if post.get("lines") is not None:
            body = " ".join(post["lines"])
            post = {"n": post["n"], "day": post["day"], "text": body, "codes": []}
        out.append(post)
    return out


def clean_channel_post(post, hidden=frozenset()):
    """(post or None, reason). The text keeps no store URL: product links are kept as codes only."""
    import channel_tips
    import sell_ready
    codes = list(dict.fromkeys(list(post.get("codes") or []) + LINK_RX.findall(post.get("text", ""))))
    if codes_hidden(codes, hidden):
        return None, "hidden or unlisted product link"
    text = LINK_RX.sub("", post.get("text", ""))
    text = " ".join(re.sub(r"https?://\S+", "", text).split()).rstrip(" :-")
    text = re.sub(r"\s*(?:is\s+)?here\s*$", "", text, flags=re.I).rstrip(" :-")   # "... is here: <link>"
    if not text:
        return None, "empty after the link was removed"
    if len(text) > CHANNEL_MAX:
        return None, f"over {CHANNEL_MAX} characters ({len(text)})"
    if not channel_tips._clean(text):
        return None, "failed the Cowork gate, money or secret check"
    if sell_ready.check_money_text(text):
        return None, "money amount"
    return dict(post, text=text, codes=codes), ""


def import_channel(sources, out_path, hidden=frozenset()):
    posts, dropped = [], []
    for source in sources:
        for post in parse_channel(Path(source).read_text(encoding="utf-8")):
            kept, reason = clean_channel_post(post, hidden)
            if kept is None:
                dropped.append(f"post {post['n']} ({post.get('day', '')}): dropped, {reason}")
            else:
                posts.append({"n": kept["n"], "day": kept["day"], "text": kept["text"], "codes": kept["codes"]})
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(posts, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(posts), dropped


def parse_sample(text):
    """{'title', 'lines'} from a free-sample file: the line under '## Title', the '1. ...' lines under
    '## 3-line description'. The ' — 55 chars' counter after the title is not part of the title."""
    title, lines, part = "", [], None
    for line in str(text).splitlines():
        low = line.strip().lower()
        if line.startswith("## "):
            part = "title" if low.startswith("## title") else "desc" if "description" in low else None
            continue
        if part == "title" and line.strip() and not title:
            title = re.sub(r"\s*[—-]\s*\d+\s*chars?\s*$", "", line.strip())
        elif part == "desc":
            match = re.match(r"\s*\d+\.\s+(.+)", line)
            if match:
                lines.append(match.group(1).strip())
    return {"title": title, "lines": lines}


def import_samples(source, out_path, hidden=frozenset()):
    out_path = Path(out_path)
    data = json.loads(out_path.read_text(encoding="utf-8")) if out_path.is_file() else {}
    imported, dropped = 0, []
    for path in sorted(Path(source).glob("pack-*.md")):
        code = path.stem
        if code in hidden:
            dropped.append(f"{code}: hidden or unlisted product, sample text not kept")
            continue
        sample = parse_sample(path.read_text(encoding="utf-8"))
        problems = []
        if not sample["title"] or len(sample["title"]) > 70:
            problems.append("title missing or over 70 characters")
        else:
            problems += cowork_gate.title_problems(sample["title"])
        if len(sample["lines"]) != 3:
            problems.append("description is not 3 lines")
        for line in sample["lines"]:
            clean, removed = cowork_gate.clean(line)
            if removed or clean != line:
                problems.append("description line failed the Cowork gate")
                break
        import sell_ready
        if any(sell_ready.check_money_text(text) for text in [sample["title"]] + sample["lines"]):
            problems.append("money amount")
        if problems:
            dropped += [f"{code}: {problem}" for problem in problems]
            continue
        data[code] = {"title": sample["title"], "description": "\n".join(sample["lines"])}
        imported += 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return imported, dropped


SITE_SECTIONS = {"1": "home", "2": "about", "3": "privacy", "4": "contact", "5": "faq"}


def _site_text(text):
    """Cowork site text after the publish rules: store links -> {profile}; [CHECK ...] lines removed."""
    text = re.sub(r"\]\(https?://[a-z0-9.-]*gumroad\.com[^)]*\)", "]({profile})", text)
    lines = [line for line in text.split("\n") if not line.strip().startswith("[CHECK")]
    return " ".join(" ".join(lines).split())


def parse_site(text):
    """{'home', 'about', 'privacy', 'contact', 'faq'} from the '## 1. ..' .. '## 5. ..' sections of site-launch.md."""
    sections, current, buf = {}, None, []
    for line in str(text).splitlines():
        match = re.match(r"##\s+(\d)\.", line)
        if match:
            current = SITE_SECTIONS.get(match.group(1))
            if current:
                sections[current] = []
            continue
        if line.startswith("## "):
            current = None
            continue
        if current is not None:
            sections[current].append(line)
    out = {}
    for name, lines in sections.items():
        body = [line for line in lines if not line.strip().startswith("**Word count")]
        checks = [line.strip() for line in lines if line.strip().startswith("[CHECK")]
        out.setdefault("_checks", {})[name] = checks
        if name == "faq":
            pairs, question = [], None
            for line in body:
                q = re.fullmatch(r"\*\*(.+?)\*\*\s*", line.strip())
                if q:
                    question = {"q": q.group(1).strip(), "a": []}
                    pairs.append(question)
                elif question is not None and line.strip():
                    question["a"].append(line.strip())
            out["faq"] = [{"q": p["q"], "a": _site_text("\n".join(p["a"]))} for p in pairs if p["a"]]
        else:
            paragraphs, buf = [], []
            for line in body + [""]:
                if line.strip():
                    buf.append(line)
                elif buf:
                    paragraphs.append(_site_text("\n".join(buf)))
                    buf = []
            if name == "home" and paragraphs:
                title = re.sub(r"^\*\*|\*\*$", "", paragraphs[0]).strip()
                out["home"] = {"title": title, "paragraphs": paragraphs[1:]}
            else:
                out[name] = {"paragraphs": paragraphs}
    return out


def import_site(source, out_path):
    import sell_ready
    parsed = parse_site(Path(source).read_text(encoding="utf-8"))
    checks = parsed.pop("_checks", {})
    kept, dropped = {}, []
    for name, value in parsed.items():
        if checks.get(name):   # the file itself says the owner must confirm this first: never published by the import
            dropped.append(f"{name}: held back, owner check first: {checks[name][0][:80]}")
            continue
        texts = []
        if name == "faq":
            texts = [item["q"] for item in value] + [item["a"] for item in value]
        elif name == "home":
            texts = [value.get("title", "")] + value.get("paragraphs", [])
        else:
            texts = value.get("paragraphs", [])
        bad = [t for t in texts if t and (cowork_gate.clean(t)[1] or sell_ready.check_money_text(t))]
        if bad:
            dropped.append(f"{name}: section held back, a sentence failed the Cowork gate or a money check")
            continue
        kept[name] = value
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(kept, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(kept), dropped


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=("pins", "articles", "channel", "samples", "site"))
    parser.add_argument("sources", nargs="+")
    parser.add_argument("--hidden", default="", help="comma list of hidden or unlisted store codes (pack-NN)")
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)
    hidden = frozenset(c.strip() for c in args.hidden.split(",") if c.strip())
    if args.kind == "pins":
        count, dropped = import_pins(args.sources[0], args.out or str(ROOT / "pin_texts.json"), hidden)
        label = "products with pin texts"
    elif args.kind == "articles":
        count, dropped = import_articles(args.sources, args.out or str(ROOT / "site_articles"), hidden)
        label = "articles"
    elif args.kind == "site":
        count, dropped = import_site(args.sources[0], args.out or str(ROOT / "cowork_content" / "site_launch.json"))
        label = "website sections"
    elif args.kind == "samples":
        count, dropped = import_samples(args.sources[0], args.out or str(ROOT / "cowork_content" / "sample_texts.json"),
                                        hidden)
        label = "free sample texts"
    else:
        count, dropped = import_channel(args.sources, args.out or str(ROOT / "cowork_content" / "channel_posts.json"),
                                        hidden)
        label = "channel posts"
    for line in dropped:
        print(line)
    print(f"Imported {count} {label}; dropped or held back {len(dropped)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
