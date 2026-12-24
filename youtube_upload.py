"""CXLD-2: upload a ready short video to YouTube through the official Data API v3 — only after the owner's
one-time OAuth setup (docs/YOUTUBE-STEPS.md) AND /youtube on. Default OFF; max 1 upload a day.

Secrets (GitHub Actions secrets, never in the repo or chat): YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET,
YOUTUBE_REFRESH_TOKEN (scope youtube.upload). An uncertain upload is never repeated.
Instagram has no free official upload for personal accounts here: its videos stay ready files the owner posts.

P4-E-1: the title and description pass the truth gate (cowork_gate: no promises, medical, money, private
data), the link is utm-tagged (selltest_site.tracked_link -> utm source 'video'), and every upload says it
was made with AI help (description line + status.containsSyntheticMedia). Owner steps: docs/YOUTUBE-STEPS.md.
"""
import datetime as dt
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import gumroad_autolist as auto

SWITCH = 'youtube_auto'
DAILY = 1
TOKEN_URL = 'https://oauth2.googleapis.com/token'
UPLOAD_URL = ('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status')
SECRETS = ('YOUTUBE_CLIENT_ID', 'YOUTUBE_CLIENT_SECRET', 'YOUTUBE_REFRESH_TOKEN')
MAX_BYTES = 256 * 1024 * 1024
AI_LINE = 'Made with AI help; the pages shown are the real files of this pack.'


class YouTubeError(Exception):
    def __init__(self, reason, status=None):
        super().__init__(reason)
        self.reason, self.status = reason, status


def configured(env=None):
    env = os.environ if env is None else env
    return all(env.get(name, '').strip() for name in SECRETS)


def is_on(db_path=None):
    return auto.get(SWITCH, False, db_path) is True


def set_on(on, db_path=None):
    auto.put(SWITCH, bool(on), db_path)
    return is_on(db_path)


