"""Lead push146 (owner 2 January 2027): thousands of his memes. Telegram itself is the store.

A photo he sends to the bot stays on Telegram; the robot keeps only its file_id (core.telegram.org/bots/faq: "file_ids can be treated as
persistent") and sends it on by that id. Nothing is saved in git or in the product archive, so there is no limit on how many wait.
An AI that sees (Gemini, free) then looks at a few every run and writes down what each one is about, which part of the day suits it, and
whether it must wait for the owner: hate, a child, a private person, nudity. Owner 3 January 2027: his readers are all grown-ups, so politics,
cinema, religion without insult and adult jokes go out by themselves.
"""
import json
import os
import re

KINDS = ('work', 'study', 'family', 'friends', 'love', 'food', 'cinema', 'cricket', 'money', 'festival', 'animals', 'daily', 'other')
TIMES = ('morning', 'noon', 'evening', 'night', 'any')
RISKS = ('none', 'hate', 'child', 'private person', 'nudity')
LOOKS = 6                       # pictures per robot run: 48 runs a day = up to 288, inside the free daily calls
ASK = ('This picture is a meme for a public channel. Answer with one JSON object only: {"kind": one of ' + ', '.join(KINDS) +
       '; "when": one of ' + ', '.join(TIMES) + ' (the part of the day when people enjoy it most); "risk": one of ' + ', '.join(RISKS) +
       ' (hate = insults a religion, caste, region or community, or calls for violence; child = a real child is shown or joked about; private person = a '
       'real person who is not publicly known; jokes about politics, cinema or adult life are none); "about": at most 8 English words}.')


def connect(db_path=None):
    import meme_channel
    conn = meme_channel.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS meme_looks (sha TEXT PRIMARY KEY, kind TEXT, at TEXT, risk TEXT, about TEXT)")
    return conn


def keep(photo, db_path=None, now=None):
    """One photo of a Telegram message -> 'added' | 'duplicate'."""
    import meme_channel
    key = 'tg:' + str(photo.get('file_unique_id') or photo['file_id'])
    with connect(db_path) as conn:
        if conn.execute('SELECT 1 FROM meme_queue WHERE sha=?', (key,)).fetchone():
            return 'duplicate'
        conn.execute('INSERT INTO meme_queue(sha,file,bytes,added_ts,state,posted_ts,channel) VALUES(?,?,0,?,?,?,?)',
                     (key, 'tg:' + photo['file_id'], meme_channel._stamp(now), 'waiting', '', ''))
    return 'added'


def quiet_reply(result, db_path=None):
    """A thousand photos never make a thousand answers: the first one and then every 50th is counted aloud."""
    import meme_channel
    waiting = meme_channel.counts(db_path)['waiting']
    if result == 'added' and waiting != 1 and waiting % 50:
        return {'handled': True}
    return {'text': meme_channel.add_reply(result, db_path) + '\nNext: /memes status chudandi.'} if result == 'added' else {'handled': True}


def send(token, target, place, caption=''):
    """A stored meme by its file_id; an old one from its file."""
    import telegram_inbox
    if not place.startswith('tg:'):
        return telegram_inbox.send_photo(token, target, place, caption=caption)
    import meme_coach
    result = telegram_inbox._call(token, 'sendPhoto', {'chat_id': str(target), 'photo': place[3:], 'reply_markup': meme_coach.button(str(target))})
    if not isinstance(result, dict) or result.get('ok') is not True:
        return False
    return (result.get('result') or {}).get('message_id') or True             # the number of the post: meme_coach counts its views


def read_answer(text):
    """{'kind','at','risk','about'} or None when the AI did not answer in the asked form."""
    found = re.search(r'\{.*\}', str(text or ''), re.S)
    try:
        said = json.loads(found[0]) if found else {}
    except ValueError:
        return None
    kind, at, risk = (str(said.get(k) or '').strip().lower() for k in ('kind', 'when', 'risk'))
    if at not in TIMES or risk not in RISKS:
        return None
    return {'kind': kind if kind in KINDS else 'other', 'at': at, 'risk': risk, 'about': ' '.join(str(said.get('about') or '').split())[:80]}


