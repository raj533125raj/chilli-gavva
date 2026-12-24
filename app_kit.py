"""app_kit.py: one HTML file that works without internet and without an account (V1-J-1).

make(key) -> the page as text. small=True is the free edition: the same app with a small number of entries. The entries
stay in the browser (localStorage); a backup file saves and brings back everything, from the free to the full edition too.
The page may not load or send anything: its content rule (CSP) forbids every connection.
"""
import html
import json
from pathlib import Path

import app_specs

HERE = Path(__file__).resolve().parent
RULE = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data: blob:; base-uri 'none'; form-action 'none'"


def _part(name):
    return (HERE / name).read_text(encoding="utf-8")


def make(key, small=False, address="", about=""):
    """The page as text. address and about are for the copy on our own site (search details)."""
    spec = {k: v for k, v in app_specs.APPS[key].items() if k not in ("words", "buyer", "limits")}
    if small:
        spec["limits"] = app_specs.APPS[key]["limits"]
        spec["foot"] += " Free edition."
    data = json.dumps(spec, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    css = _part("app_kit.css").replace("--accent:#1f5f8b", "--accent:" + spec["accent"])
    script = "window.SPEC=" + data + ";\n" + _part("app_logic.js") + _part("app_kit.js")
    assert "</script" not in script.lower() and "</style" not in css.lower()
    robots = '<meta name="robots" content="noindex">' if small else ""
    if address:
        robots += f'<meta name="description" content="{html.escape(about)}"><link rel="canonical" href="{html.escape(address)}">'
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<meta http-equiv="Content-Security-Policy" content="{RULE}">\n{robots}<title>{html.escape(spec["title"])}</title>\n<style>\n{css}</style>\n</head>\n<body>\n'
            f"<noscript><p>This page needs JavaScript, which is switched off in this browser.</p></noscript>\n<script>\n{script}</script>\n</body>\n</html>\n")


def write(key, folder, small=False):
    path = Path(folder) / f"{key}.html"
    path.write_text(make(key, small), encoding="utf-8")
    return path
