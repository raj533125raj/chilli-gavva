"""CXLA-1: what each channel cube really does for one job, by wrapping the existing marketing modules.

A runner has two parts:
  wants(product, ctx) -> job names this product still needs from the cube, most important first
  run(job, ctx)       -> (state, detail) with state in done | skipped | failed

ctx is one shared dict per Captain run: db_path, products_dir, now, day, cache (results reused by the
jobs of the same run, so for example the site is built once even when three products need a page).
Global cubes (scope "global") get product None in wants and aid 0 in their jobs.
"""
import json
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


@runner('pinterest', lambda product, ctx: _next_missing('pinterest', product['id'], PIN_JOBS, ctx),
        remaining=lambda product, ctx: sum(not team.ever_done('pinterest', product['id'], j, ctx.get('db_path'))
                                           for j in PIN_JOBS))
def run_pin(job, ctx):
    pack = pack_dir(job['aid'], ctx)
    if pack is None:
        return 'skipped', 'Pack ready kaaledu'
    import pin_ready
    folder = marketing_dir(pack, ctx) / 'pinterest'
    if pin_ready.check_pins(folder):
        import marketing_auto
        marketing_auto.build_for_pack(pack, ctx.get('db_path'), products_dir=products_root(ctx), now=ctx.get('now'))
    problems = pin_ready.check_pins(folder)
    image = folder / (job['job'] + '.png')
    if problems or not image.is_file():
        return 'failed', (problems or ['pin file missing'])[0]
    return 'done', 'ready file ' + image.name


# ---- telegram_channel: the public buyer channel post of a new listing ------------------------------
def _channel_state(aid, ctx):
    import public_channel
    channel = public_channel.username(ctx.get('db_path'))
    if not channel:
        return None, 'Channel OFF (/channel @name)'
    with public_channel.connect(ctx.get('db_path')) as conn:
        row = conn.execute('SELECT state FROM channel_posts WHERE channel=? AND aid=? ORDER BY rowid DESC LIMIT 1',
                           (channel, int(aid))).fetchone()
    return (row[0] if row else ''), channel


@runner('telegram_channel', lambda product, ctx: _next_missing('telegram_channel', product['id'], ['launch-post'], ctx))
def run_channel(job, ctx):
    state, info = _channel_state(job['aid'], ctx)
    if state is None:
        return 'skipped', info
    if state == 'sent':
        return 'done', 'posted in ' + info
    if state in ('pending', 'reserved'):
        return 'skipped', 'channel queue lo undi (rojuki max 3)'
    return 'skipped', 'channel queue lo ledu'


# ---- short_video: vertical frames (and later the video) from real pack pages ----------------------
@runner('short_video', lambda product, ctx: _next_missing('short_video', product['id'], ['video'], ctx))
def run_video(job, ctx):
    pack = pack_dir(job['aid'], ctx)
    if pack is None:
        return 'skipped', 'Pack ready kaaledu'
    import marketing_auto
    import reel_frames
    reel = Path(reel_frames.make_pack_reel(pack, marketing_auto.marketing_root(products_root(ctx))))
    frames = sorted(reel.glob('frame-*.png')) if reel.is_dir() else []
    if not frames:
        return 'failed', 'reel frames raaledu'
    return 'done', f'{len(frames)} frames ready'


# ---- free_sample_funnel: Free sample -> Full version link check -----------------------------------
@runner('free_sample_funnel', lambda product, ctx: _next_missing('free_sample_funnel', product['id'], ['sample-link'], ctx))
def run_sample(job, ctx):
    import gumroad_samples
    import tg_listed
    link = gumroad_samples.lead_link(int(job['aid']), ctx.get('db_path'))
    clean, _ = tg_listed.validate_url(link) if link else (None, '')
    if not clean:
        return 'skipped', 'Free sample inka ledu'
    return 'done', 'Free sample → Full version: ' + clean


# ---- analytics: today's real sales count (channel split comes from UTM data) ----------------------
@runner('analytics', lambda product, ctx: ['count'])
def run_count(job, ctx):
    import gumroad_sales
    sales = sum(int(row['sales'] or 0) for row in gumroad_sales.counts(ctx.get('db_path')) if row['day'] == ctx['day'])
    return 'done', json.dumps({'sales_today': sales})
