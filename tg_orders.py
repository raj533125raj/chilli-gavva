"""U2-G: /order in Telegram. The owner pastes what a client wrote; the robot answers with a message to forward, builds, proves and
delivers. Everything a client reads goes out as its own message. Nothing is ever sent to a client by the robot.
"""
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import gumroad_autolist as auto
import order_desk as desk
from owner_private import OwnerPrivateText
from tg_menu import owner_reply

COMMANDS = [
    {'cmd': '/order', 'words': [], 'category': 'Sell', 'help_en': 'Custom order: paste a client message, get the answer, the files and the proof',
     'help_te': 'Client message paste cheyandi: reply, files, check anni vastayi.'},
    {'cmd': '/orders', 'words': [], 'category': 'Sell', 'help_en': 'All custom orders with their state', 'help_te': 'Custom orders list, status tho.'},
]
VERBS = 'answer|build|change|skip|ok|price|sent|paid|thanks|nudge|late|unhappy|refund|stop|forget|file|logo|offer|show'
STATE = {'asked': 'client reply kosam', 'open': 'build ki ready', 'building': 'build lo undi, inka OK kaadu', 'ready': 'files ready, pampali', 'sent': 'client ki pampamu',
         'paid': 'dabbulu vachayi', 'refused': 'vaddu annamu', 'stopped': 'aagindi'}
KIND = {'sheet': 'spreadsheet', 'planner': 'printable', 'resume': 'resume', '': 'inka teliyadu'}
SIGNS = [(r'€|\beur(?:os?)?\b', '€'), (r'£|\b(?:gbp|pounds?)\b', '£'), (r'₹|\b(?:inr|rs\.?|rupees?|rupayalu)(?!\w)', '₹'), (r'\$|\b(?:usd|dollars?)\b', '$')]
WHY_NOT = {'homework': 'homework leda exam', 'false': 'abaddham papers', 'medical': 'health advice', 'legal': 'legal advice', 'tax': 'tax advice', 'invest': 'investment advice',
           'password': 'client password kavali', 'copy': 'vere vaalla file copy', 'personal': 'vere vaalla private data'}
ASK_EMAIL = 'Client e-mail nenu save cheyanu. Build appudu ivvandi.'


def _owner(ctx):
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    return bool(owner) and str(ctx.get('chat_id')) == str(owner)


def _to_client(ctx, text):
    """One message that can be forwarded as it is."""
    return ctx['to_client'](OwnerPrivateText(text)) is not False


def _amount(text):
    """(number, sign) of 'price 40 euro'."""
    found = re.search(r'\d[\d.,]*', text or '')
    if not found:
        return 0, ''
    raw = found[0].rstrip('.,')
    raw = re.sub(r'[.,](?=\d{3}(?:\D|$))', '', raw).replace(',', '.')
    sign = next((s for words, s in SIGNS if re.search(words, text, re.I)), '')
    try:
        return float(raw), sign
    except ValueError:
        return 0, ''


def _money(value, sign):
    return f'{sign}{value:g}' if value else ''


def _attached(ctx):
    """(Telegram file number, name) of a document or picture that came with the message."""
    message = ctx.get('message') or {}
    if message.get('document'):
        return message['document'].get('file_id', ''), message['document'].get('file_name') or 'file'
    if message.get('photo'):
        return message['photo'][-1].get('file_id', ''), 'photo.jpg'
    return '', ''


def _fetch(ctx, file_id, folder, name):
    path = Path(folder) / ('client' + (Path(name).suffix.lower() if re.fullmatch(r'\.\w{1,5}', Path(name).suffix) else '.bin'))
    return path if ctx['download_file'](file_id, str(path)) else None


def _table(ctx, rec, folder):
    """(table or None, problem)."""
    if not rec['file']:
        return None, ''
    import order_build
    path = _fetch(ctx, rec['file'], folder, rec['file_name'])
    if path is None:
        return None, 'Client file Telegram nundi raledu.'
    table = order_build.read_table(path)
    path.unlink()
    return (None, 'Client file chadavalekapoyanu: ' + table['problem']) if table['problem'] else (table, '')


