"""Private price advice. Never written to public files.

Rule-based suggested price band per pack from pages, formats, variants, niche.
Stored in private DB. /price <id> can show it to owner; autolist can use
lowest band for launch only when owner has not set a price.
"""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path

import guardrails
import product_counts

# (low, high) in USD cents-equivalent whole dollars for simplicity.
BANDS = {
    "resume": (5, 9),
    "sheets": (4, 8),
    "budget": (4, 8),
    "planner": (4, 9),
    "dated_planner": (5, 10),
    "notion": (5, 12),
    "wall_art": (3, 7),
    "flashcards": (3, 7),
    "default": (4, 9),
}


def _connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS price_advice ("
        "approval_id INTEGER PRIMARY KEY, low_usd INTEGER, high_usd INTEGER, "
        "suggested_usd INTEGER, reason TEXT, updated TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS owner_prices ("
        "approval_id INTEGER PRIMARY KEY, price_usd INTEGER, updated TEXT)"
    )
    return conn


def _pack(approval_id, db_path=None, products_dir=None):
    snap = product_counts.snapshot(db_path, products_dir) or {}
    for p in snap.get("packs", []):
        if isinstance(p, dict):
            if int(p.get("id", 0)) == int(approval_id):
                return p
        elif int(p[0]) == int(approval_id):      # U6-B-1: the real snapshot gives (id, title, folder, evaluation)
            inside = evidence(p[2])
            import store_kits
            kind = store_kits.gumroad_product_type(p[2], store_kits.parse_listing_file(Path(p[2]) / "listing.txt"))
            return {"id": int(p[0]), "title": p[1], "folder": Path(p[2]).name, "format": kind, "niche": p[1],
                    "pages": inside["pages"], "files": inside["files"]}
    return None


def _band_for(pack):
    kind = str(pack.get("format") or "default").lower()
    niche = str(pack.get("niche") or "").lower()
    key = kind
    if "budget" in niche or "budget" in kind or "sheets" in kind:
        key = "budget" if "budget" in niche else "sheets"
    if "resume" in niche or kind == "resume":
        key = "resume"
    if "notion" in niche or kind == "notion":
        key = "notion"
    if kind == "dated_planner":
        key = "dated_planner"
    if kind in ("wall_art", "flashcards"):
        key = kind
    return BANDS.get(key, BANDS["default"])


def compute(approval_id, db_path=None, products_dir=None):
    pack = _pack(approval_id, db_path, products_dir)
    if not pack:
        return None
    low, high = _band_for(pack)
    pages = int(pack.get("pages") or 0)
    files = int(pack.get("files") or 0)
    variants = 0
    # Variant hint from filenames in upload pack.
    try:
        folder = Path(products_dir or os.path.join(os.path.dirname(db_path or guardrails.DB_PATH), "real-products")) / "upload" / str(pack.get("folder") or "")
        if folder.is_dir():
            names = [p.name.lower() for p in folder.iterdir() if p.is_file()]
            variants = sum(1 for n in names if "monday-start" in n or "sunday-start" in n or n.endswith("-letter.pdf") or n.endswith("-a4.pdf"))
            variants = min(4, max(0, variants - 2))  # base A4+Letter not counted as extra
    except Exception:
        pass
    score = pages + files * 0.5 + variants * 1.5
    suggested = low
    if score >= 30:
        suggested = min(high, low + 2)
    elif score >= 18:
        suggested = min(high, low + 1)
    suggested = max(low, min(high, suggested))
    reason = f"pages={pages}, files={files}, variants={variants}, niche={pack.get('format')}"
    return {
        "approval_id": int(approval_id),
        "low_usd": int(low),
        "high_usd": int(high),
        "suggested_usd": int(suggested),
        "reason": reason,
    }


def save(approval_id, db_path=None, products_dir=None, now=None):
    advice = compute(approval_id, db_path, products_dir)
    if not advice:
        return None
    ts = (now or datetime.datetime.now(datetime.timezone.utc)).isoformat(timespec="seconds")
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO price_advice(approval_id,low_usd,high_usd,suggested_usd,reason,updated) "
            "VALUES(?,?,?,?,?,?) ON CONFLICT(approval_id) DO UPDATE SET "
            "low_usd=excluded.low_usd,high_usd=excluded.high_usd,suggested_usd=excluded.suggested_usd,"
            "reason=excluded.reason,updated=excluded.updated",
            (advice["approval_id"], advice["low_usd"], advice["high_usd"], advice["suggested_usd"], advice["reason"], ts),
        )
    return advice


