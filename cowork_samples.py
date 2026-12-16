"""W6-F-1: Cowork free-sample texts (cowork_content/sample_texts.json, made by tools/import_cowork_content.py
samples) used by the EXISTING free sample listing path (gumroad_samples.build). A Cowork title and description
are used only when they pass the same truth check as every new listing (listing_truth.check against the sample's
own files). Otherwise the robot keeps its own text. Price stays $0; caps, the link back and /unlist are unchanged."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLES_FILE = ROOT / "cowork_content" / "sample_texts.json"
LINK_CODE = re.compile(r"/l/([A-Za-z0-9_-]+)")


def load(path=None):
    path = Path(path or SAMPLES_FILE)
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def text_for(paid_url, path=None):
    """The Cowork {'title', 'description'} for the paid pack behind this store link, or None."""
    match = LINK_CODE.search(str(paid_url or ""))
    if not match:
        return None
    entry = load(path).get(match.group(1))
    return entry if isinstance(entry, dict) and entry.get("title") and entry.get("description") else None


def fit(entry, folder):
    """(title, description) when the Cowork text passes the truth check against the sample's own files, else None."""
    import file_facts
    import listing_truth
    try:
        facts = file_facts.read(folder)
    except (OSError, ValueError, KeyError):
        return None
    title = str(entry["title"])
    description = "\n\n".join(str(entry["description"]).split("\n"))   # one paragraph per line
    if listing_truth.check(title, description, facts, others=()):
        return None
    return title, description


def fit_for(paid_url, folder, path=None):
    """(title, plain description) for the sample of this paid pack, or None (the robot keeps its own text)."""
    entry = text_for(paid_url, path)
    return fit(entry, folder) if entry else None
