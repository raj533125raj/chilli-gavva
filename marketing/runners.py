"""CXLA-1: what each channel cube really does for one job, by wrapping the existing marketing modules.

A runner has two parts:
  wants(product, ctx) -> job names this product still needs from the cube, most important first
  run(job, ctx)       -> (state, detail) with state in done | skipped | failed

ctx is one shared dict per Captain run: db_path, products_dir, now, day, cache (results reused by the
jobs of the same run, so for example the site is built once even when three products need a page).
Global cubes (scope "global") get product None in wants and aid 0 in their jobs.
"""
from pathlib import Path

from marketing import team

RUNNERS = {}


def runner(cube_id, wants, **extra):
    """extra: remaining(product, ctx) -> jobs left in total (week plan); weekly -> jobs per week of a global cube."""
    def register(run):
        RUNNERS[cube_id] = dict(extra, wants=wants, run=run)
        return run
    return register


# ---- shared helpers -------------------------------------------------------------------------------
def products_root(ctx):
    import selltest
    return selltest.products_root(ctx.get('products_dir'))


def pack_dirs(ctx):
    """{aid: upload pack folder} for listed packs that pass the real readiness gates (cached per run)."""
    cache = ctx.setdefault('cache', {})
    if 'packs' not in cache:
        import selltest
        import tg_listed
        listed = set(tg_listed.listed_ids(ctx.get('db_path')))
        products = products_root(ctx)
        found = {}
        if listed:
            for pack in selltest.candidates(ctx.get('db_path'), products, now=None, include=listed):
                folder = products / 'upload' / pack['folder']
                if pack['id'] in listed and folder.is_dir() and not folder.is_symlink():
                    found[pack['id']] = folder
                    cache.setdefault('formats', {})[pack['id']] = pack['format']
        cache['packs'] = found
    return cache['packs']


def pack_dir(aid, ctx):
    return pack_dirs(ctx).get(int(aid))


def marketing_dir(pack, ctx):
    import marketing_auto
    return marketing_auto.pack_marketing_dir(pack, products_root(ctx))


def _next_missing(cube_id, aid, names, ctx):
    for name in names:
        if not team.ever_done(cube_id, aid, name, ctx.get('db_path')):
            return [name]
    return []


# ---- site_seo: one public product page per listed product, then one how-to guide --------------------
def _site_wants(product, ctx):
    page = _next_missing('site_seo', product['id'], ['page'], ctx)
    if page:
        return page
    if team.ever_done('site_seo', product['id'], 'blog', ctx.get('db_path')):
        return []
    import site_seo
    fmt = pack_formats(ctx).get(product['id'])
    return ['blog'] if fmt and site_seo.blog_allowed(fmt, ctx.get('db_path'), ctx.get('now')) else []


def pack_formats(ctx):
    pack_dirs(ctx)
    return ctx['cache'].get('formats', {})


def _build_site(ctx, fresh=False):
    cache = ctx.setdefault('cache', {})
    if fresh or 'site_built' not in cache:
        import listed_site
        cache['site_built'] = list(listed_site.prepare(ctx.get('db_path'), ctx.get('products_dir')) or [])
    return cache['site_built']


@runner('site_seo', _site_wants)
def run_site(job, ctx):
    slug = f"listed-{job['aid']}"
    if job['job'] == 'blog':
        import site_seo
        fmt = pack_formats(ctx).get(job['aid'])
        if not fmt:
            return 'skipped', 'Pack ready kaaledu'
        if not site_seo.add_blog(job['aid'], fmt, ctx.get('db_path'), ctx.get('now')):
            return 'skipped', 'ee vaaram ee niche ki 2 guides ayyayi'
        _build_site(ctx, fresh=True)
        guide = products_root(ctx) / 'listed-site' / 'blog' / str(job['aid']) / 'index.html'
        return ('done', f'listed-site/blog/{job["aid"]}/index.html') if guide.is_file() else ('failed', 'guide page raaledu')
    if slug in _build_site(ctx):
        return 'done', f'listed-site/{slug}/index.html'
    return 'skipped', 'Pack page ready kaaledu (listing check pass avvali)'


