"""Weekly backup restore check.

In a temp folder, decrypt a COPY of saved encrypted state with the run's key,
unpack products, open the DB, count tables/packs, compare with live counts.
Never touches real files. On mismatch returns one owner line. Standard library only.
"""
from __future__ import annotations

from contextlib import closing
import datetime
import json
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_KEY = "backup_restore_check_last_week"


def _utc(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=datetime.timezone.utc)


def _week_key(now=None):
    iso = _utc(now).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def _connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS backup_restore_check (
            week TEXT PRIMARY KEY, ts TEXT, ok INTEGER, detail TEXT
        )"""
    )
    conn.commit()
    return conn


def _get_state(conn, key, default=None):
    row = conn.execute("SELECT value FROM control WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def _set_state(conn, key, value):
    conn.execute(
        "INSERT INTO control (key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )
    conn.commit()


def _safe_count_tables(db_path: Path):
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        names = sorted(r[0] for r in rows)
        return len(names), names


def _safe_count_packs(db_path: Path, products_dir: Path):
    pack_count = 0
    table_counts = {}
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        for table in ("product_builds", "listed_packs", "approvals"):
            try:
                n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                table_counts[table] = int(n)
                if table == "product_builds":
                    pack_count = max(pack_count, int(n))
            except Exception:
                pass
    if products_dir.exists():
        try:
            dirs = [p for p in products_dir.iterdir() if p.is_dir()]
            pack_count = max(pack_count, len(dirs))
            table_counts["product_dirs"] = len(dirs)
        except Exception:
            pass
    return pack_count, table_counts


def _live_counts(root: Path, db_path=None):
    live_db = Path(db_path) if db_path else (root / "agent_data.db")
    products_dir = root / "exported_content" / "products"
    tables = 0
    table_names = []
    if live_db.exists():
        tables, table_names = _safe_count_tables(live_db)
    packs, detail = _safe_count_packs(live_db, products_dir) if live_db.exists() else (0, {})
    return {"tables": tables, "table_names": table_names, "packs": packs, "detail": detail}


def check_restore(root: Path = ROOT, db_path=None, environ=None):
    """Decrypt a COPY of encrypted backup state in temp dir and compare counts."""
    env = os.environ if environ is None else environ
    root = Path(root)
    db_enc = root / "agent_data.db.enc"
    prod_enc = root / "products.tar.gz.enc"
    if not db_enc.exists() or not prod_enc.exists():
        return {"ok": False, "reason": "backup files missing"}
    key = (env or {}).get("DB_KEY", "")
    if not str(key).strip():
        return {"ok": False, "reason": "DB_KEY missing"}

    from scripts import db_crypt

    live = _live_counts(root, db_path=db_path)
    with tempfile.TemporaryDirectory(prefix="backup-restore-check-") as td:
        tmp = Path(td)
        db_enc_copy = tmp / "agent_data.db.enc"
        prod_enc_copy = tmp / "products.tar.gz.enc"
        shutil.copy2(db_enc, db_enc_copy)
        shutil.copy2(prod_enc, prod_enc_copy)

        restored_db = tmp / "restored.db"
        restored_products = tmp / "products"
        db_crypt.decrypt(str(db_enc_copy), str(restored_db), environ=env)
        db_crypt.unpack_products(str(prod_enc_copy), str(restored_products), environ=env)

        restored_tables, restored_names = _safe_count_tables(restored_db)
        restored_packs, restored_detail = _safe_count_packs(restored_db, restored_products)

    mismatches = []
    if live["tables"] != restored_tables:
        mismatches.append(f"tables live={live['tables']} backup={restored_tables}")
    # Compare pack-relevant counts where present in live.
    for k in ("product_builds", "listed_packs", "product_dirs"):
        lv = live["detail"].get(k)
        rv = restored_detail.get(k)
        if lv is not None and rv is not None and lv != rv:
            mismatches.append(f"{k} live={lv} backup={rv}")
    ok = len(mismatches) == 0
    return {
        "ok": ok,
        "reason": "; ".join(mismatches) if mismatches else "ok",
        "live": {"tables": live["tables"], "packs": live["packs"], "detail": live["detail"]},
        "backup": {"tables": restored_tables, "packs": restored_packs, "detail": restored_detail},
    }


def owner_line(result: dict) -> str:
    if result.get("ok"):
        return ""
    reason = result.get("reason") or "mismatch"
    return f"Backup restore check: mismatch kanipinchindi ({reason}). Owner check cheyandi."


def run_weekly(db_path=None, now=None, root: Path = ROOT, environ=None):
    now = _utc(now)
    week = _week_key(now)
    conn = _connect(db_path)
    row = conn.execute("SELECT ok, detail FROM backup_restore_check WHERE week=?", (week,)).fetchone()
    if row:
        conn.close()
        detail = {}
        try:
            detail = json.loads(row[1] or "{}")
        except Exception:
            detail = {"reason": str(row[1] or "")}
        detail.setdefault("ok", bool(row[0]))
        return {"ran": False, "week": week, "result": detail, "line": owner_line(detail)}
    result = check_restore(root=Path(root), db_path=db_path, environ=environ)
    conn.execute(
        "INSERT OR REPLACE INTO backup_restore_check (week, ts, ok, detail) VALUES (?,?,?,?)",
        (week, now.isoformat(), 1 if result.get("ok") else 0, json.dumps(result, default=str)),
    )
    conn.commit()
    conn.close()
    return {"ran": True, "week": week, "result": result, "line": owner_line(result)}


def maybe_run_weekly(db_path=None, now=None, root: Path = ROOT, environ=None):
    now = _utc(now)
    if now.weekday() != 6:
        return {"ran": False, "reason": "not_sunday"}
    conn = _connect(db_path)
    last = _get_state(conn, STATE_KEY)
    if last == _week_key(now):
        conn.close()
        return {"ran": False, "reason": "already_ran"}
    conn.close()
    res = run_weekly(db_path=db_path, now=now, root=root, environ=environ)
    conn = _connect(db_path)
    _set_state(conn, STATE_KEY, _week_key(now))
    conn.close()
    return res
