"""CXLG-1: one offline marketing week with the real robot code and fake outside services.

Two real packs are built and listed; the owner switches are on (autolist, /channel, /site auto, /youtube).
For 7 days (Monday..Sunday) the Captain plans and runs the team; the site is built, checked, published
through a fake GitHub dispatch and announced to a fake IndexNow; one fake Gumroad sale arrives from
Pinterest on day 3; Pinterest clicks come from a fake analytics API. Nothing leaves this machine.

    python3 tools/marketing_rehearsal.py [WORKDIR]
"""
import datetime as dt
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / 'tools'):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

MONDAY = dt.datetime(2026, 11, 23, 6, tzinfo=dt.timezone.utc)
PACKS = ((51, 'sheets'), (52, 'resume'))


class Response(io.BytesIO):
    def __init__(self, payload=b'', status=200, headers=None):
        super().__init__(payload if isinstance(payload, bytes) else json.dumps(payload).encode())
        self.status, self.headers = status, headers or {}


class World:
    """Fake Pinterest, YouTube, GitHub Actions, IndexNow and Gumroad sales, recording every call."""

    def __init__(self):
        self.pins, self.boards, self.uploads, self.dispatches, self.indexnow, self.sales = [], {}, [], [], [], []
        self.runs = []

    def pinterest(self, request, timeout=None):
        url, method = request.full_url, request.get_method()
        body = json.loads(request.data) if request.data else None
        if url.startswith('https://api.pinterest.com/v5/boards?'):
            return Response({'items': [{'id': i, 'name': n} for n, i in self.boards.items()]})
        if url == 'https://api.pinterest.com/v5/boards':
            self.boards[body['name']] = 'board' + str(len(self.boards) + 1)
            return Response({'id': self.boards[body['name']]})
        if url == 'https://api.pinterest.com/v5/pins':
            self.pins.append(body)
            return Response({'id': 'pin' + str(len(self.pins))})
        if '/analytics?' in url:
            return Response({'all': {'daily_metrics': [{'date': '2026-11-25', 'metrics': {'OUTBOUND_CLICK': 9}},
                                                       {'date': '2026-11-26', 'metrics': {'OUTBOUND_CLICK': 3}}]}})
        raise AssertionError(url)

    def youtube(self, request, timeout=None):
        import youtube_upload
        if request.full_url == youtube_upload.TOKEN_URL:
            return Response({'access_token': 'access'})
        if request.full_url == youtube_upload.UPLOAD_URL:
            return Response(b'', headers={'Location': 'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=1'})
        self.uploads.append(len(request.data))
        return Response({'id': 'yt' + str(len(self.uploads))})

    def github(self, request, timeout=None):
        if request.get_method() == 'POST':
            self.dispatches.append(json.loads(request.data))
            self.runs.append({'head_sha': 'x', 'status': 'completed', 'conclusion': 'success',
                              'created_at': self.clock.strftime('%Y-%m-%dT%H:%M:%SZ')})
            return Response(b'', status=204)
        return Response({'workflow_runs': list(self.runs)})

    def index(self, request, timeout=None):
        self.indexnow.append(json.loads(request.data))
        return Response(b'', status=202)


def fake_ffmpeg(command, cwd=None, **kwargs):
    if '-f' in command:
        Path(cwd, command[-1]).write_bytes(b'\x00' * 4096)
        return subprocess.CompletedProcess(command, 0, '', '')
    return subprocess.CompletedProcess(command, 1, '', 'Duration: 00:00:19.00, start: 0.0\n')


def build_packs(db, products):
    import guardrails
    import product_builder as pb
    from sell_proof import spec_for
    with mock.patch.object(pb, 'PRODUCTS_DIR', str(products)):
        for aid, kind in PACKS:
            spec = spec_for(kind)
            with guardrails.connect(db) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,?,'approved')",
                             (aid, 'Draft: raw title', json.dumps(spec)))
            folder = pb.build_product(spec, aid, out_dir=str(products))
            pb._record(db, aid, 'built', folder)
            result = pb.truth_check_folder(aid, folder, db_path=db, out_dir=str(products), notify_fn=lambda text: True)
            if result['verdict'] != 'ready':
                raise RuntimeError(f'pack {aid} not ready: {result}')