# ---- pinterest: three pin variants per product over three days ------------------------------------
PIN_JOBS = ('pin-1', 'pin-2', 'pin-3')


def _pin_finished(aid, job, ctx):
    """With a Pinterest token a variant counts only when it was really posted; without, a ready file counts."""
    from marketing import channels
    rows = team.jobs(None, ctx.get('db_path'), cube='pinterest', aid=aid, state='done')
    rows = [r for r in rows if r['job'] == job]
    if channels.pinterest_ready(ctx):
        return any(r['detail'].startswith('posted') for r in rows)
    return bool(rows)


def _pin_wants(product, ctx):
    return [j for j in PIN_JOBS if not _pin_finished(product['id'], j, ctx)][:1]


@runner('pinterest', _pin_wants,
        remaining=lambda product, ctx: sum(not _pin_finished(product['id'], j, ctx) for j in PIN_JOBS))
def run_pin(job, ctx):
    pack = pack_dir(job['aid'], ctx)
    if pack is None:
        return 'skipped', 'Pack ready kaaledu'
    import pin_ready
    from marketing import channels
    folder = marketing_dir(pack, ctx) / 'pinterest'
    if pin_ready.check_pins(folder):
        import marketing_auto
        marketing_auto.build_for_pack(pack, ctx.get('db_path'), products_dir=products_root(ctx), now=ctx.get('now'))
    problems = pin_ready.check_pins(folder)
    image = folder / (job['job'] + '.png')
    if problems or not image.is_file():
        return 'failed', (problems or ['pin file missing'])[0]
    if channels.pinterest_ready(ctx):
        return channels.post_pin(job, ctx, image)
    return 'done', 'ready file ' + image.name


# ---- telegram_channel: launch post + "Free sample -> Full version" post ----------------------------
def _channel_wants(product, ctx):
    import gumroad_samples
    jobs = ['launch-post']
    if gumroad_samples.lead_link(int(product['id']), ctx.get('db_path')):
        jobs.append('sample-post')
    return [j for j in jobs if not team.ever_done('telegram_channel', product['id'], j, ctx.get('db_path'))][:1]


@runner('telegram_channel', _channel_wants)
def run_channel(job, ctx):
    from marketing import channels
    return channels.channel_post(job, ctx)


# ---- short_video: a 15-25 s vertical video from real pages, then (owner ON) one YouTube upload/day ---
def _video_wants(product, ctx):
    db = ctx.get('db_path')
    if not team.ever_done('short_video', product['id'], 'video', db):
        return ['video']
    import youtube_upload
    if youtube_upload.is_on(db) and not team.ever_done('short_video', product['id'], 'youtube', db):
        old = youtube_upload.state(product['id'], db)
        if not old or old[0] == 'failed':
            return ['youtube']
    return []


def short_dir(pack, ctx):
    return marketing_dir(pack, ctx) / 'short'


@runner('short_video', _video_wants)
def run_video(job, ctx):
    pack = pack_dir(job['aid'], ctx)
    if pack is None:
        return 'skipped', 'Pack ready kaaledu'
    import gumroad_samples
    import message_diet
    import tg_listed
    db, now = ctx.get('db_path'), ctx.get('now')
    if job['job'] == 'youtube':
        import youtube_upload
        from marketing import channels
        title = channels.buyer_title(job['aid'], ctx) or (tg_listed.get_listed(job['aid'], db) or {}).get('title') or pack.name
        return youtube_upload.upload_short(job['aid'], short_dir(pack, ctx) / 'short.mp4', title, db, now,
                                           client=ctx.get('youtube_client'))
    from tools import short_video
    sample = bool(gumroad_samples.lead_link(int(job['aid']), db))
    script = None
    try:   # CUI-1: checked Cowork words (hook, on-screen lines, caption); the pictures stay the real pages
        import file_facts
        import short_scripts
        script = short_scripts.for_link((tg_listed.get_listed(job['aid'], db) or {}).get('url'), file_facts.read(pack))
    except (OSError, ValueError, KeyError, ImportError):
        script = None
    result = short_video.make(pack, short_dir(pack, ctx), sample, env=ctx.get('env'), runner=ctx.get('ffmpeg_runner') or
                              short_video.subprocess.run, script=script)
    if result['video']:
        message_diet.enqueue(f"Short video ready ✅ Pack #{job['aid']} ({result['total']:.0f} s, music ledu)\n"
                             'Instagram Reels / YouTube Shorts lo post cheyochu.\nNext: /team plan', db, now, group='post')
        return 'done', f"video short.mp4 {result['total']:.0f}s"
    return 'done', f"{len(result['frames'])} frames + caption ready ({result['reason']})"


