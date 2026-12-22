"""Five-slide Instagram drafts from existing live/approved artwork; never publishes."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import guardrails
import gumroad_autolist as auto


def root(products_dir=None):
    import selltest
    return selltest.products_root(products_dir)/'instagram-drafts'


def artwork(aid, pack, db_path=None):
    import design_review as review
    before = review.before_images(pack)
    decided = review.review(aid, db_path)
    after = review.after_images(pack)
    if decided and decided['state'] in ('approved', 'applied') and review._digest(after) == decided['digest']:
        before = [p for p in after if 'thumb' not in Path(p).name.lower()]
    paths = [Path(p) for p in before]
    if len(paths) < 2 or any(p.is_symlink() or Path(pack).resolve() not in p.resolve().parents for p in paths):
        raise ValueError('Approved artwork missing')
    return (paths+[paths[0]]*5)[:5]


def build(aid, pack, products_dir=None, db_path=None):
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None
    import file_facts
    import claim_check
    import listing_description
    import listing_truth
    import cowork_gate
    pack = Path(pack)
    if pack.is_symlink():
        raise ValueError('Pack symlink refused')
    sources = artwork(aid, pack, db_path)
    facts = file_facts.read(pack)
    caption = file_facts.opening(facts)+'\n'+'\n'.join(file_facts.file_line(n, facts) for n in facts['buyer_files'][:3])
    caption += '\nPersonal use. Check the file list and previews before choosing. Pack details: link in bio.\n#digitaldownloads #templates #planning'
    if len(caption)>2200 or claim_check.check(caption, facts)[1] or cowork_gate.sentence_problems(caption) or listing_description.UNSUPPORTED.search(caption):
        raise ValueError('Caption truth gate failed')
    digest = hashlib.sha256(caption.encode()+b''.join(p.read_bytes() for p in sources)).hexdigest()
    destination = root(products_dir)/str(int(aid))
    if destination.is_symlink() or destination.parent.is_symlink():raise ValueError('Draft symlink refused')
    if (destination/'draft.json').is_file():
        if (destination/'draft.json').is_symlink():raise ValueError('Draft manifest symlink refused')
        try:saved = json.loads((destination/'draft.json').read_text())
        except (OSError,ValueError):saved={}
        if not isinstance(saved,dict):saved={}
        expected={f'slide{i}.jpg' for i in range(1,6)}
        if (saved.get('digest') == digest and set(saved.get('files',{}))==expected
            and all((destination/name).is_file() and not (destination/name).is_symlink()
                    and hashlib.sha256((destination/name).read_bytes()).hexdigest()==saved['files'][name] for name in expected)
            and (destination/'caption.txt').is_file() and not (destination/'caption.txt').is_symlink()
            and (destination/'caption.txt').read_text()==caption):
            return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp)
        for i, source in enumerate(sources, 1):
            with Image.open(source) as image:
                image = ImageOps.contain(image.convert('RGBA'), (1080,1080))
                canvas = Image.new('RGB', (1080,1080), 'white')
                canvas.paste(image, ((1080-image.width)//2,(1080-image.height)//2), image)
                canvas.save(stage/f'slide{i}.jpg', quality=92)
        (stage/'caption.txt').write_text(caption)
        (stage/'draft.json').write_text(json.dumps(dict(aid=int(aid), digest=digest, sources=[p.name for p in sources],
            files={f'slide{i}.jpg':hashlib.sha256((stage/f'slide{i}.jpg').read_bytes()).hexdigest() for i in range(1,6)}),indent=2))
        destination.mkdir(exist_ok=True)
        for source in stage.iterdir():
            if (destination/source.name).is_symlink():raise ValueError('Draft symlink refused')
            shutil.copyfile(source, destination/source.name)
    return destination


def run(db_path=None, products_dir=None):
    if not guardrails.automation_allowed(db_path):return []
    import cubes
    if cubes.get_cube_state('instagram-team', db_path, default='on') == 'off':return []
    import design_review
    built=[]
    for aid, _pid, _url in design_review.live_packs(db_path):
        pack = design_review.pack_folder(aid, products_dir)
        if pack is None:continue
        try:
            if build(aid, pack, products_dir, db_path):built.append(aid)
        except (OSError, ValueError, KeyError):continue
    auto.put('instagram_drafts_ready', len(built), db_path)
    return built


def host(site, models, products_dir=None):
    """Copy only validated draft JPEGs of products already in the approved public catalog."""
    for model in models:
        aid=int(model['pack_id']); source=root(products_dir)/str(aid)
        if not (source/'draft.json').is_file():continue
        if (source/'draft.json').is_symlink():continue
        try:saved=json.loads((source/'draft.json').read_text())
        except (OSError,ValueError):continue
        if not isinstance(saved,dict):continue
        files=saved.get('files', {})
        if source.is_symlink() or not isinstance(files,dict) or set(files)!={f'slide{i}.jpg' for i in range(1,6)} or any(not (source/name).is_file() or (source/name).is_symlink() or
            hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest for name,digest in files.items()):continue
        import selltest_site
        target=selltest_site.safe_path(Path(site),Path('instagram')/str(aid));target.mkdir(parents=True,exist_ok=True)
        for name in files:
            if name not in {f'slide{i}.jpg' for i in range(1,6)}:raise ValueError('Unexpected draft image')
            shutil.copyfile(source/name,selltest_site.safe_path(target,name))
