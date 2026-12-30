"""phone_trouble.py - what is not right at this moment, from saved state only. "Is there a problem?" must never get "all fine" while one is open."""


def _save(db):
    import message_diet
    row = message_diet.incident_state(db)
    return 'Save avvatledu; robot paatha code tho nadustundi, malli malli try chestunna.' if row.get('opened') and not row.get('closed') else ''


def _shop(db):
    import gumroad_autolist as auto
    import phone_reasons
    proof = auto.get('probe', {}, db) or {}
    if auto.get('enabled', False, db) is True and proof.get('ok') is False:
        return phone_reasons.say(proof.get('reason') or 'API timeout')
    return ''


def _stopped(db):
    import guardrails
    return 'Robot pani aapi undi. Malli start: /resume' if guardrails.is_paused(db) or guardrails.is_killed() else ''


def _safety(db):
    import cycle_safety
    return 'Files daachukovadam aagindi, anduke kotha panulu aapanu.' if cycle_safety.paused(db) else ''


def _files(db):
    import guardrails
    import sqlite3
    try:
        with guardrails.connect(db) as conn:
            count = conn.execute("SELECT COUNT(*) FROM product_builds WHERE status IN ('needs_fix','retry','failed')").fetchone()[0]
    except sqlite3.OperationalError:
        return ''
    return f'{count} products files sariga raaledu; malli chestunna.' if count else ''


def now_open(db_path=None):
    """Plain sentences, the most serious first; a check that breaks says so itself."""
    found = []
    for check in (_stopped, _save, _safety, _shop, _files):
        try:
            said = check(db_path)
        except Exception as exc:
            print(f'phone_trouble {check.__name__} skipped: {type(exc).__name__}', flush=True)
            said = ''
        if said and said not in found:
            found.append(said)
    return found


def answer(old, db_path=None):
    """The /doctor answer: open troubles first; the old log ("all fine", or the last cases) below or alone."""
    found = now_open(db_path)
    if not found:
        return old
    head = f'Avunu, ippudu {len(found)} undi:' if len(found) == 1 else f'Avunu, ippudu {len(found)} unnayi:'
    rest = [] if 'No cases recorded' in old or 'Tappulu emi levu' in old or 'problems emi levu' in old else ['', old]
    return '\n'.join([head] + [f'• {line}' for line in found[:4]] + rest + ['Next: ' + ('/resume' if 'Robot pani aapi' in found[0] else 'emi cheyakkarledu; nene chusukuntunna')])