# ---- free_sample_funnel: Free sample -> Full version link check -----------------------------------
def _sample_wants(product, ctx):
    import gumroad_samples
    if not gumroad_samples.lead_link(int(product['id']), ctx.get('db_path')):
        return []   # no sample yet: nothing to check (the sample maker makes one when the pack qualifies)
    return _next_missing('free_sample_funnel', product['id'], ['sample-link'], ctx)


@runner('free_sample_funnel', _sample_wants)
def run_sample(job, ctx):
    import gumroad_samples
    import tg_listed
    link = gumroad_samples.lead_link(int(job['aid']), ctx.get('db_path'))
    clean, _ = tg_listed.validate_url(link) if link else (None, '')
    if not clean:
        return 'skipped', 'Free sample inka ledu'
    return 'done', 'Free sample → Full version: ' + clean


# ---- community_drafts: 3 helpful answer drafts per week (Sunday), the owner posts by hand --------------
def _community_wants(product, ctx):
    if not ctx.get('sunday'):
        return []
    from marketing import community
    done = {r['slot'] for r in community.community_rows(ctx.get('db_path'), community.week_of(ctx.get('now')))}
    return [f'answer-{n}' for n in (1, 2, 3) if n not in done]


@runner('community_drafts', _community_wants, weekly=3)
def run_community(job, ctx):
    from marketing import captain, community
    db, now = ctx.get('db_path'), ctx.get('now')
    row = community.make_community(int(job['job'].split('-')[1]), captain.products(db, now), db, now, pack_formats(ctx))
    if row is None:
        return 'skipped', 'listed products ledu (leda off-limits topic)'
    if row['slot'] == 3:
        import message_diet
        message_diet.enqueue('Community answer drafts ready (3) ✅ meeru chadivi post cheyandi.\nNext: /drafts community',
                             db, now, group='draft')
    return 'done', f"draft for {row['place']}"


# ---- email_followers: one update draft per newly listed pack ------------------------------------------
EMAIL_NEW_DAYS = 14


def _email_wants(product, ctx):
    from marketing import community
    import datetime as dt
    cutoff = (ctx['now'] - dt.timedelta(days=EMAIL_NEW_DAYS)).strftime('%Y-%m-%dT%H:%M:%SZ')
    if (product.get('listed_ts') or '') < cutoff or not community.has_followers(ctx.get('db_path')):
        return []
    return _next_missing('email_followers', product['id'], ['update-draft'], ctx)


@runner('email_followers', _email_wants)
def run_email(job, ctx):
    from marketing import community
    import message_diet
    db, now = ctx.get('db_path'), ctx.get('now')
    row = community.make_email({'id': job['aid']}, pack_dir(job['aid'], ctx), db, now)
    if row is None:
        return 'skipped', 'listed kaadu'
    message_diet.enqueue(f"Email update draft ready ✅ Pack #{job['aid']} (Gumroad followers ki meere pampandi).\n"
                         'Next: /drafts email', db, now, group='draft')
    return 'done', 'draft: ' + row['subject'][:80]


# ---- affiliate: weekly owner-step check ----------------------------------------------------------------
@runner('affiliate', lambda product, ctx: ['check'] if ctx.get('sunday') else [], weekly=1)
def run_affiliate(job, ctx):
    from marketing import community
    if community.affiliate_done(ctx.get('db_path')):
        return 'done', 'Gumroad affiliates ON (owner)'
    return 'done', 'owner step pending: docs/AFFILIATE-TENGLISH.md'


# ---- analytics: per-channel visits and sales (private table), see marketing/analytics.py ------------
@runner('analytics', lambda product, ctx: ['count'])
def run_count(job, ctx):
    from marketing import analytics
    return 'done', analytics.count(ctx)
