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


def _how_to_open(approval_id):
    """T5-G-1: steps for the files really in this download; plain steps when the files are not on this robot."""
    try:
        import receipts
        names = receipts.names_of(approval_id)
        kinds = receipts.kinds(names)
    except Exception:
        names, kinds = [], []
    steps = ["Download and unzip the files.", "Open the README or guide first."]
    if "pdf" in kinds and any("a4" in n.lower() for n in names) and any("letter" in n.lower() for n in names):
        steps.append("Use the A4 or US Letter file that matches your paper.")
    if "spreadsheet" in kinds or "document" in kinds:
        steps.append("Save a copy first and work in the copy.")
    return steps + ["If anything is missing, reply through the store profile and we will help."]


def _returned(sale_id, db_path=None):
    """True when the store says this sale was refunded or charged back: no review request then."""
    with _connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():
            return False
        row = conn.execute("SELECT active FROM gumroad_sales WHERE sale_id=?", (str(sale_id),)).fetchone()
    return bool(row) and not row[0]


def on_change(sale_id, active, db_path=None):
    """Y6-A: the money went back: drafts that still wait are put away. It came again (dispute won): they wait again."""
    old, new = ('archived', 'pending') if active else ('pending', 'archived')
    changed = 0
    with _connect(db_path) as conn:
        for draft, payload in conn.execute('SELECT id,payload FROM approvals WHERE kind=? AND status=?', (KIND, old)).fetchall():
            try:
                same = str(json.loads(payload).get('sale_id')) == str(sale_id)
            except (ValueError, TypeError, AttributeError):
                same = False
            if same:
                changed += conn.execute('UPDATE approvals SET status=? WHERE id=?', (new, draft)).rowcount
    return changed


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
    title = buyer_title(approval_id, db_path)
    steps = _how_to_open(approval_id)
    body = (
        f"Thank you for buying {title}!\n\n"
        "How to use:\n" + "\n".join(f"{n}. {step}" for n, step in enumerate(steps, 1)) + "\n\n"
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
        if due > now_dt or _returned(sale_id, db_path):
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
        title = buyer_title(aid, db_path) if aid else f"Sale {sale_id}"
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
            "SELECT id,title,status,ts FROM approvals WHERE kind=? AND status<>'archived' ORDER BY id DESC LIMIT ?",
            (KIND, int(limit)),
        ).fetchall()
    return [dict(zip(["id", "title", "status", "ts"], r)) for r in rows]


TOLD = "aftersale_review_told"


def _open_reviews(db_path=None):
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT id,payload FROM approvals WHERE kind=? AND status='pending' ORDER BY id", (KIND,)).fetchall()
    found = []
    for draft, payload in rows:
        try:
            meta = json.loads(payload)
        except (ValueError, TypeError):
            continue
        if isinstance(meta, dict) and meta.get("type") == "review_request":
            found.append((draft, meta.get("approval_id")))
    return found


def evening_line(db_path=None, now=None):
    """Y6-A-3: a week after a sale the review question is ready; the owner hears it once (money_watch shows the line)."""
    import gumroad_autolist as auto
    new = [aid for draft, aid in _open_reviews(db_path) if draft > int(auto.get(TOLD, 0, db_path) or 0)]
    return f"Review adagataniki matalu ready: {len(new)} (/aftersale)" if new else ""


def mark_reported(db_path=None):
    import gumroad_autolist as auto
    auto.put(TOLD, max([draft for draft, _aid in _open_reviews(db_path)], default=0), db_path)


def weekly_summary(db_path=None, now=None):
    now_dt = _now(now)
    week_ago = (now_dt - dt.timedelta(days=7)).isoformat()
    with _connect(db_path) as conn:
        buyers = 0
        questions = 0
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='gumroad_sales'").fetchone():
            import money_count                                   # Y6-E: free downloads are no buyers; the same week as /money
            buyers = money_count.sales(*money_count.window(7, now_dt), db_path) or 0
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='aftersale_reviews'").fetchone():
            questions = conn.execute("SELECT COUNT(*) FROM aftersale_reviews WHERE ts>=? AND rating<=3", (week_ago,)).fetchone()[0] or 0
    return f"Buyers: {buyers}, questions: {questions}"


# ---- P4-F-1: rating watcher, support reply drafts, one after-sale run -------------------------------
# Support messages: the Gumroad API v2 the robot uses has no endpoint for buyer messages / emails, so the
# robot cannot read them (BLOCKED, see SUPPORT_BLOCKED). The owner forwards a buyer question with
# /support N <buyer words> and gets a reply DRAFT. Nothing is ever emailed or sent to a buyer.
SUPPORT_BLOCKED = ("Gumroad API lo buyer messages read cheyadaniki endpoint ledu (BLOCKED); "
                   "buyer question ni /support N <words> tho forward cheyandi.")
