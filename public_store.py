"""CTG-1 / CTG-2: what the PUBLIC store page really shows vs what the official API says is live.

Read-only. Once a day the robot reads the seller's own public profile page with one plain GET (no login, no
cookies, robots.txt respected) and compares the product links on it with the API's published list. It never
writes anything to the store. The evening card gets one line only when the numbers differ:
"Public lo 9/12 kanipistunnayi — /hidden".
"""
import html
import re
from urllib.parse import urlparse

USER_AGENT = "chilli-store-check/1.0 (+read-only public profile check, once a day)"
STATE_KEY = "public_store_check"
LINK_RX = re.compile(r"""(?:https?://[a-z0-9-]+\.gumroad\.com)?/l/([A-Za-z0-9_-]+)""")
JSON_PERMALINK_RX = re.compile(r'"(?:permalink|custom_permalink|unique_permalink)"\s*:\s*"([A-Za-z0-9_-]+)"')
MORE_RX = re.compile(r"(?i)load more|show more|next page|rel=\"next\"|\bpage=2\b")
SECTION_RX = re.compile(r"(?i)data-section|\"sections\"\s*:\s*\[|profile-section")


HREF_RX = re.compile(r"""href=["'](?:https?://[a-z0-9-]+\.gumroad\.com)?/l/([A-Za-z0-9_-]+)""")
PAGINATION_RX = re.compile(r'(?i)"pagination"\s*:\s*"button"')


def visible_permalinks(page):
    """Product link codes a visitor can see on the public page (anchors + embedded page data)."""
    text = html.unescape(str(page or ""))
    found = set(LINK_RX.findall(text)) | set(JSON_PERMALINK_RX.findall(text))
    return {p for p in found if p}


def first_list(page):
    """P2-C-1: the codes in the FIRST product list a visitor sees, when the page draws a 'load more' button and
    the page data holds more products than the cards (16 Dec: 25 in the data, 9 cards). None = no such split."""
    text = html.unescape(str(page or ""))
    cards = {c for c in HREF_RX.findall(text) if c}
    if not cards or not (PAGINATION_RX.search(text) or MORE_RX.search(text)):
        return None
    data = {c for c in JSON_PERMALINK_RX.findall(text) if c}
    return cards if data - cards else None


def profile_url(api_rows):
    """https://<seller>.gumroad.com/ from the API's own short URLs ('' when they disagree or are missing)."""
    hosts = {urlparse(str(r.get("short_url") or r.get("url") or "")).netloc for r in api_rows}
    hosts = {h for h in hosts if h.endswith(".gumroad.com") and h != "gumroad.com"}
    return f"https://{hosts.pop()}/" if len(hosts) == 1 else ""


def _codes(row):
    codes = {str(row.get(k) or "") for k in ("custom_permalink", "permalink", "unique_permalink")}
    for key in ("short_url", "url"):
        match = LINK_RX.search(str(row.get(key) or ""))
        if match:
            codes.add(match.group(1))
    return {c for c in codes if c}


def section_totals(page):
    """Q2-H-1: Gumroad's own profile page data (Inertia data-page): [(products in the section, codes shown on first
    load, pagination)] per products section. [] when the page has no such data."""
    import json
    match = re.search(r'data-page="([^"]+)"', str(page or ""))
    if not match:
        return []
    try:
        props = json.loads(html.unescape(match.group(1))).get("props") or {}
    except (ValueError, AttributeError):
        return []
    out = []
    for section in props.get("sections") or []:
        results = section.get("search_results") if isinstance(section, dict) else None
        if not isinstance(results, dict) or not isinstance(results.get("total"), int):
            continue
        codes = set()
        for product in results.get("products") or []:
            if isinstance(product, dict):
                codes |= {str(product.get(k) or "") for k in ("permalink", "custom_permalink")}
                found = LINK_RX.search(str(product.get("url") or ""))
                if found:
                    codes.add(found.group(1))
        out.append((results["total"], {c for c in codes if c}, str(section.get("pagination") or "")))
    return out