def _order(rec, ctx):
    """(order, problem): read together with the table that the client sent."""
    if not rec['file']:
        return desk.read(rec), ''
    with tempfile.TemporaryDirectory() as home:
        table, problem = _table(ctx, rec, home)
    return desk.read(rec, table), problem


# ---- cards for the owner --------------------------------------------------------------------------------------------
def _can(order):
    if order['refused']:
        return f'Cheyagalama: kaadu. Karanam: {WHY_NOT.get(order["refused"], "mana pani kaadu")}.'
    if order['can'] == 'yes':
        return 'Cheyagalama: avunu.'
    other = next((r['text'] for r in order['reqs'] if r['kind'] == 'other'), '')
    why = 'chala pedda pani, mundu chinna part cheddam' if order.get('too_big') else 'idi cheyalemu: ' + ', '.join(order['cannot']) if order['cannot'] else f'idi meere chudali: "{other[:80]}"' if other \
        else 'emi kavalo inka cheppaledu' if not order['service'] else 'rows ekkuva, years ga split cheddam'
    return f'Cheyagalama: konchem matrame ({why}).'


def _card(rec, order, extra=''):
    title = f'Order {rec["id"]}: {KIND[order["service"]]}' + (f' - {order["title"]}' if order['title'] and order['service'] != 'resume' else '')
    lines = [title + f' ({STATE[rec["state"]]})', _can(order)]
    if order['reqs']:
        lines[1] += f' Points {len(order["reqs"])}, time {order["days"]} rojulu.'
    if extra:
        lines.append(extra)
    return '\n'.join(lines[:4])


def _next(rec):
    n = rec['id']
    return {'asked': f'client reply vaste /order {n} answer <aa reply>', 'open': f'/order {n} build', 'building': f'/order {n} build', 'ready': f'files + message client ki pampaka /order {n} sent',
            'sent': f'dabbulu vaste /order {n} paid; marpu kavali ante /order {n} change <text>', 'paid': '/orders', 'refused': '/orders', 'stopped': f'/order {n} forget'}[rec['state']]


def _say(text, step):
    return {'text': OwnerPrivateText(f'{text}\nNext: {step}')}


# ---- steps -----------------------------------------------------------------------------------------------------------
def _helper(text, order, db):
    """Columns that the free AI saw in the client's own words. Only when the owner switched it on and the client did not say no."""
    if not auto.get('order_ai', False, db) or order['service'] != 'sheet' or order['flags']['no_ai']:
        return []
    import copy
    import llm_router
    import order_read

    def ask(prompt):
        try:
            answer = llm_router.chat(prompt, db_path=db)
        except Exception:                                     # no free answer today: the rules alone are enough
            return ''
        return answer if isinstance(answer, str) else str((answer or {}).get('text') or '') if isinstance(answer, dict) else ''
    better = order_read.improve(copy.deepcopy(order), text, ask)
    return [r['column'] for r in better['reqs'][len(order['reqs']):]]


def _new(text, ctx):
    import order_words
    db, now = ctx.get('db_path'), ctx.get('now')
    if len(text.strip()) < 2:
        return _say('Client message kuda pettandi.', '/order <client message>')
    number = desk.add(text, db, now)
    rec = desk.get(number, db)
    order = desk.read(rec)
    rec['hints'] = _helper(rec['text'], order, db)
    if rec['hints']:
        order = desk.read(rec)
    file_id, name = _attached(ctx)
    if file_id:
        rec['logo' if name.lower().endswith(('.png', '.jpg', '.jpeg')) and order['service'] == 'planner' else 'file'] = file_id
        rec['file_name'] = name if rec['file'] else ''
        rec['had_file'] = bool(rec['file'])
    order, problem = _order(rec, ctx)
    rec['kind'] = order['service']
    rec['state'] = 'refused' if order['refused'] else 'asked' if order['questions'] or not desk.ready_to_build(order) or order['flags']['no_ai'] or order.get('too_big') else 'open'
    desk.save(rec, db, now)
    extra = problem
    if order['also'] and not order['refused']:
        second = desk.get(desk.add(text, db, now, order['also'][0], number), db)
        other = desk.read(second)
        second.update(kind=other['service'], state='asked' if other['questions'] else 'open')
        desk.save(second, db, now)
        _to_client(ctx, order_words.first_answer(order))
        _to_client(ctx, order_words.first_answer(other).replace(order_words._hello(other), f'And about the {order_words.THING[other["service"]]}:', 1))
        extra = f'Rendu panulu unnayi: Order {number}, Order {second["id"]}.'
    else:
        _to_client(ctx, order_words.first_answer(order) if rec['state'] != 'open' else order_words.offer(order, hello=True))
    if order['service'] == 'resume' and desk.EMAIL in rec['text']:
        extra = f'{extra} {ASK_EMAIL}'.strip()
    return _say(_card(rec, order, extra + ' Paina message client ki pampandi.' if extra else 'Paina message client ki pampandi.'), _next(rec))


