"""Q1-H-1: three cover STYLE MOCKUPS (PNG) so the owner can pick one look for the whole store in /pics.

MOCKUPS ONLY: this never changes a live cover, a pack, or mockups.py. It builds two real packs in a temporary
folder (a 2027 planner PDF and a spreadsheet), reads their real pages with mockups.product_info, and draws each
pack in three consistent styles:
  A "Shelf band"   - the current layout plus the same bottom facts strip on every cover
  B "Big page"     - one large real page, short title on top: the page is the hero
  C "Split panel"  - a solid theme panel with the title on the left, two real pages on the right
Same size as today's covers (mockups.COVER_SIZE). Text = the pack's own name and file facts only.

Usage: python tools/q1_cover_mockups.py OUT_DIR   (writes style-<a|b|c>-<planner|sheet>.png + INDEX.txt)
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cover_styles import NAMES   # noqa: E402  (one list of style names for the tool and /pics)

STYLES = tuple(NAMES)
PACKS = (("2027 Planners Agent", "2027 Self-Care Habit Tracker", "planner"),
         ("Budget Sheets Agent", "Wedding Budget Planner", "sheet"))


def _facts_line(info):
    return "  ·  ".join(info["chips"][:3]) if info.get("chips") else info["label"].title()


def style_a(info):
    """Current cover + a fixed bottom strip (facts): the same frame on every pack."""
    import mockups
    from PIL import ImageDraw
    im = mockups.cover_image(info)
    w, h = im.size
    d = ImageDraw.Draw(im)
    theme = info["theme"]
    d.rectangle([0, h - 58, w, h], fill=theme["ink"])
    mockups.draw_text(d, (40, h - 42), _facts_line(info), mockups.font("semibold", 20), (255, 255, 255))
    return im


def style_b(info):
    import mockups
    from PIL import Image, ImageDraw
    w, h = mockups.COVER_SIZE
    theme = info["theme"]
    im = Image.new("RGBA", (w, h), theme["bg"] + (255,))
    d = ImageDraw.Draw(im)
    lines, f = mockups.fit(info["name"], "bold", 54, 34, w - 120, 1)
    mockups.draw_text(d, (60, 34), lines[0], f, theme["ink"])
    mockups.draw_text(d, (62, 34 + mockups._line_h(f) + 4), info["label"], mockups.font("semibold", 20),
                      theme["accent"], 3)
    if info["pages"]:
        # a real data page, like the listing's inside image (not the Instructions page)
        best = next((pg for pg in info["pages"] if "instruction" not in pg["title"].lower()), info["pages"][0])
        page = best["picture"](h - 170)
        x = (w - page.width) // 2
        shadow = Image.new("RGBA", (page.width + 16, page.height + 16), (0, 0, 0, 40))
        im.alpha_composite(shadow, (x - 4, 150))
        im.paste(page.convert("RGB"), (x, 142))
    return im.convert("RGB")


def style_c(info):
    import mockups
    from PIL import Image, ImageDraw
    w, h = mockups.COVER_SIZE
    theme = info["theme"]
    im = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 520, h], fill=theme["accent"])
    mockups.draw_text(d, (52, 70), info["label"], mockups.font("semibold", 19), (255, 255, 255), 3)
    lines, f = mockups.fit(info["name"], "bold", 56, 34, 420, 4)
    y = 120
    for line in lines:
        mockups.draw_text(d, (50, y), line, f, (255, 255, 255))
        y += mockups._line_h(f)
    facts = mockups.font("regular", 22)
    for chip in info.get("chips", [])[:3]:
        y += 14
        mockups.draw_text(d, (52, y + 20), "• " + chip, facts, (255, 255, 255))
        y += mockups._line_h(facts)
    shown = info["pages"][:2]
    if len(shown) > 1:
        mockups._tilted(im, shown[1]["picture"](520), (1010, 380), -4)
    if shown:
        mockups._tilted(im, shown[0]["picture"](560), (860, 370), 3)
    return im.convert("RGB")


DRAW = {"a": style_a, "b": style_b, "c": style_c}


def build_packs(out):
    """Two real packs built by the normal builder from proven specs (temporary, private)."""
    import draft_writer
    import product_builder
    import proven_specs_p1
    proven_specs_p1.install(draft_writer)
    folders = {}
    for number, (niche, job, key) in enumerate(PACKS, 1):
        spec = next(s for s in draft_writer.PROVEN if s["job"] == job)
        built, why = product_builder.fallback_spec(niche, draft_writer.compose(spec, spec["angles"][0]))
        if built is None:
            raise ValueError(why)
        folders[key] = Path(out) / product_builder.build_product(built, 900 + number, out_dir=str(out))
    return folders


def make(out_dir):
    import mockups
    if not mockups.available():
        raise RuntimeError("needs Pillow and poppler (pdftoppm) to draw real pages")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    with tempfile.TemporaryDirectory() as tmp:
        for key, folder in build_packs(tmp).items():
            info = mockups.product_info(str(folder))
            for style in STYLES:
                path = out_dir / f"style-{style}-{key}.png"
                DRAW[style](info).save(path, optimize=True)
                written.append(path)
    (out_dir / "INDEX.txt").write_text(
        "Q1-H cover style mockups (NOT live). Owner picks one in /pics; nothing changes until then.\n"
        + "\n".join(f"style-{s}-*.png  {NAMES[s]}" for s in STYLES) + "\n", encoding="utf-8")
    return written


if __name__ == "__main__":
    for p in make(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "q1-cover-mockups")):
        print(p)