def compare(api_rows, page, details=None):
    """{'api': n live, 'public': n of those visible, 'hidden': [{'id','name','reason'}]}."""
    seen = visible_permalinks(page)
    first = first_list(page)
    details = details or {}
    live = [r for r in api_rows if r.get("published") in (True, "true") and not r.get("deleted")]
    hidden = []
    paged = bool(MORE_RX.search(str(page or "")))
    sections = bool(SECTION_RX.search(str(page or "")))
    totals = section_totals(page)   # Q2-H-1: the section says how many products it really holds
    in_sections = sum(t for t, _codes_shown, _p in totals)
    for row in live:
        if _codes(row) & seen and (first is None or _codes(row) & first):
            continue
        detail = details.get(str(row.get("id"))) or {}
        if detail.get("deleted"):
            reason = "deleted (API lo deleted)"
        elif detail and detail.get("published") not in (True, "true"):
            reason = "unpublished (API detail lo published kaadu)"
        elif first is not None and _codes(row) & seen:
            reason = LOAD_MORE   # P2-C-1: in the page data, but not in the first list a buyer sees
        elif totals and in_sections >= len(live) and any(p == "button" for _t, _c, p in totals):
            reason = LOAD_MORE   # Q2-H-1: the products section holds every live product; this one is after the button
        elif paged:
            reason = "page lo 'load more' tarvata undi (max-per-page)"
        elif sections:
            reason = "profile section lo ledu (section hidden / not added)"
        else:
            reason = "profile lo kanipinchaledu (section settings check cheyandi)"
        hidden.append({"id": str(row.get("id")), "name": str(row.get("name") or ""), "reason": reason})
    shown = len(live) - len(hidden)
    for row in api_rows:   # lead ADD-ON: unpublished (not deleted) products are named too; not in the count
        if row.get("published") not in (True, "true") and not row.get("deleted") and not (_codes(row) & seen):
            hidden.append({"id": str(row.get("id")), "name": str(row.get("name") or ""),
                           "reason": "unpublished (API lo published kaadu)"})
    return {"api": len(live), "public": shown, "hidden": hidden}


LOAD_MORE = "page data lo undi, first list lo ledu ('load more' button venaka)"


def profile_clicks(saved):
    """P2-C-1: the exact Gumroad clicks for every live product the store page does not show and the official
    API cannot fix (profile layout / load more). '' when none."""
    rows = [h for h in (saved or {}).get("hidden") or []
            if not str(h.get("reason") or "").startswith(("unpublished", "deleted"))]
    if not rows:
        return ""
    names = "; ".join(str(h.get("name") or "")[:40] for h in rows)
    later = [h for h in rows if h.get("reason") == LOAD_MORE]
    missing = [h for h in rows if h.get("reason") != LOAD_MORE]
    # Q2-H-1: words from Gumroad's help article 'Build a website on Gumroad' (section editor in profile settings)
    # and the public page data (products section, sort 'page_layout' = the seller's own order, 'Load more' button)
    steps = []
    if missing:
        steps.append("Gumroad → Settings → Profile → section editor → Products section → ee products add cheyandi → Save")
    if later:
        steps.append("Gumroad → Settings → Profile → section editor → Products section → buyers modata chudalsina "
                     "products ni paina pettandi (order = mee page layout) → Save; migatavi 'Load more' tho kanipistayi")
    return " | ".join(steps) + f": {names}"


def coverage(saved, todo_kinds=()):
    """P2-C-1: every live product is either on the public page or inside ONE /todo row. Returns the ids that are
    neither ([] = all covered). unpublished/deleted -> its own 'hidden' row; profile/load-more -> the 'profile' row."""
    saved = saved or {}
    if "api" not in saved:
        return []
    out = []
    for h in saved.get("hidden") or []:
        own = str(h.get("reason") or "").startswith(("unpublished", "deleted"))
        if (own and "hidden" not in todo_kinds) or (not own and "profile" not in todo_kinds):
            out.append(str(h.get("id")))
    return out


