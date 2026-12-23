"""CUI-1: Cowork short-video scripts (G-1, untrusted) for the EXISTING short video maker (tools/short_video.py).

Only the words are used: hook line, on-screen lines, caption and hashtags. The shots stay the maker's own:
the REAL cover and rendered pages of the pack (the Cowork shot lists describe screen recordings the robot
cannot make, so they are not used). Every line passes the Cowork gate and the claim check against the pack's
real files; a hashtag must be plain words with no brand name. Upload stays OFF (youtube_upload owner switch).

    python3 short_scripts.py import SOURCE_DIR     # one time: .jobs/cowork/shorts -> short_scripts.json
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "short_scripts.json"


def parse(text):
    """[{'hook', 'on_screen': [...], 'caption', 'hashtags': [...]}] from a Cowork shorts file."""
    scripts = []
    for block in re.split(r"(?m)^## Script", str(text))[1:]:
        hook = re.search(r'\*\*Hook line:\*\*\s*"?([^"\n]+)"?', block)
        screen = re.search(r"\*\*On-screen text:\*\*\s*(.+)", block)
        caption = re.search(r"\*\*Caption:\*\*\s*(.+)", block)
        tags = re.search(r"\*\*Hashtags:\*\*\s*(.+)", block)
        scripts.append({"hook": hook.group(1).strip() if hook else "",
                        "on_screen": (re.findall(r'"([^"]+)"', screen.group(1))
                                      or [t.strip(' ."') for t in screen.group(1).split("/")]) if screen else [],
                        "caption": caption.group(1).strip() if caption else "",
                        "hashtags": re.findall(r"#[A-Za-z0-9]+", tags.group(1)) if tags else []})
    return scripts


def _ok(text, facts=None):
    import cowork_gate
    import pin_ready
    return bool(text) and cowork_gate.clean(text, facts) == (text, []) and not pin_ready.BRAND_CHECK.search(text) \
        and not pin_ready.check_money_text(text)


def _tag_ok(tag):
    import title_safety
    return bool(re.fullmatch(r"#[a-z0-9]{3,30}", tag.lower())) and not title_safety.ANY_BRAND_RX.search(tag[1:]) \
        and not re.search(r"(?i)excel|sheets|gumroad|notion|canva|adhd", tag)


def gate(script, facts=None):
    """The script with only the lines that pass (None when no hook or no on-screen line is left)."""
    out = {"hook": script["hook"] if _ok(script["hook"], facts) else "",
           "on_screen": [t for t in script["on_screen"] if _ok(t, facts)][:3],
           "caption": script["caption"] if _ok(script["caption"], facts) else "",
           "hashtags": [t.lower() for t in script["hashtags"] if _tag_ok(t)][:5]}
    return out if out["hook"] or out["on_screen"] else None


def for_link(link, facts):
    """The first stored script for this product that still passes against its REAL files (None = maker's own)."""
    match = re.search(r"/l/([A-Za-z0-9_-]+)", str(link or ""))
    try:
        data = json.loads(DATA.read_text(encoding="utf-8")) if match else {}
    except (OSError, ValueError):
        return None
    if facts is None:
        return None
    for script in data.get(match.group(1), []) if match else []:
        checked = gate(script, facts)
        if checked:
            return checked
    return None


JANUARY = ROOT / "short_scripts_january.json"
TOPIC_WORDS = [("debt", r"\bdebt|payoff|\bloan"), ("resume", r"resume|cover letter|\bjob\b|interview"),
               ("study", r"student|study|class|school|textbook"), ("business", r"freelanc|invoice|business|client|revenue"),
               ("budget", r"budget|expense|subscription|sinking|money|cost"), ("habits", r"planner|habit|routine|weekly|daily")]


def january(path=None):
    """T5-C-3: the 30 checked scripts for January topics."""
    try:
        rows = json.loads(Path(path or JANUARY).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [r for r in rows if isinstance(r, dict) and r.get("key")]


def for_topic(title, day, used=(), facts=None, path=None):
    """The next unused January script for this product's topic (December and January only); None outside the season."""
    if day.month not in (12, 1):
        return None
    topic = next((name for name, words in TOPIC_WORDS if re.search(words, str(title).lower())), None)
    for row in january(path):
        if row.get("topic") != topic or row["key"] in used:
            continue
        checked = gate({k: row.get(k) or ([] if k in ("on_screen", "hashtags") else "") for k in
                        ("hook", "on_screen", "caption", "hashtags")}, facts)
        if checked and checked["hook"] and len(checked["on_screen"]) == 3:
            return dict(checked, key=row["key"])
    return None


def import_dir(source, out=DATA):
    data, report = {}, []
    for path in sorted(Path(source).glob("pack-*.md")):
        kept = []
        for script in parse(path.read_text(encoding="utf-8")):
            checked = gate(script)
            if checked:
                kept.append(checked)
            else:
                report.append(f"{path.stem}: script dropped")
        if kept:
            data[path.stem] = kept
    Path(out).write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return data, report


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "import":
        found, notes = import_dir(sys.argv[2])
        print("\n".join(notes))
        print(f"Imported scripts for {len(found)} products")
    else:
        print(__doc__)
