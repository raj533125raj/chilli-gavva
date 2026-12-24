"""COB-1: bundle packs for one buyer, listed through the SAME guarded autolist (counts in its 2/day).

When 3 or more listed, READY paid packs share a buyer (for example freelancers: invoice + rate + client
tracker), one bundle is made per buyer:
  products/bundles/<aid>-<buyer>-bundle/
    product.zip   every member's buyer files, each in its own folder, plus CONTENTS.txt, README.txt,
                  LICENSE.txt (personal use)
    cover.png     collage (fan) of the members' REAL cover images
    listing.txt   title + description (no amounts)
The bundle description links every single pack; each single pack's site page links back to the bundle
(listed_site). The bundle price is private: lower than the sum of its parts (price advice table only;
the public text never shows amounts). Nothing is listed here: gumroad_autolist.run lists a bundle only
while /autolist is ON, inside the same daily limit, with the same reservation and undo path.
"""
import hashlib
import html
import json
from pathlib import Path
import re
import sqlite3
import zipfile

import guardrails
import listing_builder

MIN_MEMBERS = 3
MAX_MEMBERS = 4
ADVICE_SHARE = 70          # bundle advice = 70% of the sum of the member prices (private)

# (slug, buyer label, words in a pack's title / tags / kind that mean this buyer). First match wins.
BUYERS = [
    ("freelancer", "Freelancer", r"freelanc|self[- ]employed|invoice|clients?\b|rate card|contractor"),
    ("job-seeker", "Job Seeker", r"resume|cover letter|job (?:search|application|tracker)|interview"),
    ("teacher", "Teacher", r"teacher|classroom|lesson"),
    ("student", "Student", r"student|study|exam|semester|college|university"),
    ("small-business", "Small Business", r"small business|shop owner|orders?\b|inventory|biz"),
    ("budget", "Budget", r"budget|debt|savings|sinking fund|expense|money"),
    ("planner", "Planner", r"adhd|planner|routine|habit"),
]


# CUF-1: two-pack bundles the Cowork H-1 note proposed (store link codes; prices are NOT taken from Cowork).
# A pair is built only when BOTH packs are listed, READY, and visible on the public store page (/hidden check).
COWORK_PAIRS = [
    ("pair-home-pet", "Home and Pet Costs", ("pack-31", "pack-17")),
    ("pair-monthly-money", "Monthly Money Check", ("pack-32", "pack-12")),
    ("pair-student", "Student Money and Planning", ("pack-16", "pack-22")),
    ("pair-freelance-money", "Freelancer Money", ("pack-13", "pack-35")),
    ("pair-remote-job", "Remote Job Search", ("pack-90", "pack-13")),
]


def visible_codes(paid, db_path=None):
    """{store link code: listing} of listed packs the public store check saw (none until that check ran)."""
    import gumroad_autolist as auto
    import tg_listed
    saved = auto.get("public_store_check", {}, db_path) or {}
    if "api" not in saved:
        return {}
    hidden = {str(h.get("id")) for h in saved.get("hidden", []) if isinstance(h, dict)}
    receipts = auto.records(db_path)
    out = {}
    for item in paid:
        if str((receipts.get(item.aid) or {}).get("product_id") or "") in hidden:
            continue
        match = re.search(r"/l/([A-Za-z0-9_-]+)", str((tg_listed.get_listed(item.aid, db_path) or {}).get("url") or ""))
        if match:
            out[match.group(1)] = item
    return out


def cowork_groups(paid, db_path=None):
    """{slug: (label, [members])} for Cowork pairs whose packs are all live AND visible."""
    visible = visible_codes(paid, db_path)
    out = {}
    for slug, label, codes in COWORK_PAIRS:
        members = [visible.get(c) for c in codes]
        if all(members) and len({m.aid for m in members}) == len(members) and len({m.currency for m in members}) == 1 \
                and all(m.price > 0 and not m.sample_parent and not getattr(m, "bundle_members", ()) for m in members):
            out[slug] = (label, members)
    return out


def schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS gumroad_bundles (buyer TEXT PRIMARY KEY, aid INTEGER UNIQUE NOT NULL, "
                 "members TEXT NOT NULL, parts_cents INTEGER NOT NULL, advice_cents INTEGER NOT NULL, "
                 "url TEXT DEFAULT '')")
    conn.execute("CREATE TABLE IF NOT EXISTS bundle_text_queue (bundle_aid INTEGER PRIMARY KEY, "
                 "day TEXT NOT NULL, state TEXT NOT NULL)")


def rows(db_path=None):
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return []
    with sqlite3.connect(path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_bundles'").fetchone():
            return []
        return [dict(zip(("buyer", "aid", "members", "parts_cents", "advice_cents", "url"), r[:5] + (r[5] or "",)))
                | {"members": json.loads(r[2])}
                for r in conn.execute("SELECT buyer,aid,members,parts_cents,advice_cents,url FROM gumroad_bundles")]


def buyer_of(listing):
    """(slug, label) of the buyer a pack is for, from its own title, tags and kind; None when unclear."""
    text = " ".join([listing.name, " ".join(listing.tags), listing.kind.replace("_", " ")]).lower()
    for slug, label, rx in BUYERS:
        if re.search(rx, text):
            return slug, label
    return None


def price_advice(member_prices):
    """Private bundle price: lower than the sum of its parts (whole currency units when possible)."""
    parts = sum(int(p) for p in member_prices)
    advice = parts * ADVICE_SHARE // 100
    if advice >= 100:
        advice = advice // 100 * 100
    advice = max(1, min(advice, parts - 1))
    return parts, advice


def groups(listings):
    """{buyer slug: (label, [member listings])} for buyers with at least MIN_MEMBERS paid packs."""
    found = {}
    for item in sorted(listings, key=lambda p: p.aid):
        if item.price <= 0 or item.sample_parent or getattr(item, "bundle_members", ()):
            continue
        who = buyer_of(item)
        if who:
            found.setdefault(who[0], (who[1], []))[1].append(item)
    out = {}
    for slug, (label, members) in found.items():
        currencies = {m.currency for m in members}
        if len(members) >= MIN_MEMBERS and len(currencies) == 1:
            out[slug] = (label, members[:MAX_MEMBERS])
    return out


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:40] or "pack"


def _member_files(member):
    with zipfile.ZipFile(member.zip_path) as archive:
        return [(info.filename, archive.read(info)) for info in archive.infolist()
                if not info.is_dir() and not Path(info.filename).name.startswith(".")]


def _links(members, db_path):
    import tg_listed
    out = {}
    for m in members:
        row = tg_listed.get_listed(m.aid, db_path)
        if not row or not row.get("url"):
            raise ValueError("Bundle member must be listed")
        out[m.aid] = row["url"]
    return out


def _short_name(title):
    """What one pack is, without its buyer and file words: "Wedding Budget Spreadsheet for Couples" -> "Wedding Budget"."""
    import listing_truth
    words = re.split(r"\s+(?:for|with|in)\s+|\s+-\s+|[:,(]", listing_truth.natural_title(title), maxsplit=1)[0].split()
    drop = {"spreadsheet", "template", "templates", "printable", "pdf", "workbook", "sheet", "pack"}
    while len(words) > 1 and words[-1].lower() in drop:
        words.pop()
    return " ".join(words)


