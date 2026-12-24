"""Every page helps the next one (job U3-G): a "What next?" list at the end of each free page, guide and pack page.

The links are chosen by topic and by shared words, and pages that few others mention come first. After that no page has less than
MIN links coming in from the text of other pages, and none has less than MIN going out. site_finish leaves this list out of its
"when did the words change" mark, so a new neighbour is no new content.
"""
import re
from pathlib import Path

MIN, SHOWN, MOST = 3, 3, 7
KINDS = ("tools", "printables", "blog", "calendar-2027")
FIXED = {"printables": ("january-kit", "calendar-2027"), "tools": ("printables", "january-kit"), "calendar-2027": ("january-kit", "tools/calendar-2027-maker"),
         "january-kit": ("tools/bill-calendar-maker", "calendar-2027")}
NEAR = {"budget": ("debt-payoff", "planners-2027"), "debt-payoff": ("budget",), "job-search": ("small-business", "planners-2027"), "small-business": ("job-search", "budget"),
        "students": ("planners-2027",), "planners-2027": ("students", "budget"), "": ("planners-2027", "budget")}
SMALL = set("a an the your you my our to for in on of and or with when what how do does is are it that this from at by one free printable pdf simple make start "
            "2027 guide which week month year page".split())
BLOCK = re.compile(r'<section class="next">.*?</section>', re.S)


def _words(text):
    return {re.sub(r"s$", "", w) for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in SMALL}


def pages(site):
    """{address inside the site: title} of the pages that take part: free pages, topics, guides and packs."""
    import site_extras
    names = {n for n in site_extras.owned_names() if "." not in n} - {"boards"}
    out = {}
    for path in sorted(Path(site).rglob("index.html")):
        rel = path.parent.relative_to(site).as_posix()
        top = rel.split("/")[0]
        if top in names or top == "blog" or re.fullmatch(r"listed-\d+", rel):
            out[rel] = site_extras._page_title(path)
    return out


def main_links(text, base, known):
    """Pages (of `known`) that the text of this page links to: only inside <main>, without the breadcrumb."""
    found = text[text.find("<main"):text.find("</main>")]
    found = re.sub(r'<nav[^>]*(?:aria-label="Breadcrumb"|class="crumbs?")[^>]*>.*?</nav>', "", found, flags=re.S)
    links = {h.split("#")[0].split("?")[0][len(base) + 1:].strip("/") for h in re.findall(r'href="([^"]+)"', found) if h.startswith(base + "/")}
    return links & set(known)


def topic(rel, title):
    import site_extras
    return rel if rel in site_extras.TOPICS else site_extras.topic_of(title) or site_extras.topic_of(rel.replace("-", " "))


def choose(names, linked):
    """{page: [next pages]}. names = {page: title}, linked = {page: pages it links to already}."""
    import calendar_pages
    topics = {r: topic(r, t) for r, t in names.items()}
    words = {r: _words(t) for r, t in names.items()}
    coming = {r: 0 for r in names}
    for targets in linked.values():
        for t in targets:
            coming[t] += 1
    out = {r: [] for r in names}
    hubs = {r for r in names if "/" not in r and not r.startswith("listed-")}

    def like(a, b):
        near = 3 if topics[a] == topics[b] else 1.5 if topics[b] in NEAR.get(topics[a], ()) else 0
        both = words[a] & words[b]
        return near + 2 * len(both) - (4 if b.startswith("listed-") else 0) - (1 if b in hubs else 0)

    def give(a, b):
        if a != b and b in names and b not in linked[a] and b not in out[a]:
            out[a].append(b)
            coming[b] += 1

    for a in sorted(names):
        month = re.fullmatch(r"calendar-2027/([a-z]+)", a)
        fixed = FIXED.get(a, ())
        if month and month[1] in calendar_pages.SLUGS:
            fixed = ("/".join(calendar_pages.NEXT[calendar_pages.SLUGS.index(month[1]) + 1]),)
        for b in fixed:
            give(a, b)
        while len(out[a]) < SHOWN:
            rest = [b for b in names if b != a and b not in out[a] and b not in linked[a]]
            if not rest:
                break
            give(a, max(rest, key=lambda b: (like(a, b) - 0.8 * coming[b], b)))
    for b in sorted(names):      # nobody stays alone
        for a in sorted((a for a in names if a != b and b not in linked[a] and b not in out[a]), key=lambda a: (-like(a, b), a)):
            if coming[b] >= MIN:
                break
            if len(out[a]) < MOST:
                give(a, b)
    return out


def apply(site, base):
    """Write the lists into the pages. Returns the number of pages."""
    import html
    import selltest_site
    site, base = Path(site), base.rstrip("/")
    names = pages(site)
    texts = {r: BLOCK.sub("", (site / r / "index.html").read_text(encoding="utf-8")) for r in names}
    linked = {r: main_links(t, base, names) - {r} for r, t in texts.items()}
    for rel, following in choose(names, linked).items():
        text = texts[rel]
        if following and "</main>" in text:
            rows = "".join(f'<li><a href="{html.escape(base + "/" + b + "/", quote=True)}">{html.escape(names[b])}</a></li>' for b in following)
            block = f'<section class="next"><h2>What next?</h2><ul class="links">{rows}</ul></section>'
            text = text.replace("</main>", block + "</main>", 1)
        selltest_site.public_check(text)
        path = site / rel / "index.html"
        if text != path.read_text(encoding="utf-8"):
            path.write_text(text, encoding="utf-8")
    return len(names)


def problems(site, base):
    """Pages with less than MIN links coming in or going out ([] = fine)."""
    site, base = Path(site), base.rstrip("/")
    names = pages(site)
    linked = {r: main_links((site / r / "index.html").read_text(encoding="utf-8"), base, names) - {r} for r in names}
    out = [f"{r}: only {len(linked[r])} links out" for r in names if len(linked[r]) < MIN]
    for r in names:
        n = sum(r in t for t in linked.values())
        if n < MIN:
            out.append(f"{r}: only {n} links in")
    return out
