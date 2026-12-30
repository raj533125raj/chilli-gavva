"""Owner-authorized public product pages, separate from general approved articles."""
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import urllib.error
import urllib.request

import gumroad_autolist as auto
import selltest
import selltest_site
import tg_listed
from gumroad_api import NoRedirect


PAGES_KEY = 'site_product_pages'
HIDDEN, DEFECT = 'hidden', 'defect'      # hidden = on purpose; defect = something to repair


def plain_model(aid, title, folder, url, kind, db_path=None):
    """S1-E-1: a product page made only from the real files, for a live product the full listing build does not take
    (a bundle, or an older pack that today's stricter gate refuses). ValueError when it cannot be true."""
    import file_facts
    import listing_truth
    folder = Path(folder)
    if folder.is_symlink():raise ValueError('Pack symlink refused')
    facts = file_facts.read(folder)
    name = str(title or '').strip()
    if kind != 'bundle' and (not name or listing_truth.wrong_words(name, facts) or listing_truth.title_shape(name)):
        name = listing_truth.true_title(facts)
    if not name:raise ValueError('peru files tho match kaaledu')
    text = file_facts.description(facts)
    if listing_truth.check(name, text, facts) and kind != 'bundle':raise ValueError('page text files tho match kaaledu')
    images = [n for n in ['cover.png'] + [p.name for p in sorted(folder.glob('preview*.png'))
                                          if re.fullmatch(r'preview[-_][1-9][0-9]*\.png', p.name)][:3]
              if (folder/n).is_file() and not (folder/n).is_symlink()]
    if images[:1] != ['cover.png']:raise ValueError('nijamaina cover ledu')
    files = sorted(facts['files'])
    return dict(title=name, description=text, tags=file_facts.honest_tags(facts), files=files, images=images,
                faq=file_facts.sections(facts)['faq'], link=selltest_site.tracked_link(url, 'site'), sample=False,
                pack_id=aid, folder=folder.name, image_root=folder, format=kind, launch='', plain=True)


def _only(root, aid):
    found = [p for p in Path(root).glob(f'{aid}-*') if p.is_dir() and not p.is_symlink()]
    return found[0] if len(found) == 1 else None


def live_rows(db_path, products):
    """Every live product: [{aid, title, url, kind: pack|bundle|sample, folder}] (one row each)."""
    import gumroad_bundles
    import gumroad_samples
    receipts = auto.records(db_path)
    parents = {r['aid']: r['parent'] for r in gumroad_samples.rows(db_path)}
    bundles = {r['aid']: r for r in gumroad_bundles.rows(db_path)}
    out = {}
    for row in tg_listed.all_listed(db_path):
        out[row['id']] = dict(aid=row['id'], title=receipts.get(row['id'], {}).get('title') or row['title'], url=row['url'])
    for aid, row in receipts.items():
        if row['state'] == 'listed' and aid not in out:
            out[aid] = dict(aid=aid, title=row['title'], url=row.get('url') or bundles.get(aid, {}).get('url') or '')
    for aid, row in out.items():
        row['kind'] = 'sample' if aid in parents else 'bundle' if aid in bundles else 'pack'
        row['parent'] = parents.get(aid)
        row['members'] = list(bundles.get(aid, {}).get('members') or [])
        row['folder'] = (_only(products/'lead-samples', parents[aid]) if aid in parents else
                         _only(products/'bundles', aid) or _only(products/'upload', aid) if aid in bundles else
                         _only(products/'upload', aid))
    return list(out.values())


def related(model, models, limit=2):
    """S1-E-2: live products to show next: a bundle shows its own packs; a pack shows the same kind first, then the
    same buyer, then products whose names share a word. Always real pages of this site."""
    import listing_truth
    if model.get('members'):
        mine = [m for m in models if m['pack_id'] in model['members']]
        if mine:return mine
    others = [m for m in models if m is not model and not m.get('members')]
    words = listing_truth._tokens(model['title'])
    buyer = model['title'].rpartition(' for ')[2].casefold() if ' for ' in model['title'] else ''
    def near(m):
        return (m['format'] == model['format']) * 4 + bool(buyer and m['title'].casefold().endswith(' for ' + buyer)) * 3 \
            + len(words & listing_truth._tokens(m['title']))
    # The page menu (site_seo.nav_html) already shows up to 4 of the same kind: show other ones when there are enough.
    menu = [id(m) for m in others if m['format'] == model['format']][:4]
    fresh = [m for m in others if id(m) not in menu]
    return sorted(fresh if len(fresh) >= limit else others, key=lambda m: (-near(m), m['pack_id']))[:limit]


