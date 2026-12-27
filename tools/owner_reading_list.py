"""V5-G-1: every text the owner can get, in one list to read, the hardest first.

    python3 tools/owner_reading_list.py [N]      # the N hardest (default 80)

Two sources: the real answers of all commands in an empty and in a running shop (temporary database, nothing is sent), and the reply
sentences written in the code. The marks are a reading aid, not a law; tests/test_v5_words.py holds the rules that must stay true."""
import ast
import datetime as dt
import glob
import os
import re
import sys
import tempfile
from pathlib import Path

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OFFICE = re.compile(r'\b(?:status|configured?|configuration|update[sd]?|summary|report|details?|settings?|sellability|similarity|schema|pipeline|provider|retry|'
                    r'retries|council|gate|scrubbed|snapshot|threshold|metadata|verification|permission|token|digest|queue|export|payload|timeout|'
                    r'eligible|threshold|category|keywords?|proposal|approval|automation|optional|manual|available|generated?|invalid|missing|required)\b', re.I)
CODE = re.compile(r'\b\w+_\w+\b|\b\w+\.(?:py|json|db|yml|md)\b|\{[^}]*\}|\b(?:None|True|False|null)\b')
NOW = dt.datetime(2026, 12, 28, 6, tzinfo=dt.timezone.utc)
CALM = ('/pause', '/resume', '/undo', '/forget', '/reportpdf', '/dashboard', '/calendar')   # they change something or write a file


def hard(text):
    """Marks for one answer: more = harder to read on a phone."""
    import owner_lines_check
    lines = [x for x in str(text).split('\n') if x.strip()]
    marks = 3 * max(0, len(lines) - 5) + sum(max(0, len(x) - 110) // 30 for x in lines)
    marks += 2 * len({w.lower() for w in OFFICE.findall(text)}) + 3 * len(CODE.findall(text)) + 4 * len(owner_lines_check.problems(text))
    return marks + 2 * abs(sum(x.startswith('Next:') for x in lines) - 1)


def answers(db, owner='4242', extra=()):
    """{command: answer} from the real command handlers."""
    import telegram_inbox as inbox
    import tg_menu
    found = {}
    plugins = sorted(inbox.discover_plugins(), key=lambda p: -int(getattr(p, 'PRIORITY', 0) or 0))
    for command in [r['cmd'] for r in tg_menu.collect_all_commands() if r['cmd'] not in CALM] + list(extra):
        kept = []
        ctx = {'chat_id': owner, 'db_path': db, 'now': NOW, 'products_dir': str(Path(db).parent), 'send_text': lambda t, keyboard=None, **k: kept.append(str(t)) or True}
        for name in ('send_photo', 'send_document', 'send_video'):
            ctx[name] = lambda path, caption='', **k: kept.append(str(caption)) or True
        ctx['send_media_group'] = lambda paths, caption='', **k: kept.append(str(caption)) or True
        try:
            cmd, ids = inbox.parse_command(command)
            builtin = cmd in ('list', 'packs', 'marketing', 'status', 'pipeline', 'week', 'doctor', 'rules', 'errors')
            if builtin:
                reply = {'text': inbox.handle_command(cmd, ids, db)}
            else:                                                  # tg_menu's guess only when nobody else answers (as the inbox does)
                reply = guess = None
                for plugin in plugins:
                    reply = plugin.handle(command, ctx)
                    if plugin.__name__ == 'tg_menu' and 'kaaledu:' in str(reply):
                        reply, guess = None, reply
                    if reply is not None:
                        break
                reply = reply if reply is not None else guess
        except Exception as exc:
            found[command] = f'BROKEN {type(exc).__name__}'
            continue
        text = reply if isinstance(reply, str) else (reply or {}).get('text') or ''
        found[command] = '\n'.join([*kept, text]).strip()
    return found


def written():
    """[(file:line, text)] reply sentences in the code."""
    import owner_lines_check
    out = []
    for path in sorted(glob.glob(str(ROOT / 'tg_*.py')) + [str(ROOT / n) for n in ('telegram_inbox.py', 'phone_base.py', 'phone_office.py', 'phone_crash.py', 'phone_drafts.py', 'phone_status.py', 'phone_packs.py', 'owner_setup.py', 'owner_todo.py', 'golive.py', 'owner_talk.py')]):
        try:
            tree = ast.parse(Path(path).read_text(encoding='utf-8'))
        except SyntaxError:
            continue
        seen = set()
        for line, text in owner_lines_check._owner_strings(tree):
            if text.strip() and text not in seen and len(text) > 12:
                seen.add(text)
                out.append((f'{Path(path).name}:{line}', text))
    return out


def running_shop(db):
    import gumroad_autolist as auto
    auto.put('enabled', True, db)
    auto.put('probe', {'ok': True}, db)
    with auto.connect(db) as conn:
        conn.execute("INSERT INTO gumroad_attempts VALUES(1,1,'2026-12-20','listed','p1','https://gumroad.com/l/p1','sheets','Budget Pack')")


def collect():
    """[(marks, where, text)], hardest first."""
    import guardrails
    rows = {}
    before = os.environ.get('TELEGRAM_CHAT_ID')
    os.environ['TELEGRAM_CHAT_ID'] = '4242'
    try:
        for name, prepare in (('new', None), ('shop', running_shop)):
            with tempfile.TemporaryDirectory(prefix='reading-') as temp:
                db = str(Path(temp) / 'robot.db')
                guardrails.connect(db).close()
                if prepare:
                    prepare(db)
                for command, text in answers(db).items():
                    if text and text not in {t for _w, t in rows.items()}:
                        rows[f'{command} ({name})'] = text
    finally:
        os.environ.pop('TELEGRAM_CHAT_ID', None) if before is None else os.environ.update(TELEGRAM_CHAT_ID=before)
    rows.update(dict(written()))
    return sorted(((hard(t), w, t) for w, t in rows.items()), key=lambda r: (-r[0], r[1]))


def main():
    most = int(sys.argv[1]) if len(sys.argv) > 1 else 80
    rows = collect()
    for marks, where, text in rows[:most]:
        print(f'== {marks} · {where}\n{text[:900]}')
    print(f'{len(rows)} texts; marks 8 or more: {sum(m >= 8 for m, _w, _t in rows)}')


if __name__ == '__main__':
    main()