def get(approval_id, db_path=None):
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT approval_id,low_usd,high_usd,suggested_usd,reason,updated FROM price_advice WHERE approval_id=?",
            (int(approval_id),),
        ).fetchone()
    if not row:
        return None
    return dict(zip(["approval_id", "low_usd", "high_usd", "suggested_usd", "reason", "updated"], row))


def set_owner_price(approval_id, price_usd, db_path=None, now=None):
    price = int(round(float(price_usd)))
    if price < 0 or price > 500:
        raise ValueError("price out of range")
    ts = (now or datetime.datetime.now(datetime.timezone.utc)).isoformat(timespec="seconds")
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO owner_prices(approval_id,price_usd,updated) VALUES(?,?,?) "
            "ON CONFLICT(approval_id) DO UPDATE SET price_usd=excluded.price_usd, updated=excluded.updated",
            (int(approval_id), price, ts),
        )
    return price


def owner_price(approval_id, db_path=None):
    with _connect(db_path) as conn:
        row = conn.execute("SELECT price_usd FROM owner_prices WHERE approval_id=?", (int(approval_id),)).fetchone()
    return int(row[0]) if row else None


def launch_price(approval_id, db_path=None, products_dir=None):
    """Owner-set price wins; else lowest of advice band for launch."""
    p = owner_price(approval_id, db_path)
    if p is not None:
        return p, "owner"
    advice = get(approval_id, db_path) or save(approval_id, db_path, products_dir)
    if not advice:
        return None, "missing"
    return int(advice["low_usd"]), "advice-low"


def format_owner(approval_id, db_path=None, products_dir=None):
    advice = get(approval_id, db_path) or save(approval_id, db_path, products_dir)
    if not advice:
        return f"Pack #{approval_id}: price advice ledu."
    owner = owner_price(approval_id, db_path)
    owner_line = f"Owner price: USD {owner}" if owner is not None else "Owner price: not set"
    return (
        f"Pack #{approval_id} price advice (private)\n"
        f"Band: USD {advice['low_usd']}-{advice['high_usd']}\n"
        f"Suggested launch: USD {advice['suggested_usd']} (lowest band for launch if owner not set)\n"
        f"{owner_line}\n"
        f"Reason: {advice['reason']}\n"
        "Note: private only; never put in public files."
    )


# ------------------------------------------------------------------ U6-B: prices that fit what is inside now
# Three steps from the owner's own lowest price: small (that price), full, deep; a bundle costs less than its parts.
# Nothing here writes to the store: price_writer does, only after the owner's yes.
STEPS = {"small": 100, "full": 140, "deep": 180}      # percent of the owner's lowest price
FLOOR_KEY = "price_floor_cents"
WHY = {"small": "chinna pack", "full": "pedda pack", "deep": "full system"}


def floor_cents(db_path=None):
    """The owner's own lowest price (/prices min N); without one the launch price he gave in October."""
    import gumroad_autolist as auto
    import listing_profile
    value = auto.get(FLOOR_KEY, None, db_path)
    return value if type(value) is int and 0 < value <= 50000 else listing_profile._price(db_path)


def evidence(folder):
    """What a buyer really gets: counted in product.zip, never taken from the listing text."""
    import file_facts
    facts = file_facts.read(folder)
    helper = {"instructions", "start here", "how to use", "readme", "license"}
    tabs = max([sum(1 for t in names if t.strip().lower() not in helper) for names in facts["sheets"].values()] + [0])
    # The A4, Letter and ink-saving copies of one guide are the same pages: the longest PDF counts, not the sum.
    pages = max([n for name, n in facts["pages"].items() if name.lower().endswith(".pdf") and n] + [0])
    depth = facts.get("depth") or {}
    return {"tabs": tabs, "pages": pages, "files": len(facts["buyer_files"]), "rows": depth.get("rows", 0),
            "charts": depth.get("charts", 0), "docs": sum(1 for n in facts["buyer_files"] if n.lower().endswith((".docx", ".md")))}


