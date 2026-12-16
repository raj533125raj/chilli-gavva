"""P3-G-1: the Cowork pin texts (pin_texts.json, cowork-out4 path-e) as a slow, checked Pin queue.

Each visible product (listed, page built, not hidden on the store page) gets its Cowork title/description pairs
that pass, at release time:
  - the Cowork truth gate + the claim check against the pack's REAL files (cowork_gate.clean with file facts),
  - title safety (cowork_gate.title_problems), and the Pin text rules (no money words, no brand names, length).
The queue releases at most ONE new text per product per day and at most DAILY_MAX a day in total, oldest product
first; released texts are kept (state) so a Pin never changes after Pinterest made it.

Where a released text goes:
  - into the product's Pinterest RSS feed item list (pinterest_rss.build): Pinterest auto-publish makes a Pin from
    each new item, so nothing posts until the owner has connected the feed (P3-A-1);
  - the token path (pin_designs.post_ready, owner's Autolist ON + token) keeps using pins.json as before.
"""
import json
from pathlib import Path

STATE_KEY = 'pin_queue'          # {pack_id: [{'i': index, 'day': 'YYYY-MM-DD'}]}
DAILY_MAX = 5
ROOT = Path(__file__).resolve().parent
TEXTS_FILE = ROOT / 'pin_texts.json'


def _texts(code, path=None):
    try:
        data = json.loads(Path(path or TEXTS_FILE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    raw = data.get(code) or {}
    return raw if isinstance(raw, dict) else {}


def facts_for(model, products_dir=None):
    """The pack's real file facts (None when the delivery zip cannot be read: then no text is used)."""
    import file_facts
    import selltest
    import zipfile
    folder = model.get('folder')
    if not folder or Path(str(folder)).name != str(folder):
        return None
    try:
        return file_facts.read(selltest.products_root(products_dir) / 'upload' / folder / file_facts.DELIVERY_ZIP)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return None


def checked_pairs(aid, facts, path=None):
    """[(title, description)] of Cowork texts for pack-<aid> that pass every check, in file order."""
    import cowork_gate
    import pin_ready
    if facts is None:
        return []
    raw = _texts('pack-%d' % int(aid), path)

    def ok(text, limit):
        return (bool(text) and cowork_gate.clean(text, facts) == (text, []) and not pin_ready.text_problems(text, 't', limit))
    titles = [t for t in raw.get('titles', []) if ok(t, 100) and not cowork_gate.title_problems(t)]
    descs = [d for d in raw.get('descriptions', []) if ok(d, 500)]
    if not titles or not descs:
        return []
    return [(t, descs[i % len(descs)]) for i, t in enumerate(titles)]


def release(models, db_path=None, now=None, products_dir=None, path=None):
    """Release today's new texts. Returns {pack_id: [(title, description), ...]} = every released, still-valid text."""
    import gumroad_autolist as auto
    day = auto.local_day(now)
    state = auto.get(STATE_KEY, {}, db_path) or {}
    state = {str(k): list(v) for k, v in state.items() if isinstance(v, list)}
    today = sum(1 for rows in state.values() for r in rows if r.get('day') == day)
    out = {}
    order = sorted(models, key=lambda m: min([r.get('day', '9') for r in state.get(str(m['pack_id']), [])] or ['0']))
    for model in order:
        aid = model['pack_id']
        pairs = checked_pairs(aid, facts_for(model, products_dir), path)
        rows = state.setdefault(str(aid), [])
        done = {r['i'] for r in rows}
        if pairs and today < DAILY_MAX and not any(r.get('day') == day for r in rows):
            nxt = next((i for i in range(len(pairs)) if i not in done), None)
            if nxt is not None:
                rows.append({'i': nxt, 'day': day})
                today += 1
        out[aid] = [(pairs[r['i']], r['day'], r['i']) for r in rows if r['i'] < len(pairs)]
    auto.put(STATE_KEY, state, db_path)
    return out


def counts(db_path=None, path=None):
    """(released, waiting) over every pack in pin_texts.json (waiting = not yet released; checks run at release)."""
    import gumroad_autolist as auto
    state = auto.get(STATE_KEY, {}, db_path) or {}
    try:
        data = json.loads(Path(path or TEXTS_FILE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        data = {}
    released = sum(len(v) for v in state.values() if isinstance(v, list))
    total = sum(len((v or {}).get('titles', [])) for v in data.values() if isinstance(v, dict))
    return released, max(0, total - released)
