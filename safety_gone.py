"""safety_gone.py - a product of the robot was deleted in the shop, perhaps by mistake (Y5 list).

The robot went on counting it as live, and pins and the website kept linking to a page that is gone. Once a day the robot's own list is compared with the shop.
Missing on two different days: the robot corrects its own memory and tells the owner once. Nothing in the shop is changed here.
The way back is only the owner's word: /gone N back. Then the pack waits for a place like a new one, with every normal check.
A product that is only hidden is not ours to judge here; hidden_repair.py looks after those.
"""
import datetime as dt
import json

DAY, NOTE = 'gone_day', 'gone_products'


def _notes(db_path=None):
    import gumroad_autolist as auto
    found = auto.get(NOTE, {}, db_path)
    return found if isinstance(found, dict) else {}


def _keep(notes, db_path=None):
    import gumroad_autolist as auto
    auto.put(NOTE, notes, db_path)


def daily(db_path=None, now=None, client=None):
    """The numbers of the packs that are now known to be gone. One reading a day; an answer that looks wrong decides nothing."""
    import gumroad_autolist as auto
    from gumroad_api import APIError
    today = auto.local_day(now)
    if auto.get(DAY, '', db_path) == today:
        return []
    if client is None:
        if not auto.configured_token():
            return []
        client = auto.Client(auto.configured_token())
    auto.put(DAY, today, db_path)
    ours = {str(row['aid']): row for row in auto.records(db_path).values() if row['state'] == 'listed' and row['product_id']}
    if not ours:
        return []
    try:
        there = {str(row.get('id')) for row in client.list_products() if not row.get('deleted')}
    except APIError:
        return []
    missing = {aid for aid, row in ours.items() if row['product_id'] not in there}
    notes = {aid: note for aid, note in _notes(db_path).items() if note.get('state') != 'missing' or aid in missing}
    # Half of the shelf gone at once is an odd answer of the shop, not a finger of the owner.
    if len(missing) > max(1, len(ours) // 2):
        return []
    done = []
    for aid in sorted(missing, key=int):
        note = notes.setdefault(aid, {'state': 'missing', 'first': today})
        if note['state'] != 'missing':
            notes[aid] = {'state': 'missing', 'first': today}
        elif note['first'] < today:
            _forget_link(int(aid), db_path)
            notes[aid] = {'state': 'gone', 'day': today, 'name': str(ours[aid]['title'])[:80]}
            done.append(int(aid))
    _keep(notes, db_path)
    return done


def _forget_link(aid, db_path=None):
    import gumroad_autolist as auto
    import gumroad_bundles
    import gumroad_samples
    import tg_listed
    tg_listed.remove_listed(aid, db_path)
    gumroad_samples.remove_link(aid, db_path)
    gumroad_bundles.remove_link(aid, db_path)
    with auto.connect(db_path) as conn:
        conn.execute("UPDATE gumroad_attempts SET state='disabled' WHERE aid=? AND state='listed'", (aid,))


def _gone(db_path=None):
    return {int(aid): note for aid, note in sorted(_notes(db_path).items(), key=lambda pair: int(pair[0])) if note.get('state') == 'gone'}


def evening_line(db_path=None, now=None):
    news = [(aid, note) for aid, note in _gone(db_path).items() if not note.get('told')]
    if not news:
        return ''
    aid, note = news[0]
    more = f' (inka {len(news) - 1})' if len(news) > 1 else ''
    return f"Shop lo ledu: #{aid} {note['name']}{more}. Thappuga delete ayithe: /gone {aid} back"


def mark_reported(db_path=None, now=None):
    notes = _notes(db_path)
    for note in notes.values():
        if note.get('state') == 'gone':
            note['told'] = True
    _keep(notes, db_path)


def back(aid, db_path=None, now=None):
    """The owner wants it again: the pack may be listed as a new product, one more time."""
    import gumroad_autolist as auto
    notes = _notes(db_path)
    if int(aid) not in _gone(db_path):
        return f'#{aid} delete ayina list lo ledu.\nNext: /gone'
    yesterday = (dt.date.fromisoformat(auto.local_day(now)) - dt.timedelta(days=1)).isoformat()
    with auto.connect(db_path) as conn:
        # One try is left, as after a failed listing; the old number of the deleted product is forgotten.
        conn.execute("UPDATE gumroad_attempts SET state='failed',tries=1,day=?,product_id=NULL,url=NULL WHERE aid=? AND state='disabled'", (yesterday, int(aid)))
        conn.execute('DELETE FROM gumroad_settings WHERE key=?', (f'upload_digest_{int(aid)}',))
    notes.pop(str(aid), None)
    _keep(notes, db_path)
    return f'#{aid} malli shop lo pedatanu: anni checks tarvata, roju 2 places lo okati.\nPatha link pani cheyadu; kotha link vastundi.\nNext: /autolist status'


def reply(words='', db_path=None, now=None):
    parts = str(words or '').lower().split()
    if len(parts) == 2 and parts[0].isdigit() and parts[1] in ('back', 'kavali'):
        return back(int(parts[0]), db_path, now)
    found = _gone(db_path)
    if not found:
        return 'Robot pettina products anni shop lo unnayi (roju okkasari chustanu).\nNext: emi cheyyakkarledu.'
    shown = [f"#{aid} {note['name']}" for aid, note in list(found.items())[:3]]
    return f'Shop lo levu: {len(found)}\n' + '\n'.join(shown) + f'\nNext: malli kavali ante /gone {next(iter(found))} back'
