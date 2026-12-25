"""Prepare a local, price-free hand-upload pack. No accounts or network access."""
import argparse
import html
import os
from pathlib import Path
import re
import shutil
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

import truth_check


_NUMBER = r"[+-]?(?:\d{1,3}(?:[,\s]\d{2,3})+|\d+)(?:[.,]\d+)?"
_CURRENCY = (r"(?:USD|INR|EUR|GBP|AUD|CAD|NZD|SGD|HKD|JPY|CNY|RMB|AED|CHF|"
             r"ZAR|PKR|BDT|NGN|PHP|KRW|RUB|BRL|MXN|Rs\.?|rupees?|dollars?|"
             r"euros?|pounds?|yen|cents?|paise|paisa)")
_MONEY = re.compile(r"(?:\b" + _CURRENCY + r"\s*" + _NUMBER
                    + r"|(?<!\w)" + _NUMBER + r"\s*" + _CURRENCY + r"\b)", re.I)
_STATE = {".enc", ".db", ".sqlite", ".sqlite3", ".json"}
_TEXT = {".md", ".txt", ".csv", ".tsv", ".html", ".xml", ".yaml", ".yml", ".rst", ".svg"}
_READMES = {"README", "README.md", "README.txt"}


def _is_state(path):
    name = path.name.casefold()
    return (any(suffix in _STATE for suffix in Path(name).suffixes)
            or any(name.endswith(suffix + tail) for suffix in _STATE
                   for tail in ("-journal", "-wal", "-shm")))


def _plain(text):
    """Keep the words and punctuation, discard Markdown presentation."""
    text = html.unescape(text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]*>", "", text)
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:#{1,6}\s+|>\s*|[-+*•]\s+|\d+[.)]\s+)", "", line)
        line = re.sub(r"[*`~]", "", line)
        line = re.sub(r"(?<!\w)_+|_+(?!\w)", "", line)
        if re.fullmatch(r"\s*[-=_]{3,}\s*", line):
            continue
        lines.append(line.strip())
    return "\n".join(lines).strip()


def _check_money(text, where):
    text = unicodedata.normalize("NFKC", html.unescape(text))
    text = re.sub(r"[*`_~]", "", text)
    symbols = "".join(re.escape(c) for c in set(text) if unicodedata.category(c) == "Sc")
    symbol_money = bool(symbols and re.search(
        r"(?:[" + symbols + r"]\s*" + _NUMBER + r"|" + _NUMBER + r"\s*[" + symbols + r"])", text))
    if symbol_money or _MONEY.search(text):
        # Do not echo the rejected text: it could be private buyer information.
        raise ValueError(f"Money amount found in {where}; the owner must set the price.")


def _clean_tags(raw_tags, title):
    valid_tags = []
    seen = set()
    for tag in raw_tags:
        cleaned = tag.strip()
        if not cleaned:
            continue
        if len(cleaned) > 20:
            continue
        if not re.fullmatch(r"[A-Za-z0-9 ]+", cleaned):
            continue
        norm = cleaned.casefold()
        if norm not in seen:
            seen.add(norm)
            valid_tags.append(cleaned)

    if len(valid_tags) < 3 and title:
        # Build relevant candidate tags from words in title
        words = re.findall(r"[A-Za-z0-9]+", title)
        candidates = []
        for word in words:
            if word not in candidates:
                candidates.append(word)
        for i in range(len(words) - 1):
            pair = f"{words[i]} {words[i+1]}"
            if pair not in candidates:
                candidates.append(pair)
        for cand in candidates:
            if len(valid_tags) >= 3:
                break
            cand_clean = cand.strip()
            if not cand_clean or len(cand_clean) > 20:
                continue
            if not re.fullmatch(r"[A-Za-z0-9 ]+", cand_clean):
                continue
            norm = cand_clean.casefold()
            if norm not in seen:
                seen.add(norm)
                valid_tags.append(cand_clean)

    keyword = _title_keyword(title)
    first = re.findall(r"\w+", str(title or "").casefold())[:5]
    def in_head(tag):
        want = re.findall(r"\w+", tag.casefold())
        return bool(want) and any(first[i:i + len(want)] == want for i in range(len(first)))
    if keyword and valid_tags and not in_head(valid_tags[0]):
        # B12-U1: the store gate wants the first Tag to be the title's own topic (first 5 title words).
        # The topic words from the title itself become the first tag (no new claim: they are the title).
        valid_tags = [keyword] + [t for t in valid_tags if t.casefold() != keyword]
    return valid_tags[:10]


