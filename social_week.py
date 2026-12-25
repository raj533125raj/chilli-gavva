"""U4-C: one sitting a week. Seven ready videos with their words, sent to the owner's own chat; the robot uploads nothing.

Each video comes with three texts, each in its own message so one long press copies it: title, description, tags.
One table (a picture) shows day, time and title of the whole week. Default OFF until /week on.
A run makes videos only for BUDGET seconds; the next run goes on with the ones that are left.
"""
import datetime as dt
import re
import tempfile
import time
from pathlib import Path

import gumroad_autolist as auto
import social_plan as plan

SWITCH, WANTED = 'social_week', 'social_week_wanted'
SIZE, BUDGET = 7, 200
TOPIC_WORDS = {'budget': r'budget|bill|expense|paycheck|saving', 'debt': r'debt|loan', 'calendar': r'planner|calendar|week',
               'habits': r'habit|routine|goal|clean', 'resume': r'resume|cv\b|job|interview', 'study': r'study|student|exam|school',
               'shop': r'invoice|shop|business|freelanc|order|bookkeep'}


def connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS social_week (no INTEGER PRIMARY KEY, day TEXT NOT NULL UNIQUE, entry INTEGER NOT NULL, pack INTEGER NOT NULL, '
                 "kind TEXT NOT NULL DEFAULT '', title TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'planned', "
                 'views INTEGER, reported INTEGER NOT NULL DEFAULT 0)')
    return conn


def is_on(db_path=None):
    return auto.get(SWITCH, False, db_path) is True


def rows(db_path=None, where='1=1', values=()):
    keys = ('no', 'day', 'entry', 'pack', 'kind', 'title', 'state', 'views')
    with connect(db_path) as conn:
        return [dict(zip(keys, r)) for r in conn.execute(f"SELECT {','.join(keys)} FROM social_week WHERE {where} ORDER BY no", values)]


def _set(no, db_path=None, **fields):
    names = ','.join(f'{k}=?' for k in fields)
    with connect(db_path) as conn:
        conn.execute(f'UPDATE social_week SET {names} WHERE no=?', (*fields.values(), int(no)))


def score(db_path=None):
    """{kind: middle number of views}, only when there are enough numbers: 6 videos, and 2 of every kind that is compared."""
    seen = {}
    for r in rows(db_path, 'views IS NOT NULL'):
        seen.setdefault(r['kind'], []).append(r['views'])
    if sum(map(len, seen.values())) < 6:
        return {}
    import statistics
    fair = {kind: statistics.median(v) for kind, v in seen.items() if len(v) >= 2}
    return fair if len(fair) >= 2 else {}


def winner(db_path=None):
    """The kind of video that is clearly seen more (half as much again as the next one), or ''."""
    ranked = sorted(score(db_path).items(), key=lambda x: -x[1])
    return ranked[0][0] if ranked and ranked[0][1] >= 1.5 * max(1, ranked[1][1]) else ''


def choose(day, used, last_topic='', db_path=None):
    """The plan's entry for this day; when it is used up, the first unused one with another topic.
    With a clear winner five of seven days show that kind, as long as there are videos of it."""
    best = winner(db_path)
    if best and day.weekday() not in (2, 6):
        near = plan.number_of(day)
        good = [n for n in range(1, plan.DAYS + 1) if n not in used and plan.PLAN[n - 1]['kind'] == best and plan.PLAN[n - 1]['topic'] != last_topic]
        if good:
            return min(good, key=lambda n: abs(n - near))
    number = plan.number_of(day)
    if 1 <= number <= plan.DAYS and number not in used and plan.PLAN[number - 1]['topic'] != last_topic:
        return number
    left = [n for n in range(1, plan.DAYS + 1) if n not in used]
    return next((n for n in left if plan.PLAN[n - 1]['topic'] != last_topic), None)


def plan_pack(db_path=None, now=None):
    """Write down the next seven days. Returns how many days were planned (0 = the thirty videos are used up)."""
    today = dt.date.fromisoformat(auto.local_day(now))
    old = rows(db_path)
    day = max([plan.START, today + dt.timedelta(days=1)] + [dt.date.fromisoformat(r['day']) + dt.timedelta(days=1) for r in old[-1:]])
    used, last = {r['entry'] for r in old}, plan.PLAN[old[-1]['entry'] - 1]['topic'] if old else ''
    pack, no, made = (old[-1]['pack'] if old else 0) + 1, old[-1]['no'] if old else 0, 0
    for step in range(SIZE):
        number = choose(day, used, last, db_path)
        if number is None:
            break
        row = plan.PLAN[number - 1]
        with connect(db_path) as conn:
            conn.execute('INSERT INTO social_week(no,day,entry,pack,kind,title) VALUES(?,?,?,?,?,?)',
                         (no + step + 1, day.isoformat(), number, pack, row['kind'], row['title']))
        used.add(number)
        last, day, made = row['topic'], day + dt.timedelta(days=1), made + 1
    return made


