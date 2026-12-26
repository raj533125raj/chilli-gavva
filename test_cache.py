"""Finished test packs, built once and used often. For tests only: the robot never imports this file.

A pack is kept under a name made from its whole recipe AND from every code, text, font and picture file that can
change it. Change one of them and the name changes, so an old pack can never answer for new code. Every caller gets
a fresh copy, so a test may break its own copy as it likes.

    import test_cache
    folder = test_cache.build_product(spec, 7, out_dir=products)     # same result as product_builder.build_product

Do NOT use it in a test that replaces a builder, a clock or a drawing function and then looks at the pack: the kept
pack was made without the replacement.
"""
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

try:
    import fcntl
except ImportError:  # not on Windows: then two processes may build the same pack, never share a half one
    fcntl = None

ROOT = Path(__file__).resolve().parent
PLACE = 'CHILLI_TEST_CACHE'
# Folders whose files can end up in a pack. Python files of the main folder are added in code_files().
PARTS = ('fonts', 'specs', 'recipes', 'site_assets/fonts')
TEXTS = ('.py', '.json', '.txt', '.csv', '.toml')
_CODE = {}
_OWN = None
NUMBER, NAME = 990000017, 'pack'            # stand-ins; every copy gets its own number and folder name
NUMBERED = ('build-format.json', 'listing.md')
COUNTS = {'built': 0, 'copied': 0, 'thrown_away': 0}


class NotATest(RuntimeError):
    """The cache was called outside a test run."""


def code_files(root=ROOT):
    root = Path(root)
    found = [path for path in root.iterdir() if path.is_file() and path.suffix in TEXTS]
    for part in PARTS:
        if (root / part).is_dir():
            found += [path for path in (root / part).rglob('*') if path.is_file() and '__pycache__' not in path.parts]
    return sorted(found)


