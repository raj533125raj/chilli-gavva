"""ebook_reader.py - the strict reader: what a buyer would dislike in a book, found by program (V3-C-2, V3-I-1).

problems(book, others) lists hard faults: a sentence twice (here or in another book), nearly the same sentence twice, a sum
that does not add up, a promise, advice on law, tax, health or investments, a brand, a currency sign, empty chapters, filler
words, letters the print font does not have. measure(book) gives the numbers for the report.

  python ebook_reader.py [key ...]
"""
import re
import sys

import ebook_kit

MIN_WORDS = 12000
MIN_CHAPTERS = 9
FILLER = [r"\bin today's (?:fast|busy|modern|digital)\b", r"\bit is important to (?:note|remember|understand)\b", r"\blet(?:'s| us) dive\b", r"\bgame.?changer\b",
          r"\bat the end of the day\b", r"\bneedless to say\b", r"\bin this day and age\b", r"\bunlock\b", r"\bjourney\b", r"\bdelve\b", r"\bseamless", r"\bempower",
          r"\bever-changing\b", r"\bin conclusion\b", r"\bas mentioned (?:above|before|earlier)\b", r"\bwhen it comes to\b", r"\bthe key (?:is|to)\b", r"\bsupercharge", r"\btake (?:it )?to the next level\b"]
PROMISE = [r"\bguarantee[ds]?\b", r"\byou will (?:save|earn|get the job|get hired|lose weight|be debt)", r"\bget rich\b", r"\bmake money fast\b", r"\bproven to\b", r"\bnever fail", r"\balways works\b",
           r"\bdouble your\b", r"\bfinancial freedom\b"]
ADVICE = [r"\btax.deductible\b", r"\bdeduct (?:it|this|them)\b", r"\bfile your taxes\b", r"\binvest (?:in|your)\b", r"\bstock market\b", r"\bindex funds?\b", r"\bcrypto", r"\bmutual funds?\b",
          r"\bsue\b", r"\blegally (?:required|binding|entitled)\b", r"\bdiagnos", r"\btherap", r"\bdepress(?:ion|ed)\b", r"\banxiety\b", r"\bcures?\b", r"\blose weight\b", r"\bdiet\b", r"\bcalories\b",
          r"\bmedication\b", r"\bADHD\b", r"\binterest will (?:rise|fall)\b"]
BRANDS = [r"\bexcel\b", r"\bgoogle\b", r"\bmicrosoft\b", r"\bnotion\b", r"\betsy\b", r"\bamazon\b", r"\bgumroad\b", r"\blinkedin\b", r"\bpaypal\b", r"\bnetflix\b", r"\bspotify\b", r"\bpinterest\b",
          r"\bfacebook\b", r"\binstagram\b", r"\bwhatsapp\b", r"\bcanva\b", r"\bairtable\b", r"\btrello\b", r"\bindeed\.com\b", r"\bapple\b(?! (?:juice|cake|pie|tree|sauce|crumble|jam|chutney|jelly))", r"\bikea\b", r"\byoutube\b"]
ANCHOR = re.compile(r"(?<![\w$])(?!US\$)(?:\$[A-Z]{1,2}\$?\d+|[A-Z]{1,2}\$\d+)(?!\w|\.\d)")      # $D$2 in a formula is an address, not money
_SMALL = set("a an and are as at be but by for from have if in is it not of on or so that the then this to was were will with you your".split())


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", ebook_kit.plain(text)) if s.strip()]


def key_of(sentence):
    return " ".join(re.findall(r"[a-z0-9]+", sentence.lower()))


def said(book):
    """[(chapter title, sentence)] of everything that is a sentence for the reader; table cells and labels are not."""
    return [(c["title"], s) for c in book["chapters"] for kind, text in ebook_kit.strings(c) if kind not in ("cell", "title", "h", "notes") for s in sentences(text)]


def _shingles(sentence):
    words = [w for w in re.findall(r"[a-z]+", sentence.lower()) if w not in _SMALL]
    return frozenset(words)


def near_pairs(rows, limit=0.8, least=6):
    """Sentences that say nearly the same thing with the same words."""
    prepared = [(t, s, _shingles(s)) for t, s in rows]
    prepared = [p for p in prepared if len(p[2]) >= least]
    index, out = {}, []
    for i, (title, sentence, words) in enumerate(prepared):
        seen = {}
        for w in words:
            for j in index.get(w, ()):
                seen[j] = seen.get(j, 0) + 1
        for j, same in seen.items():
            if same / len(words | prepared[j][2]) >= limit:
                out.append((prepared[j][1], sentence))
        for w in words:
            index.setdefault(w, []).append(i)
    return out


def _number(cell):
    cell = ebook_kit.plain(cell).strip().replace(",", "")
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)", cell)
    return float(m.group(1)) if m else None


def table_faults(rows):
    """A row that starts with Total must be the sum of the plain numbers above it, column by column."""
    out = []
    for r, row in enumerate(rows):
        if r < 2 or not re.match(r"(?i)\**total\b", row[0]):
            continue
        for c in range(1, len(row)):
            total = _number(row[c])
            above = [_number(x[c]) for x in rows[1:r]]
            values = [v for v in above if v is not None]
            if total is None or not values or any(v is None and x[c].strip() not in ("", "-") for v, x in zip(above, rows[1:r])):
                continue
            if abs(sum(values) - total) > 0.005:
                out.append(f"table {rows[0]}: column {rows[0][c]!r} adds up to {sum(values):g}, the total says {total:g}")
    return out


