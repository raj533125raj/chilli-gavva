"""Lead push147 (owner 3 January 2027: "not only automatic posting, look at the channel like a professional and improve it").

Once a day the channel's own public page (t.me/s/<name>) is read: followers, and views and reactions of our last posts. What people liked
goes out more often; every fifth post tries something else, so that a new subject gets its chance. On Sunday the owner hears the result in
five lines. Only what Telegram shows to everybody is read, nothing about single people. No number is said before there are enough posts.
"""
import datetime as dt
import re

WEIGHT = 10        # one reaction counts like ten views: it needs a finger, a view does not
ENOUGH, EACH = 12, 3      # posts in all, and posts of one subject, before the numbers may decide anything
SHARE = 'Friends ki pampu'


def connect(db_path=None):
    import meme_store
    conn = meme_store.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS meme_results (post INTEGER PRIMARY KEY, kind TEXT, part TEXT, ts TEXT, views INTEGER, liked INTEGER)')
    conn.execute('CREATE TABLE IF NOT EXISTS meme_followers (day TEXT PRIMARY KEY, n INTEGER)')
    return conn


def number(text):
    """'1.28K' -> 1280, '3.2M' -> 3200000, '12 345' -> 12345."""
    found = re.match(r'([\d.,\s]+)([KM]?)', str(text).strip())
    if not found or not re.search(r'\d', found[1]):
        return 0
    if found[2]:
        return round(float(found[1].strip().replace(',', '.')) * {'K': 1000, 'M': 1000000}[found[2]])
    return int(re.sub(r'\D', '', found[1]))


def read(page, name):
    """The public page -> (followers, {post number: (views, reactions)})."""
    page = str(page)
    head = re.search(r'class="tgme_header_counter">([^<]*)<', page)
    posts = {}
    for piece in re.split(r'(?=data-post=")', page)[1:]:
        known = re.match(r'data-post="([^"/]+)/(\d+)"', piece)
        seen = re.search(r'class="tgme_widget_message_views">([^<]+)<', piece)
        if not known or known[1].lower() != name.lstrip('@').lower() or not seen:
            continue
        liked = 0
        for part in re.split(r'<span class="tgme_reaction[ "]', piece)[1:]:
            count = re.findall(r'\d[\d.]*[KM]?', re.sub(r'<[^>]*>', ' ', '<' + part.split('</div>')[0]))
            liked += number(count[-1]) if count else 0
        posts[int(known[2])] = (number(seen[1]), liked)
    return (number(head[1]) if head else None), posts


def button(channel):
    """Under every meme: one tap sends the channel to a friend. The only growth a bot may cause by itself: people share by their own will."""
    return {'inline_keyboard': [[{'text': SHARE, 'url': 'https://t.me/share/url?url=https://t.me/' + channel.lstrip('@')}]]}


def posted(post, sha, now=None, db_path=None):
    """Remember which post was which subject. post is Telegram's number; True (an old way of sending) has none."""
    import meme_channel
    import meme_store
    import notification_hours
    if not isinstance(post, int) or isinstance(post, bool):
        return
    with connect(db_path) as conn:
        kind = conn.execute('SELECT kind FROM meme_looks WHERE sha=?', (sha,)).fetchone()
        conn.execute('INSERT OR REPLACE INTO meme_results VALUES(?,?,?,?,0,0)', (post, kind[0] if kind else 'other',
                     meme_store.part_of_day(notification_hours.local_now(now).hour), meme_channel._stamp(now)))


