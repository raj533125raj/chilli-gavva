"""W6-G-1: website launch text from cowork_content/site_launch.json (made by tools/import_cowork_content.py site).
A section is used only when the import let it through (no owner [CHECK] pending, Cowork gate and money check
passed). Without it, the site keeps its own text. Store links are the {profile} placeholder, filled with the
real Gumroad profile URL at build time (site_trust._gumroad_profile)."""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE_FILE = ROOT / "cowork_content" / "site_launch.json"
LINK = re.compile(r"\[([^\]]+)\]\(\{profile\}\)")


def load(path=None):
    path = Path(path or SITE_FILE)
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _para(text, profile):
    out = html.escape(str(text), quote=True)
    if profile and profile.startswith("https://"):
        out = LINK.sub(lambda m: '<a rel="noopener" href="' + html.escape(profile, quote=True) + '">' + m.group(1) + '</a>',
                       out)
    return "<p>" + LINK.sub(lambda m: m.group(1), out) + "</p>"


def section_html(name, profile="", path=None):
    """HTML paragraphs of one section ('' when the import did not keep it)."""
    value = load(path).get(name)
    if not isinstance(value, dict):
        return ""
    return "".join(_para(p, profile) for p in value.get("paragraphs", []) if str(p).strip())


def faq_html(profile="", path=None):
    items = load(path).get("faq")
    if not isinstance(items, list) or not items:
        return ""
    return "".join("<h2>" + html.escape(str(item.get("q", "")), quote=True) + "</h2>" + _para(item.get("a", ""), profile)
                   for item in items if isinstance(item, dict) and item.get("q") and item.get("a"))


def home_html(profile="", path=None):
    """The home intro (title + paragraphs) above the product cards, or ''."""
    value = load(path).get("home")
    if not isinstance(value, dict) or not value.get("title"):
        return ""
    return ('<section class="intro"><h2>' + html.escape(str(value["title"]), quote=True) + "</h2>"
            + "".join(_para(p, profile) for p in value.get("paragraphs", []) if str(p).strip()) + "</section>")
