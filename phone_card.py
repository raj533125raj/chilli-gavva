"""phone_card.py - finished answers for the alarm clock (Cloudflare), so that a question is answered in seconds and not after the next run.

After every robot run the answers of the commands in READ are made with the robot's own code and sent to the owner's private store at the
alarm clock (docs/Y3-HANDOFF-instant-worker.patch). There only a whole known word or command gets such an answer, with the time it was made.
Nothing in READ changes anything (tests/test_y3_instant.py checks that); a text with money of the owner never leaves the robot this way.
"""
import datetime as dt
import json
import re
import time

READ = ('/status', '/sales', '/listed', '/list', '/week', '/health', '/system', '/autolist', '/ready', '/packs', '/orders', '/more', '/setup', '/accounts', '/doctor', '/logs', '/team', '/teams',
        '/site', '/traffic', '/pinterest', '/channel', '/youtube', '/shorts', '/instagram', '/weekpack', '/google', '/next', '/ideas', '/trends', '/reviews', '/samples', '/books', '/partners', '/todo',
        '/fixes', '/hidden', '/shoppage', '/settings', '/autoapprove', '/instant', '/voice', '/rules', '/cubes', '/ops', '/dbcare', '/keep', '/refund', '/newyear', '/apps', '/yearplanners', '/rd', '/help')
LIMIT, BUDGET, PAGES = 180_000, 4.0, 5
PRESS = re.compile(r'pc:(/[a-z_]{2,30}):(\d)')
LATER = 'phone_card_at'


def _answer(command, db_path):
    """(pages, buttons) of one command, or None when it does not fit into plain cards."""
    import phone_edge
    import telegram_inbox as inbox
    sent = []
    before = phone_edge.current()
    phone_edge.begin(command, lambda text, buttons, keyboard: sent.append((text, buttons, keyboard)) or True, db_path)
    answer = phone_edge.current()
    try:
        cmd, ids = inbox.parse_command(command)
        if command == '/sales':                           # the count only: the report with his money stays in the robot
            import sales_question
            answer.text(str(sales_question.reply(db_path, dt.datetime.now(dt.timezone.utc))['text']))
            return _pages(answer, command)
        if command == '/help':
            answer.shown.append(inbox._help_page())
            return [str(answer.shown[0])], None
        if cmd and cmd not in ('rules', 'cubes'):
            answer.text(inbox.handle_command(cmd, ids, db_path))
        else:
            found, reply = inbox.call_plugins(command, 'unused', inbox_owner(), db_path=db_path)
            if not found or not isinstance(reply, dict):
                return None
            if reply.get('text'):
                answer.text(reply['text'], None, reply.get('keyboard'))
        if sent and not answer.texts:                     # parts that write texts of their own shape (phone_edge.COPY)
            if any(keyboard is not None or buttons for _t, buttons, keyboard in sent) or len(sent) > 1:
                return None
            answer.texts = [(sent[0][0], None)]
        return _pages(answer, command)
    finally:
        phone_edge._NOW.set(before)


def inbox_owner():
    import os
    return os.environ.get('TELEGRAM_CHAT_ID', '').strip()


def _pages(answer, command):
    import phone_easy
    import phone_edge
    import phone_family
    from owner_private import OwnerPrivateText
    import telegram_inbox as inbox
    texts = [text for text, _keyboard in answer.texts]
    if not texts or any(isinstance(text, OwnerPrivateText) for text in texts) or any(keyboard is not None for _t, keyboard in answer.texts):
        return None                                       # private money, or keys that need the live robot
    lines, step = [], ''
    for text in texts:
        body, found = phone_edge.split(text)
        step, lines = found or step, lines + [line for line in body if line not in lines]
    step, lines, pages = step or 'Next: /today', phone_edge.known_first(lines), []
    while lines and len(pages) < PAGES:
        first, lines = phone_edge.page(lines)
        pages.append(phone_easy.say(inbox._scrub_outgoing(phone_edge.fix_next('\n'.join(first + [step]), answer))))
    return pages, phone_family.buttons(command)


def words():
    """{what he types: command} for everything that is answered from the card."""
    import phone_words
    out = {command: command for command in READ}
    for word in phone_words.table():
        meant = phone_words.route(word)
        if isinstance(meant, str) and meant in READ:
            out[word] = meant
    return out


def build(db_path=None, now=None, budget=BUDGET):
    now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    until, answers = time.monotonic() + budget, {}
    for command in READ:
        if time.monotonic() > until:                      # the others are asked from the robot as before
            break
        try:
            found = _answer(command, db_path)
        except Exception as exc:
            print(f'phone card {command} skipped: {type(exc).__name__}', flush=True)
            continue
        if found and found[0]:
            answers[command] = {'p': [page[:1400] for page in found[0]], 'b': [[label, data] for row in found[1] or () for label, data in row]}
    return {'version': 1, 'last_run': now.isoformat(timespec='seconds'), 'answers': answers, 'words': {w: c for w, c in words().items() if c in answers and len(w) <= 60}}


def publish(db_path=None, now=None, call=None):
    """Send the card once per run; '' when the alarm clock is not set up, 'ok', or 'old' when it does not know this address yet."""
    import always_on
    if call is None and not all(always_on.settings()):
        return ''
    card = build(db_path, now)
    if len(json.dumps(card, ensure_ascii=False).encode()) > LIMIT:
        return 'big'
    reply = (call or always_on.call)('/phone-card', card)
    return 'ok' if isinstance(reply, dict) and reply.get('ok') is True else 'old'


def pressed(data):
    """(command, page) of a button under a card answer that reached the robot instead of the alarm clock."""
    match = PRESS.fullmatch(str(data or ''))
    return (match.group(1), int(match.group(2))) if match and match.group(1) in READ else None