def finished(db_path=None):
    return len({r['entry'] for r in rows(db_path)}) >= plan.DAYS


def pack_due(db_path=None, now=None):
    """Is it time for a new week? The day before the last planned video at the latest."""
    old = rows(db_path)
    tomorrow = dt.date.fromisoformat(auto.local_day(now)) + dt.timedelta(days=1)
    return not finished(db_path) and (not old or dt.date.fromisoformat(old[-1]['day']) <= tomorrow)


def work_left(db_path=None, now=None):
    return bool(rows(db_path, "state='planned'")) or pack_due(db_path, now)


def due(db_path=None, now=None):
    """Asked by tg_shorts.due(): the workflow fetches the video tool only for a run that needs it."""
    return is_on(db_path) and work_left(db_path, now)


# ---- the words and the video of one day ----------------------------------------------------------

def site_live(db_path=None):
    import site_health
    return site_health.saved(db_path).get('state') == 'live'


def product(words, db_path=None, products_dir=None, now=None, workbook=False):
    """(aid, link, workbook path) of the first listed product whose name fits, or None."""
    import design_review
    import short_kinds
    import tg_shorts
    for aid, title in tg_shorts.products(db_path, products_dir, now):
        if not re.search(words, title, re.I):
            continue
        link = tg_shorts.link(aid, db_path)
        folder = design_review.pack_folder(aid, products_dir) if link else None
        path = short_kinds.workbook_of(folder) if folder and workbook else None
        if link and (path or not workbook):
            return aid, link, path
    return None


def _without_free(row):
    """The website is not reachable: nothing in the video or its words may promise a free page there."""
    keep = [s for s in re.split(r'(?<=[.!?])\s+', row['caption']) if 'free' not in s.lower()]
    return dict(row, title=re.sub(r'\s*\([^)]*free[^)]*\)', '', row['title'], flags=re.I), caption=' '.join(keep), end=plan.SAVE)


def prepare(item, db_path=None, products_dir=None, now=None):
    """Everything of one day: the clip, title, description and tags. A sheet day without a fitting product becomes its stand-in."""
    row, clip, link = plan.entry(item['entry']), None, ''
    if row['kind'] == 'sheet':
        found = product(row['show'], db_path, products_dir, now, workbook=True)
        try:
            clip, link = (plan.clip(row, found[2]), found[1]) if found else (None, '')
        except (OSError, ValueError, KeyError):
            clip = None                                      # this workbook cannot be shown as a video
        if clip is None:
            row = dict(row, **{k: v for k, v in row['other'].items() if k != 'other'})
    if clip is None:
        if site_live(db_path):
            import selltest_site
            link = plan.site_link(row['link'], item['entry'], selltest_site.base_url(db_path))
        else:
            row = _without_free(row)
            found = product(TOPIC_WORDS[row['topic']], db_path, products_dir, now)
            link = found[1] if found else ''
        clip = plan.clip(row)
    lines = [row['caption'], plan.MADE_UP if row['kind'] in ('page', 'before', 'sheet') else '', link]
    text = '\n'.join(line for line in lines if line) + '\n\n' + ' '.join(row['tags'])
    return dict(clip=clip, kind=row['kind'], title=row['title'], text=text, tags=', '.join(t.lstrip('#') for t in row['tags']), link=link)


def when(item):
    day = dt.date.fromisoformat(item['day'])
    return f"{day:%a} {day.day} {day:%b}", plan.TIMES[day.weekday()]


# ---- sending -------------------------------------------------------------------------------------

def senders(ctx=None):
    """{'video','text','photo'} to the owner's own chat, or None."""
    import tg_shorts
    if ctx and ctx.get('send_video'):
        return {'video': ctx['send_video'], 'text': ctx['send_text'], 'photo': ctx['send_photo']}
    found = tg_shorts._senders()
    if not found:
        return None
    import notify
    import telegram_inbox as inbox
    _ok, token, owner = notify._telegram_configured()
    return {'video': found[0], 'text': lambda text: inbox.send_text(token, owner, text),
            'photo': lambda path, caption='': inbox.send_photo(token, owner, path, caption=caption)}


def _ok(answer):
    return answer is not False and bool(answer)