def title_for(label, members):
    kit = re.fullmatch(r"Start 20\d\d \w+ Kit", label)      # U6-C-1: a start kit is named by what is inside too
    if kit:
        inside = list(dict.fromkeys(n for n in (_short_name(getattr(m, "name", "")) for m in members) if n))
        for take in range(len(inside), 0, -1):
            title = f"{label}: " + " + ".join(inside[:take]) + (f" + {len(members) - take} More" if take < len(members) else "")
            if len(title) <= 70:
                return title
        return f"{label}: {len(members)} Packs in One Download"
    # S1-A-2: "Budget Bundle: 3 Packs in One Download" and "Planner Bundle: 3 Packs ..." differ by one word, so the
    # second bundle never passed the same-title check. A buyer group's bundle is named by what is inside.
    if label in {row[1] for row in BUYERS}:
        inside = list(dict.fromkeys(n for n in (_short_name(getattr(m, "name", "")) for m in members) if n))
        for take in (len(inside), 2, 1):
            more = len(members) - take
            title = f"{label} Bundle: " + (" + ".join(inside[:take]) + (f" + {more} More" if more else ""))
            if inside[:take] and take <= len(inside) and len(title) <= 70:
                return title
    return f"{label} Bundle: {len(members)} Packs in One Download"


FORMAT_NAMES = {"xlsx": "spreadsheet", "csv": "CSV table", "pdf": "PDF", "docx": "editable document", "html": "web page file"}


def page_sections(members, formats=(), folders_ok=True):
    """S1-B-2: the parts every product page needs and bundle pages lacked: who it is for, how to use it, the file
    formats really in the ZIP and two questions. Nothing here is a promise about results."""
    n = len(members)
    lines = ["", "WHO IT IS FOR", f"Anyone who needs these {n} packs and prefers one download over {n} separate ones.",
             "", "HOW TO USE", "1. Download and unzip the file."]
    lines += ["2. Open CONTENTS.txt and choose the pack folder you need today." if folders_ok else
              "2. Open CONTENTS.txt and choose the pack you need today.", "3. Start with that pack's own guide."]
    known = [f"{FORMAT_NAMES[f]} (.{f})" for f in FORMAT_NAMES if f in formats]
    if known:
        lines += ["", "FORMATS", ", ".join(known)]
    return lines + ["", "FAQ", "Q: Are these the same files as in the single packs?", "A: Yes, each pack is complete.",
                    "Q: Is anything shipped?", "A: No, it is a digital download."]


def description_text(label, members, links, titles=None, folders_ok=True, formats=(), why=""):
    """Plain text; every line passes the claim cleaner on its own, the store links are added after it
    (the cleaner removes store brand names, which would break the links to the single packs).
    W6-C-1: each item is named by its CURRENT live title (titles = {pack aid: live title}); the 'own folder
    inside the ZIP' promise is written only when the ZIP really has one folder per pack (folders_ok)."""
    import title_safety
    clean = lambda line: title_safety.sanitize_claim_text(line).strip()  # noqa: E731
    titles = titles or {}
    promise = " in its own folder inside the ZIP" if folders_ok else ""
    opening = f"{label}: {len(members)} packs" if why else f"{len(members)} {label.lower()} packs"
    lines = [clean(f"{opening} in one download. Each pack is the same set of files "
                   f"that is sold on its own page{promise}."),
             # S1-D-1: line 2 = who it helps, line 3 = how it is used
             f"For anyone who needs all {len(members)} packs and wants one download.",
             "Unzip it, open CONTENTS.txt and start with the pack you need today."] + ([clean(why)] if why else []) + ["",
             "WHAT YOU GET"]
    for n, m in enumerate(members, 1):
        lines.append(f"{n}. {clean(titles.get(m.aid) or m.name)} - single pack page: {links[m.aid]}")
    lines += ["", "CONTENTS", "CONTENTS.txt in the ZIP lists every file of every pack.", "",
              "LICENSE", "Personal use only. Read LICENSE.txt for the included terms.", "",
              "DELIVERY", "Instant download. Digital files; nothing is shipped."]
    lines += [clean(line) for line in page_sections(members, formats, folders_ok)]
    return "\n".join(lines)


BUNDLE_TOP_FILES = ("CONTENTS.txt", "README.txt", "LICENSE.txt")


def zip_has_pack_folders(entries, subs):
    """True when every file of every member sits in that member's own folder (<n>-<slug>/...) and every
    member has at least one file. entries = [(name, data)] of the member files only."""
    names = [name for name, _data in entries]
    if not names:
        return False
    for sub in subs:
        if not any(name.startswith(sub + "/") for name in names):
            return False
    return all(name.split("/", 1)[0] in subs for name in names)


