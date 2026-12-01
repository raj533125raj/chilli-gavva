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
    snap = product_counts.snapshot(db_path, products_dir)
    for p in snap.get("packs", []):
        if int(p.get("id", 0)) == int(approval_id):
            return p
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
