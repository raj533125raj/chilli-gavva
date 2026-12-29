"""T3-J / T3-K: the seller's own shop home page, and one product page as a trial (picture only).

Gumroad shows an own HTML page on the shop's address (official API, 2026): GET / PUT /user/custom_html (scope
edit_profile; the answer holds previous_custom_html), POST /user/preview_custom_html checks a page without saving it.
Pictures only from Gumroad, no price typed here (Gumroad fills data-gumroad-field="price"), no outside form, no fetch.

run()       once per robot run: remembers the live products for the page. It publishes only after the owner's
            "/shoppage on" (default OFF): preview must come back clean -> the old page is kept -> PUT -> read back.
"/shoppage off" brings the old page back. A page the owner changed by hand is never overwritten.
The products, their names, texts, prices, files and links are never touched here.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from gumroad_api import APIError
import shop_plug

MAX_BYTES = 150 * 1024
KEY = "shop_page"             # {"rows", "wish", "live" (digest), "before" (the page that was there), "problem", "told"}
GUMROAD_LINK = re.compile(r"^https://(?:[a-z0-9-]+\.)?gumroad\.com/l/([A-Za-z0-9_-]+)$")
PICTURE = re.compile(r"^https://(?:[a-z0-9-]+\.)*gumroad\.com/[^\s\"'<>]+$")
SHELF_WORDS = {
    "Money": ("Sort out your money", "Budgets, savings and debt trackers"),
    "Job search": ("Find your next job", "Resumes, letters and application trackers"),
    "Small business": ("Run your small business", "Clients, orders, income and invoices"),
    "Students": ("Study and teach", "Study plans, lesson plans and learning cards"),
    "Planners": ("Plan your days", "Daily, weekly and family planners"),
}
FAQ = [
    ("What do I get?", "A digital file, ready to download right after checkout. Nothing is sent by post."),
    ("Which app do I need?", "Every product page says which files are inside and what opens them."),
    ("Can I see it first?", "Yes. Every product shows pictures of its real pages.{free}"),
    ("May I share the file?", "Each download has a read-me file with the rules for use."),
]


def _auto():
    import gumroad_autolist
    return gumroad_autolist


def saved(db_path=None):
    value = _auto().get(KEY, {}, db_path) or {}
    return value if isinstance(value, dict) else {}


def _save(db_path, **changes):
    _auto().put(KEY, dict(saved(db_path), **changes), db_path)


# ------------------------------------------------------------------ the products

def rows(details, db_path=None):
    """[{name, short, link, code, pic, kind, shelf}] of the live products with a real shop link."""
    import cover_shop
    import gumroad_bundles
    import gumroad_retitle
    import shop_pictures
    bundles = {r["aid"] for r in gumroad_bundles.rows(db_path)}
    out, seen = [], set()
    for p in details:
        link = str(p.get("short_url") or p.get("url") or "")
        found = GUMROAD_LINK.match(link)
        if p.get("published") not in (True, "true") or p.get("deleted") or not found or found.group(1) in seen:
            continue
        seen.add(found.group(1))
        aid = gumroad_retitle.matching_aid(p, db_path)
        name = str(p.get("name") or "")
        kind = "sample" if shop_pictures.is_sample(aid, name, db_path) else "bundle" if aid in bundles else "product"
        covers = shop_pictures.covers_of(p)
        pic = str(p.get("thumbnail_url") or (covers[0][1] if covers else ""))
        out.append({"name": cover_shop.real_name(name), "short": cover_shop.short_name(name), "link": link,
                    "code": found.group(1), "pic": pic if PICTURE.match(pic) else "", "kind": kind, "aid": aid,
                    "shelf": cover_shop.shelf(name, kind == "bundle", kind == "sample")})
    return sorted(out, key=lambda r: r["name"].lower())


# ------------------------------------------------------------------ the page

_CSS = """
:root{--bg:#fbfaf7;--card:#fff;--ink:#1b2028;--soft:#4b5563;--line:#d9dbe0;--go:#1b2028;--on:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#14171c;--card:#1e232b;--ink:#f3f4f6;--soft:#c3c8d0;--line:#3a414c;--go:#f3f4f6;--on:#14171c}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:0 18px}
header{padding:34px 0 10px}h1{font-size:clamp(29px,6.4vw,50px);line-height:1.12;margin:0 0 12px;max-width:17em}
h2{font-size:clamp(23px,4.2vw,32px);line-height:1.2;margin:0}p{margin:0 0 10px}.soft{color:var(--soft)}
nav{display:flex;flex-wrap:wrap;gap:8px;padding:12px 0 4px}nav a{color:#fff;text-decoration:none;font-weight:600;
padding:11px 16px;border-radius:999px;min-height:44px}
section{padding:26px 0 4px}.head{border-left:8px solid var(--c);padding-left:14px;margin-bottom:16px}.head p{margin:2px 0 0}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}@media(min-width:760px){.grid{grid-template-columns:repeat(4,minmax(0,1fr));gap:20px}}
.card{display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;color:var(--ink);text-decoration:none}
.card:hover,.card:focus-visible{border-color:var(--c,var(--ink));box-shadow:0 0 0 2px var(--c,var(--ink))}
.card img,.card .none{display:block;width:100%;height:auto;aspect-ratio:1/1;object-fit:cover}.card .none{background:var(--c);color:#fff;font-weight:700;font-size:21px;padding:16px}
.card b{padding:11px 13px 2px;font-size:16px;line-height:1.3}.card span{padding:0 13px 13px;color:var(--soft);font-size:15px;margin-top:auto}
.strip{background:#ffe08a;color:#2a2205;border-radius:18px;padding:20px 16px;margin-top:22px}.strip .soft{color:#4d3f0c}.strip .head{border-color:#785400}
.steps{display:grid;gap:12px;padding:0;margin:14px 0 0;list-style:none;counter-reset:s}@media(min-width:760px){.steps{grid-template-columns:repeat(3,1fr)}}
.steps li{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;counter-increment:s}
.steps li:before{content:counter(s);display:inline-block;width:34px;height:34px;line-height:34px;border-radius:50%;background:var(--go);color:var(--on);text-align:center;font-weight:700;margin-bottom:8px}
.steps b{display:block}details{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:10px 0;padding:4px 16px}
summary{font-weight:650;cursor:pointer;padding:12px 0;min-height:44px}
form{display:flex;flex-wrap:wrap;gap:10px;margin:12px 0}input{flex:1 1 220px;font:inherit;padding:12px 14px;border:1px solid var(--soft);border-radius:10px;background:var(--card);color:var(--ink)}
button,.buy{font:inherit;font-weight:700;padding:12px 22px;border:0;border-radius:10px;background:var(--go);color:var(--on);cursor:pointer;text-decoration:none;display:inline-block}
footer{padding:26px 0 40px}
.hero{display:grid;gap:22px;align-items:center;padding-top:26px}@media(min-width:860px){.hero{grid-template-columns:1.15fr 1fr}}
.hero img,.shots img{width:100%;height:auto;display:block;border-radius:14px;border:1px solid var(--line)}.shots{display:grid;gap:18px;margin-top:14px}@media(min-width:760px){.shots{grid-template-columns:1fr 1fr}.shots img:first-child{grid-column:1/-1}}
.price{font-size:26px;font-weight:700;margin:0 0 14px}ul.files{padding:0;list-style:none}ul.files li{display:flex;flex-wrap:wrap;gap:4px 18px;padding:12px 0;border-bottom:1px solid var(--line)}ul.files b{min-width:220px}
"""

# New products appear and removed ones disappear by themselves: the page is compared with Gumroad's own live list.
_JS = """
(function(){try{var e=document.getElementById('gumroad-data');if(!e)return;var d=JSON.parse(e.textContent),ps=d.products||[],live={},have={};
function code(u){var m=/\\/l\\/([A-Za-z0-9_-]+)/.exec(u||'');return m?m[1]:''}
ps.forEach(function(p){live[code(p.url)]=1});
[].forEach.call(document.querySelectorAll('a.card'),function(a){var c=code(a.href);have[c]=1;if((d.products_total||0)<=ps.length&&ps.length&&!live[c])a.style.display='none'});
var box=document.getElementById('new-grid'),n=0;ps.forEach(function(p){var c=code(p.url);if(!c||have[c]||!/^https:\\/\\//.test(p.url))return;
var a=document.createElement('a');a.className='card';a.href=p.url;a.target='_blank';a.rel='noopener';
var pic=p.thumbnail_url||p.cover_url;if(pic){var i=document.createElement('img');i.src=pic;i.alt='';i.loading='lazy';a.appendChild(i)}
var b=document.createElement('b');b.textContent=p.name;a.appendChild(b);var s=document.createElement('span');s.textContent='Open';a.appendChild(s);box.appendChild(a);n++});
if(n)document.getElementById('new').hidden=false}catch(x){}})();
"""


def _e(value):
    return html.escape(str(value or ""), quote=True)


def _card(row, color, word):
    pic = (f'<img src="{_e(row["pic"])}" alt="{_e(row["name"])}" width="600" height="600" loading="lazy">' if row["pic"]
           else f'<div class="none">{_e(row["short"])}</div>')
    return (f'<a class="card" style="--c:{color}" href="{_e(row["link"])}" target="_blank" rel="noopener">{pic}<b>{_e(row["name"])}</b>'
            f'<span data-gumroad-product="{_e(row["code"])}" data-gumroad-field="price">{word}</span></a>')


def _hex(color):
    return "#%02x%02x%02x" % tuple(color)


def _shelf(anchor, title, line, items, color, word="See the pages", cls=""):
    if not items:
        return ""
    return (f'<section id="{anchor}" class="{cls}"><div class="head" style="--c:{color}"><h2>{_e(title)}</h2><p class="soft">{_e(line)}</p></div>'
            f'<div class="grid">{"".join(_card(r, color, word) for r in items)}</div></section>')


def page(items, limit=MAX_BYTES):
    """The whole shop page as one HTML text. items = rows(). A shop with hundreds of products does not fit any more (Y6-I-1: from about 400 the
    page was never renewed): then every shelf shows its newest ones and says how many more there are."""
    for most in (None, 60, 40, 25, 15, 8):
        try:
            return _page(items, limit, most)
        except ValueError as problem:
            if "too large" not in str(problem) or most == 8:
                raise


def _page(items, limit, most):
    import cover_shop
    if not items:
        raise ValueError("no live products for the page")
    colors = {name: _hex(look[0]) for name, look in cover_shop.SHELVES.items()}
    samples = [r for r in items if r["kind"] == "sample"]
    bundles = [r for r in items if r["kind"] == "bundle"]
    parts, menu, shown = [], [], []

    def add(anchor, title, line, chosen, color, short, **kw):
        if chosen:
            if most and len(chosen) > most:
                line = f"{line} {len(chosen) - most} more are in the shop."
                newest = {id(r) for r in sorted(chosen, key=lambda r: -(r.get("aid") or 0))[:most]}
                chosen = [r for r in chosen if id(r) in newest]
            shown.extend(chosen)
            parts.append(_shelf(anchor, title, line, chosen, color, **kw))
            menu.append(f'<a href="#{anchor}" style="background:{color}">{_e(short)}</a>')
    add("free", "Try one for free", "Real sample pages. No payment.", samples, "#785400", "Free samples", word="Free sample", cls="strip")
    for name, (title, line) in SHELF_WORDS.items():
        add(re.sub(r"\W+", "-", name.lower()), title, line,
            [r for r in items if r["kind"] == "product" and r["shelf"] == name], colors[name], name)
    add("bundles", "Bundles", "Several products in one download", bundles, colors["Bundles"], "Bundles")
    faq = "".join(f"<details><summary>{_e(q)}</summary><p>{_e(a.format(free=' The free samples can be opened first.' if samples else ''))}</p></details>"
                  for q, a in FAQ)
    text = f"""<style>{_CSS}</style>
<div class="wrap"><header><h1>Planners and spreadsheets that are ready to use</h1>
<p class="soft">Look at the real pages first. Then download, print or fill in.</p><nav aria-label="Shelves">{''.join(menu)}</nav></header>
<main>{''.join(parts)}
<section id="new" hidden><div class="head" style="--c:#1b2028"><h2>New in the shop</h2></div><div class="grid" id="new-grid"></div></section>
<section id="how"><h2>How it works</h2><ol class="steps"><li><b>Pick</b>Open a product and look at its real pages.</li><li><b>Download</b>Your files are ready right after checkout.</li><li><b>Use</b>Print the pages or fill in your own copy.</li></ol></section>
<section id="questions"><h2>Short answers</h2>{faq}</section>
<section id="follow"><h2>Hear about new products</h2><p class="soft">Leave your email to follow this shop. You can stop at any time.</p>
<form data-gumroad-follow><input type="email" name="email" required autocomplete="email" aria-label="Your email" placeholder="Your email"><button type="submit">Follow</button></form><p data-gumroad-follow-message role="status"></p></section></main>
<footer></footer></div>
<script>{_JS}</script>"""
    problems = check(text, shown if most else items, limit)
    if problems:
        raise ValueError("; ".join(problems))
    return text


MONEY = re.compile(r"[$€£₹]\s*\d|\b(?:usd|inr|rs\.?)\s*\d|\d+\s*(?:usd|dollars|rupees)\b", re.IGNORECASE)


def check(text, items=(), limit=MAX_BYTES):
    """[] when the page keeps Gumroad's rules and ours: size, no typed price, pictures and links only from Gumroad."""
    out = []
    if len(text.encode()) > limit:
        out.append("page too large")
    if MONEY.search(re.sub(r"<style>.*?</style>|<script>.*?</script>|data:image/[\w;,+/=]*", "", text, flags=re.S)):
        out.append("typed price")
    for src in re.findall(r'\ssrc="([^"]*)"', text):
        if not (PICTURE.match(html.unescape(src)) or src.startswith("data:image/")):
            out.append("picture from another place")
            break
    ids = set(re.findall(r'\sid="([^"]+)"', text))
    for link in re.findall(r'\shref="([^"]*)"', text):
        if link.startswith("#") and link[1:] not in ids:
            out.append(f"dead link {link}")
        elif not link.startswith("#") and not GUMROAD_LINK.match(html.unescape(link)):
            out.append("link to another place")
    if re.search(r"\bfetch\s*\(|XMLHttpRequest|<iframe|<form[^>]*\saction=|<a[^>]*\sdownload\b", text):
        out.append("not allowed on the shop page")
    missing = [r["code"] for r in items if f'/l/{r["code"]}"' not in text]
    if missing:
        out.append("products missing: " + ", ".join(missing[:5]))
    return out


def product_page(product, pictures, code):
    """T3-K-1: ONE product page (a trial). product = cover_shop.read(); pictures = [cover, previews] links."""
    import cover_shop
    b = [f'<img src="{_e(p)}" alt="{_e(a)}" loading="lazy">' for p, a in zip(pictures[1:], (
        "The best page with its parts named", "All pages or tabs", "An example with made-up entries", "How it works", "The files and what opens them"))]
    steps = "".join(f"<li><b>{_e(h)}</b>{_e(t)}</li>" for h, t in cover_shop.steps(product))
    files = "".join(f"<li><b>{_e(what)}</b><span class='soft'>{_e(opens)}</span></li>" for what, opens in cover_shop.file_rows(product))
    buy = '<a class="buy" data-gumroad-action="buy" href="https://gumroad.com/l/%s">Get this product</a>' % _e(code)
    return f"""<style>{_CSS}</style><div class="wrap"><main><div class="hero"><img src="{_e(pictures[0])}" alt="{_e(product['title'])}">
<div><h1>{_e(product['title'])}</h1><p class="soft">{_e(product['fact'])}</p><p class="price" data-gumroad-field="price"></p>{buy}</div></div>
<section><h2>Look inside</h2><div class="shots">{''.join(b)}</div></section>
<section><h2>What you get</h2><ul class="files">{files}</ul></section>
<section><h2>How it works</h2><ol class="steps">{steps}</ol></section>
<section>{buy}</section></main><footer></footer></div>"""


# ------------------------------------------------------------------ the store

def digest(text):
    return hashlib.sha256(str(text or "").strip().encode()).hexdigest()[:16] if text else ""


def preview(client, text, path="/user/preview_custom_html"):
    """Gumroad's own check without saving: True only when nothing would be removed or cut."""
    answer = shop_plug.do(client, "check_shop_page", text, path)
    report = answer.get("sanitization_report") or {}
    return isinstance(answer.get("sanitization_report"), dict) and not report.get("total_removed") and not report.get("truncated") \
        and not report.get("removed_tags") and not report.get("removed_attributes")


def _current(client):
    return shop_plug.do(client, "shop_page")


def publish(client, text, db_path=None, now=None):
    """'live', 'same', 'owner_page' (changed by hand: left alone) or 'not_clean'."""
    info, there = saved(db_path), _current(client)
    ours = info.get("live") or ""
    if there and (digest(there) == digest(text) or (digest(there) == ours and info.get("sent") == digest(text))):
        _save(db_path, live=digest(there), sent=digest(text), problem="")
        return "same"
    if ours and there and digest(there) != ours:
        return "owner_page"
    if not preview(client, text):
        return "not_clean"
    if not ours:
        _save(db_path, before=there)          # kept BEFORE the change, for /shoppage off
    shop_plug.do(client, "set_shop_page", text)
    seen = _current(client)
    if not seen:
        raise APIError("Shop page Store lo confirm kaaledu")
    _save(db_path, live=digest(seen), sent=digest(text), day=_auto().local_day(now), problem="")
    return "live"


def bring_back(client, db_path=None):
    """The page that was there before ours (or Gumroad's normal page). True when the store shows it again."""
    info, there = saved(db_path), _current(client)
    if not info.get("live"):
        return True
    if there and digest(there) != info["live"]:
        _save(db_path, live="", sent="")                       # the owner already changed it: nothing to bring back
        return True
    shop_plug.do(client, "set_shop_page", info.get("before"))
    if digest(_current(client)) != digest(info.get("before")):
        return False
    _save(db_path, live="", sent="", before=None)
    return True


def _token_mark():
    return hashlib.sha256(("shop-page:" + _auto().configured_token()).encode()).hexdigest()[:12]


def run(db_path=None, products_dir=None, now=None, client=None):
    """Once per robot run. Returns the state word."""
    import gumroad_retitle
    import listing_repairs
    if not listing_repairs.allowed(db_path):
        return "off"
    client = client or _auto().Client(_auto().configured_token())
    details = [_auto().read_page(client, str(p["id"])) for p in gumroad_retitle.live_products(client)]
    items = rows(details, db_path)
    _save(db_path, rows=items, total=len(details))
    info = saved(db_path)
    if info.get("wish") != "on" and not (info.get("wish") == "off" and info.get("live")):
        return "off"
    if info.get("problem") == "scope" and info.get("mark") == _token_mark():
        return "scope"                                         # told once; a new token is tried by itself
    try:
        if info["wish"] == "off":
            state = "back" if bring_back(client, db_path) else "back_failed"
        else:
            text = page(items)
            if info.get("live") and info.get("sent") == digest(text) and info.get("day") == _auto().local_day(now):
                return "same"
            state = publish(client, text, db_path, now)
    except APIError as exc:
        state = "scope" if exc.status in (401, 403) else "failed"
    except ValueError:
        state = "not_clean"
    _save(db_path, problem=state if state in ("scope", "failed", "owner_page", "not_clean", "back_failed") else "",
          mark=_token_mark() if state == "scope" else "", state=state)
    if state == "owner_page":
        _save(db_path, wish="", live="", sent="")
    return state


LINES = {
    "live": "Shop kotha home page live ayyindi",
    "back": "Shop paata home page malli vachindi",
    "scope": "Shop page: Gumroad → Settings → Advanced → Applications lo edit_profile access tho kotha token chesi, GitHub → "
             "Settings → Secrets → GUMROAD_ACCESS_TOKEN lo pettandi",
    "owner_page": "Shop page meeru marcharu; robot danni muttaledu",
    "not_clean": "Shop page Gumroad check pass kaaledu; paata page alage undi",
    "failed": "Shop page ippudu pettaleka poyam; repu malli try",
    "back_failed": "Paata shop page inka raaledu; repu malli try",
}


def evening_line(db_path=None, now=None):
    """One plain line when something new happened; every message is said once."""
    info = saved(db_path)
    state = info.get("state") or ""
    return LINES.get(state, "") if state and info.get("told") != f"{state}:{info.get('mark') or ''}" else ""


def mark_reported(db_path=None):
    info = saved(db_path)
    if info.get("state"):
        _save(db_path, told=f"{info['state']}:{info.get('mark') or ''}")


# ------------------------------------------------------------------ pictures for the owner

def _chrome():
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(name):
            return shutil.which(name)
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    return mac if os.path.exists(mac) else None


def shot(text, out, width, height, dark=False):
    """The page as a browser shows it (local file, no network); None when there is no browser here."""
    browser = _chrome()
    if not browser:
        return None
    with tempfile.TemporaryDirectory(prefix="chilli-shop-page-", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        body = re.sub(r'loading="lazy"', "", text)
        body = body.replace("@media(prefers-color-scheme:dark)", "@media all" if dark else "@media not all")
        (tmp / "page.html").write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                                       f"<body>{body}</body></html>", encoding="utf-8")
        frame = max(width, 500)         # a browser window is never narrower than this: the phone is a frame in it
        (tmp / "frame.html").write_text(f'<!doctype html><body style="margin:0"><iframe src="page.html" style="border:0;width:{width}px;height:{height}px"></iframe>',
                                        encoding="utf-8")
        target = tmp / "shot.png"
        done = subprocess.Popen(
            [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-background-networking", "--disable-extensions",
             "--host-resolver-rules=MAP * 127.0.0.1:9", "--allow-file-access-from-files", f"--user-data-dir={tmp / 'profile'}", f"--window-size={frame},{height}",
             "--virtual-time-budget=2000", f"--screenshot={target}", (tmp / "frame.html").as_uri()],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        size, end = -1, time.monotonic() + 30
        while done.poll() is None and time.monotonic() < end:
            now = target.stat().st_size if target.is_file() else -1
            if now > 0 and now == size:
                break                   # the picture is complete; the browser itself often stays open much longer
            size = now
            time.sleep(0.25)
        if done.poll() is None:
            done.terminate()            # our own browser process only
            try:
                done.wait(5)
            except subprocess.TimeoutExpired:
                done.kill()
                done.wait(5)
        if not target.is_file():
            return None
        from PIL import Image
        import cover_shop
        with Image.open(target) as image:
            return cover_shop.save(image.convert("RGB").crop((0, 0, width, min(height, image.height))), out)


def with_local_pictures(items, db_path=None, products_dir=None, out=None):
    """The same rows with the products' new squares from our own folder as small data: pictures (no network)."""
    import base64
    import io
    from PIL import Image
    import cover_shop
    import design_review
    import shop_pictures

    def one(row):
        folder, members = shop_pictures.home(row["aid"], db_path, products_dir) if row.get("aid") is not None else (None, ())
        if folder is None:
            return dict(row, pic="")
        try:
            if design_review.style_state(db_path) == "rejected":
                with tempfile.TemporaryDirectory() as tmp:
                    path = shop_pictures.square_from_cover(shop_pictures.own_covers(folder, members)[0], row["name"], Path(tmp) / "s.png")
                    with Image.open(path) as im:
                        image = im.convert("RGB")
            else:
                product = cover_shop.read(folder, row["name"], members, row["kind"] == "sample")
                image = cover_shop.square(product).done()
        except Exception:
            return dict(row, pic="")
        data = io.BytesIO()
        image.resize((420, 420), Image.LANCZOS).save(data, "JPEG", quality=82)
        return dict(row, pic="data:image/jpeg;base64," + base64.b64encode(data.getvalue()).decode())
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as pool:
        return list(pool.map(one, items))


def pictures(db_path, out, products_dir=None):
    """[phone picture, computer picture] of the page for the owner. Without a browser: the same shelves, drawn."""
    items = with_local_pictures(saved(db_path).get("rows") or [], db_path, products_dir)
    text, out = page(items, 1 << 30), Path(out)      # data: pictures are larger than the real page may be
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as pool:
        made = list(pool.map(lambda a: shot(text, out / a[0], a[1], a[2]), (("phone.png", 390, 2400), ("computer.png", 1200, 1900))))
    return [str(p) for p in made] if all(made) else [str(_drawn(items, out / "phone.png", 390, 2)), str(_drawn(items, out / "computer.png", 1200, 4))]


def _drawn(items, path, width, columns):
    import base64
    import io
    from PIL import Image
    import cover_shop
    import mockups
    from PIL import ImageDraw
    parts = []
    groups = [("Try one for free", [r for r in items if r["kind"] == "sample"])]
    groups += [(SHELF_WORDS[s][0], [r for r in items if r["kind"] == "product" and r["shelf"] == s]) for s in SHELF_WORDS]
    groups += [("Bundles", [r for r in items if r["kind"] == "bundle"])]
    for title, chosen in groups:
        if chosen:
            tiles = [(r["name"], io.BytesIO(base64.b64decode(r["pic"].split(",")[1])) if r["pic"] else None) for r in chosen]
            parts.append(cover_shop.shop_view(tiles, columns, width, title))
    head = Image.new("RGB", (width, 150), (251, 250, 247))
    d, font = ImageDraw.Draw(head), mockups.font("bold", 30 if width < 600 else 46)
    for i, line in enumerate(mockups.wrap("Planners and spreadsheets that are ready to use", font, width - 30)[:3]):
        d.text((15, 16 + i * font.size * 1.2), line, font=font, fill=(27, 32, 40))
    im = Image.new("RGB", (width, 150 + sum(p.height for p in parts)), (251, 250, 247))
    y = 0
    for part in [head] + parts:
        im.paste(part, (0, y))
        y += part.height
    return cover_shop.save(im.crop((0, 0, width, min(im.height, 2600))), path)
