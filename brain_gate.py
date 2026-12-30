"""brain_gate.py - the last gate. It starts from "needs work"; a pass needs a proof for every point, and the proof is named.

decide() reads the Draft itself: buyer, named contents, a format we can build, not a copy, no promise that no file can prove, clean copy rules, and
no weakness of brain_judges. A point without proof is a no, never a guess. It changes nothing.

The ready-made way (OFF until /cube ready on): while no AI answers, a Draft that the ready-made writer took from a proven recipe and that has all
proofs may count as checked by rules. The review says so in words. An AI-written Draft never passes this way.
"""
import re

import brain_judges
import brain_trace

SWITCH = 'switch:ready'


def is_on(db_path=None):
    return brain_trace.load(SWITCH, db_path) == 'on'


def switch(on, db_path=None):
    brain_trace.save(SWITCH, 'on' if on else 'off', db_path)


def decide(text, topic='', item=None, db_path=None, ask=None, products_dir=None):
    """{'verdict': 'PASS' | 'NEEDS WORK', 'proof': [(point, what was seen)], 'missing': [(point, why)]}"""
    import brain_reader
    import draft_labels
    import draft_quality
    import draft_writer
    text = draft_labels.normalize(str(text or ''))
    proof, missing = [], []

    def point(name, seen, why):
        (proof if seen else missing).append((name, seen or why))
    f, rows = brain_judges.fields(text), [r for r in brain_judges.items(text) if brain_judges.concrete(r) > 0]
    buyer = f.get('BUYER', '').split('\n')[0]
    point('buyer', buyer[:80] if len(buyer) > 8 else '', 'no buyer is named')
    point('contents', f'{len(rows)} parts: {rows[0][:60]}' if len(rows) >= 3 else '', 'fewer than three named parts')
    fid = draft_writer.plan_format(topic or buyer, text)
    point('can be built', fid or '', 'no format that the builder can make')
    olds = brain_judges.nearest(text, db_path, exclude=item)
    result = brain_judges.judge(text, topic, olds, ask)
    point('no weakness', '' if not result['ok'] else result['proof'] or f'rules looked at format, {len(olds)} older ones, contents and price', f"{result['kind']}: {result['proof']}")
    found = brain_reader._SECTION.search(text)
    lines = [s for line in brain_reader.split(found[2]) for s in line if s.strip()] if found else []
    facts = ' '.join(m[0] for m in brain_reader._FACTS.finditer(text))
    risky = [s for s in lines if brain_reader.promise(s, facts)]
    point('honest words', f'{len(lines)} sentences read' if lines and not risky else '', risky[0][:100] if risky else 'no shop text to read')
    issues = draft_quality.validate(text)
    point('copy rules', '' if issues else 'all copy rules', '; '.join(issues[:2]))
    ok = not missing
    brain_trace.note('last_gate', ok, item, '' if ok else missing[0][0] + ' ' + str(missing[0][1])[:60], db_path=db_path)
    return {'verdict': 'PASS' if ok else 'NEEDS WORK', 'proof': proof, 'missing': missing}


def ready_made(approval, check, text, topic, db_path=None):
    """The review line of a proven recipe while the AI is silent, or '' (then it waits for the AI as before)."""
    if not is_on(db_path) or not re.search(r', rules\)', str((approval or {}).get('title'))) or (approval or {}).get('status', 'pending') != 'pending':
        return ''
    if not (check.get('fallback') and check.get('passed') and check.get('verdict') == 'pass' and check.get('score', 0) >= 70):
        return ''
    if decide(text, topic, approval.get('id'), db_path)['verdict'] != 'PASS':
        return ''
    return f"CHECKER: PASS (rules; AI down)"