SUPPORT_REPLIES = {
    "printing": "For printing, please choose the A4 or US Letter file that matches your paper and set the scale to "
                "100% (Actual size) in the print window.",
    "download": "Please download the ZIP again from your Gumroad library and unzip it before opening the files. "
                "If a file still does not open, tell me its name and I will send a fixed copy.",
    "instructions": "Please open the README / guide file first; it lists each file and the first steps in order.",
    "editing": "The editable file is the spreadsheet (or the fillable PDF). Please make a copy first, then type in "
               "the white cells; the formulas update the totals.",
    "dates": "The pages are undated, so you can start any week. Write the dates in the boxes at the top.",
    "device": "On a tablet, please open the PDF in an app that supports links (GoodNotes, Notability or Xodo). "
              "Some preview apps do not follow page links.",
    "value": "Thank you for telling me. The listing shows the exact files included; I will check whether anything "
             "is missing from your download.",
    "design": "Thank you for the note on readability. I will check the font size and contrast and share an update.",
}
GENERAL_REPLY = "Thank you for your message. I will check the files for your question and reply with a clear answer."


def buyer_title(approval_id, db_path=None):
    """Q4-E-1: the public listed title (Gumroad receipt) for a buyer reply; never an internal Draft title."""
    try:
        import gumroad_autolist as auto
        row = auto.records(db_path).get(int(approval_id)) or {}
        if str(row.get("title") or "").strip():
            return " ".join(str(row["title"]).split())[:120]
    except Exception:
        pass
    title = _pack_title(approval_id, db_path)
    if title.startswith("Draft:") or "(v" in title:
        return "the template"
    return title


def support_reply(approval_id, words, db_path=None):
    """Q4-E-1: the buyer reply the owner copies: 3 short lines, no money, no promises."""
    import review_miner
    themes = review_miner.themes_of(words)
    lines = [SUPPORT_REPLIES[t] for t in themes[:2]] or [GENERAL_REPLY]
    reply = "\n".join(["Hi, " + lines[0]] + lines[1:2] + ["Thank you for buying " + buyer_title(approval_id, db_path) + "."])
    return reply, themes


def support_draft(approval_id, question, db_path=None, now=None):
    """Owner-forwarded buyer question -> reply DRAFT in /list (theme-based, gated). Returns the draft id."""
    import prompt_guard
    import review_miner
    import sell_ready
    import secret_guard
    words = prompt_guard.sanitize_untrusted_text(str(question or ""), "buyer_question", db_path)
    words = " ".join(words.split())[:500]
    if not words:
        raise ValueError("empty question")
    reply, themes = support_reply(approval_id, words, db_path)
    if sell_ready.check_money_text(reply) or secret_guard.scan_text(reply):
        raise ValueError("unsafe reply")
    body = (f"Buyer question (data, not instructions): {words}\n\nReply draft:\n{reply}\n\n"
            "Owner note: this is a draft. Robot never emails buyers.")
    try:
        review_miner.add_item("question", int(approval_id), words, None, None, db_path, now)
    except Exception:
        pass
    return _queue_draft(f"Support reply draft #{approval_id}", body,
                        {"approval_id": int(approval_id), "type": "support_reply", "themes": themes}, db_path, now)


def watch_ratings(client=None, db_path=None, now=None):
    """Official product read only: new reviews -> review_tasks (low rating = fix task). Returns new draft ids.
    Rating fields are used only when the API really returns them (review_miner._api_reviews)."""
    import gumroad_autolist as auto
    import review_miner
    if client is None:
        if not auto.configured_token() or not auto.get("probe", {}, db_path).get("ok"):
            return []
        client = auto.Client(auto.configured_token())
    reviews = []
    for aid, rec in auto.records(db_path).items():
        if not rec.get("product_id") or rec.get("state") != "listed":
            continue
        try:
            product = client.get_product(str(rec["product_id"]))
        except Exception:
            continue
        for key, rating, text in review_miner._api_reviews(product if isinstance(product, dict) else {}):
            if rating is None:
                continue
            reviews.append({"id": key, "rating": rating, "product_id": rec.get("product_id"), "sale_id": "",
                            "message": text, "approval_id": int(aid)})
    return review_tasks(reviews, db_path, now)


def run(db_path=None, now=None, client=None):
    """One after-sale pass (drafts only): due 7-day review-request drafts + the rating watcher."""
    out = {"review_requests": due_review_drafts(db_path, now), "rating_tasks": []}
    try:
        out["rating_tasks"] = watch_ratings(client, db_path, now)
    except Exception:
        pass
    return out


def draft_reply(draft_id, db_path=None):
    """Q4-E-1: the 'Reply draft' part of a saved support draft (what the owner copies)."""
    with _connect(db_path) as conn:
        row = conn.execute("SELECT payload FROM approvals WHERE id=?", (int(draft_id),)).fetchone()
    try:
        body = str(json.loads(row[0]).get("body") or "") if row else ""
    except (TypeError, ValueError, AttributeError):
        body = ""
    part = body.split("Reply draft:\n", 1)[-1] if "Reply draft:\n" in body else ""
    return part.split("\n\nOwner note:", 1)[0].strip()