def _answer(rec, rest, ctx):
    import order_words
    db, now = ctx.get('db_path'), ctx.get('now')
    if not rest:
        return _say('Client emi cheppado kuda pettandi.', f'/order {rec["id"]} answer <client reply>')
    if rec['state'] not in ('asked', 'open', 'building'):
        return _say(f'Order {rec["id"]} ki answer ippudu avasaram ledu ({STATE[rec["state"]]}).', _next(rec))
    rec['answers'].append(desk.private(rest))
    order, _problem = _order(rec, ctx)
    if order['flags']['no_ai'] and not order['refused']:
        said = desk.ai_answer(rec)
        if said != 'yes':
            rec['state'], rec['kind'] = 'stopped' if said == 'no' else 'asked', order['service']
            desk.save(rec, db, now)
            _to_client(ctx, order_words.goodbye(order) if said == 'no' else order_words.NO_AI)
            return _say(f'Order {rec["id"]}: client ki AI vaddu. ' + ('Aapesamu; paina message pampandi.' if said == 'no' else 'Inka OK cheppaledu; paina message pampandi.'), _next(rec))
    if order['refused']:
        rec['state'] = 'refused'
        desk.save(rec, db, now)
        _to_client(ctx, order_words.polite_no(order))
        return _say(_card(rec, order, 'Paina message client ki pampandi.'), _next(rec))
    rec['kind'] = order['service']
    ready = desk.ready_to_build(order) and not order['questions']
    rec['state'] = 'open' if ready else 'asked'
    desk.save(rec, db, now)
    _to_client(ctx, order_words.offer(order, _money(rec['agreed'], rec['sign'])) if ready else order_words.first_answer(order))
    helper = desk.price_helper(order, auto.get('order_rate', 0, db)) if ready and not rec['agreed'] else None
    extra = f'Mee kosam matrame, price idea: {helper[0]}-{helper[1]}. /order {rec["id"]} price <enta>' if helper else 'Offer paina undi, client ki pampandi.' if ready else 'Inka oka vishayam teliyali; paina message pampandi.'
    return _say(_card(rec, order, extra), _next(rec) if not ready else f'client yes ante /order {rec["id"]} build')


def _strangers(rec, db):
    """Names of other clients: they must not stand in these files."""
    out = []
    for other in desk.every(db):
        if other['id'] not in (rec['id'], rec.get('part_of')) and other.get('part_of') != rec['id'] and (other.get('kind') or other['service']) == 'resume':
            name = desk.read(other)['spec']['person']['name']
            out += [name] if name else []
    return out


def _with_email(order, address):
    """Puts the real address into the resume for this one build. It is not saved."""
    person = order['spec']['person']
    person['contact'] = [address if c == desk.EMAIL else c for c in person['contact']]
    person['fields']['email'] = address
    for req in order['reqs']:
        if desk.EMAIL in req['text']:
            req['text'] = req['text'].replace(desk.EMAIL, address)
            req['words'] = [w.replace(desk.EMAIL, address) for w in req['words']]