def daily(db_path=None, now=None, fetch=None):
    """Read the page once a day. Returns True when it was read."""
    import meme_channel
    import notification_hours
    name, local = meme_channel.channel(db_path), notification_hours.local_now(now)
    today = local.date().isoformat()
    if not name or meme_channel.get('coach_day', '', db_path) == today:
        return False
    if fetch is None:
        import guardrails
        if guardrails._TEST_DATABASE is not None:
            return False
        import live_check
        fetch = live_check.http_get
    meme_channel.put('coach_day', today, db_path)
    try:
        status, _kind, body = fetch('https://t.me/s/' + name.lstrip('@'))
    except OSError:
        return False            # the line was down: tomorrow again; the memes go out without it
    if status != 200:
        return False
    followers, posts = read(body.decode('utf-8', 'replace'), name)
    meme_channel.put('coach_sees', followers is not None, db_path)
    if followers is None:
        return False
    old = (local.date() - dt.timedelta(days=90)).isoformat()
    with connect(db_path) as conn:
        conn.execute('INSERT OR REPLACE INTO meme_followers VALUES(?,?)', (today, followers))
        conn.executemany('UPDATE meme_results SET views=?, liked=? WHERE post=?', [(v, r, p) for p, (v, r) in posts.items()])
        conn.execute('DELETE FROM meme_followers WHERE day<?', (old,))
        conn.execute('DELETE FROM meme_results WHERE ts<?', (old,))
    if local.weekday() == 6:
        import message_diet
        message_diet.enqueue(text(db_path, now), db_path, now, group='robot')
    return True


def averages(column, db_path=None, now=None):
    """[(name, average, posts)] best first; only posts older than a day, only names with enough posts, [] before there are enough in all."""
    import meme_channel
    day_ago = meme_channel._stamp((now or dt.datetime.now(dt.timezone.utc)) - dt.timedelta(days=1))
    with connect(db_path) as conn:
        rows = conn.execute(f"SELECT {'part' if column == 'part' else 'kind'}, AVG(views+{WEIGHT}*liked), COUNT(*) FROM meme_results "
                            'WHERE ts<? AND views>0 GROUP BY 1', (day_ago,)).fetchall()
    if sum(r[2] for r in rows) < ENOUGH:
        return []
    return sorted((r for r in rows if r[2] >= EACH), key=lambda r: (-r[1], r[0]))


def liking(db_path=None, now=None):
    """{subject: place}, 0 = liked most; empty when it is too early or when this post is the one that tries something else."""
    with connect(db_path) as conn:
        count = conn.execute('SELECT COUNT(*) FROM meme_results').fetchone()[0]
    return {} if count % 5 == 4 else {kind: place for place, (kind, _avg, _n) in enumerate(averages('kind', db_path, now))}


def text(db_path=None, now=None):
    import meme_channel
    with connect(db_path) as conn:
        days = conn.execute('SELECT n FROM meme_followers ORDER BY day DESC LIMIT 8').fetchall()
        count, views, liked = conn.execute('SELECT COUNT(*), COALESCE(SUM(views),0), COALESCE(SUM(liked),0) FROM meme_results').fetchone()
    if not days:
        why = ('Channel private ga undi leda peru tappu; public channel aithe ne lekka chudagalanu.'
               if meme_channel.get('coach_sees', None, db_path) is False else 'Inka chadavaledu; rojuki okasari chustanu.')
        return f'Meme channel lekka: {why}\nNext: /memes status'
    grew = days[0][0] - days[-1][0]
    lines = [f'Meme channel: {days[0][0]} followers ({grew:+d} ee vaaram). {count} posts, {views} views, {liked} reactions.']
    kinds, parts = averages('kind', db_path, now), averages('part', db_path, now)
    if kinds:
        lines.append(f'Baaga nachindi: {kinds[0][0]}. Takkuva nachindi: {kinds[-1][0]}. Nachinavi ekkuva pedutunna.' if len(kinds) > 1 else f'Baaga nachindi: {kinds[0][0]}.')
    else:
        lines.append(f'Inka tondara: kaneesam {ENOUGH} posts ayyaka edi nachindo cheptanu.')
    if len(parts) > 1:
        lines.append(f'Manchi time: {parts[0][0]}.')
    if count >= ENOUGH and not liked:
        lines.append('Reactions okati kuda ledu: channel settings lo Reactions ON undo chudandi.')
    elif grew <= 0 and len(days) > 6:
        lines.append('Followers peragaledu: vere channel tho okari post okaru pettukovadam try cheyandi.')
    return '\n'.join(lines + ['Next: /memes status'])
