"""CUG-1: /hidden decisions. Each hidden product gets two owner buttons; nothing changes without a press.

  "Store lo chupinchu N"  unpublished product -> the official API publishes it (enable); a product hidden by the
                          profile layout -> the API cannot set profile sections, so the reply gives the exact
                          Gumroad click path.
  "Hidden unlist N"       a robot pack -> the existing /unlist path (disable + site refresh, /relist undo);
                          any other product -> official API disable.
Near-copies (two listings whose distinctive words overlap >= 93%, CC-BIG-9 near-copy check): the reply
recommends keeping the one with the better design score + truth score.
"""
import re

CLICK_PATH = ('Gumroad → mee Profile page → Edit profile → Products section (leda kotha section) → '
              '"{name}" tick → Save')


def truth_score(text):
    """100 minus 25 per text problem (garble, condition word as a promise, money amount, promise word)."""
    import cowork_gate
    problems = 0
    for sentence in cowork_gate.sentences(re.sub(r"<[^>]+>", " ", str(text or ""))):
        problems += bool(cowork_gate.sentence_problems(sentence))
    return max(0, 100 - 25 * problems)


def design_score(aid, db_path=None):
    """Latest design_check score (0-100) of a robot pack; None when the pack was never scored."""
    import guardrails
    if aid is None:
        return None
    with guardrails.connect(db_path) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='design_scores'").fetchone():
            return None
        row = conn.execute("SELECT score FROM design_scores WHERE aid=? ORDER BY day DESC LIMIT 1", (int(aid),)).fetchone()
    return int(row[0]) if row else None


def aid_of(product_id, db_path=None):
    import gumroad_autolist as auto
    return next((aid for aid, row in auto.records(db_path).items() if str(row.get('product_id')) == str(product_id)), None)


def decorate(result, rows, db_path=None):
    """Add aid, scores and the near-copy recommendation to each hidden entry of a public_store result."""
    import listing_truth
    by_id = {str(r.get('id')): r for r in rows}
    texts = [listing_truth._plain(r.get('description')) for r in rows]
    common = listing_truth.template_words(texts)
    for entry in result.get('hidden', []):
        row = by_id.get(entry['id'], {})
        entry['aid'] = aid_of(entry['id'], db_path)
        entry['truth'] = truth_score(row.get('description'))
        entry['design'] = design_score(entry['aid'], db_path)
        mine = listing_truth._plain(row.get('description'))
        for other in rows:
            if str(other.get('id')) == entry['id'] or not mine:
                continue
            if listing_truth.near_copy(mine, listing_truth._plain(other.get('description')), common):
                other_aid = aid_of(other.get('id'), db_path)
                other_total = (design_score(other_aid, db_path) or 0) + truth_score(other.get('description'))
                total = (entry['design'] or 0) + entry['truth']
                entry['near'] = {'id': str(other.get('id')), 'name': str(other.get('name') or ''),
                                 'keep': 'this' if total > other_total else 'other'}
                break
    return result


def _line(n, entry):
    score = f"design {entry['design']}" if entry.get('design') is not None else 'design ?'
    text = f"{n}. {entry['name'][:45]}: {entry['reason']} ({score}, truth {entry.get('truth', '?')})"
    near = entry.get('near')
    if near:
        keep = entry['name'][:30] if near['keep'] == 'this' else near['name'][:30]
        text += f" — near-copy of {near['name'][:30]}; '{keep}' unchala manchidi"
    return text


def list_reply(db_path=None):
    """/hidden: every hidden product with its two buttons (reply keyboard rows)."""
    import gumroad_autolist as auto
    import public_store
    saved = auto.get(public_store.STATE_KEY, {}, db_path) or {}
    hidden = saved.get('hidden') or []
    if 'api' not in saved or not hidden:
        return {'text': public_store.hidden_text(db_path)}
    lines = [f"Public lo {saved['public']}/{saved['api']} kanipistunnayi ({saved.get('day', '')}):"]
    lines += [_line(n, e) for n, e in enumerate(hidden[:8], 1)]
    if len(hidden) > 8:   # P2-C-1: every hidden product is named (the rest in one line, no button)
        lines.append(f"+{len(hidden) - 8} inka: " + "; ".join(e['name'][:30] for e in hidden[8:]))
    clicks = public_store.profile_clicks(saved)
    if clicks:
        lines.append('Clicks: ' + clicks)
    lines.append('Next: button nokkandi — Store lo chupinchu leda Hidden unlist (meeru nokkakunda emi maaradu).')
    keyboard = [[f'Store lo chupinchu {n}', f'Hidden unlist {n}'] for n in range(1, min(len(hidden), 8) + 1)]
    return {'text': '\n'.join(lines), 'keyboard': keyboard}


def _entry(n, db_path=None):
    import gumroad_autolist as auto
    import public_store
    hidden = (auto.get(public_store.STATE_KEY, {}, db_path) or {}).get('hidden') or []
    return hidden[n - 1] if 1 <= n <= len(hidden) else None


def show(n, db_path=None, client=None):
    """'Store lo chupinchu N'."""
    import guardrails
    entry = _entry(n, db_path)
    if entry is None:
        return 'Aa number list lo ledu.\nNext: /hidden'
    path = CLICK_PATH.format(name=entry['name'][:50])
    if not entry['reason'].startswith('unpublished'):
        return (f"{entry['name'][:50]}: profile section settings API tho maarchalemu. Click path:\n{path}\n"
                'Next: repu /hidden lo malli chudandi.')
    if not guardrails.automation_allowed(db_path):
        return 'Robot pause lo undi; emi maarchaledu.\nNext: /resume tarvata malli nokkandi.'
    client = client or _client()
    if client is None:
        return f"Gumroad token ledu. Meere publish cheyandi: Gumroad → Products → {entry['name'][:40]} → Publish\nNext: /hidden"
    from gumroad_api import APIError
    try:
        client.enable(entry['id'])
    except (APIError, OSError) as exc:
        return f"Publish kaaledu ({type(exc).__name__}).\nNext: Gumroad → Products → {entry['name'][:40]} → Publish"
    return (f"{entry['name'][:50]} publish chesanu ✅ (official API). Profile lo kanipinchakapothe:\n{path}\n"
            'Next: repu /hidden')


def unlist(n, db_path=None, products_dir=None, client=None):
    """'Hidden unlist N'."""
    import guardrails
    import gumroad_autolist as auto
    entry = _entry(n, db_path)
    if entry is None:
        return 'Aa number list lo ledu.\nNext: /hidden'
    if not guardrails.automation_allowed(db_path):
        return 'Robot pause lo undi; emi maarchaledu.\nNext: /resume tarvata malli nokkandi.'
    aid = aid_of(entry['id'], db_path)
    client = client or _client()
    if aid is not None:
        return auto.change_listing(aid, False, db_path, products_dir, client=client)
    if client is None:
        return f"Gumroad token ledu. Meere: Gumroad → Products → {entry['name'][:40]} → Unpublish\nNext: /hidden"
    from gumroad_api import APIError
    try:
        client.disable(entry['id'])
    except (APIError, OSError) as exc:
        return f"Unlist kaaledu ({type(exc).__name__}).\nNext: Gumroad → Products → {entry['name'][:40]} → Unpublish"
    return f"{entry['name'][:50]} Gumroad lo unpublish chesanu ✅\nNext: Gumroad lo malli Publish tho undo"


def _client():
    import gumroad_autolist as auto
    token = auto.configured_token()
    if not token:
        return None
    from gumroad_api import Client
    return Client(token)