def _build(rec, rest, ctx):
    import order_build
    import order_check
    import order_words
    db, now, n = ctx.get('db_path'), ctx.get('now'), rec['id']
    if rec['state'] in ('refused', 'stopped'):
        return _say(f'Order {n} aagindi ({STATE[rec["state"]]}).', '/orders')
    if rec['had_file'] and not rec['file']:
        return _say(f'Order {n}: client file delivery tarvata delete chesanu. Malli pampandi.', f'file ki caption /order {n} file')
    with tempfile.TemporaryDirectory() as home:
        table, problem = _table(ctx, rec, home)
        if problem:
            return _say(f'Order {n}: {problem}', f'file ki caption /order {n} file tho malli pampandi')
        order = desk.read(rec, table)
        if order['flags']['no_ai'] and desk.ai_answer(rec) != 'yes':
            return _say(f'Order {n}: client AI vaddu annaru. Mundu vaalla OK kavali.', f'/order {n} answer <client reply>')
        if not desk.ready_to_build(order):
            return _say(f'Order {n}: inka idi teliyali: {order["questions"][0] if order["questions"] else "client ki emi kavalo"}', f'/order {n} answer <client reply>')
        source = desk.source(rec)
        address = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]*\w', rest)
        if order['service'] == 'resume' and desk.EMAIL in order['spec']['person']['contact']:
            if not address:
                return _say(f'Order {n}: {ASK_EMAIL}', f'/order {n} build <client e-mail>')
            _with_email(order, address[0])
            source += '\n' + address[0]
        logo = _fetch(ctx, rec['logo'], home, 'logo.png') if rec['logo'] else ''
        if logo is None:
            return _say(f'Order {n}: logo Telegram nundi raledu.', f'logo ki caption /order {n} logo')
        folder = Path(home) / 'files'
        try:
            built = order_build.build(order, folder, desk.moment(now).date(), logo=str(logo or ''), table=table)
            result = order_check.check(order, folder, built, source, _strangers(rec, db), table)
        except ValueError as exc:
            return _say(f'Order {n} build avvaledu: {str(exc)[:160]}', f'/order {n} answer <client reply>')
        rows = result['rows'] + result['extra']
        missing = [r for r in rows if not r['ok']]
        rec['seconds'] = round(rec['seconds'] + built['seconds'], 1)
        rec['state'] = 'building'
        picture = Path(home) / f'order-{n}-proof.jpg'
        shown = False
        try:
            order_check.picture(picture, order, folder, built, result)
            shown = ctx['send_photo'](str(picture), caption=f'Order {n}: check') is not False
        except ImportError:                                   # no Pillow: the list alone
            pass
        if missing:
            desk.save(rec, db, now)
            first = missing[0]
            words = '; '.join((f'{r["n"]}. ' if r.get('n') else '') + r['text'][:70] for r in missing[:3])
            step = f'client oppukunte /order {n} skip {first["n"]}, meere chusi OK ante /order {n} ok {first["n"]}, leda /order {n} change <text>' if first.get('n') else f'/order {n} change <text>'
            return _say(f'Order {n}: {len(rows) - len(missing)}/{len(rows)} OK, {len(missing)} NOT. Files pampaledu.\nNOT: {words}', step)
        for name in built['files']:
            if ctx['send_document'](str(folder / name), caption='') is False:
                desk.save(rec, db, now)
                return _say(f'Order {n}: files Telegram ki vellaledu.', f'/order {n} build')
        rec['state'] = 'ready'
        desk.save(rec, db, now)
        _to_client(ctx, order_words.changed(order) if rec['sent'] else order_words.delivery(order, built['files']))
        left = f' Vadani mata: "{order["left"][0][:70]}"' if order.get('left') else ''
        return _say(f'Order {n}: {len(rows)}/{len(rows)} points OK, {len(built["files"])} files, {max(1, round(built["seconds"]))} sec.'
                    + ('' if shown else ' Check picture raledu.') + f'\n' + ('Check picture, files' if shown else 'Files') + f', last message: anni client ki pampandi.{left}', f'/order {n} sent')