class Client:
    def __init__(self, client_id, client_secret, refresh_token, opener=None):
        self._id, self._secret, self._refresh = client_id, client_secret, refresh_token
        self._open = opener or urllib.request.urlopen

    def _token(self):
        body = urllib.parse.urlencode({'client_id': self._id, 'client_secret': self._secret,
                                       'refresh_token': self._refresh, 'grant_type': 'refresh_token'}).encode()
        try:
            with self._open(urllib.request.Request(TOKEN_URL, data=body, method='POST'), timeout=30) as response:
                token = json.load(response).get('access_token')
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            raise YouTubeError('YouTube login (OAuth) sari ledu; docs/YOUTUBE-STEPS.md malli cheyandi', code) from None
        except (OSError, ValueError):
            raise YouTubeError('YouTube token response raaledu; next run lo try') from None
        if not isinstance(token, str) or not token:
            raise YouTubeError('YouTube token raaledu')
        return token

    def upload(self, video, title, description, tags=()):
        data = Path(video).read_bytes()
        token = self._token()
        meta = {'snippet': {'title': title, 'description': description, 'tags': list(tags)[:10], 'categoryId': '26'},
                'status': {'privacyStatus': 'public', 'selfDeclaredMadeForKids': False,
                           'containsSyntheticMedia': True}}   # P4-E-1: AI disclosure
        start = urllib.request.Request(UPLOAD_URL, data=json.dumps(meta).encode(), method='POST', headers={
            'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json; charset=UTF-8',
            'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(len(data))})
        try:
            with self._open(start, timeout=30) as response:
                location = response.headers.get('Location')
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            raise YouTubeError({403: 'YouTube upload permission/quota ledu (403)', 401: 'YouTube login expire (401)'}
                               .get(code, 'YouTube upload start kaaledu'), code) from None
        except OSError:
            raise YouTubeError('YouTube upload start confirm kaaledu') from None
        if not location or not location.startswith('https://www.googleapis.com/'):
            raise YouTubeError('YouTube upload link raaledu')
        put = urllib.request.Request(location, data=data, method='PUT', headers={
            'Authorization': 'Bearer ' + token, 'Content-Type': 'video/mp4'})
        try:
            # No retry: a timeout may already have created the video.
            with self._open(put, timeout=300) as response:
                result = json.load(response)
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            raise YouTubeError('YouTube video upload fail ayindi', code) from None
        except (OSError, ValueError):
            raise YouTubeError('YouTube upload result confirm kaaledu') from None
        video_id = result.get('id') if isinstance(result, dict) else None
        if not isinstance(video_id, str) or not video_id:
            raise YouTubeError('YouTube video ID raaledu')
        return video_id


TEST = 'youtube_test'        # U4-E: {'state': 'wait' | 'public' | 'locked', 'id': video id, 'at': ISO time, 'aid': product}
TEST_HOURS = 24
LOOK_URL = 'https://www.youtube.com/oembed?format=json&url='


def test_state(db_path=None):
    row = auto.get(TEST, {}, db_path)
    return row if isinstance(row, dict) else {}


def look(video_id, opener=None):
    """'public' | 'locked' | '' (no clear answer). Asks YouTube's public embed address like any visitor: no login, no extra permission."""
    page = 'https://www.youtube.com/watch?v=' + urllib.parse.quote(str(video_id), safe='')
    try:
        with (opener or urllib.request.urlopen)(urllib.request.Request(LOOK_URL + urllib.parse.quote(page, safe='')), timeout=20) as response:
            return 'public' if isinstance(json.load(response), dict) else ''
    except urllib.error.HTTPError as exc:
        code = exc.code
        exc.close()
        return 'locked' if code in (401, 403, 404) else ''
    except (OSError, ValueError):
        return ''


def check_test(db_path=None, now=None, opener=None):
    """Once per robot run: 24 hours after the ONE test video, is it public? The daily upload then waits for the owner's own yes."""
    row = test_state(db_path)
    if row.get('state') != 'wait' or (opener is None and auto.guardrails._TEST_DATABASE is not None):
        return ''
    now = now or dt.datetime.now(dt.timezone.utc)
    if now - dt.datetime.fromisoformat(row['at']) < dt.timedelta(hours=TEST_HOURS):
        return ''
    found = look(row['id'], opener)
    if not found:
        return ''
    auto.put(TEST, dict(row, state=found), db_path)
    set_on(False, db_path)
    import message_diet
    text = ('YouTube test video andariki kanipistondi ✅ Ippudu roju upload ON cheyochu.\nNext: /youtube on' if found == 'public' else
            'YouTube test video ni public ga chupinchadam ledu; robot upload OFF. Videos meere upload cheyandi.\nNext: /week on')
    message_diet.enqueue(text, db_path, now, group='post')
    return found


def _schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS youtube_uploads (aid INTEGER PRIMARY KEY, day TEXT NOT NULL, '
                 'state TEXT NOT NULL, video_id TEXT)')


def uploaded_today(db_path=None, now=None):
    with auto.connect(db_path) as conn:
        _schema(conn)
        return conn.execute("SELECT COUNT(*) FROM youtube_uploads WHERE day=?", (auto.local_day(now),)).fetchone()[0]


def state(aid, db_path=None):
    with auto.connect(db_path) as conn:
        _schema(conn)
        row = conn.execute('SELECT state,video_id FROM youtube_uploads WHERE aid=?', (int(aid),)).fetchone()
    return row


def truth_ok(text):
    """P4-E-1: one line passes the same truth gate as every Cowork / channel text (no raw links)."""
    import cowork_gate
    text = ' '.join(str(text or '').split())
    return bool(text) and not cowork_gate.sentence_problems(text) and 'http' not in text.lower()


def description(title, link, sample):
    import secret_guard
    import sell_ready
    if not truth_ok(title):
        raise YouTubeError('YouTube title truth check pass avvaledu')
    text = '\n'.join([title, 'A short look at the real pages of this digital pack.',
                      ('Free sample — ' if sample else 'Full version — ') + link,
                      'Personal use digital download.', AI_LINE])
    if sell_ready.check_money_text(text) or secret_guard.scan_text(text):
        raise YouTubeError('YouTube text safe kaadu')
    if not all(truth_ok(line) for line in text.splitlines() if 'http' not in line):
        raise YouTubeError('YouTube text truth check pass avvaledu')
    return text


def upload_short(aid, video, title, db_path=None, now=None, env=None, client=None):
    """Returns (state, detail) for the Captain's job book."""
    import cycle_safety
    import gumroad_samples
    import selltest_site
    import tg_listed
    env = os.environ if env is None else env
    if not is_on(db_path):
        return 'skipped', 'YouTube OFF (/youtube on)'
    if client is None and not configured(env):
        return 'skipped', 'YouTube setup ledu (docs/YOUTUBE-STEPS.md)'
    if not auto.guardrails.automation_allowed(db_path) or cycle_safety.paused(db_path):
        return 'skipped', 'robot paused'
    video = Path(video)
    if not video.is_file() or video.is_symlink() or video.stat().st_size > MAX_BYTES:
        return 'skipped', 'video file ledu'
    old = state(aid, db_path)
    if old and old[0] == 'uploaded':
        return 'done', 'uploaded ' + str(old[1])
    if old and old[0] in ('working', 'uncertain'):
        return 'skipped', 'mundu upload confirm kaaledu; repeat cheyanu'
    if test_state(db_path).get('state') == 'locked':
        return 'skipped', 'YouTube test video public kaadu; meere upload cheyandi'
    sample = gumroad_samples.lead_link(int(aid), db_path)
    row = tg_listed.get_listed(int(aid), db_path)
    if not row:
        return 'skipped', 'listed kaadu'
    try:
        link = selltest_site.tracked_link(sample or row['url'], 'youtube')
        text = description(title, link, bool(sample))
    except YouTubeError as exc:
        return 'skipped', exc.reason
    except ValueError:
        return 'skipped', 'YouTube link safe kaadu'

    with auto.connect(db_path) as conn:
        _schema(conn)
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT COUNT(*) FROM youtube_uploads WHERE day=?', (auto.local_day(now),)).fetchone()[0] >= DAILY:
            return 'skipped', 'ee roju 1 YouTube upload ayyindi'
        if test_state(db_path).get('state') == 'wait':
            return 'skipped', 'YouTube test video check avvali (24 gantalu)'
        conn.execute("INSERT OR REPLACE INTO youtube_uploads VALUES(?,?,'working',NULL)", (int(aid), auto.local_day(now)))
    client = client or Client(env['YOUTUBE_CLIENT_ID'], env['YOUTUBE_CLIENT_SECRET'], env['YOUTUBE_REFRESH_TOKEN'])
    try:
        video_id = client.upload(video, (title[:90] + ' #Shorts'), text, ('printable', 'digital download', 'organization'))
    except YouTubeError as exc:
        with auto.connect(db_path) as conn:
            conn.execute('UPDATE youtube_uploads SET state=? WHERE aid=?', ('failed' if exc.status else 'uncertain', int(aid)))
        return 'failed', exc.reason
    with auto.connect(db_path) as conn:
        conn.execute("UPDATE youtube_uploads SET state='uploaded',video_id=? WHERE aid=?", (video_id, int(aid)))
    import message_diet
    if test_state(db_path).get('state') != 'public':         # the first upload is the test: nothing more until it was read back
        at = (now or dt.datetime.now(dt.timezone.utc)).isoformat()
        auto.put(TEST, {'state': 'wait', 'id': video_id, 'at': at, 'aid': int(aid)}, db_path)
        message_diet.enqueue(f'YouTube ki okka test video pampanu. {TEST_HOURS} gantala tarvata public ga undo ledo chusta.\n'
                             f'https://youtube.com/shorts/{video_id}\nNext: /youtube', db_path, now, group='post')
        return 'done', 'uploaded ' + video_id
    message_diet.enqueue(f'YouTube Short upload chesanu ✅ Pack #{aid}\nhttps://youtube.com/shorts/{video_id}\nNext: /youtube',
                         db_path, now, group='post')
    return 'done', 'uploaded ' + video_id


STEPS = {   # secret name -> the ONE tap path that gives it (docs/YOUTUBE-STEPS.md has the direct links)
    'YOUTUBE_CLIENT_ID': 'Google Cloud → Clients → Create client → Web application; Client ID copy cheyandi.',
    'YOUTUBE_CLIENT_SECRET': 'Google Cloud → Clients → mee client → Client secret copy cheyandi.',
    'YOUTUBE_REFRESH_TOKEN': 'OAuth Playground → Authorize → Exchange; Refresh token copy cheyandi.'}


def missing(db_path=None, env=None):
    """T5-E-1: the ONE next thing that is missing: ('secret', name) | ('switch', '') | ('', '') when all is done."""
    env = os.environ if env is None else env
    for name in SECRETS:
        if not str(env.get(name, '')).strip():
            return 'secret', name
    return ('', '') if is_on(db_path) else ('switch', '')


def status_text(db_path=None, env=None):
    """/youtube status: ON or OFF and exactly one missing thing (at most 5 lines, one Next)."""
    kind, name = missing(db_path, env)
    head = 'YouTube: ' + ('ON' if is_on(db_path) else 'OFF') + f'; rojuki max {DAILY} upload.'
    test = test_state(db_path).get('state')
    if test == 'locked':
        return head + '\nTest video public ga ledu, anduke robot upload cheyadu. Videos meere upload cheyandi.\nNext: /week on'
    if test == 'wait':
        return head + f'\nTest video vellindi; {TEST_HOURS} gantala tarvata public ga undo ledo chustanu. Appati varaku inka upload ledu.\nNext: repu /youtube status'
    if kind == 'secret':
        left = SECRETS.index(name) + 1
        return (head + f'\nOkkati kavali ({left}/{len(SECRETS)}): GitHub Secret ' + name + '\n' + STEPS[name]
                + '\nChat lo pampakandi; GitHub Secrets lo matrame (docs/YOUTUBE-STEPS.md).\nNext: add chesaka /youtube status')
    if kind == 'switch' and test == 'public':
        return head + '\nTest video public ga undi ✅. Roju upload ON cheyochu.\nNext: /youtube on'
    if kind == 'switch':
        return head + '\nSetup ready ✅. Okkati migilindi: ON cheyadam.\nNext: /youtube on'
    return head + '\nAnni ready ✅; ' + ('kotha video unte robot upload chestundi.' if test == 'public' else 'modata okka test video matrame veltundi.') + '\nNext: /youtube off (aapali ante)'