def live_titles(db_path=None):
    """W6-C-1: the title each member pack has on Gumroad now (its last confirmed retitle), by pack aid."""
    path = Path(db_path or guardrails.DB_PATH)
    if not path.is_file():
        return {}
    with sqlite3.connect(path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='listing_retitles'").fetchone():
            return {}
        out = {}
        # P2-E-1 handoff: a member that was never retitled keeps its LISTED title (gumroad_attempts.title, which
        # listing_repairs.after_rename keeps current), not the local pack name.
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_attempts'").fetchone():
            for aid, title in conn.execute("SELECT aid,title FROM gumroad_attempts WHERE state='listed' AND title<>''"):
                out[int(aid)] = title
        for aid, title, state in conn.execute("SELECT aid,new_title,state FROM listing_retitles ORDER BY rowid"):
            if state == "done" and aid is not None and title:
                out[int(aid)] = title
        return out


def build(slug, label, members, aid, db_path, products_dir):
    """Write the bundle folder and return its listing_builder.Listing (bundle_members set)."""
    import bundle_builder
    import secret_guard
    import sell_ready
    import selltest
    import title_safety
    links = _links(members, db_path)
    products = selltest.products_root(products_dir)
    folder = products / "bundles" / f"{aid}-{slug}-bundle"
    folder.mkdir(parents=True, exist_ok=True)
    title = title_for(label, members)
    safe, issues = title_safety.sanitize_title(title)
    if issues and not safe:
        raise ValueError("Bundle title safety fail")
    title = safe or title
    contents = [f"{title}", "=" * len(title), ""]
    entries = []
    subs = []
    titles_now = live_titles(db_path)
    for n, m in enumerate(members, 1):
        sub = f"{n}-{_slug(m.name)}"
        subs.append(sub)
        files = _member_files(m)
        contents.append(f"{sub}/  ({m.name})")
        for name, data in files:
            entries.append((f"{sub}/{name}", data))
            contents.append(f"  - {name}")
        contents.append("")
    folders_ok = zip_has_pack_folders(entries, subs)
    readme = (f"{title}\n\nOpen CONTENTS.txt to see every file. Each folder is one complete pack with its own "
              "README. Start with the pack you need today.\n")
    license_text = ("Personal use only. You may use these files for yourself. You may not resell, share or "
                    "redistribute them. Each pack folder keeps its own licence file.\n")
    zpath = folder / "product.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in [("CONTENTS.txt", "\n".join(contents).encode()), ("README.txt", readme.encode()),
                           ("LICENSE.txt", license_text.encode())] + entries:
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    listing_builder.check_public_zip(zpath)
    bundle_builder.titled_cover([str(m.cover_path) for m in members], str(folder / "cover.png"), title.split(": ")[0])
    import start_kits
    text = description_text(label, members, links, titles=titles_now, folders_ok=folders_ok, why=start_kits.why(slug, members),
                            formats={Path(name).suffix.lower().lstrip('.') for name, _data in entries})
    if sell_ready.check_money_text(title + "\n" + text) or secret_guard.scan_text(title + "\n" + text):
        raise ValueError("Bundle public text lo amounts / private data vaddu")
    (folder / "listing.txt").write_text(f"TITLE: {title}\n\nDESCRIPTION:\n{text}\n", encoding="utf-8")
    parts, advice = price_advice([m.price for m in members])
    blocks = []
    for block in text.split("\n\n"):
        safe_block = html.escape(block)
        for m in members:
            url = html.escape(links[m.aid], quote=True)
            safe_block = safe_block.replace(url, f'<a href="{url}">{url}</a>')
        blocks.append("<p>" + safe_block.replace("\n", "<br>") + "</p>")
    tags = listing_builder.useful_tags([re.sub(r"^start 20\d\d ", "", label.lower()) + " bundle", "bundle"] + [t for m in members for t in m.tags])
    return listing_builder.Listing(aid, folder, title, "\n".join(blocks), advice, members[0].currency, tags,
                                   zpath, folder / "cover.png", "bundle",
                                   f"{label}: {len(members)} packs in one download." if label.startswith("Start ") else f"{len(members)} {label.lower()} packs in one download.",
                                   bundle_members=tuple(m.aid for m in members))


