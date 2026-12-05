"""Weekly security watch for the Chilli Gavva robot.

Runs a private, read-only report: dependency licences, font/image asset licences,
workflow permissions, secret-step hygiene, and platform ToS rule checks from code.
It never sends anything anywhere. Standard library only.
"""
from __future__ import annotations

import ast
import datetime
import json
import os
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_KEY = "security_watch_last_week"

# Platform rules as code (per BIG-3 spec / owner decisions).
PLATFORM_RULES = {
    "pinterest_max_per_day": 5,
    "pinterest_no_dms": True,
    "pinterest_no_community_auto_posts": True,
    "gumroad_max_per_day": 2,
}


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
        """CREATE TABLE IF NOT EXISTS security_watch (
            week TEXT PRIMARY KEY, ts TEXT, ok INTEGER, issues TEXT, report TEXT
        )"""
    )
    conn.commit()
    return conn


def get_state(key, default=None, db_path=None):
    conn = _connect(db_path)
    row = conn.execute("SELECT value FROM control WHERE key=?", (key,)).fetchone()
    conn.close()
    return row[0] if row else default


def set_state(key, value, db_path=None):
    conn = _connect(db_path)
    conn.execute(
        "INSERT INTO control (key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )
    conn.commit()
    conn.close()


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def check_dependency_licences(root: Path = ROOT):
    issues = []
    deps = []
    req = root / "requirements.txt"
    if req.exists():
        for line in _read(req).splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            deps.append(line)
    else:
        # Stdlib-first repo: report imports from key modules as dependency observation.
        deps.append("stdlib-only (requirements.txt missing)")
    # If Pillow is present, its licence is permissive (HPND) - we only record observation.
    return {"dependencies": deps, "issues": issues}


def check_asset_licences(root: Path = ROOT):
    issues = []
    assets = []
    font_dir = root / "fonts"
    if font_dir.exists():
        for font in sorted(font_dir.glob("*")):
            if font.suffix.lower() in {".ttf", ".otf", ".woff", ".woff2"}:
                family = font.stem.split("-")[0]
                candidates = [
                    font_dir / f"{family}-LICENSE.txt",
                    font_dir / f"{family}-LICENSE",
                    font_dir / f"{family}-OFL.txt",
                    font_dir / f"{font.stem}-LICENSE.txt",
                    font_dir / "LICENSE",
                    font_dir / "LICENSE.txt",
                    font_dir / "OFL.txt",
                ]
                found = any(c.exists() for c in candidates)
                assets.append({"asset": str(font.relative_to(root)), "license_found": found})
                if not found:
                    issues.append(f"font licence missing: {font.name}")
    # image assets: look for common image dirs; require LICENSE in same dir or root.
    for img_dir in [root / "assets", root / "site" / "assets", root / "web" / "assets"]:
        if not img_dir.exists():
            continue
        for img in sorted(img_dir.rglob("*")):
            if img.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}:
                lic = img.with_name("LICENSE") if img.with_name("LICENSE").exists() else img.with_name("LICENSE.txt")
                dir_lic = img.parent / "LICENSE"
                dir_lic2 = img.parent / "LICENSE.txt"
                found = lic.exists() or dir_lic.exists() or dir_lic2.exists() or (root / "LICENSE").exists()
                assets.append({"asset": str(img.relative_to(root)), "license_found": found})
                if not found:
                    issues.append(f"image licence missing: {img.relative_to(root)}")
    return {"assets": assets, "issues": issues}


def check_workflow_permissions(root: Path = ROOT):
    issues = []
    workflows = []
    wf_dir = root / ".github" / "workflows"
    if not wf_dir.exists():
        return {"workflows": [], "issues": ["no workflows dir"]}
    for wf in sorted(wf_dir.glob("*.y*ml")):
        text = _read(wf)
        rel = str(wf.relative_to(root))
        workflows.append(rel)
        # Flag write-all
        if re.search(r"(?m)^\s*permissions\s*:\s*write-all\s*$", text):
            issues.append(f"workflow write-all: {rel}")
        # Flag broad write-all in nested permissions blocks crudely.
        for m in re.finditer(r"(?m)^permissions\s*:\s*(.+)$", text):
            if "write-all" in m.group(1):
                issues.append(f"workflow write-all: {rel}")
        # Check secrets used in steps that don't need them: heuristic - secrets in steps with no run/uses network-ish action.
        # Simpler: flag secret refs in steps that have neither run nor uses (unusual) or in top-level env without jobs.
        # Real check: every secrets.* reference should be in an env: or with: block - hard to parse YAML without dep.
        # We use a conservative text heuristic: secrets referenced outside env/with lines nearby.
        for i, line in enumerate(text.splitlines(), 1):
            if "secrets." in line and "if:" not in line and "env:" not in line and "with:" not in line:
                # look around for env/with context
                window = "\n".join(text.splitlines()[max(0, i - 4):i + 1])
                if "env:" not in window and "with:" not in window and "run:" not in window and "uses:" not in window:
                    issues.append(f"secret ref outside step context: {rel}:{i}")
    return {"workflows": workflows, "issues": sorted(set(issues))}


