"""Free tools site pages: copy into site output and add to sitemap.

No tracking, no money amounts in static content, mobile-friendly plain HTML+JS.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOOLS_SRC = ROOT / "site" / "tools"

TOOL_PAGES = [
    "tools/",
    "tools/freelance-hourly-rate/",
    "tools/budget-50-30-20/",
    "tools/invoice-late-fee/",
    "tools/study-hours-planner/",
]


def copy_tools(site_dir) -> list[str]:
    """Copy site/tools into site_dir/tools. Returns copied relative paths."""
    src = TOOLS_SRC
    dst = Path(site_dir) / "tools"
    if not src.exists():
        return []
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    copied = []
    for p in sorted(dst.rglob("*")):
        if p.is_file():
            copied.append(str(p.relative_to(Path(site_dir))))
    return copied


def sitemap_urls(base_url: str) -> list[str]:
    base = (base_url or "").rstrip("/")
    return [f"{base}/{p}" for p in TOOL_PAGES]


def append_to_sitemap(site_dir, base_url: str) -> str:
    """Append free tool URLs to sitemap.xml if present. Creates minimal sitemap if missing."""
    import xml.etree.ElementTree as ET
    site_dir = Path(site_dir)
    sitemap_path = site_dir / "sitemap.xml"
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    if sitemap_path.exists():
        try:
            tree = ET.parse(sitemap_path)
            root = tree.getroot()
        except Exception:
            root = ET.Element(f"{{{ns}}}urlset")
            tree = ET.ElementTree(root)
    else:
        root = ET.Element(f"{{{ns}}}urlset")
        tree = ET.ElementTree(root)
    existing = set()
    for loc in root.findall(f".//{{{ns}}}loc"):
        if loc.text:
            existing.add(loc.text.strip())
    for url in sitemap_urls(base_url):
        if url in existing:
            continue
        url_el = ET.SubElement(root, f"{{{ns}}}url")
        ET.SubElement(url_el, f"{{{ns}}}loc").text = url
        ET.SubElement(url_el, f"{{{ns}}}changefreq").text = "monthly"
        ET.SubElement(url_el, f"{{{ns}}}priority").text = "0.7"
    tree.write(sitemap_path, encoding="utf-8", xml_declaration=True)
    return str(sitemap_path)


def build(site_dir, base_url: str) -> dict:
    copied = copy_tools(site_dir)
    sm = append_to_sitemap(site_dir, base_url)
    return {"copied": copied, "sitemap": sm, "tools": list(TOOL_PAGES)}