def choices(db_path=None, products_dir=None, now=None):
    """Bundles ready for the autolist today (built, not yet listed or a failed first try)."""
    import gumroad_autolist as auto
    import tg_listed
    if not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
        return []
    listed = set(tg_listed.listed_ids(db_path))
    if len(listed) < 2:
        return []
    paid = [p for p in auto.choices(db_path, products_dir, now, {"include": listed}) if p.aid in listed]
    attempts = auto.records(db_path)
    result = []
    candidates = groups(paid)
    candidates.update(cowork_groups(paid, db_path))   # CUF-1
    import start_kits
    live = {r["buyer"]: frozenset(r["members"]) for r in rows(db_path)
            if (attempts.get(r["aid"]) or {}).get("state") in ("listed", "working", "uncertain")}
    kits = start_kits.groups(paid, now, [ids for buyer, ids in live.items() if not buyer.startswith("start-")],
                             first=set(auto.get("keep_bundle_first", [], db_path) or []))
    same = [frozenset(m.aid for m in members) for _label, members in kits.values()]
    # U6-C-1: the kits have a season, so they go first; the same packs are never sold in two bundles.
    candidates = {**kits, **{slug: row for slug, row in candidates.items() if slug in live or frozenset(m.aid for m in row[1]) not in same}}
    for slug, (label, members) in candidates.items():
        ids = [m.aid for m in members]
        parts, advice = price_advice([m.price for m in members])
        with auto.connect(db_path) as conn:
            schema(conn)
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT aid,members FROM gumroad_bundles WHERE buyer=?", (slug,)).fetchone()
            if row is None:
                aid = conn.execute("INSERT INTO approvals(kind,title,payload,status) VALUES('bundle',?,'{}','approved')",
                                   ("Bundle: " + title_for(label, members),)).lastrowid
                conn.execute("INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents) VALUES(?,?,?,?,?)",
                             (slug, aid, json.dumps(ids), parts, advice))
            else:
                aid = row[0]
                prior = attempts.get(aid)
                if prior and prior["state"] in ("listed", "working", "uncertain"):
                    continue           # a listed bundle keeps its members (undo with /unlist first)
                conn.execute("UPDATE gumroad_bundles SET members=?,parts_cents=?,advice_cents=? WHERE buyer=?",
                             (json.dumps(ids), parts, advice, slug))
        prior = auto.records(db_path).get(aid)
        if prior and not (prior["state"] == "failed" and prior["tries"] < 2 and prior["day"] < auto.local_day(now)):
            continue
        try:
            result.append(build(slug, label, members, aid, db_path, products_dir))
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile):
            continue
    return result


def _members_now(pack, db_path, products_dir):
    import gumroad_autolist as auto
    found = {p.aid: p for p in auto.choices(db_path, products_dir, None, {"include": set(pack.bundle_members)})}
    if set(found) != set(pack.bundle_members):
        raise ValueError("Bundle member pack is no longer ready")
    return [found[a] for a in pack.bundle_members]


def check(pack, db_path=None, products_dir=None):
    """Before enabling: every member is still listed, and the ZIP holds exactly the members' current files."""
    members = _members_now(pack, db_path, products_dir)
    _links(members, db_path)
    want = {}
    for n, m in enumerate(members, 1):
        for name, data in _member_files(m):
            want[f"{n}-{_slug(m.name)}/{name}"] = hashlib.sha256(data).hexdigest()
    with zipfile.ZipFile(pack.zip_path) as archive:
        have = {i.filename: hashlib.sha256(archive.read(i)).hexdigest() for i in archive.infolist()
                if i.filename not in ("CONTENTS.txt", "README.txt", "LICENSE.txt")}
    if have != want:
        raise ValueError("Bundle ZIP does not match its member packs")
    parts, advice = price_advice([m.price for m in members])
    if not 0 < pack.price < parts:
        raise ValueError("Bundle price must be lower than the sum of its parts")