def _change(rec, rest, ctx):
    db, n = ctx.get('db_path'), rec['id']
    if not rest:
        return _say('Emi marchali kuda cheppandi.', f'/order {n} change <client words>')
    if rec['state'] in ('refused', 'stopped'):
        return _say(f'Order {n} aagindi.', '/orders')
    if not desk.ready_to_build(desk.read(rec)):
        return _answer(rec, rest, ctx)
    before = {r['n'] for r in desk.read(rec)['reqs'] if r['kind'] == 'other'}
    rec['changes'].append(desk.private(rest))
    order = desk.read(rec)
    unclear = [r for r in order['reqs'] if r['kind'] == 'other' and r['n'] not in before]
    rec['state'] = 'building'
    desk.save(rec, db, ctx.get('now'))
    count = len(rec['changes'])
    note = 'Marpu artham ayyindi.' if not unclear else f'Idi artham kaledu: "{unclear[0]["text"][:80]}". Client ni adagandi.'
    return _say(f'Order {n}: marpu {count}. {note}' + ('\nOka marpu matrame free ani cheppamu; idi extra.' if count > 1 and rec['sent'] else ''), f'/order {n} build')


def _points(rec, rest, ctx, key):
    n = rec['id']
    picked = [int(v) for v in re.findall(r'\d+', rest)]
    order = desk.read(rec)
    allowed = {r['n'] for r in order['reqs'] if key == 'skipped' or r['kind'] == 'other'}
    good = [p for p in picked if p in allowed]
    if not good:
        return _say(f'Order {n}: point number sari chudandi. ' + ('"ok" meere chudalsina points ki matrame.' if key == 'looked' else ''), f'/order {n} {"skip" if key == "skipped" else "ok"} <point number>')
    rec[key] = sorted(set(rec[key]) | set(good))
    desk.save(rec, ctx.get('db_path'), ctx.get('now'))
    return _say(f'Order {n}: point {", ".join(map(str, good))} ' + ('client tho matladi vadilesamu.' if key == 'skipped' else 'meeru chusi OK annaru.'), f'/order {n} build')