def code_mark(root=ROOT):
    """One mark for all code and all material. Read again only when a size or a time stamp changed."""
    root = Path(root)
    files = code_files(root)
    stamp = tuple((str(path), (info := path.stat()).st_size, info.st_mtime_ns) for path in files)
    known = _CODE.get(str(root))
    if known and known[0] == stamp:
        return known[1]
    total = hashlib.sha256()
    for path in files:
        total.update(str(path.relative_to(root)).encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    _CODE[str(root)] = (stamp, total.hexdigest())
    return total.hexdigest()


def surroundings():
    """What else changes a pack: Python, Pillow, the PDF tool, the day and the robot's own switches."""
    try:
        import PIL
        pillow = PIL.__version__
    except ImportError:
        pillow = 'none'
    # Not in the name: where a test keeps its packs. No builder reads these two (looked at for all 27 kinds, 25 Dec 2026).
    switches = {name: value for name, value in os.environ.items() if name.startswith('CHILLI_') and name not in (
        PLACE, 'CHILLI_TEST_JOBS', 'CHILLI_TEST_CHUNK_TIMEOUT', 'CHILLI_PRODUCTS_DIR', 'CHILLI_MARKETING_DIR')}
    return [sys.version, pillow, bool(shutil.which('pdftoppm')), dt.datetime.now(dt.timezone.utc).date().isoformat(), switches]


def key(recipe, root=ROOT):
    text = json.dumps([recipe, surroundings(), code_mark(root)], sort_keys=True, ensure_ascii=False, default=repr)
    return hashlib.sha256(text.encode()).hexdigest()[:40]


def place():
    """The shared folder of this test run (set by tools/run_tests_chunked.py), else one for this process only."""
    global _OWN
    if os.environ.get('CHILLI_TEST') != '1':
        raise NotATest('test_cache is for tests only')
    shared = os.environ.get(PLACE, '').strip()
    if shared:
        Path(shared).mkdir(parents=True, exist_ok=True)
        return Path(shared)
    if _OWN is None or _OWN[0] != os.getpid() and not _OWN[1].is_dir():
        import atexit
        folder, owner = Path(tempfile.mkdtemp(prefix='test_packs_')), os.getpid()
        atexit.register(lambda: os.getpid() == owner and shutil.rmtree(folder, ignore_errors=True))
        _OWN = (owner, folder)
    return _OWN[1]


def contents(folder):
    folder = Path(folder)
    return {str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(folder.rglob('*')) if path.is_file()}


def whole(kept):
    """The kept result when every file is still exactly as it was written, else None."""
    try:
        paper = json.loads((kept / 'paper.json').read_text())
        return paper if contents(kept / 'files') == paper['files'] else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


@contextlib.contextmanager
def alone(base, name):
    """Only one process at a time makes this pack; the others wait for it and then copy."""
    with open(base / (name + '.lock'), 'a') as handle:
        if fcntl:
            fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def keep(recipe, make, root=ROOT):
    """Folder of the finished files and the value make() returned. make(folder) runs at most once per recipe."""
    base, name = place(), key(recipe, root)
    kept = base / name
    with alone(base, name):
        paper = whole(kept)
        if paper is None:
            if kept.exists():
                COUNTS['thrown_away'] += 1
                shutil.rmtree(kept)
            work = Path(tempfile.mkdtemp(prefix='making-', dir=base))
            try:
                (work / 'files').mkdir()
                value = make(work / 'files')
                paper = {'value': value, 'files': contents(work / 'files'), 'made': time.time()}
                (work / 'paper.json').write_text(json.dumps(paper))
                os.rename(work, kept)
            finally:
                shutil.rmtree(work, ignore_errors=True)
            COUNTS['built'] += 1
        else:
            COUNTS['copied'] += 1
    return kept / 'files', paper['value']


def copy(source, target):
    """A fresh copy with new time stamps, like files that were just built."""
    shutil.copytree(source, target, dirs_exist_ok=True, copy_function=shutil.copyfile)


@contextlib.contextmanager
def through():
    """Inside this block the robot's own steps (pipeline, launch pack) get their packs from here as well.

    For a test about what happens around a build. Not for a test that replaces a part of the builder itself."""
    from unittest import mock
    import product_builder
    real = product_builder.build_product

    def shared(spec, approval_id, out_dir=None, folder_name=None):
        if out_dir is None:
            return real(spec, approval_id, out_dir=out_dir, folder_name=folder_name)
        return build_product(spec, approval_id, out_dir=out_dir, folder_name=folder_name, real=real)
    with mock.patch.object(product_builder, 'build_product', shared):
        yield


@contextlib.contextmanager
def free_planners():
    """Inside this block the 54 free planner PDFs of the website are made once per test run, then copied.

    They depend on nothing but the edition, the paper and the first day of the week (planner_free._page). Making them
    is half the time of a website build. tests/test_u3_*.py look at the files themselves and do not use this."""
    from unittest import mock
    import planner_free
    real = planner_free.shop.sample
    if getattr(real, 'from_cache', False):     # already on (a file and its base class): a second layer would wait for itself
        yield
        return

    def shared(target, edition, size, first):
        def make(folder):
            real(str(folder / 'sample.pdf'), edition, size, first)
        files, _ = keep(['free planner', edition, size, first], make)
        shutil.copyfile(files / 'sample.pdf', target)
    shared.from_cache = True
    with mock.patch.object(planner_free.shop, 'sample', shared):
        yield


@contextlib.contextmanager
def shop_pictures():
    """Inside this block two packs with the same page pictures, words and colours share one set of shop pictures.

    For a test with many packs of a few recipes. The pictures themselves: tests/test_*images*.py."""
    from unittest import mock
    import gumroad_images as shop
    real = shop.build_gumroad_images

    def shared(pack_dir, out_dir):
        pack, out = Path(pack_dir).resolve(), Path(out_dir).resolve()
        meta, theme = shop._product_meta(pack), shop._theme(pack)
        pages = [[page.mode, page.size, hashlib.sha256(page.tobytes()).hexdigest()] for page in shop._pages(pack, theme, meta['name'])]
        files, names = keep(['shop pictures', meta, repr(theme), pages], lambda folder: [os.path.basename(path) for path in real(pack, folder)])
        copy(files, out)
        return [str(out / name) for name in names]
    with mock.patch.object(shop, 'build_gumroad_images', shared):
        yield


@contextlib.contextmanager
def pages_read_once():
    """Inside this block the check for private data and amounts reads each different page text once.

    The answer depends on the text alone. A page that changed by one letter is read again, and a page that is refused
    is refused every time (an error is never kept). For a test that builds the same website several times."""
    import functools
    from unittest import mock
    import selltest_site
    with mock.patch.object(selltest_site, 'public_check', functools.lru_cache(maxsize=None)(selltest_site.public_check)):
        yield


# Free pages with their own tests; a test about one product page, an article or a Pin does not look at them.
BIG_PARTS = ('planner_free', 'app_pages', 'book_pages', 'template_pages', 'es_pages', 'india_pages', 'calendar_pages', 'calendar_2028')


@contextlib.contextmanager
def small_site(keep=()):
    """Inside this block the website is built without the big groups of free pages (1.5 seconds instead of 3.7).
    keep: groups that this question needs after all.

    Only for tests that build the site on the way to another question. The whole site is checked by test_cxgc_catalog,
    test_p3_launch_check and test_t4_*.py: a class says WHOLE_SITE = True when it looks at all of it."""
    from unittest import mock
    import site_extras
    with mock.patch.object(site_extras, 'PARTS', tuple(part for part in site_extras.PARTS if part[0] not in BIG_PARTS or part[0] in keep)):
        yield


def build_product(spec, approval_id, out_dir=None, folder_name=None, real=None):
    """product_builder.build_product, but a pack that was already made in this test run is only copied."""
    import product_builder
    import next_step
    import product_year
    import resume_profiles
    real = real or product_builder.build_product
    if out_dir is None:
        raise ValueError('a test must name its own products folder')
    fresh = product_year.refresh(spec)
    try:
        json.dumps(fresh)
        sure = not next_step.is_on()   # that line in a pack comes from the shop's own list of the moment
    except (TypeError, ValueError):    # something in the recipe has no stable text
        sure = False
    if not sure:                       # never guess, build it
        return real(spec, approval_id, out_dir=out_dir, folder_name=folder_name)

    def make(folder):
        return real(spec, number, out_dir=str(folder), folder_name=NAME)
    # Six live packs get their own files because of their number (resume_profiles.BY_ID): they are kept apart.
    number = NUMBER if type(approval_id) is int and approval_id not in resume_profiles.BY_ID else approval_id
    files, name = keep(['build_product', fresh, number], make)
    target = Path(out_dir) / (folder_name or f"{approval_id}-{fresh['short_name']}")
    if number == approval_id:
        copy(files / name, target)
        return target.name
    # The number of the draft stands in two small text files and nowhere else (looked at for all 27 kinds, 24 Dec
    # 2026). Should it ever turn up in another file, the kept pack is not good enough: build a real one.
    mark, places = str(NUMBER).encode(), {}
    for path in sorted((files / name).rglob('*')):
        if path.is_file() and mark in (data := path.read_bytes()):
            places[str(path.relative_to(files / name))] = data
    if set(places) - set(NUMBERED):
        return real(spec, approval_id, out_dir=out_dir, folder_name=folder_name)
    copy(files / name, target)
    for place, data in places.items():
        (target / place).write_bytes(data.replace(mark, str(approval_id).encode()))
    return target.name


def dressed(spec, approval_id, base):
    """tools/sell_proof.dress, but a pack that was already dressed in this test run is only copied to base."""
    from tools import sell_proof
    import next_step
    import product_year

    class Unsure(Exception):
        """A step was too slow or failed on this busy computer: use this result once, never keep it."""

    def make(folder):
        facts = sell_proof.dress(spec, approval_id, folder)
        if facts['failed']:
            raise Unsure
        return facts
    marks = [code_mark(ROOT / name) for name in ('marketing', 'tools', 'scripts')]
    try:
        recipe = ['dressed', product_year.refresh(spec), approval_id, marks]
        json.dumps(recipe)
        if next_step.is_on():
            raise Unsure
        files, facts = keep(recipe, make)
    except (TypeError, ValueError, Unsure):
        return sell_proof.dress(spec, approval_id, base)
    shutil.copytree(files, base, dirs_exist_ok=True)      # with the old time stamps: the order of the steps stays visible
    return dict(facts)