def label_of(slug):
    """U6-C-1: the name behind a saved bundle. Pairs and kits were missing here, so their page could never be made again."""
    import start_kits
    known = {s: lb for s, lb, _ in BUYERS} | {s: lb for s, lb, _ in COWORK_PAIRS}
    label = known.get(slug) or start_kits.label(slug)
    if not label:
        raise ValueError("Bundle name unknown")
    return label


def fresh(pack, db_path=None, products_dir=None):
    members = _members_now(pack, db_path, products_dir)
    row = next((r for r in rows(db_path) if r["aid"] == pack.aid), None)
    if row is None:
        raise ValueError("Bundle record missing")
    label = label_of(row["buyer"])
    return build(row["buyer"], label, members, pack.aid, db_path, products_dir)


def rebuild(aid, db_path=None, products_dir=None):
    """The bundle Listing for /relist: same members, current files."""
    import types
    row = next(r for r in rows(db_path) if r["aid"] == aid)
    return fresh(types.SimpleNamespace(aid=aid, bundle_members=tuple(row["members"])), db_path, products_dir)


def save_link(pack, url, db_path=None):
    import gumroad_autolist as auto
    with auto.connect(db_path) as conn:
        schema(conn)
        conn.execute("UPDATE gumroad_bundles SET url=? WHERE aid=?", (url, pack.aid))
    return {"ok": True}


def remove_link(aid, db_path=None):
    import gumroad_autolist as auto
    with auto.connect(db_path) as conn:
        schema(conn)
        conn.execute("UPDATE gumroad_bundles SET url='' WHERE aid=?", (aid,))


def links_for_members(db_path=None):
    """{member pack aid: (bundle title, bundle url)} for listed bundles (single pack pages link back)."""
    import gumroad_autolist as auto
    attempts = auto.records(db_path) if Path(db_path or guardrails.DB_PATH).is_file() else {}
    out = {}
    for row in rows(db_path):
        state = attempts.get(row["aid"], {})
        if row["url"] and state.get("state") == "listed":
            for member in row["members"]:
                out.setdefault(member, (state.get("title") or "Bundle", row["url"]))
    return out


def advice_lines(db_path=None):
    """Private owner lines: bundle price advice vs the sum of its parts (cents, never public)."""
    return [f"Bundle #{r['aid']} ({r['buyer']}): advice {r['advice_cents']} < parts {r['parts_cents']} (cents, private)"
            for r in rows(db_path)]


def queue_member_change(member_aid, db_path=None, now=None):
    """W6-C-1: a member pack was retitled -> every bundle that holds it gets its description queued for the
    guarded bundle text repair (repair_queued). Returns the bundle aids queued."""
    import gumroad_autolist as auto
    hits = [r["aid"] for r in rows(db_path) if int(member_aid) in r["members"]]
    if not hits:
        return []
    with auto.connect(db_path) as conn:
        schema(conn)
        for aid in hits:
            conn.execute("INSERT INTO bundle_text_queue(bundle_aid,day,state) VALUES(?,?,'queued') "
                         "ON CONFLICT(bundle_aid) DO UPDATE SET state='queued', day=excluded.day",
                         (aid, auto.local_day(now)))
    return hits


def queue_text(aid, db_path=None, now=None):
    """S1-B-2: this bundle's own page text is missing a part -> the same guarded text repair, once."""
    import gumroad_autolist as auto
    with auto.connect(db_path) as conn:
        schema(conn)
        conn.execute("INSERT INTO bundle_text_queue(bundle_aid,day,state) VALUES(?,?,'queued') "
                     "ON CONFLICT(bundle_aid) DO UPDATE SET state='queued', day=excluded.day", (int(aid), auto.local_day(now)))