def step_for(inside, twin=False):
    """'small' | 'full' | 'deep'. twin: another live product has the same name, so this one is not special."""
    size = max(2 if inside["tabs"] >= 11 else 1 if inside["tabs"] >= 7 or (inside["tabs"] >= 5 and inside["rows"] >= 100) else 0,
               2 if inside["pages"] >= 40 else 1 if inside["pages"] >= 16 else 0,
               2 if inside["docs"] >= 8 else 1 if inside["docs"] >= 4 else 0)
    points = size + (1 if size and (inside["rows"] >= 100 or inside["charts"]) else 0)
    order = ["small", "full", "full", "deep"][points]
    return {"deep": "full", "full": "small"}.get(order, order) if twin else order


def step_price(step, floor):
    """Whole units when the owner's lowest price is a whole unit; never below it."""
    price = floor * STEPS[step] // 100
    return max(floor, price // 100 * 100 if floor % 100 == 0 else price)


def _folder(aid, db_path=None, products_dir=None):
    """The checked pack that is (or will be) live: a rebuilt one that waits for the store first."""
    import design_review
    import gumroad_autolist as auto
    import live_rebuild
    return live_rebuild.staged(aid, auto.selltest.products_root(products_dir)) or design_review.pack_folder(aid, products_dir)


def table(db_path=None, products_dir=None):
    """[{aid, product_id, title, today, want, step, why, state}] of listed paid products.
    state: 'go' | 'same' | 'wait' (the new file is not live yet) | 'unknown' (no files or no known price here: no advice)."""
    import file_upgrade
    import gumroad_bundles
    import store_write
    floor = floor_cents(db_path)
    targets = store_write.targets(db_path)
    names = [" ".join(t.lower().split()) for _a, _p, t in targets]
    bundles = {r["aid"]: r for r in gumroad_bundles.rows(db_path)}
    waiting = {row[0] for row in file_upgrade.waiting(db_path, products_dir)}
    known = known_prices(db_path)
    rows, later = {}, []
    for aid, pid, title in sorted(targets):
        row = dict(aid=aid, product_id=pid, title=title, today=known.get(aid), want=None, step="", why="files ledu", state="unknown")
        rows[aid] = row
        if aid in bundles:
            row["today"] = row["today"] or bundles[aid]["advice_cents"]
            later.append(aid)
            continue
        folder = _folder(aid, db_path, products_dir)
        try:
            inside = evidence(folder) if folder else None
            if folder and row["today"] is None:
                value = json.loads((Path(folder) / "listing-profile.private.json").read_text()).get("price_cents")
                row["today"] = value if type(value) is int else None
        except (OSError, ValueError, KeyError):
            inside = None
        if not inside or not row["today"]:
            continue
        twin = names.count(" ".join(title.lower().split())) > 1
        row["step"] = step_for(inside, twin)
        row["want"] = step_price(row["step"], floor)
        count = f"{inside['tabs']} tabs" if inside["tabs"] else f"{inside['pages']} pages" if inside["pages"] else f"{inside['files']} files"
        row["why"] = "ade peru inkoti" if twin else f"{count}, {WHY[row['step']]}"
        row["state"] = "same" if row["want"] == row["today"] else "wait" if aid in waiting else "go"
    for aid in later:
        row, members = rows[aid], [rows.get(m) for m in bundles[aid]["members"]]
        if not all(m and m["want"] for m in members) or not row["today"]:
            row["why"] = "loni packs teliyavu"
            continue
        parts, advice = gumroad_bundles.price_advice([m["want"] for m in members])
        row["want"] = min(max(floor, advice), parts - 1)
        row["step"], row["why"] = "bundle", f"{len(members)} packs kalipi"
        row["state"] = "same" if row["want"] == row["today"] else "wait" if any(m["state"] == "wait" for m in members) else "go"
    return [rows[a] for a in sorted(rows)]


def known_prices(db_path=None):
    """{aid: cents} the store itself confirmed after a change of ours."""
    import price_writer
    return {aid: r["new"] if r["state"] == "live" else r["old"] for aid, r in price_writer.rows(db_path).items()
            if r["state"] in ("live", "undo", "undone")}
