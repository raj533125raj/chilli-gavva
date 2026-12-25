"""CNC-2: a live-shaped 3-day rehearsal: every NEW listing gets its launch kit.

Each new listing must get: its site page (/site auto), 3 Pinterest pin files, a Telegram channel post
(when /channel is set) and a short-video file. Day 1 morning: two packs are listed and the Captain plans
the day. Day 1 evening (20:30 owner time): a third pack is listed AFTER the plan (autolist runs later than the Captain) and the
Captain runs again. Days 2-3: normal runs. Real robot code; fake Pinterest / YouTube / GitHub / IndexNow and
a fake ffmpeg when none is installed. Nothing leaves this machine.

    python3 tools/listing_kit_rehearsal.py [WORKDIR]     # prints LISTING KIT REHEARSAL: PASS / FAIL
"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / 'tools'):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import marketing_rehearsal as base  # noqa: E402

START = dt.datetime(2026, 12, 2, 6, tzinfo=dt.timezone.utc)      # Wednesday
PACKS = ((61, 'sheets', 0), (62, 'resume', 0), (63, 'planner', 9))   # (id, kind, hours after START when listed)


def build_packs(db, products):
    import guardrails
    import product_builder as pb
    from sell_proof import spec_for
    build = pb.build_product
    if os.environ.get('CHILLI_TEST') == '1':
        import test_cache                  # in a test run a pack that is already built is only copied
        build = test_cache.build_product
    with mock.patch.object(pb, 'PRODUCTS_DIR', str(products)):
        for aid, kind, _ in PACKS:
            spec = spec_for(kind)
            with guardrails.connect(db) as conn:
                conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,?,'approved')",
                             (aid, 'Draft: raw title', json.dumps(spec)))
            folder = build(spec, aid, out_dir=str(products))
            pb._record(db, aid, 'built', folder)
            result = pb.truth_check_folder(aid, folder, db_path=db, out_dir=str(products), notify_fn=lambda text: True)
            if result['verdict'] != 'ready':
                raise RuntimeError(f'pack {aid} not ready: {result}')


def list_pack(aid, when, db):
    import gumroad_autolist as auto
    import tg_listed
    tg_listed.set_listed(aid, f'https://example.gumroad.com/l/p{aid}', db, when)
    with auto.connect(db) as conn:
        conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,?,'listed',?,?,'pack',?)",
                     (aid, when.date().isoformat(), f'prod{aid}', f'https://example.gumroad.com/l/p{aid}', f'Pack {aid}'))


def kit(aid, products, channel_posts, db):
    """What one listing really got: files on disk + channel posts."""
    import marketing_auto
    import selltest
    pack = next((products / 'upload' / p['folder'] for p in selltest.candidates(db, products, include={aid})
                 if p['id'] == aid), None)
    if pack is None:
        return {'pack': False}
    marketing = marketing_auto.pack_marketing_dir(pack, products)
    pins = sorted(name for name in ('pin-1.png', 'pin-2.png', 'pin-3.png') if (marketing / 'pinterest' / name).is_file())
    short = marketing / 'short'
    return {
        'pack': True,
        'site_page': (products / 'listed-site' / f'listed-{aid}' / 'index.html').is_file(),
        'pins': pins,
        'channel_post': sum(1 for text in channel_posts if f'p{aid}' in text),
        'short_video': (short / 'short.mp4').is_file(),
    }


def rehearse(workdir):
    import gumroad_autolist as auto
    import message_diet
    import pinterest_api
    import site_seo
    import youtube_upload
    from marketing import captain
    work = Path(workdir)
    products, db = work / 'products', str(work / 'robot.db')
    products.mkdir(parents=True, exist_ok=True)
    world = base.World()
    world.clock = START
    build_packs(db, products)
    auto.put('probe', {'ok': True}, db)
    auto.put('enabled', True, db)
    auto.put('public_channel', '@chilli_buyers', db)
    site_seo.set_auto(True, db)
    pinterest = pinterest_api.Client('token-' + 'fake', '', opener=world.pinterest)
    youtube = youtube_upload.Client('id', 'secret', 'refresh', opener=world.youtube)
    channel_posts = []
    ffmpeg = shutil.which('ffmpeg')
    env = {'SHORT_VIDEO_FFMPEG': ffmpeg or sys.executable}
    runs = [START + dt.timedelta(hours=h) for h in (0, 9, 24, 33, 48)]   # morning + evening runs, 3 days
    listed, log = set(), []
    for now in runs:
        world.clock = now
        for aid, _kind, hours in PACKS:
            when = START + dt.timedelta(hours=hours)
            if aid not in listed and when <= now:
                list_pack(aid, when, db)
                listed.add(aid)
        ctx = captain.context(db, str(products), now)
        ctx.update(pinterest_client=pinterest, youtube_client=youtube, env=env,
                   send_channel_photo=lambda channel, path, text: channel_posts.append(text) or True,
                   ffmpeg_runner=None if ffmpeg else base.fake_ffmpeg)
        result = captain.run_day(db, str(products), now, ctx)
        log.append({'at': now.isoformat(), 'result': result, 'line': captain.evening_line(db, now)})
    kits = {aid: kit(aid, products, channel_posts, db) for aid, _, _ in PACKS}
    card = message_diet.card('evening', db, runs[-1] + dt.timedelta(hours=7))
    from marketing import team
    # Jobs on the owner's local day of the listing itself (not "tomorrow").
    first_day = {aid: captain.today(START + dt.timedelta(hours=hours)) in {row['day'] for row in team.jobs(None, db, aid=aid)}
                 for aid, _, hours in PACKS}
    return {'kits': kits, 'runs': log, 'card': card, 'pins_posted': len(world.pins), 'first_day_jobs': first_day,
            'real_ffmpeg': bool(ffmpeg)}


def ok(result):
    return all(k['pack'] and k['site_page'] and len(k['pins']) == 3 and k['channel_post'] >= 1 and k['short_video']
               for k in result['kits'].values()) and all(result['first_day_jobs'].values())


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        result = rehearse(argv[0])
    else:
        with tempfile.TemporaryDirectory(prefix='listing-kit-rehearsal-') as temp:
            result = rehearse(temp)
    for aid, k in result['kits'].items():
        print(f"#{aid}: site page {k.get('site_page')}, pins {len(k.get('pins', []))}, "
              f"channel posts {k.get('channel_post')}, short video {k.get('short_video')}")
    print('First-day jobs:', result['first_day_jobs'])
    passed = ok(result)
    print('LISTING KIT REHEARSAL: ' + ('PASS' if passed else 'FAIL'))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