def queued_bundles(db_path=None):
    import gumroad_autolist as auto
    with auto.connect(db_path) as conn:
        schema(conn)
        return [r[0] for r in conn.execute("SELECT bundle_aid FROM bundle_text_queue WHERE state='queued' "
                                           "ORDER BY bundle_aid")]


def repair_queued(client, db_path=None, products_dir=None, now=None):
    """W6-C-1: write the rebuilt bundle description of every queued bundle, through the SAME guards as the
    listing repairs: autolist and automation switches, the 3-a-day product counter, a reservation row, one
    description-only PUT, and a read-back. A bundle whose live text already matches is marked done without a
    write. Returns the bundle aids whose text was confirmed on Gumroad."""
    import gumroad_autolist as auto
    import gumroad_retitle
    import listing_repairs
    import tg_listed
    if not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
        return []
    queued = queued_bundles(db_path)
    if not queued:
        return []
    day = auto.local_day(now)
    live = gumroad_retitle.live_products(client)
    changed = []
    own = {r["aid"]: r["url"] for r in rows(db_path)}   # S1-B-2: bundle links are saved here, not in listed_packs
    for aid in queued:
        listed = tg_listed.get_listed(aid, db_path) or {}
        url = str(own.get(aid) or listed.get("url") or "")
        product = next((p for p in live if url and url in (str(p.get("short_url") or ""), str(p.get("url") or ""))),
                       None)
        if product is None:
            continue                       # not on the store (any more): stays queued, nothing is written
        pid = str(product["id"])
        pack = rebuild(aid, db_path, products_dir)
        if str(product.get("description") or "") == pack.description:
            _set_queue(aid, "done", db_path)
            continue
        key = pid + ":bundle-text:" + hashlib.sha256(pack.description.encode("utf-8")).hexdigest()
        with listing_repairs.connect(db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            used = listing_repairs.used_products(conn, day)
            if pid not in used and len(used) >= 3:
                break                      # the daily cap of 3 is shared with every other store change
            if conn.execute("SELECT 1 FROM listing_repairs WHERE key=?", (key,)).fetchone():
                continue                   # this exact text was already tried: never write it twice
            conn.execute("INSERT INTO listing_repairs(key,product_id,day,state,expected) VALUES(?,?,?,?,?)",
                         (key, pid, day, "reserved", json.dumps({
                             "bundle": aid, "before": listing_repairs.invariant(product), "covers": 0,
                             "thumbnail": False, "fields": {"description": pack.description}})))
        if not auto.enabled(db_path) or not guardrails.automation_allowed(db_path):
            break
        client.update_listing(pid, description=pack.description)
        actual = client.get_product(pid)
        if str(actual.get("description") or "") != pack.description:
            break                          # read-back differs: stays reserved, the owner sees it in /fixes
        with listing_repairs.connect(db_path) as conn:
            conn.execute("UPDATE listing_repairs SET state='done' WHERE key=?", (key,))
        _set_queue(aid, "done", db_path)
        changed.append(aid)
    return changed


def _set_queue(aid, state, db_path=None):
    import gumroad_autolist as auto
    with auto.connect(db_path) as conn:
        schema(conn)
        conn.execute("UPDATE bundle_text_queue SET state=? WHERE bundle_aid=?", (state, aid))


def new_year_build(listed_pack_folders, products_dir=None, year=2027):
    """P1-D-1 handoff: the BUILD side of a 'New Year Reset <year>' bundle from listed READY packs (one per job,
    no pack naming another year): product.zip with one folder per pack, cover.png, FACTS.json. P2 writes the
    title / description / member links here as for buyer bundles and lists it through the same guarded slots."""
    import bundle_builder
    import selltest
    out = selltest.products_root(products_dir) / "bundles"
    return bundle_builder.build_theme_bundle(list(listed_pack_folders), out, year=year)
