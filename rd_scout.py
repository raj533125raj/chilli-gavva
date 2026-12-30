"""rd_scout.py — weekly R&D scout (CUF-1, roadmap #47).

Once a week the scout reads a FEW allowed public sources — the official GitHub REST API release notes
of the tools the robot really uses (WATCHED) — and proposes at most 3 improvements, each with
what / why / licence / effort. Every fetched text passes prompt_guard before it is read. The owner
answers in Telegram (/rd approve N, /rd reject N); approved items are written to docs/RD-QUEUE.md, a
worklist for the lead. The scout never installs anything and never changes code.

Not used on purpose: "GitHub trending" has no official API (that page would be scraping, which this
project does not do) and no search engines. Works without AI: the "why" is the first real line of
the release notes. Switch: /rd on | off (on by default); at most one scout run per ISO week and
MAX_FETCHES requests per run.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.request
from pathlib import Path

import guardrails

ROOT = Path(__file__).resolve().parent
QUEUE_FILE = ROOT / "docs" / "RD-QUEUE.md"
API = "https://api.github.com"
MAX_PROPOSALS = 3
MAX_FETCHES = 8
TIMEOUT = 20
# Tools the robot really uses (workflow + image tools). Licence is read from the repo API, not assumed.
WATCHED = (
    ("python-pillow/Pillow", "Pillow (covers, previews, pictures)"),
    ("actions/checkout", "GitHub checkout action (cloud run)"),
    ("actions/setup-python", "GitHub setup-python action (cloud run)"),
    ("actions/cache", "GitHub cache action (cloud run)"),
)
ALLOWED_HOSTS = ("api.github.com",)


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS rd_proposals (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, week TEXT, "
                 "repo TEXT, tag TEXT, what TEXT, why TEXT, licence TEXT, effort TEXT, url TEXT, "
                 "state TEXT NOT NULL DEFAULT 'proposed', decided_ts TEXT, UNIQUE(repo, tag))")
    conn.execute("CREATE TABLE IF NOT EXISTS rd_settings (key TEXT PRIMARY KEY, value TEXT)")
    return conn


def _get(key, default=None, db_path=None):
    with connect(db_path) as conn:
        row = conn.execute("SELECT value FROM rd_settings WHERE key=?", (key,)).fetchone()
    return json.loads(row[0]) if row else default


def _put(key, value, db_path=None):
    with connect(db_path) as conn:
        conn.execute("INSERT INTO rd_settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (key, json.dumps(value)))


def is_on(db_path=None):
    return bool(_get("on", True, db_path))


def set_on(on, db_path=None):
    _put("on", bool(on), db_path)


def week_of(now=None):
    year, week, _ = (now or dt.datetime.now(dt.timezone.utc)).isocalendar()
    return f"{year}-W{week:02d}"


def http_json(url):
    """Official GitHub REST API only (GET, JSON)."""
    host = re.match(r"https://([^/]+)/", url)
    if not host or host.group(1) not in ALLOWED_HOSTS:
        raise ValueError("source not allowed")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ChilliGavvaBot/1.0"}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read(2_000_000).decode("utf-8"))


def _version(tag):
    nums = re.findall(r"\d+", str(tag))
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def effort(old_tag, new_tag):
    old, new = _version(old_tag or "0"), _version(new_tag)
    if new[0] > old[0]:
        return "2-4 h (major version: read breaking changes, full test run)"
    if new[1] > old[1]:
        return "about 1 h (minor version: update pin, full test run)"
    return "about 15 min (patch: update pin, focused tests)"


def why_line(notes, source, db_path=None):
    """The first real sentence of the (guarded) release notes; never instructions to the robot."""
    import prompt_guard
    clean = prompt_guard.sanitize_untrusted_text(str(notes or ""), source=source, db_path=db_path)
    for line in clean.splitlines():
        line = re.sub(r"[#*`>\[\]_]+", " ", line)
        line = " ".join(line.split())
        if len(line) >= 12 and not re.match(r"(?i)^(what'?s changed|full changelog|changes|release notes)\b", line):
            return line[:160]
    return "Kotha release; notes lo details levu."


def scout(db_path=None, now=None, fetch=None):
    """Read the watched release notes and save up to MAX_PROPOSALS new proposals. Returns them."""
    fetch = fetch or http_json
    week = week_of(now)
    seen = _get("seen_tags", {}, db_path) or {}
    out, fetches, looked = [], 0, 0
    for repo, use in WATCHED:
        if len(out) >= MAX_PROPOSALS or fetches + 2 > MAX_FETCHES:
            break
        try:
            fetches += 1
            releases = fetch(f"{API}/repos/{repo}/releases?per_page=3")
        except Exception:
            continue
        looked += 1
        stable = [r for r in (releases or []) if isinstance(r, dict) and not r.get("prerelease") and not r.get("draft")
                  and r.get("tag_name")]
        if not stable:
            continue
        latest = stable[0]
        tag = str(latest["tag_name"])[:40]
        old = seen.get(repo)
        seen[repo] = tag
        if old is None or old == tag:
            continue                        # first look only remembers the version; no change -> nothing
        try:
            fetches += 1
            meta = fetch(f"{API}/repos/{repo}")
            licence = str(((meta or {}).get("license") or {}).get("spdx_id") or "unknown")
        except Exception:
            licence = "unknown"
        item = {"repo": repo, "tag": tag, "what": f"{use}: {old} -> {tag} update",
                "why": why_line(latest.get("body"), f"rd_scout:{repo}", db_path), "licence": licence,
                "effort": effort(old, tag), "url": f"https://github.com/{repo}/releases/tag/{tag}"}
        with connect(db_path) as conn:
            cur = conn.execute("INSERT OR IGNORE INTO rd_proposals(ts,week,repo,tag,what,why,licence,effort,url) "
                               "VALUES(?,?,?,?,?,?,?,?,?)", ((now or dt.datetime.now(dt.timezone.utc)).isoformat(),
                                                            week, repo, tag, item["what"], item["why"], licence,
                                                            item["effort"], item["url"]))
            if cur.rowcount:
                item["id"] = cur.lastrowid
                out.append(item)
    _put("seen_tags", seen, db_path)
    import brain_trace
    brain_trace.note('tool_scout', looked > 0, reason='network', db_path=db_path, now=now)   # nothing could be read = no result
    return out


def weekly(send, db_path=None, now=None, fetch=None):
    """At most one scout run per ISO week; sends one short card when there is something new."""
    if not is_on(db_path) or guardrails.is_killed() or guardrails.is_paused(db_path):
        return []
    week = week_of(now)
    if _get("last_week", "", db_path) == week:
        return []
    _put("last_week", week, db_path)
    items = scout(db_path, now, fetch)
    if items:
        send(card(items))
    return items


def card(items):
    lines = [f"R&D scout: {len(items)} idea(s) ee vaaram"]
    for it in items[:MAX_PROPOSALS]:
        lines.append(f"#{it['id']} {it['what']} ({it['licence']}; {it['effort'].split(' (')[0]})")
    lines.append(f"Next: /rd approve {items[0]['id']} leda /rd reject {items[0]['id']}; /rd list lo details.")
    return "\n".join(lines)


def proposals(db_path=None, state=None):
    with connect(db_path) as conn:
        q = "SELECT id,repo,tag,what,why,licence,effort,url,state FROM rd_proposals"
        rows = conn.execute(q + (" WHERE state=?" if state else "") + " ORDER BY id DESC LIMIT 20",
                            (state,) if state else ()).fetchall()
    keys = ("id", "repo", "tag", "what", "why", "licence", "effort", "url", "state")
    return [dict(zip(keys, r)) for r in rows]


def decide(pid, approve, db_path=None, now=None, queue_file=None):
    """Approve -> docs/RD-QUEUE.md (worklist for the lead). Returns the item or None."""
    with connect(db_path) as conn:
        row = conn.execute("SELECT id FROM rd_proposals WHERE id=? AND state='proposed'", (pid,)).fetchone()
        if not row:
            return None
        conn.execute("UPDATE rd_proposals SET state=?, decided_ts=? WHERE id=?",
                     ("approved" if approve else "rejected", (now or dt.datetime.now(dt.timezone.utc)).isoformat(), pid))
    if approve:
        write_queue(db_path, queue_file)
    return next(p for p in proposals(db_path) if p["id"] == pid)


def write_queue(db_path=None, queue_file=None):
    """Render every approved proposal into the lead's worklist file."""
    path = Path(queue_file or QUEUE_FILE)
    items = list(reversed(proposals(db_path, "approved")))
    lines = ["# R&D queue (owner-approved, for the lead)", "",
             "Written by rd_scout.py when the owner approves an R&D scout idea in Telegram. The robot never",
             "installs or changes code itself: the lead picks an item, makes the change with tests, and removes it here.",
             ""]
    for it in items:
        lines += [f"## #{it['id']} {it['what']}", f"- Why: {it['why']}", f"- Licence: {it['licence']}",
                  f"- Effort: {it['effort']}", f"- Source: {it['url']}", ""]
    if not items:
        lines.append("(empty)")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return path


def main(argv):
    if argv[1:2] == ["write-queue"]:
        print(write_queue())
        return 0
    print("usage: python3 rd_scout.py write-queue")
    return 2


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv))