def rehearse(workdir):
    import gumroad_autolist as auto
    import gumroad_sales
    import gumroad_samples as samples
    import listed_site
    import listing_builder
    import message_diet
    import pinterest_api
    import selltest
    import site_seo
    import tg_listed
    import youtube_upload
    from marketing import analytics, captain
    work = Path(workdir)
    products, db, site = work / 'products', str(work / 'robot.db'), work / 'site'
    products.mkdir(parents=True, exist_ok=True)
    world = World()
    world.clock = MONDAY
    build_packs(db, products)
    for aid, _ in PACKS:
        tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', db, MONDAY)
        with auto.connect(db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,?,'listed',?,?,'pack',?)",
                         (aid, '2026-11-23', f'prod{aid}', f'https://example.gumroad.com/l/p{aid}', f'Pack {aid}'))
    auto.put('probe', {'ok': True}, db)
    auto.put('enabled', True, db)
    folder = next(p['folder'] for p in selltest.candidates(db, products, include={51}) if p['id'] == 51)
    (products / 'upload' / folder / listing_builder.PROFILE).write_text(json.dumps({'price_cents': int('2' + '00')}))
    sample = next(s for s in samples.choices(db, products) if s.sample_parent == 51)
    samples.save_link(sample, 'https://example.gumroad.com/l/free51', db)
    with auto.connect(db) as conn:
        samples.schema(conn)
        conn.execute('INSERT OR IGNORE INTO gumroad_samples VALUES(?,?,?)', ('sheets', sample.aid, 51))
        conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-11-23','listed','prodS',?,'sample','Free sample')",
                     (sample.aid, 'https://example.gumroad.com/l/free51'))
    auto.put('public_channel', '@chilli_buyers', db)
    site_seo.set_auto(True, db)
    youtube_upload.set_on(True, db)
    auto.put(youtube_upload.TEST, {'state': 'public'}, db)   # U4-E: the one test video was already read back as public
    pinterest = pinterest_api.Client('token-' + 'fake', '', opener=world.pinterest)
    youtube = youtube_upload.Client('id', 'secret', 'refresh', opener=world.youtube)
    channel_posts = []
    ffmpeg = shutil.which('ffmpeg')
    env = {'SHORT_VIDEO_FFMPEG': ffmpeg or sys.executable}
    github_env = {'GITHUB_TOKEN': 'fake-' + 'token', 'GITHUB_REPOSITORY': 'owner/robot'}
    site_problems, days = [], []
    for number in range(7):
        now = MONDAY + dt.timedelta(days=number)
        world.clock = now
        ctx = captain.context(db, str(products), now)
        ctx.update(pinterest_client=pinterest, youtube_client=youtube, env=env,
                   send_channel_photo=lambda channel, path, text: channel_posts.append((channel, path, text)) or True,
                   ffmpeg_runner=None if ffmpeg else fake_ffmpeg)
        result = captain.run_day(db, str(products), now, ctx)
        if number == 2:
            gumroad_sales.watch(db, client=FakeSales([{'id': 'sale1', 'product_id': 'prod52', 'created_at':
                                                       '2026-11-25T04:00:00Z', 'referrer': 'https://www.pinterest.com/pin/2/'}]),
                                send=lambda text: True)
        site_seo.request(db, now)
        listed_site.dispatch(db, github_env, world.github, lambda text: None)
        listed_site.build(db, site, products)
        site_problems += site_seo.check_site(site, listed_site.selltest_site.base_url(db))
        site_seo.indexnow(site, db, world.index)
        days.append({'day': captain.today(now), 'result': result, 'line': captain.evening_line(db, now)})
    # Sunday evening owner card (the week plan and best channel were made by Sunday's Captain run).
    card = message_diet.card('evening', db, MONDAY + dt.timedelta(days=6, hours=7))
    sunday_more = message_diet.sunday_details(db, MONDAY + dt.timedelta(days=6, hours=7))  # CC-BIG-11 E-1: extras live in /more sunday
    sunday_more += '\n' + '\n'.join(message_diet.overflow_lines(db, MONDAY + dt.timedelta(days=6, hours=7)))  # card parts moved to /more
    week = analytics.table(db, '2026-11-23', '2026-11-29')
    marketing_dir = products / 'marketing'
    return {
        'pins': len(world.pins), 'pin_links': [p['link'] for p in world.pins], 'boards': sorted(world.boards),
        'channel_posts': [text for _, _, text in channel_posts], 'youtube_uploads': len(world.uploads),
        'dispatches': len(world.dispatches), 'indexnow_pings': len(world.indexnow),
        'indexnow_urls': sorted(world.indexnow[-1]['urlList']) if world.indexnow else [],
        'site_pages': sorted(p.relative_to(site).as_posix() for p in site.rglob('index.html')),
        'site_problems': sorted(set(site_problems)),
        'videos': sorted(p.relative_to(marketing_dir).as_posix() for p in marketing_dir.rglob('short/short.mp4')),
        'community_drafts': len(__import__('marketing.community', fromlist=['x']).community_rows(db)),
        'email_drafts': len(__import__('marketing.community', fromlist=['x']).email_rows(db)),
        'channels': {c: v for c, v in week.items() if v['visits'] or v['sales']},
        'days': days, 'sunday_card': card, 'sunday_more': sunday_more, 'real_ffmpeg': bool(ffmpeg),
    }


class FakeSales:
    def __init__(self, sales):
        self.sales = sales

    def list_sales(self, after=None, page_key=None, product_id=None):
        return {'sales': self.sales}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        result = rehearse(argv[0])
    else:
        with tempfile.TemporaryDirectory(prefix='marketing-rehearsal-') as temp:
            result = rehearse(temp)
    result.pop('days')
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not result['site_problems'] else 1


if __name__ == '__main__':
    sys.exit(main())