_PRODUCT_NOUNS = {"planner", "planners", "spreadsheet", "spreadsheets", "tracker", "trackers", "template", "templates",
                  "workbook", "bundle", "kit", "board", "log", "checklist", "journal", "sheet", "sheets", "set",
                  "pack", "calendar", "budget", "resume", "organizer", "schedule", "printables", "printable",
                  "flashcards", "cards", "guide", "worksheet", "worksheets", "binder", "art", "prints"}
_KEYWORD_SKIP = {"notion", "excel", "google", "canva", "goodnotes", "etsy", "gumroad", "adhd", "the", "a", "an",
                 "for", "and", "with", "of", "to", "in", "your", "my"}


def _title_keyword(title):
    """The title's topic, taken from its first 5 words: the words up to its first product noun
    ("Energy-Based Daily Planner for..." -> "daily planner"), at most 3 words and 20 characters."""
    words = re.findall(r"[A-Za-z0-9]+", str(title or ""))[:5]
    for end, word in enumerate(words):
        if word.casefold() not in _PRODUCT_NOUNS:
            continue
        for size in (2, 3, 1):
            part = words[max(0, end - size + 1):end + 1]
            if (len(part) == size and len(" ".join(part)) <= 20
                    and not any(w.casefold() in _KEYWORD_SKIP for w in part)):
                return " ".join(part).lower()
    return ""


def _apple_numbers(text):
    """"Numbers" is an app only in a line about apps ("Excel, Numbers or LibreOffice"). "Important phone numbers" and "Numbers
    count up on their own" are normal words: until 25 December they became "Important phone a spreadsheet (.xlsx) file"."""
    def swap(match):
        before, after = text[max(0, match.start() - 60):match.start()], text[match.end():match.end() + 40]
        listed = re.search(r"(?:\b(?:in|with|or|and)|[,/&])\s*$", before)
        apps = re.search(r"(?i)\b(?:excel|google sheets|libreoffice|spreadsheet)\b", re.split(r"[.!?]\s", before)[-1] + re.split(r"[.!?](?:\s|$)", after)[0])
        return "a spreadsheet (.xlsx) file" if match.group(0).startswith("Apple") or listed and apps else match.group(0)
    return re.sub(r"\b(?:Apple )?Numbers\b", swap, text)


def _clean_description(description):
    # Replace spreadsheet app claims
    app_patterns = [
        r"Google Sheets",
        r"LibreOffice",
        r"your preferred spreadsheet program",
        r"any spreadsheet app",
    ]
    cleaned = description
    # S1-D: a whole honest import line stays whole ("or import a copy into a spreadsheet file" is nonsense).
    cleaned = re.sub(r"(?i),? or import a copy into Google Sheets(?: and check the layout(?: and formulas)?(?: after import)?)?",
                     "", cleaned)
    cleaned = _apple_numbers(cleaned)
    for pat in app_patterns:
        cleaned = re.sub(re.escape(pat), "a spreadsheet (.xlsx) file", cleaned, flags=re.IGNORECASE)
    own = r"a spreadsheet \(\.xlsx\) file"          # said once, and "opens in Excel", not "opens in a spreadsheet file and Excel"
    cleaned = re.sub(own + r"(?:,?\s+(?:and\s+|or\s+)?" + own + r")+", "a spreadsheet (.xlsx) file", cleaned)
    cleaned = re.sub(r"\bin " + own + r"(?:,| and| or) ((?:Microsoft )?Excel)\b", r"in \1", cleaned)
    cleaned = re.sub(r"\b(Excel)(?:,?\s+(?:and\s+|or\s+)?)" + own, r"\1", cleaned)

    import title_safety
    cleaned = title_safety.fix_known_swaps(cleaned)
    # If the description does not contain "personal use", append notice
    if "personal use" not in cleaned.lower():
        notice = "For personal use only. Do not resell or share the files."
        cleaned = f"{cleaned}\n\n{notice}" if cleaned else notice

    return cleaned