def related_html(model, models, bundle=None):
    e = lambda value: html.escape(str(value), quote=True)
    rows = ['<li><a href="' + e(m['url']) + '">' + e(m['title']) + '</a></li>' for m in related(model, models)]
    if bundle:
        rows.append('<li><a href="' + e(bundle[1]) + '">In a bundle: ' + e(bundle[0]) + '</a></li>')
    head = 'Packs in this bundle' if model.get('members') else 'You may also like'
    return '<section id="related"><h2>' + head + '</h2><ul>' + ''.join(rows) + '</ul></section>' if rows else ''


def pages_line(db_path=None):
    """S1-E-1 for /site: how many live products have a page, and why each other one has none (saved at the last build)."""
    rows = auto.get(PAGES_KEY, None, db_path)
    if not rows:return ''
    without = [r for r in rows if not r['page']]
    line = f"Product pages: {len(rows) - len(without)}/{len(rows)}"
    groups = {}
    for row in without:
        groups.setdefault(row['reason'], []).append(row['aid'])
    parts = [f"{reason} {len(aids)} (#{', #'.join(map(str, aids[:3]))}{' ...' if len(aids) > 3 else ''})"
             for reason, aids in sorted(groups.items(), key=lambda g: -len(g[1]))[:3]]
    return line + ('; page lenivi: ' + '; '.join(parts) if parts else ' ✅')


