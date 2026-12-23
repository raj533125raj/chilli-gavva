"""CVF-1: a shop front that looks worth buying from — site home + Gumroad profile plan.

Site home order (public_catalog.render uses home_body()):
  1. "Start here: free samples"  the listed free samples (real pages, the full pack one click away)
  2. "Bundles"                   listed bundles first: more value in one download
  3. Categories                  Budget · Planners · Freelancer · Job search (· More templates)
Covers on the site: the new premium cover only after the owner approved it (/pics, design_review);
otherwise the pack's current cover. Never an unapproved picture.

Gumroad profile: the robot cannot edit the profile page (no API for it). profile_plan() writes the plan
(bio + sections in the same order as the site, with the pack titles) and sunday_line() gives ONE line with
the exact clicks — only on a Sunday, and only when the plan changed since the owner last saw it.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path

CATEGORIES = [   # (name, words in the format / title that put a pack there), in shop order
    ("Budget", ("budget", "debt", "sinking", "saving", "expense", "money", "finance", "bill", "couples")),
    ("Planners", ("planner", "adhd", "habit", "routine", "calendar", "teacher", "study", "fitness", "baby",
                  "event", "kids", "chore", "dated", "undated", "digital")),
    ("Freelancer", ("freelance", "client", "invoice", "small business", "smallbiz", "biz", "order", "inventory",
                    "business")),
    ("Job search", ("resume", "job", "cover letter", "interview", "career", "application")),
]
OTHER = "More templates"
BIO = ("Printable planners and simple templates. Real page previews on every product. "
       "Start with a free sample.")


def category(model):
    """The shop category of one listed pack, from its own format and title words."""
    text = " ".join(str(model.get(k) or "") for k in ("format", "title")).lower().replace("_", " ")
    # the most specific first: a "freelance budget" pack is a Freelancer pack, a "job tracker" is Job search
    checks = sorted(CATEGORIES, key=lambda c: ["Job search", "Freelancer", "Budget", "Planners"].index(c[0]))
    for name, words in checks:
        if any(w in text for w in words):
            return name
    return OTHER


def groups(models):
    """[(category, [models])] in shop order; empty categories left out."""
    out = {}
    for model in models:
        out.setdefault(category(model), []).append(model)
    order = [name for name, _ in CATEGORIES] + [OTHER]
    return [(name, out[name]) for name in order if name in out]


def bundles(db_path=None):
    """[(title, url)] of the listed bundles (gumroad_bundles), each once."""
    try:
        import gumroad_bundles
        seen, out = set(), []
        for title, url in gumroad_bundles.links_for_members(db_path).values():
            if url not in seen:
                seen.add(url)
                out.append((title, url))
        return out
    except Exception:
        return []


def cover_source(aid, image_root, db_path=None):
    """The cover the site may show: the premium cover once the owner approved it, else cover.png."""
    root = Path(image_root)
    try:
        import design_review
        item = design_review.review(aid, db_path)
        said_yes = (item or {}).get("state") in ("approved", "applied") or design_review.new_look(aid, db_path)
    except Exception:
        said_yes = False
    if said_yes:
        premium = root / "premium" / "cover-premium.png"
        if premium.is_file():
            return premium
    return root / "cover.png"


def _text(model):
    return " ".join(str(model.get(k) or "") for k in ("format", "title"))


def home_body(models, cards, db_path=None, today=None):
    """The home page body: season picks (CUJ-1), free samples, bundles, then the categories with their cards."""
    e = lambda value: html.escape(str(value), quote=True)
    parts = ['<p>Printable planners and simple templates. Every product shows its real pages.</p>']
    import season   # CUJ-1: 4 weeks before a Jan-Mar peak its matching live products go first (order only)
    picks = [m for m in models if season.peak_of(_text(m), today)]
    if picks:
        labels = ", ".join(dict.fromkeys(season.peak_of(_text(m), today)["label"] for m in picks))
        parts.append('<section id="season-picks"><h2>Season picks: ' + e(labels) + '</h2>'
                     + cards(season.peak_first(picks, _text, today)) + '</section>')
    models = season.peak_first(models, _text, today)
    samples = [m for m in models if m.get("sample") and m.get("sample_page")]
    if samples:
        parts.append('<section id="start-here"><h2>Start here: free samples</h2><ul>' + "".join(
            '<li><a href="' + e(m["sample_page"]) + '">Free sample: ' + e(m["title"]) + '</a></li>' for m in samples)
            + '</ul></section>')
    found = bundles(db_path)
    if found:
        parts.append('<section id="bundles"><h2>Bundles</h2><ul>' + "".join(
            '<li><a rel="noopener" href="' + e(__import__('utm').tag(url, 'site')) + '">' + e(title) + '</a></li>' for title, url in found)
            + '</ul></section>')
    grouped = groups(models)
    if grouped:
        parts.append('<nav>' + "".join('<a href="#' + e(_anchor(name)) + '">' + e(name) + '</a>'
                                       for name, _ in grouped) + '</nav>')
    for name, items in grouped:
        parts.append('<section id="' + e(_anchor(name)) + '"><h2>' + e(name) + '</h2>' + cards(items) + '</section>')
    return "".join(parts)


def _anchor(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def profile_plan(models, db_path=None):
    """The Gumroad profile plan: bio + sections (same order as the site) with the pack titles."""
    sections = []
    samples = [m["title"] for m in models if m.get("sample")]
    if samples:
        sections.append(("Start here: free samples", samples))
    found = bundles(db_path)
    if found:
        sections.append(("Bundles", [t for t, _ in found]))
    sections += [(name, [m["title"] for m in items]) for name, items in groups(models)]
    lines = ["# Gumroad profile plan", "", "Bio: " + BIO, "", "Sections (top to bottom):"]
    for name, titles in sections:
        lines.append(f"- {name}: " + "; ".join(titles))
    lines += ["", "Clicks: open your Gumroad profile page -> Edit profile -> Add section -> Products -> type the "
              "section name -> tick its products -> Save. Repeat per section, top to bottom. "
              "Paste the Bio into the profile's About / bio text."]
    return {"bio": BIO, "sections": sections, "text": "\n".join(lines) + "\n"}


def write_plan(models, folder, db_path=None):
    plan = profile_plan(models, db_path)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "GUMROAD_PROFILE_PLAN.md").write_text(plan["text"], encoding="utf-8")
    _save("shop_plan", {"digest": _digest(plan), "names": [n for n, _ in plan["sections"]]}, db_path)
    return plan


def _digest(plan):
    return hashlib.sha256(json.dumps(plan["sections"], sort_keys=True).encode()).hexdigest()[:12]


def _save(key, value, db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS shop_front (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("INSERT OR REPLACE INTO shop_front VALUES (?,?)", (key, json.dumps(value)))
        conn.commit()
    finally:
        conn.close()


def _load(key, db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS shop_front (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        row = conn.execute("SELECT value FROM shop_front WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else None
    finally:
        conn.close()


def sunday_line(db_path=None, now=None):
    """ONE Sunday line with the exact clicks, only when the plan changed since the owner last saw it."""
    try:
        import post_planner
        if post_planner.owner_today(now).weekday() != 6:
            return ""
        plan = _load("shop_plan", db_path)
        if not plan or (_load("shop_plan_shown", db_path) or {}).get("digest") == plan.get("digest"):
            return ""
    except Exception:
        return ""
    names = " > ".join(plan["names"][:6])
    return (f"Gumroad profile: Edit profile > Add section > Products, ee order lo: {names} "
            "(site home lo unna groups laage)")


def mark_shown(db_path=None):
    plan = _load("shop_plan", db_path)
    if plan:
        _save("shop_plan_shown", {"digest": plan.get("digest")}, db_path)