def allowed_by_robots(url, fetch):
    """True unless the site's robots.txt disallows our user agent for this page."""
    from urllib import robotparser
    parts = urlparse(url)
    try:
        body = fetch(f"{parts.scheme}://{parts.netloc}/robots.txt")
    except OSError:
        return True   # no robots.txt reachable: a single plain GET of a public page is fine
    parser = robotparser.RobotFileParser()
    parser.parse(str(body or "").splitlines())
    return parser.can_fetch(USER_AGENT, url)


def http_get(url, timeout=15):
    """One plain GET, no cookies, no login, small and bounded."""
    from urllib.request import Request, urlopen
    if not url.startswith("https://"):
        raise OSError("https only")
    __import__('robot_visits').note(url, 'store_check')   # T5-K-1: our own reads are told apart from buyers
    with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout) as response:
        return response.read(3 * 1024 * 1024).decode("utf-8", "replace")


def run(db_path=None, client=None, now=None, fetch=None):
    """Once a day: API published list vs the public profile page. Returns the saved result or None."""
    import gumroad_autolist as auto
    from gumroad_api import APIError
    day = auto.local_day(now)
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    if saved.get("day") == day or client is None:
        return saved or None
    if fetch is None:
        import llm_provider_state   # offline tests never reach the real page (CHILLI_TEST / unittest)
        if llm_provider_state.running_tests():
            return None
    fetch = fetch or http_get
    try:
        import gumroad_retitle
        rows = gumroad_retitle.live_products(client)
        listed = client.list_products()
        rows += [r for r in listed if isinstance(r, dict) and r.get("published") not in (True, "true")
                 and not r.get("deleted")]
        url = profile_url(rows)
        if not url or not allowed_by_robots(url, fetch):
            return None
        page = fetch(url)
        details = {}
        missing = [r for r in rows if not (_codes(r) & visible_permalinks(page))]
        for row in missing[:20]:
            try:
                details[str(row["id"])] = client.get_product(str(row["id"]))
            except (APIError, KeyError):
                pass
        result = dict(compare(rows, page, details), day=day)
        try:   # S1-H-1: /setup ticks the bio and the shop name when the public page shows them
            __import__('owner_setup').observe_store(page, db_path)
        except (ImportError, KeyError, TypeError, ValueError):
            pass
        try:   # CUG-1: aid, design + truth scores and the near-copy advice for /hidden (read-only)
            __import__('hidden_actions').decorate(result, rows, db_path)
        except (ImportError, KeyError, TypeError, ValueError):
            pass
        try:   # Q2-A-1: each live product's own public page (cover, sample link, year, same title, page opens)
            __import__('store_health').run(db_path, [r for r in rows if r.get("published") in (True, "true")],
                                           fetch, now, result.get('public'))
        except (ImportError, KeyError, TypeError, ValueError, OSError):
            pass
    except (APIError, OSError, ValueError) as error:
        result = dict(day=day, error=type(error).__name__)
    auto.put(STATE_KEY, result, db_path)
    return result


def evening_line(db_path=None, now=None):
    """Only when the numbers differ: 'Public lo 9/12 kanipistunnayi — /hidden'."""
    import gumroad_autolist as auto
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    if saved.get("day") != auto.local_day(now) or "api" not in saved or saved["public"] == saved["api"]:
        return ""
    return f"Public lo {saved['public']}/{saved['api']} kanipistunnayi — /hidden"


def hidden_text(db_path=None):
    """/hidden: which live products a visitor cannot see, and the likely reason (Tenglish, short)."""
    import gumroad_autolist as auto
    saved = auto.get(STATE_KEY, {}, db_path) or {}
    if "api" not in saved:
        return "Public store check inka jaragaledu (roju okasari).\nNext: /listed"
    if not saved["hidden"]:
        return f"Public lo anni {saved['api']} kanipistunnayi ({saved.get('day', '')}).\nNext: /listed"
    lines = [f"Public lo {saved['public']}/{saved['api']} kanipistunnayi ({saved.get('day', '')}):"]
    for row in saved["hidden"][:8]:
        lines.append(f"- {row['name'][:50]}: {row['reason']}")
    lines.append("Next: Gumroad profile lo Sections chusi, ee products add cheyandi.")
    return "\n".join(lines)