def look(db_path=None, fetch=None, see=None, limit=LOOKS):
    """Look at a few new ones. fetch(file_id) -> bytes or None, see(bytes) -> text or None. Returns how many were understood."""
    if fetch is None:
        token = os.environ.get('TELEGRAM_BOT_TOKEN', '')
        if not token or os.environ.get('CHILLI_TEST') == '1':
            return 0
        import llm_router
        import media_brain
        fetch = lambda file_id: media_brain.download_telegram_file(token, file_id)[0]
        see = lambda data: llm_router.chat_vision(data, 'image/jpeg', ASK, db_path=db_path)
    with connect(db_path) as conn:
        rows = conn.execute("SELECT q.sha, q.file FROM meme_queue q LEFT JOIN meme_looks k ON k.sha=q.sha WHERE q.state='waiting' "
                            "AND q.file LIKE 'tg:%' AND k.sha IS NULL ORDER BY q.added_ts, q.rowid LIMIT ?", (limit,)).fetchall()
    done = 0
    with connect(db_path) as conn:                            # what was posted long ago needs no note; the last one says what not to repeat
        conn.execute("DELETE FROM meme_looks WHERE sha IN (SELECT sha FROM meme_queue WHERE state='posted' AND posted_ts<(SELECT MAX(posted_ts) FROM meme_queue))")
    for key, place in rows:
        data = fetch(place[3:])
        seen = read_answer(see(data)) if data else None
        if not seen:
            break                                             # the AI or the line is away: the same one again in the next run
        with connect(db_path) as conn:
            conn.execute('INSERT OR REPLACE INTO meme_looks VALUES(?,?,?,?,?)', (key, seen['kind'], seen['at'], seen['risk'], seen['about']))
            if seen['risk'] != 'none':
                conn.execute("UPDATE meme_queue SET state='held' WHERE sha=?", (key,))
        done += 1
    return done


def part_of_day(hour):
    return 'morning' if hour < 11 else 'noon' if hour < 16 else 'evening' if hour < 20 else 'night'


def order(rows, hour, db_path=None, liked=None):
    """The waiting rows (sha, file), best first: looked at and right for this hour, another subject than the last post, what people
    liked more (liked: {subject: place}), oldest first.
    A picture from Telegram that nobody has looked at yet is never posted."""
    with connect(db_path) as conn:
        looks = {sha: (kind, at) for sha, kind, at in conn.execute('SELECT sha, kind, at FROM meme_looks')}
        last = conn.execute("SELECT k.kind FROM meme_queue q JOIN meme_looks k ON k.sha=q.sha WHERE q.state='posted' ORDER BY q.posted_ts DESC LIMIT 1").fetchone()
    now, last = part_of_day(hour), last[0] if last else ''
    able = [r for r in rows if not r[1].startswith('tg:') or r[0] in looks]
    fits = lambda r: {now: 0, 'any': 1}.get(looks.get(r[0], ('', 'any'))[1], 2)
    return sorted(able, key=lambda r: (fits(r), looks.get(r[0], ('',))[0] == last and last != '', (liked or {}).get(looks.get(r[0], ('',))[0], len(liked or {}) / 2)))


def release(db_path=None):
    """The owner says the held ones are fine: '/memes release'."""
    with connect(db_path) as conn:
        return conn.execute("UPDATE meme_queue SET state='waiting' WHERE state='held'").rowcount


def line(db_path=None):
    """One line for /memes status: what is inside."""
    with connect(db_path) as conn:
        kinds = conn.execute("SELECT k.kind, COUNT(*) FROM meme_queue q JOIN meme_looks k ON k.sha=q.sha WHERE q.state='waiting' "
                             "GROUP BY k.kind ORDER BY 2 DESC, 1 LIMIT 4").fetchall()
        held = conn.execute("SELECT COUNT(*) FROM meme_queue WHERE state='held'").fetchone()[0]
    said = 'AI chusinavi: ' + ', '.join(f'{k} {n}' for k, n in kinds) + '.' if kinds else ''
    return ' '.join(x for x in (said, f'Mee maata kosam aapinavi {held} (/memes release).' if held else '') if x)
