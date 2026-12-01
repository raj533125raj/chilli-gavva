"""After-sale owner drafts (never sent to buyers by robot).

- thank-you + how-to-use draft when gumroad_sales sees a sale
- 7-day review-request draft
- low-rating task draft from Gumroad reviews API (when available)
All drafts are stored in approvals queue for owner review in Telegram.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

import guardrails

KIND = "aftersale_draft"


def _now(now=None):
    if now is None:
        return dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=dt.timezone.utc)
    return now.astimezone(dt.timezone.utc)


def _connect(db_path=None):
    return guardrails.connect(db_path)


def ensure_schema(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS aftersale_events ("
        "sale_id TEXT PRIMARY KEY, approval_id INTEGER, sale_ts TEXT, review_due TEXT, review_draft_id INTEGER)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS aftersale_reviews ("
        "review_id TEXT PRIMARY KEY, approval_id INTEGER, sale_id TEXT, rating INTEGER, ts TEXT)"
    )


def _pack_title(approval_id, db_path=None):
    with _connect(db_path) as conn:
        row = conn.execute("SELECT title FROM approvals WHERE id=?", (int(approval_id),)).fetchone()
    return str(row[0]) if row and row[0] else f"Pack #{approval_id}"


def _queue_draft(title, body, meta, db_path=None, now=None):
    payload = {"source": "aftersale", "body": body, **meta}
    text = f"AFTERSALE DRAFT\n\n{body}"
    return guardrails.add_approval(KIND, title, text, payload, db_path)


def on_sale(sale_id, approval_id, sale_ts, db_path=None, now=None):
    now_dt = _now(now)
    sale_dt = dt.datetime.fromisoformat(str(sale_ts).replace("Z", "+00:00"))
    if sale_dt.tzinfo is None:
        sale_dt = sale_dt.replace(tzinfo=dt.timezone.utc)
    review_due = (sale_dt + dt.timedelta(days=7)).isoformat()
    with _connect(db_path) as conn:
        ensure_schema(conn)
        old = conn.execute("SELECT approval_id,review_draft_id FROM aftersale_events WHERE sale_id=?", (str(sale_id),)).fetchone()
        if old:
            return {"created": False, "thank_you_id": old[0], "review_draft_id": old[1]}
    title = _pack_title(approval_id, db_path)
    body = (
        f"Thank you for buying {title}!\n\n"
        "How to use:\n"
        "1. Download and unzip the files.\n"
        "2. Open the README or guide first.\n"
        "3. Use the A4 or US Letter file that matches your paper.\n"
        "4. If anything is missing, reply through the store profile and we will help.\n\n"
        "Owner note: this is a draft. Robot never emails buyers."
    )
    draft_id = _queue_draft(
        f"After sale thank you #{approval_id}",
        body,
        {"approval_id": int(approval_id), "sale_id": str(sale_id), "type": "thank_you"},
        db_path,
        now_dt,
    )
    with _connect(db_path) as conn:
        ensure_schema(conn)
        conn.execute(
            "INSERT OR IGNORE INTO aftersale_events(sale_id,approval_id,sale_ts,review_due,review_draft_id) "
            "VALUES(?,?,?,?,NULL)",
            (str(sale_id), int(approval_id), sale_dt.isoformat(), review_due),
        )
        conn.execute("UPDATE aftersale_events SET approval_id=? WHERE sale_id=? AND (approval_id IS NULL OR approval_id=0)",
                     (int(draft_id), str(sale_id)))
    # store actual thank-you draft id in approvals payload only; events table keeps review draft separately
    with _connect(db_path) as conn:
        conn.execute("UPDATE aftersale_events SET approval_id=? WHERE sale_id=?", (int(draft_id), str(sale_id)))
    return {"created": True, "thank_you_id": draft_id, "review_draft_id": None}


def due_review_drafts(db_path=None, now=None):
    now_dt = _now(now)
    created = []
    with _connect(db_path) as conn:
        ensure_schema(conn)
        rows = conn.execute(
            "SELECT sale_id,approval_id,review_due,review_draft_id FROM aftersale_events WHERE review_draft_id IS NULL"
        ).fetchall()
    for sale_id, thank_you_id, review_due, _ in rows:
        due = dt.datetime.fromisoformat(str(review_due).replace("Z", "+00:00"))
        if due.tzinfo is None:
            due = due.replace(tzinfo=dt.timezone.utc)
        if due > now_dt:
            continue
        # find pack id from thank-you approval payload
        with _connect(db_path) as conn:
            row = conn.execute("SELECT payload FROM approvals WHERE id=?", (int(thank_you_id),)).fetchone()
        meta = {}
        if row and row[0]:
            try:
                meta = json.loads(row[0])
            except Exception:
                meta = {}
        aid = int(meta.get("approval_id") or 0)
        title = _pack_title(aid, db_path) if aid else f"Sale {sale_id}"
        body = (
            f"Quick check-in for {title}.\n\n"
            "If the files were useful, a short honest review helps other buyers know what to expect. "
            "If anything was confusing or missing, please reply through the store profile first so we can fix it.\n\n"
            "Owner note: this is a draft. Robot never emails buyers."
        )
        draft_id = _queue_draft(
            f"Review request draft #{aid or sale_id}",
            body,
            {"approval_id": aid, "sale_id": str(sale_id), "type": "review_request"},
            db_path,
            now_dt,
        )
        with _connect(db_path) as conn:
            ensure_schema(conn)
            conn.execute("UPDATE aftersale_events SET review_draft_id=? WHERE sale_id=? AND review_draft_id IS NULL",
                         (int(draft_id), str(sale_id)))
        created.append(draft_id)
    return created


def review_tasks(reviews, db_path=None, now=None):
    """Create owner draft/task for low ratings. reviews: [{id,rating,product_id,sale_id,message}]"""
    now_dt = _now(now)
    created = []
    with _connect(db_path) as conn:
        ensure_schema(conn)
        for r in reviews or []:
            rid = str(r.get("id") or "").strip()
            rating = r.get("rating")
            if not rid:
                continue
            try:
                rating_i = int(rating)
            except Exception:
                continue
            exists = conn.execute("SELECT 1 FROM aftersale_reviews WHERE review_id=?", (rid,)).fetchone()
            if exists:
                continue
            if rating_i > 3:
                conn.execute("INSERT INTO aftersale_reviews(review_id,approval_id,sale_id,rating,ts) VALUES(?,NULL,?,?,?)",
                             (rid, str(r.get("sale_id") or ""), rating_i, now_dt.isoformat()))
                continue
            aid = r.get("approval_id") or 0
            body = (
                f"Low rating alert: {rating_i}/5\n"
                f"Product: {r.get('product_id') or 'unknown'}\n"
                f"Sale: {r.get('sale_id') or 'unknown'}\n"
                f"Message: {str(r.get('message') or '').strip()[:300]}\n\n"
                "Task: check the pack files/listing for the reported issue and prepare a fix draft. Owner decides."
            )
            draft_id = _queue_draft(
                f"Low rating fix task #{aid or rid}",
                body,
                {"approval_id": int(aid) if str(aid).isdigit() else 0, "review_id": rid, "rating": rating_i, "type": "low_rating"},
                db_path,
                now_dt,
            )
            conn.execute("INSERT INTO aftersale_reviews(review_id,approval_id,sale_id,rating,ts) VALUES(?,?,?,?,?)",
                         (rid, int(draft_id), str(r.get("sale_id") or ""), rating_i, now_dt.isoformat()))
            created.append(draft_id)
    return created


def list_drafts(db_path=None, limit=20):
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id,title,status,ts FROM approvals WHERE kind=? ORDER BY id DESC LIMIT ?",
            (KIND, int(limit)),
        ).fetchall()
    return [dict(zip(["id", "title", "status", "ts"], r)) for r in rows]


def weekly_summary(db_path=None, now=None):
    now_dt = _now(now)
    week_ago = (now_dt - dt.timedelta(days=7)).isoformat()
    with _connect(db_path) as conn:
        buyers = 0
        questions = 0
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():
            buyers = conn.execute("SELECT COUNT(*) FROM gumroad_sales WHERE active=1 AND ts>=?", (week_ago,)).fetchone()[0] or 0
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='aftersale_reviews'").fetchone():
            questions = conn.execute("SELECT COUNT(*) FROM aftersale_reviews WHERE ts>=? AND rating<=3", (week_ago,)).fetchone()[0] or 0
    return f"Buyers: {buyers}, questions: {questions}"