def _listing(body):
    sections, title, current = {}, "", None
    for line in body.splitlines():
        heading = re.match(r"^\s*(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if heading:
            label = _plain(heading[2])
            if len(heading[1]) == 1 and not title:
                title = label
                current = None
            else:
                current = re.sub(r"\s*\(\d+\)$", "", label).casefold().replace("’", "'")
                sections.setdefault(current, [])
        elif current:
            sections[current].append(line)
        elif not title and _plain(line).lower().startswith("title:"):
            title = _plain(line).split(":", 1)[1].strip()
    raw_description = _plain("\n".join(sections.get("description", [])))
    tags = []
    for line in sections.get("tags", []):
        tags.extend(t.strip() for t in _plain(line).split(",") if t.strip())
    get = next((sections[k] for k in ("what you get", "what's included", "what's inside", "included files")
                if sections.get(k)), [])
    items = [_plain(line) for line in get if _plain(line)]
    missing = [name for name, value in (("Title", title), ("Description", raw_description),
                                       ("Tags", tags), ("What you get", items)) if not value]
    if missing:
        raise ValueError("listing.md is missing: " + ", ".join(missing))

    cleaned_tags = _clean_tags(tags, title)
    cleaned_desc = _clean_description(raw_description)

    extra = ""
    for heading, label in (("how to use", "How to use"), ("license", "License"), ("details", "File details")):
        value = _plain("\n".join(sections.get(heading, [])))
        if value:
            extra += f"\n\n{label}:\n{value}"
    return (f"Title: {title}\n\nDescription:\n{cleaned_desc}" + extra
            + f"\n\nTags: {', '.join(cleaned_tags)}\n\nWhat you get:\n"
            + "\n".join("- " + item for item in items) + "\n")


GUIDES = Path(__file__).resolve().parent / "specs" / "india" / "guides"


def _stored_guide(path):
    """True for an exact copy of one of our own guides. They hold Hindi and Telugu letters, so a browser drew them once and they are
    kept in the repository; the test reads the words of every one of them (tests/test_y0_india_door.py)."""
    data = Path(path).read_bytes()
    return any(kept.stat().st_size == len(data) and kept.read_bytes() == data for kept in GUIDES.glob("*.pdf"))


def _scan(path):
    """Read human text, including workbook strings and the builder's PDF pages."""
    _check_money(path.name, path.name)
    if path.suffix.lower() in _TEXT or path.name == "README":
        _check_money(path.read_text(encoding="utf-8-sig"), path.name)
    elif path.suffix.lower() == ".pdf":
        pages = truth_check._pdf_pages(str(path))
        if not pages or not any(p["items"] for p in pages):
            if _stored_guide(path):
                return
            raise ValueError(f"Cannot inspect text in {path.name}; expected a robot-built PDF.")
        _check_money("\n".join(t for p in pages for _, _, _, _, t in p["items"]), path.name)
    elif path.suffix.lower() == ".xlsx":
        with zipfile.ZipFile(path) as workbook:
            for member in workbook.namelist():
                if member.endswith(".xml"):
                    tree = ET.fromstring(workbook.read(member))
                    # Formula references ($A$1) and number-format codes are not money amounts.
                    texts = [e.text or "" for e in tree.iter()
                             if e.tag.rsplit("}", 1)[-1] == "t"]
                    texts += [c.findtext("{*}v", "") for c in tree.iter()
                              if c.tag.rsplit("}", 1)[-1] == "c" and c.get("t") == "str"]
                    _check_money("\n".join(texts), f"{path.name}/{member}")
    elif path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            return
        _check_money(text, path.name)


def _checklist(has_cover):
    cover = "Use cover.png for the cover." if has_cover else "Choose a cover image; this pack has no cover."
    return ("nothing was uploaded\n\n"
            "Price: set by owner\n\n"
            "Gumroad\n"
            "Create a digital product by hand in your own account.\n"
            "Fill the title, description and tags from listing.txt.\n"
            "Set the price yourself.\nUpload product.zip as the buyer download.\n"
            + cover + "\nReview the files and listing before deciding to publish.\n\n"
            "Topmate\n"
            "Create a digital product by hand in your own account.\n"
            "Fill the title, description and any available tags from listing.txt.\n"
            "Set the price yourself.\nUpload product.zip as the buyer download.\n"
            + cover + "\nReview the files and listing before deciding to publish.\n")


def _listed_extras(source, listing_md, present):
    """Buyer files the listing promises under "What you get" in other formats (resume .docx, signature
    .html, Notion import .zip, art / card PNGs). Without them product.zip lacked what the listing sells
    (any caller of make(), e.g. /upload, not only product_builder). Only flat, real, non-state files that
    are named in the listing; never listing pictures (cover, preview, pins ...). Every file was already
    money-checked by make()."""
    try:
        import product_builder
        wanted = product_builder.listed_files(listing_md)
        kinds = tuple(product_builder.BUYER_EXTRAS)
        pictures = tuple(product_builder.LISTING_IMAGE_PREFIXES)
    except Exception:
        return []
    extras = []
    for name in wanted:
        path = source / name
        if (name in present or not name.lower().endswith(kinds) or name.lower().startswith(pictures)
                or path.parent != source or path.is_symlink() or not path.is_file() or _is_state(path)):
            continue
        present.add(name)
        extras.append(path)
    return extras


def make(product_folder, out_dir):
    """Write out_dir/<folder-name>/ and return its Path; refuse unsafe/unready input.

    Existing packs are never overwritten. Validation finishes before output is created.
    The buyer archive holds PDF, XLSX, LICENSE.txt and README[.md/.txt], plus every other buyer file the
    listing names under "What you get" (see _listed_extras).
    """
    source = Path(product_folder).expanduser()
    if source.is_symlink() or not source.is_dir():
        raise ValueError("Product folder must be a real directory, not a symlink.")
    source = source.resolve()
    destination = Path(out_dir).expanduser().resolve() / source.name
    if source == destination or source in destination.parents or destination in source.parents:
        raise ValueError("Output pack must not overlap the product folder.")
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"Output pack already exists: {destination}")
    paths = sorted(source.iterdir())
    for path in paths:
        if path.is_symlink():
            raise ValueError(f"Symlinks are not allowed in a product folder: {path.name}")
        if path.is_dir():
            raise ValueError(f"Expected a flat robot-built product folder; found directory: {path.name}")
    # The real checker is always called with its image checks enabled.
    result = truth_check.check(str(source))
    if result.get("verdict") != "ready":
        raise ValueError("Product is not ready (NEEDS FIX): "
                         + "; ".join(result.get("problems") or ["truth_check refused readiness"]))
    if not (source / "listing.md").is_file() or not (source / "LICENSE.txt").is_file():
        raise ValueError("Product folder requires listing.md and LICENSE.txt.")
    if not any((source / name).is_file() for name in _READMES):
        raise ValueError("Product folder requires a README.")
    # The robot's products are flat folders. Do not traverse runtime/state directories.
    for path in paths:
        if path.is_file() and not _is_state(path):
            _scan(path)
    for text in truth_check.image_texts(str(source)):
        _check_money(text, "listing images")
    listing_md = (source / "listing.md").read_text(encoding="utf-8-sig")
    listing = _listing(listing_md)
    buyers = [p for p in paths if p.is_file() and not _is_state(p)
              and (p.suffix.lower() in {".pdf", ".xlsx"}
                   or p.name in _READMES or p.name == "LICENSE.txt")]
    if not any(p.suffix.lower() in {".pdf", ".xlsx"} for p in buyers):
        raise ValueError("No buyer PDF or XLSX files found.")
    buyers += _listed_extras(source, listing_md, {p.name for p in buyers})
    images = [p for p in paths if p.is_file() and not _is_state(p)
              and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}]
    cover = next((p for p in images if p.name == "cover.png"), images[0] if images else None)
    checklist = _checklist(cover is not None)
    _check_money(listing + checklist, "generated listing/checklist")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".upload-pack-", dir=destination.parent) as temp:
        stage = Path(temp) / source.name
        stage.mkdir()
        with zipfile.ZipFile(stage / "product.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            import product_builder
            for path in buyers:
                product_builder.zip_file(archive, path)                      # T1-L-1: same files, same ZIP
            if not any(path.name.lower() == "start-here.txt" for path in buyers):   # T5-F-2: open, copy, print, help, rating
                import next_step
                import receipts
                title = re.sub(r"(?i)^title:\s*", "", listing.splitlines()[0]) if listing.strip() else source.name
                product_builder.zip_text(archive, "START-HERE.txt", receipts.start_here(title, [path.name for path in buyers],
                                                                                        next_step.start_lines(source.name, title)))
        (stage / "listing.txt").write_text(listing, encoding="utf-8")
        (stage / "checklist.txt").write_text(checklist, encoding="utf-8")
        if cover:
            if cover.suffix.lower() == ".png":
                shutil.copyfile(cover, stage / "cover.png")
            else:
                from PIL import Image
                with Image.open(cover) as image:
                    image.convert("RGB").save(stage / "cover.png", "PNG")
        for image in images:
            if re.match(r"^preview[-_.]", image.name, re.I):
                shutil.copyfile(image, stage / image.name)
        # Rename the complete directory only after every file has been written.
        os.rename(stage, destination)
    return destination


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product_folder")
    parser.add_argument("out_dir")
    args = parser.parse_args(argv)
    try:
        destination = make(args.product_folder, args.out_dir)
    except (ValueError, OSError, zipfile.BadZipFile, ET.ParseError) as exc:
        parser.exit(1, f"Upload pack refused: {exc}\n")
    print(f"nothing was uploaded\nLocal pack: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