def send_one(item, send, folder, tool, db_path=None, products_dir=None, now=None, make=None):
    """Make and send one video with its three texts. The state is written before the first message: a crash never sends it twice."""
    import short_kinds
    ready = prepare(item, db_path, products_dir, now)
    path = Path(folder) / f"{item['no']:02d}.mp4"
    (make or short_kinds.encode)(ready['clip'], path, tool)
    _set(item['no'], db_path, state='uncertain', kind=ready['kind'], title=ready['title'])
    day, hour = when(item)
    ok = _ok(send['video'](str(path), f"Video {item['no']} · {day} · {hour}\nKinda 3 messages: title, description, tags."))
    if ok:
        ok = all([_ok(send['text'](part)) for part in (ready['title'], ready['text'], ready['tags'])])
    _set(item['no'], db_path, state='sent' if ok else 'uncertain')
    path.unlink(missing_ok=True)
    return ok


def closing(pack, db_path=None):
    done = rows(db_path, 'pack=?', (pack,))
    sent, lost = [r for r in done if r['state'] == 'sent'], [r['no'] for r in done if r['state'] == 'uncertain']
    text = f'Ee vaaram video pack ready: {len(sent)} videos.\nVideo save cheyandi, title/description/tags copy chesi schedule cheyandi.\n'
    if lost:
        text += f"Video {', '.join(map(str, lost))} mee chat ki vachinda ledo robot ki teliyaledu.\nNext: /week send {lost[0]}"
    else:
        text += 'Ekkada nokkalo pictures lo: /week help\nNext: /week done (schedule chesaka)'
    return text


def deliver(send, tool, db_path=None, products_dir=None, now=None, make=None, clock=time.monotonic, budget=BUDGET):
    """Send planned videos until the time is used up. Returns the numbers that were sent in this run."""
    begin, sent, tried = clock(), [], 0
    with tempfile.TemporaryDirectory() as folder:
        while clock() - begin < budget:
            waiting = rows(db_path, "state='planned'")
            if not waiting:
                break
            item = waiting[0]
            pack = rows(db_path, 'pack=?', (item['pack'],))
            if not any(r['state'] in ('sent', 'uncertain', 'done') for r in pack):
                import social_art
                for r in pack:                               # the table shows the titles that are really sent
                    r['title'] = prepare(r, db_path, products_dir, now)['title']
                table = Path(folder) / 'week.png'
                social_art.week_table([dict(r, when=when(r)) for r in pack if r['state'] != 'skip'], table)
                send['photo'](str(table), 'Ee vaaram plan: roju, time, title.')
            tried += 1
            try:
                if send_one(item, send, folder, tool, db_path, products_dir, now, make):
                    sent.append(item['no'])
            except (OSError, ValueError, KeyError, RuntimeError):
                _set(item['no'], db_path, state='uncertain')
            if not rows(db_path, "state='planned' AND pack=?", (item['pack'],)):
                send['text'](closing(item['pack'], db_path))
    if tried:
        auto.put(WANTED, None, db_path)
    return sent


def by_itself(db_path=None):
    """V5-E-1: a pack is about 30 messages. With the card of the day ON it comes only when the owner presses "send" there."""
    if auto.get(WANTED, None, db_path):
        return True
    try:
        import today_card
        return is_on(db_path) and not today_card.is_on(db_path)
    except ImportError:
        return is_on(db_path)


def run(db_path=None, now=None, send=None, tool=None, products_dir=None, make=None):
    """Once per robot run (cowork_channel.robot_day)."""
    import guardrails
    import notification_hours
    from tools import short_video
    try:
        import youtube_upload
        youtube_upload.check_test(db_path, now)              # U4-E: 24 hours after the one test video
    except (OSError, ValueError, KeyError):
        pass
    if not guardrails.automation_allowed(db_path) or notification_hours.quiet(now) or not by_itself(db_path):
        return []
    tool = tool or short_video.ffmpeg_path(None)
    if not tool or not (work_left(db_path, now) if is_on(db_path) else rows(db_path, "state='planned'")):
        return []
    if send is None:
        send = senders() if guardrails._TEST_DATABASE is None else None
        if send is None:
            return []
    if not rows(db_path, "state='planned'"):
        plan_pack(db_path, now)
    return deliver(send, tool, db_path, products_dir, now, make)


def evening_line(db_path=None, now=None):
    with connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM social_week WHERE state='sent' AND reported=0").fetchone()[0]
    return f'Video pack: {count} kotha videos chat lo unnayi (schedule chesaka /week done)' if count else ''


def mark_reported(db_path=None):
    with connect(db_path) as conn:
        conn.execute("UPDATE social_week SET reported=1 WHERE state IN ('sent','done','skip')")