def build(db_path=None, site_dir=None, products_dir=None, release=False):
    import gumroad_samples
    import public_catalog
    import site_seo
    products=selltest.products_root(products_dir)
    site=Path(site_dir)
    site.mkdir(parents=True,exist_ok=True)
    listed=set(tg_listed.listed_ids(db_path))
    packs=selltest.candidates(db_path,products,now=None,include=listed) if listed else []
    base=selltest_site.base_url(db_path)
    receipts=auto.records(db_path)
    samples={}
    for sample in gumroad_samples.rows(db_path):
        row=receipts.get(sample['aid'],{})
        parent=next((p for p in packs if p['id']==sample['parent'] and p['id'] in listed),None)
        if row.get('state')!='listed' or parent is None:continue
        source=selltest_site.safe_path(products,Path('lead-samples')/parent['folder'])
        if source.is_dir():samples[parent['id']]=(sample['aid'],source)
    blogs={row['aid'] for row in site_seo.blog_rows(db_path)}
    import site_health
    broken=site_health.broken_links(db_path)   # B12-C: product links the last site check found broken
    built=[]
    models=[]
    reasons={}
    # Pass 1: the checked page models of every listed pack.
    for pack in packs:
        if pack['id'] not in listed:continue
        try:   # S1-E-1: one pack that today's gate refuses must never stop the page of every other product
            model=selltest_site.page_model(pack['id'],False,products,db_path,pack_spec=pack)
        except (OSError,ValueError,KeyError):
            continue
        image_root=selltest_site.safe_path(products,Path('upload')/pack['folder'])
        images=['cover.png']+[p.name for p in sorted(image_root.glob('preview*.png'))
                              if re.fullmatch(r'preview[-_][1-9][0-9]*\.png',p.name)][:3]
        model['images']=images
        model['image_root']=image_root
        launch=__import__('gumroad_offers').mention(pack['id'],db_path)
        model['launch']=launch
        if launch:model['description']+=' '+launch
        sample_link=gumroad_samples.lead_link(pack['id'],db_path)
        if sample_link:
            model['full_link']=model['link']
            model['link']=selltest_site.tracked_link(sample_link,'site')
            model['sample']=True
            model['description']+=' Try the free sample first: two real content pages and a full-version link. The complete pack is a separate download.'
            if pack['id'] in samples:
                model['sample_aid']=samples[pack['id']][0]
                model['sample_url']=sample_link
                model['sample_page']=base+'/sample-'+str(model['sample_aid'])+'/'
        if broken and any(site_health._plain(str(model.get(k) or '')) in broken for k in ('link','full_link')):
            reasons[pack['id']]=(HIDDEN,'Gumroad link pani cheyyatledu')
            continue   # B12-C: a page whose buy link is gone is removed until the link works again
        slug=f'listed-{pack["id"]}'
        model['url']=base+'/'+slug+'/'
        model["format"]=pack["format"]
        if pack['id'] in blogs:model['blog']=base+'/blog/'+str(pack['id'])+'/'
        models.append(model)
    # S1-E-1: every other live product: a page from its real files, or the exact reason why it has none.
    live=live_rows(db_path,products)
    done={m['pack_id'] for m in models}
    import product_builder
    for row in live:
        aid=row['aid']
        if aid in done or aid in reasons or row['kind']=='sample':continue
        if product_builder.is_held(aid,db_path):
            reasons[aid]=(HIDDEN,'meeru hold lo pettaru');continue
        if row['folder'] is None:
            reasons[aid]=(DEFECT,'files robot daggara levu');continue
        if not row['url']:
            reasons[aid]=(DEFECT,'Gumroad link save kaaledu');continue
        if site_health._plain(row['url']) in broken:
            reasons[aid]=(HIDDEN,'Gumroad link pani cheyyatledu');continue
        try:
            model=plain_model(aid,row['title'],row['folder'],row['url'],'bundle' if row['kind']=='bundle' else 'more',db_path)
            if row['kind']=='pack':
                import store_kits
                model['format']=store_kits.gumroad_product_type(row['folder'],store_kits.parse_listing_file(row['folder']/'listing.txt'))
        except Exception as exc:   # an unreadable pack never stops the site; the reason is shown in /site
            import logging;logging.getLogger('listed_site').warning('page %s skipped: %s',aid,type(exc).__name__)
            text=str(exc) if isinstance(exc,ValueError) and len(str(exc))<50 else 'files chadavaledu'
            reasons[aid]=(DEFECT,text);continue
        model['url']=base+f'/listed-{aid}/';model['members']=row['members']
        if aid in blogs:model['blog']=base+'/blog/'+str(aid)+'/'
        models.append(model)
    # Two packs of one format can get the same template title/description: search engines then see
    # duplicate pages. On a clash use each pack's own listing title and first description sentences.
    site_seo.unique_copy(models)
    bundle_back=__import__('gumroad_bundles').links_for_members(db_path)
    # Pass 2: product pages with navigation, related packs and the how-to guide link.
    for model in models:
        slug=f'listed-{model["pack_id"]}'
        page=selltest_site.render(model)
        page=page.replace('</body>',__import__('public_channel').html_link(db_path)+'</body>')
        bundle=bundle_back.get(model['pack_id'])
        if bundle and site_health._plain(bundle[1]) in broken:bundle=None
        own=next((m for m in models if model['pack_id'] in (m.get('members') or ())),None)
        page=page.replace('</body>',related_html(model,models,(own['title'],own['url']) if own else None)+'</body>',1)   # S1-E-2
        if bundle:   # COB-1: a single pack page links back to its listed bundle
            page=page.replace('</body>','<p><a href="'+html.escape(__import__('utm').tag(bundle[1],'site'),quote=True)+'">Also in a bundle: '+html.escape(bundle[0])+'</a></p></body>',1)
        if model.get('blog'):
            page=page.replace('</body>','<p><a href="'+html.escape(model['blog'],quote=True)+'">How to use '+html.escape(model['title'])+' (step-by-step guide)</a></p></body>',1)
        page=site_seo.add_nav(page,base,model,models)
        page=site_seo.add_structured_data(page,base,model)   # P3-B-1: breadcrumb + FAQ JSON-LD
        page=re.sub(r'<meta property="og:type" content="[^"]*"\s*/?>', '', page)
        page=page.replace("</head>", public_catalog.product_meta(model)+"</head>")
        selltest_site.public_check(page)
        dest=selltest_site.safe_path(site,slug);dest.mkdir(exist_ok=True)
        draft=selltest_site.safe_path(products,Path('listed-page-drafts')/slug)
        draft.mkdir(parents=True,exist_ok=True)
        for root in (draft,dest):
            selltest_site.safe_path(root,'index.html').write_text(page)
            for name in model['images']:
                source=selltest_site.safe_path(model['image_root'],name)
                if name=='cover.png':   # CVF-1: the premium cover only after the owner approved it (/pics)
                    source=__import__('shop_front').cover_source(model['pack_id'],model['image_root'],db_path)
                if selltest_site.landing_page.HAS_PILLOW:
                    with selltest_site.landing_page.Image.open(source) as image:image.verify()
                shutil.copyfile(source,selltest_site.safe_path(root,name))
        built.append(slug)
    for path in site.glob('listed-*'):
        if re.fullmatch(r'listed-\d+',path.name) and path.name not in built:
            if path.is_symlink():raise ValueError('Listed page symlink refused')
            shutil.rmtree(path)
    # S1-E-1: what /site shows. A sample has its page when its full pack has one.
    paged={m['pack_id'] for m in models}
    sampled={m['sample_aid'] for m in models if m.get('sample_page')}
    rows=[]
    for row in live:
        ok=row['aid'] in (sampled if row['kind']=='sample' else paged)
        kind,reason=reasons.get(row['aid'],(DEFECT,'full pack ki page ledu' if row['kind']=='sample' else 'page kaaledu'))
        rows.append(dict(aid=row['aid'],kind=row['kind'],page=ok,reason='' if ok else reason,why='' if ok else kind))
    auto.put(PAGES_KEY,rows,db_path)
    # Free listings reuse the same live-byte-verified image transport, with
    # their own sample artwork and a Free sample -> Full version page.
    active_samples=set()
    extra_urls=[]
    for model in models:
        if not model.get('sample_page'):continue
        source=samples[model['pack_id']][1]
        slug='sample-'+str(model['sample_aid']);active_samples.add(slug)
        dest=selltest_site.safe_path(site,slug);dest.mkdir(exist_ok=True)
        for name in ('cover.png','preview-1.png','preview-2.png','preview-3.png'):
            image=selltest_site.safe_path(source,name)
            if selltest_site.landing_page.HAS_PILLOW:
                with selltest_site.landing_page.Image.open(image) as pic:pic.verify()
            shutil.copyfile(image,selltest_site.safe_path(dest,name))
        url,page=site_seo.sample_page(model,model['sample_url'],source,base,db_path)
        selltest_site.safe_path(dest,'index.html').write_text(page)
        extra_urls.append(url)
    for path in site.glob('sample-*'):
        if re.fullmatch(r'sample-\d+',path.name) and path.name not in active_samples:
            if path.is_symlink():raise ValueError('Sample image symlink refused')
            shutil.rmtree(path)
    # How-to guides (max 2 new per niche per week; the Captain's site_seo cube adds them).
    blog_root=selltest_site.safe_path(site,'blog')
    active_blogs=set()
    for model in models:
        if not model.get('blog'):continue
        url,page=site_seo.article(model,model['image_root'],base,db_path)
        dest=selltest_site.safe_path(blog_root,str(model['pack_id']))
        dest.mkdir(parents=True,exist_ok=True)
        selltest_site.safe_path(dest,'index.html').write_text(page)
        active_blogs.add(str(model['pack_id']));extra_urls.append(url)
    articles=[]
    try:   # CUC-2: owner-approved how-to articles, only with a verified live + visible product
        import site_articles
        by_product={}
        if release:site_articles.release(models,db_path,products)   # S1-F-1: only the robot's own daily run releases
        for slug,url,title in site_articles.build(blog_root,models,base,db_path,products,by_product=by_product):
            active_blogs.add(slug);extra_urls.append(url);articles.append((url,title))
        site_articles.add_guide_links(site,by_product)   # Q3-E-1: product page -> its articles (both ways)
    except (OSError,ValueError,KeyError) as exc:
        import logging;logging.getLogger('listed_site').warning('articles skipped: %s',type(exc).__name__)
    if blog_root.is_dir():
        if blog_root.is_symlink():raise ValueError('Blog symlink refused')
        for path in blog_root.iterdir():
            if path.name not in active_blogs:
                if path.is_symlink():raise ValueError('Blog symlink refused')
                shutil.rmtree(path) if path.is_dir() else path.unlink()
        if not active_blogs:blog_root.rmdir()
    for model in models:
        model.pop('image_root',None)
    site_seo.write_root_files(site,db_path)
    try:
        import site_trust
        site_trust.build(site,db_path)
        extra_urls.extend(site_trust.urls(base))
    except Exception:
        pass
    try:   # P3-A-1: Pinterest auto-publish RSS (one feed per board) for the visible products
        import pinterest_rss
        pinterest_rss.build(site,models,base,db_path,products_dir=products)
        auto.put(pinterest_rss.ERROR_KEY,'',db_path)
    except (OSError,ValueError,KeyError) as exc:
        import logging;logging.getLogger('listed_site').warning('pin feeds skipped: %s',type(exc).__name__)
        auto.put(pinterest_rss.ERROR_KEY,type(exc).__name__,db_path)   # S1-G-1: the site check names it
    extras=_extras('build',site,models,base,db_path,products) or []   # T4: free tools, free printables, topic pages
    extra_urls.extend(url for url in extras if url not in extra_urls)
    public_catalog.render(site, models, db_path, extra_urls, articles=articles)
    _extras('after_render',site,models,base,db_path,products)         # T4: their links on the finished home page
    __import__('shelf_links').build(site, models, base, db_path)      # Y6: old pin links of a product that rests lead to a small true page
    import instagram_drafts
    instagram_drafts.host(site, models, products)
    try:   # CVF-1: Gumroad profile plan (same groups as the site home); the owner sets it by hand
        __import__('shop_front').write_plan(models, products/'shop-front', db_path)
    except (OSError, ValueError):
        pass
    return built