def _one(rec, verb, rest, ctx):
    import order_words
    db, now, n = ctx.get('db_path'), ctx.get('now'), rec['id']
    if verb == 'answer':
        return _answer(rec, rest, ctx)
    if verb == 'build':
        return _build(rec, rest, ctx)
    if verb == 'change':
        return _change(rec, rest, ctx)
    if verb in ('skip', 'ok'):
        return _points(rec, rest, ctx, 'skipped' if verb == 'skip' else 'looked')
    if verb == 'forget':
        desk.forget(n, db)
        return _say(f'Order {n}: robot daggara client data anta delete ayyindi.\nEe chat lo unna messages, files meere delete cheyandi.', '/orders')
    if verb in ('file', 'logo'):
        file_id, name = _attached(ctx)
        if not file_id:
            return _say('File ni attach chesi, caption lo idi rayandi.', f'/order {n} {verb}')
        rec[verb] = file_id
        if verb == 'file':
            rec['file_name'], rec['had_file'] = name, True
            with tempfile.TemporaryDirectory() as home:
                table, problem = _table(ctx, rec, home)
            if problem:
                return _say(f'Order {n}: {problem}', 'CSV leda XLSX file adagandi')
            order = desk.read(rec, table)
            note = f'File lo {len(table["columns"])} columns, {len(table["rows"])} rows. File save cheyaledu.'
        else:
            order, note = desk.read(rec), 'Logo vachindi.'
        if rec['state'] == 'asked' and desk.ready_to_build(order) and rec['answers']:
            rec['state'] = 'open'
        desk.save(rec, db, now)
        return _say(f'Order {n}: {note}', f'/order {n} build' if desk.ready_to_build(order) else _next(rec))
    order, _problem = _order(rec, ctx)
    if verb == 'show' or not verb:
        extra = '; '.join(p for p in (f'Price {_money(rec["agreed"], rec["sign"])}' if rec['agreed'] else '', f'marpulu {len(rec["changes"])}' if rec['changes'] else '') if p)
        return _say(_card(rec, order, extra), _next(rec))
    if verb == 'price':
        value, sign = _amount(rest)
        if not value:
            helper = desk.price_helper(order, auto.get('order_rate', 0, db)) if order['service'] else None
            return _say(f'Order {n} price idea (mee kosam matrame): {helper[0]}-{helper[1]}.' if helper else 'Mundu mee ganta rate cheppandi, price idea istanu.', f'/order {n} price <enta>' if helper else '/order rate <oka gantaku enta>')
        rec['agreed'], rec['sign'] = value, sign or rec['sign']
        desk.save(rec, db, now)
        if desk.ready_to_build(order):
            _to_client(ctx, order_words.offer(order, _money(value, rec['sign'])))
        return _say(f'Order {n} price: {_money(value, rec["sign"])}. Private ga untundi.', _next(rec))
    if verb == 'sent':
        if rec['state'] not in ('ready', 'sent'):
            return _say(f'Order {n} inka ready kaadu ({STATE[rec["state"]]}).', _next(rec))
        had_file = bool(rec['file'])
        rec.update(state='sent', sent=desk.moment(now).isoformat(), file='', file_name='')      # nothing of his own file stays after delivery
        desk.save(rec, db, now)
        return _say(f'Order {n}: client ki pampamu.' + (' Client file robot daggara ledu; chat lo unnadi meere delete cheyandi.' if had_file else ''), _next(rec))
    if verb == 'paid':
        value, sign = _amount(rest)
        if rec['state'] not in ('sent', 'ready', 'paid'):
            rec['got'], rec['sign'] = value or rec['got'], sign or rec['sign']      # paid before the work, as some sites do
            desk.save(rec, db, now)
            return _say(f'Order {n}: mundu payment note chesanu. Pani inka undi.', _next(rec))
        rec.update(state='paid', paid=rec['paid'] or desk.moment(now).isoformat(), got=value or rec['got'] or rec['agreed'], sign=sign or rec['sign'], file='', logo='')
        rec['thanked'] = _to_client(ctx, order_words.thanks(order))
        desk.save(rec, db, now)
        return _say(f'Order {n}: payment vachindi. Paina thank you message pampandi.\nClient data {desk.KEEP_DAYS} rojula tarvata delete avutundi.', '/orders')
    if verb == 'stop':
        rec['state'] = 'stopped'
        desk.save(rec, db, now)
        return _say(f'Order {n} aapesamu. Data {desk.KEEP_DAYS} rojula tarvata pothundi.', f'ippude delete cheyali ante /order {n} forget')
    if verb == 'refund':
        _to_client(ctx, order_words.refund(order))
        rec.update(state='stopped', got=0)
        desk.save(rec, db, now)
        return _say(f'Order {n}: dabbulu meere aa site lo venakki ivvandi. Paina message tarvata pampandi.', f'ichaka /order {n} forget')
    if verb == 'thanks':
        rec['thanked'] = _to_client(ctx, order_words.thanks(order))
        desk.save(rec, db, now)
        return _say(f'Order {n}: paina message client ki pampandi.', '/orders')
    if verb == 'offer':
        if not desk.ready_to_build(order):
            return _say(f'Order {n}: offer ki mundu client answers kavali.', _next(rec))
        _to_client(ctx, order_words.offer(order, _money(rec['agreed'], rec['sign'])))
    else:
        _to_client(ctx, {'nudge': order_words.nudge, 'late': order_words.late, 'unhappy': order_words.unhappy}[verb](order))
        rec['reminded'][{'nudge': 'answer'}.get(verb, verb)] = desk.moment(now).isoformat()
        desk.save(rec, db, now, touch=False)
    return _say(f'Order {n}: paina message client ki pampandi.', _next(rec))