def guide_sentences():
    """What our free guides already say: a paid book says it in new words."""
    out = {}
    for path in sorted((ebook_kit.ROOT / "site_articles").glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            for s in sentences(re.sub(r"^[-*#\d. ]+", "", line.strip())):
                out.setdefault(key_of(s), path.name)
    return out


def problems(book, others=()):
    bad, title = [], book["meta"].get("title", "")
    for name in ("title", "subtitle"):
        if not book["meta"].get(name):
            bad.append(f"head: {name} is missing")
    count = ebook_kit.word_count(book)
    if count < MIN_WORDS:
        bad.append(f"{count} words, at least {MIN_WORDS}")
    if len(book["chapters"]) < MIN_CHAPTERS:
        bad.append(f"{len(book['chapters'])} chapters, at least {MIN_CHAPTERS}")
    rows = said(book)
    seen = {}
    for chapter, sentence in rows:
        k = key_of(sentence)
        if len(k.split()) >= 4 and k in seen:
            bad.append(f"twice: {sentence!r} ({seen[k]} / {chapter})")
        seen.setdefault(k, chapter)
    elsewhere = {}
    for other in others:
        for _c, sentence in said(other):
            elsewhere.setdefault(key_of(sentence), other["meta"].get("title", "?"))
    bad += [f"also in {elsewhere[key_of(s)]!r}: {s!r}" for _c, s in rows if len(key_of(s).split()) >= 6 and key_of(s) in elsewhere]
    free = guide_sentences()
    bad += [f"copied from our free guide {free[key_of(s)]}: {s!r}" for _c, s in rows if len(key_of(s).split()) >= 7 and key_of(s) in free]
    bad += [f"nearly the same: {a!r} / {b!r}" for a, b in near_pairs(rows) if key_of(a) != key_of(b)]
    heads = [b[1] for c in book["chapters"] for b in c["blocks"] if b[0] == "h"]
    bad += [f"section title twice: {h!r}" for h in sorted({h for h in heads if heads.count(h) > 1})]
    for chapter in book["chapters"]:
        texts = list(ebook_kit.strings(chapter))
        for kind, text in texts:
            strange = sorted({ch for ch in text if not 32 <= ord(ch) <= 126})
            if strange:
                bad.append(f"letters the print font does not have {strange}: {text[:60]!r}")
            for label, group in (("filler", FILLER), ("promise", PROMISE), ("advice", ADVICE), ("brand", BRANDS)):
                for pattern in group:
                    hit = re.search(pattern, text, re.I)
                    if hit:
                        bad.append(f"{label} {hit[0]!r}: {text[max(0, hit.start() - 40):hit.end() + 30]!r}")
            if re.search(r"(?:\$|\bUSD\b|\bINR\b|\bRs\b|\bEUR\b)", ANCHOR.sub("", text)):
                bad.append(f"currency: {text[:60]!r}")
            if re.search(r"https?:|www\.|\S+@\S+\.\w", text):
                bad.append(f"address: {text[:60]!r}")
        kinds = [b[0] for b in chapter["blocks"]]
        if sum(len(t.split()) for _k, t in texts) < 500:
            bad.append(f"thin chapter: {chapter['title']!r}")
        if not {"table", "box", "check", "ol"} & set(kinds):
            bad.append(f"chapter with nothing to do or to look at: {chapter['title']!r}")
        for a, b in zip(kinds, kinds[1:] + ["h"]):
            if a == "h" and b == "h":
                bad.append(f"section without text in {chapter['title']!r}")
        for block in chapter["blocks"]:
            if block[0] == "pic" and not (ebook_kit.PRINTABLES / f"{block[1]}-Letter.pdf").is_file():
                bad.append(f"{chapter['title']}: there is no picture {block[1]!r}")
            if block[0] == "table":
                bad += [f"{chapter['title']}: {f}" for f in table_faults(block[1])]
                if len(block[1][0]) > 6:
                    bad.append(f"{chapter['title']}: a table with {len(block[1][0])} columns is too wide for a small page")
            if block[0] == "p" and len(block[1].split()) > 130:
                bad.append(f"very long paragraph: {block[1][:50]!r}")
        for _c, sentence in [(0, s) for k, t in texts if k in ("p", "ul", "ol", "box", "check") for s in sentences(t)]:
            if len(sentence.split()) > 42:
                bad.append(f"very long sentence: {sentence[:70]!r}")
    return bad


def measure(book):
    kinds = [b for c in book["chapters"] for b in c["blocks"]]
    rows = [s for _c, s in said(book)]
    return {"title": book["meta"].get("title", ""), "words": ebook_kit.word_count(book), "chapters": len(book["chapters"]),
            "sections": sum(b[0] == "h" for b in kinds), "tables": sum(b[0] == "table" for b in kinds), "boxes": sum(b[0] == "box" for b in kinds),
            "tick_lists": sum(b[0] == "check" for b in kinds), "pictures": sum(b[0] == "pic" for b in kinds), "notes": sum(b[0] == "notes" for b in kinds),
            "sentences": len(rows), "words_per_sentence": round(sum(len(s.split()) for s in rows) / max(1, len(rows)), 1)}


def main(argv):
    wanted = argv or ebook_kit.keys()
    books = {k: ebook_kit.load(k) for k in ebook_kit.keys()}
    failed = 0
    for key in wanted:
        found = problems(books[key], [b for k, b in books.items() if k != key])
        print(key, measure(books[key]))
        for line in found:
            print("  -", line)
        failed += len(found)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