def _extras(step, *args):
    """Plug point (job T4): site_extras.build / after_render once that file exists. A problem there never stops the
    product pages: it is logged and the site is published without the extra pages."""
    import importlib
    try:
        plug=importlib.import_module('site_extras')
    except ModuleNotFoundError as exc:
        if exc.name!='site_extras':raise
        return None
    try:
        return getattr(plug,step)(*args)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        import logging;logging.getLogger('listed_site').warning('site extras %s skipped: %s',step,type(exc).__name__)
        return None


def prepare(db_path=None,products_dir=None):
    if (not tg_listed.listed_ids(db_path) and not auto.get('pages_catalog',None,db_path)
            and not auto.get('google_site_verification',None,db_path)
            and not auto.get('bing_site_verification',None,db_path)):return []
    products=selltest.products_root(products_dir)
    site=products/'listed-site'
    built=build(db_path,site,products,release=True)
    digest=hashlib.sha256()
    for path in sorted(site.rglob('*')):
        if path.is_file():digest.update(str(path.relative_to(site)).encode());digest.update(path.read_bytes())
    auto.put('pages_catalog',digest.hexdigest(),db_path)
    return built


def sync_covers(db_path=None, products_dir=None, client=None, opener=None, max_checks=8):
    """Attach only the exact checked images already live on the public Pages site."""
    if not auto.enabled(db_path) or not __import__('guardrails').automation_allowed(db_path):
        return []
    if client is None and not auto.configured_token():
        return []
    from gumroad_api import Client, APIError
    client=client or Client(auto.configured_token())
    opener=opener or urllib.request.build_opener(NoRedirect()).open
    products=selltest.products_root(products_dir)
    base=selltest_site.base_url(db_path)
    completed=[]
    checked=0
    sample_ids={s['aid'] for s in __import__('gumroad_samples').rows(db_path)}
    for aid,row in auto.records(db_path).items():
        if row['state']!='listed' or not row['product_id']:
            continue
        slug=('sample-' if aid in sample_ids else 'listed-')+str(aid)
        root=selltest_site.safe_path(products,Path('listed-site')/slug)
        if not root.is_dir():
            continue
        images=[root/'cover.png']+sorted(p for p in root.glob('preview*.png')
                    if re.fullmatch(r'preview[-_][1-9][0-9]*\.png',p.name))[:3]
        for image in images:
            if not image.is_file():continue
            if not re.fullmatch(r'cover\.png|preview[-_][1-9][0-9]*\.png',image.name):
                continue
            image=selltest_site.safe_path(root,image.name)
            data=image.read_bytes()
            digest=hashlib.sha256(data).hexdigest()
            key=f'pages-cover:{aid}:{image.name}'
            if auto.get(key,None,db_path)==digest:
                continue
            if checked>=max_checks:
                return completed
            checked+=1
            url=base+'/'+slug+'/'+image.name
            try:
                request=urllib.request.Request(url,headers={'User-Agent':'chilli-gavva-cover-check'})
                with opener(request,timeout=10) as response:
                    live=response.read(8*1024*1024+1)
                if hashlib.sha256(live).hexdigest()!=digest:
                    continue
                if not auto.enabled(db_path) or not __import__('guardrails').automation_allowed(db_path):
                    return completed
                client.add_cover(row['product_id'],url)
                auto.put(key,digest,db_path)
                completed.append(url)
            except (APIError,OSError,ValueError):
                continue  # Pages can still be deploying; the next normal cycle checks again.
    return completed