def _list(ctx):
    rows = desk.every(ctx.get('db_path'))
    if not rows:
        return _say('Custom orders inka levu.', '/order <client message>')
    first = ('ready', 'building', 'open', 'asked', 'sent', 'paid', 'stopped', 'refused')
    rows.sort(key=lambda r: (first.index(r['state']), r['id']))
    names = [f'{r["id"]} {KIND[r.get("kind") or r["service"]]}: {STATE[r["state"]]}' for r in rows]
    lines = names[:3] if len(names) > 4 else names[:4]
    if len(names) > 4:
        lines.append('Inka: ' + '; '.join(f'{r["id"]} {STATE[r["state"]].split(",")[0]}' for r in rows[3:15]))
    return _say('\n'.join(lines), _next(rows[0]))


def _numbers(ctx):
    found = desk.numbers(ctx.get('db_path'))
    if not found:
        return _say('Custom orders numbers inka levu.', '/order <client message>')
    total = lambda sums: ' + '.join(_money(v, s) for s, v in sums.items()) or '0'
    lines = [f'{KIND.get(k, k)}: {v["orders"]} orders, {v["paid"]} paid, robot time {v["seconds"] / 60:.1f} min, marpulu {v["changes"]}, matladindi {total(v["agreed"])}, vachindi {total(v["got"])}' for k, v in found.items()]
    return _say('\n'.join(lines[:4]), '/orders')


def _setting(word, rest, ctx):
    db = ctx.get('db_path')
    if word == 'link':
        if rest.lower() in ('off', 'delete', 'remove'):
            auto.put('order_link', '', db)
            return _say('Link teesesanu. "Made for you" page ika publish avvadu.', '/order link <mee gig address>')
        parts = urlparse(rest.split()[0]) if rest else urlparse('')
        if parts.scheme != 'https' or not re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z]{2,}', parts.hostname or '') or parts.username or re.search(r'["\'<>\s]', rest):
            return _say('https tho start ayye oka address ivvandi.', '/order link https://...')
        auto.put('order_link', rest.split()[0], db)
        return _say('Link save ayyindi. "Made for you" page button idi vadutundi, next website update lo vastundi.', '/orders')
    if word == 'rate':
        value, _sign = _amount(rest)
        if not value:
            return _say('Oka gantaku enta kavalo number ivvandi.', '/order rate <number>')
        auto.put('order_rate', value, db)
        return _say('Rate save ayyindi. Meeku matrame kanipistundi.', '/orders')
    if rest.lower() in ('on', 'off'):
        auto.put('order_ai', rest.lower() == 'on', db)
    return _say('Free AI helper: ' + ('ON. Client words nundi columns matrame vetukutundi; e-mail, phone pampadu.' if auto.get('order_ai', False, db) else 'OFF. Rules tho ne pani jarugutundi.'), '/order ai on leda off')


def handle(text, ctx):
    # Client texts leave through the plain sender: the owner's wording filter would put Telugu words and 'Next:' into them.
    return _reply(text, dict(ctx, to_client=ctx.get('send_text')))


@owner_reply
def _reply(text, ctx):
    raw = str(text or '').strip()
    found = re.match(r'(?is)^/(orders?)(?:@\w+)?(?=\s|$)\s*(.*)$', raw)
    if not found or not _owner(ctx):
        return None
    word, rest = found[1].lower(), found[2].strip()
    if re.fullmatch(r'(?i)numbers?|count|money', rest):
        return _numbers(ctx)
    if word == 'orders' or rest.lower() == 'list':
        return _list(ctx)
    if not rest and not _attached(ctx)[0]:
        return _say('Client message ni /order tarvata paste cheyandi.\nReply, files, check anni nenu istanu; pampedi meere.', '/order <client message>')
    setting = re.match(r'(?is)^(link|rate|ai)(?:\s+(\S+.*))?$', rest)
    if setting and (len(rest.split()) <= 3):
        return _setting(setting[1].lower(), (setting[2] or '').strip(), ctx)
    known = re.match(rf'(?is)^#?(\d+)(?:\s+({VERBS})\b\s*(.*))?$', rest)
    if known:
        rec = desk.get(int(known[1]), ctx.get('db_path'))
        if not rec:
            return _say(f'Order {known[1]} ledu.', '/orders')
        return _one(rec, (known[2] or '').lower(), (known[3] or '').strip(), ctx)
    return _new(rest, ctx)