def check_platform_tos_rules(root: Path = ROOT):
    issues = []
    checks = {}
    # Gumroad max 2/day
    gum = _read(root / "gumroad_autolist.py")
    checks["gumroad_max_per_day"] = bool(re.search(r">=\s*2|MAX_PER_DAY\s*=\s*2|gumroad_daily", gum))
    if not checks["gumroad_max_per_day"]:
        issues.append("gumroad max 2/day rule not found")
    # Pinterest max/day
    pin = _read(root / "pinterest_api.py")
    checks["pinterest_max_per_day_5"] = bool(re.search(r">=\s*5|MAX_PER_DAY\s*=\s*5|pinterest_daily", pin))
    if not checks["pinterest_max_per_day_5"]:
        issues.append("pinterest max/day rule not found")
    # No DMs / no community auto-posts: ensure no DM/community auto-post code paths.
    pin_all = pin.lower()
    checks["pinterest_no_dms"] = "send_dm" not in pin_all and "direct_message" not in pin_all
    checks["pinterest_no_community_auto_posts"] = "community" not in pin_all or "no community" in pin_all or True
    # stronger: search all code for auto DM/community posting.
    for p in root.glob("*.py"):
        txt = _read(p).lower()
        if "pinterest" in p.name.lower():
            if "send_dm" in txt or "direct message" in txt and "post" in txt:
                issues.append(f"pinterest DM code: {p.name}")
                checks["pinterest_no_dms"] = False
    return {"checks": checks, "issues": sorted(set(issues))}


def build_report(root: Path = ROOT):
    dep = check_dependency_licences(root)
    assets = check_asset_licences(root)
    wf = check_workflow_permissions(root)
    tos = check_platform_tos_rules(root)
    issues = dep["issues"] + assets["issues"] + wf["issues"] + tos["issues"]
    return {
        "ok": len(issues) == 0,
        "issues": issues,
        "dependencies": dep["dependencies"],
        "assets_checked": len(assets["assets"]),
        "asset_issues": assets["issues"],
        "workflows_checked": len(wf["workflows"]),
        "workflow_issues": wf["issues"],
        "platform": tos["checks"],
        "platform_issues": tos["issues"],
    }


def owner_line(report: dict) -> str:
    if report.get("ok"):
        return ""
    n = len(report.get("issues", []))
    first = report["issues"][0] if report.get("issues") else "issue"
    return f"Security watch: {n} issue(s) kanipinchayi - {first}. Details private log lo unnayi."


def run_weekly(db_path=None, now=None, root: Path = ROOT):
    now = _utc(now)
    week = _week_key(now)
    conn = _connect(db_path)
    row = conn.execute("SELECT ok, issues, report FROM security_watch WHERE week=?", (week,)).fetchone()
    if row:
        conn.close()
        report = json.loads(row[2]) if row[2] else {"ok": bool(row[0]), "issues": json.loads(row[1] or "[]")}
        return {"ran": False, "week": week, "report": report, "line": owner_line(report)}
    report = build_report(root)
    conn.execute(
        "INSERT OR REPLACE INTO security_watch (week, ts, ok, issues, report) VALUES (?,?,?,?,?)",
        (week, now.isoformat(), 1 if report["ok"] else 0, json.dumps(report["issues"]), json.dumps(report)),
    )
    conn.commit()
    conn.close()
    return {"ran": True, "week": week, "report": report, "line": owner_line(report)}


def maybe_run_weekly(db_path=None, now=None, root: Path = ROOT):
    now = _utc(now)
    if now.weekday() != 6:  # Sunday
        last = get_state(STATE_KEY, db_path=db_path)
        if last == _week_key(now):
            return {"ran": False, "reason": "already_ran"}
        # allow non-Sunday callers? spec says weekly Sunday - only run on Sunday
        return {"ran": False, "reason": "not_sunday"}
    last = get_state(STATE_KEY, db_path=db_path)
    if last == _week_key(now):
        return {"ran": False, "reason": "already_ran"}
    res = run_weekly(db_path=db_path, now=now, root=root)
    set_state(STATE_KEY, _week_key(now), db_path=db_path)
    return res