def dispatch(db_path=None,env=None,opener=None,send=None):
    """Run after saved state is available on main. The bot build ships listed pages only."""
    env=os.environ if env is None else env
    if not auto.get('pages_catalog',None,db_path):return False
    import site_seo
    # CXLB-1: the robot publishes only after the owner's one-time /site auto on, and only for a recorded
    # request (new listing, or once a day when the prepared site changed).
    if not site_seo.auto_on(db_path) or not isinstance(auto.get(site_seo.REQUEST_KEY,None,db_path),dict):return False
    repo,token=env.get('GITHUB_REPOSITORY',''),env.get('GITHUB_TOKEN','')
    sha=env.get('LISTED_STATE_SHA','')
    if not token or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo):return False
    opener=opener or urllib.request.build_opener(NoRedirect()).open
    base='https://api.github.com/repos/'+repo+'/actions/workflows/publish.yml'
    headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','User-Agent':'chilli-listed-pages','Content-Type':'application/json'}
    try:
        with opener(urllib.request.Request(base+'/runs?per_page=10',headers=headers),timeout=15) as response:
            runs=json.load(response).get('workflow_runs',[])
        def jobs(run):   # B11-C-1: read-only; a skipped deploy job = the Pages preflight said setup missing
            url='https://api.github.com/repos/'+repo+'/actions/runs/'+str(int(run['id']))+'/jobs?per_page=20'
            with opener(urllib.request.Request(url,headers=headers),timeout=15) as response:
                return json.load(response).get('jobs',[])
        site_seo.record_runs(runs,db_path,jobs)   # CSC-1: /site auto status shows how the last publish ended
        if sha and any(r.get('head_sha')==sha and (r.get('status')!='completed' or r.get('conclusion')=='success') for r in runs):
            return False
        if site_seo.pending_request(db_path,runs) is None:
            return False
        body=json.dumps({'ref':'main','inputs':{'publish_approved':True}}).encode()
        with opener(urllib.request.Request(base+'/dispatches',data=body,headers=headers,method='POST'),timeout=15) as response:
            if response.status != 204:raise ValueError('dispatch result')
        site_seo.record_result('started',db_path=db_path)
        return True
    except (OSError,ValueError,urllib.error.URLError):
        site_seo.record_result('failed','GitHub Pages request kaaledu',db_path)
        auto.report('Listed Pack Pages request kaaledu; Pages setup/Actions permissions check cheyandi.\nNext: /autolist status',send)
        return False


if __name__=='__main__':
    dispatch()
