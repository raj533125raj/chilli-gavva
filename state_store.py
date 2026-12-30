"""Keep the robot's saved state, encrypted, in official GitHub Release assets: the products and the database.

Only encrypted bytes leave the runner. A pointer is written only after upload
succeeds; downloads are verified before replacing any local file. Recovery from
an older pointer restores its committed encrypted database at the same time.

The database has three forms, and the reader knows all of them: the file in git, the squeezed file in git
(scripts/db_crypt.py opens both), and a file state-<hash>.db.enc in the release that products.version names
under "database". Database and products are one pair because one small committed file names both.
A database file that is tracked in git is never older than the pointer beside it (the save that moves the
database to the release takes the file out of the tree), so it always wins.
"""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent
ARCHIVE = 'products.tar.gz.enc'
POINTER = 'products.version'
TAG = 'robot-state'
CHUNK = 1024 * 1024
DUAL_SAVES = 6
MAX_ASSET_SIZE = 2 * 1024 ** 3
DATABASE = 'agent_data.db.enc'
# Where a save writes the database. 'git': the file in git, as always. 'both': git and the release.
# 'release': only the release, once DUAL_SAVES good saves in a row proved it; one pair a week stays in git.
# 31 Dec 2026, lead: step one of three. Back = the word 'git'; 'release' comes after a quiet week of 'both' on the real GitHub.
DATABASE_MODE = 'both'
DATABASE_MODES = ('git', 'both', 'release')
ASSET_NAME = re.compile(r'(?:products-[a-f0-9]{16}\.tar\.gz\.enc|state-[a-f0-9]{16}\.db\.enc)')
TRIES = 3               # a short network trouble is not a reason to stop, and never a reason to go back in time
PAUSE = 2.0


class StoreError(Exception):
    pass


class StoreAway(StoreError):
    """GitHub did not answer, or answered "not now" (rate limit, rights, its own trouble): everything but 404.
    Nothing is known about the files then, so nothing older may take their place."""


def database_mode(environ=None):
    mode = (os.environ if environ is None else environ).get('DATABASE_MODE') or DATABASE_MODE
    return mode if mode in DATABASE_MODES else 'git'


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(CHUNK), b''):
            digest.update(block)
    return digest.hexdigest()


def atomic(path, data):
    from atomic_state import write_bytes
    write_bytes(path, data)


def validate(pointer):
    if not isinstance(pointer, dict):
        raise StoreError('Invalid products pointer')
    digest = pointer.get('sha256', '')
    if (not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest) or
            type(pointer.get('size')) is not int or pointer['size'] <= 0 or
            pointer.get('asset') != 'products-' + digest[:16] + '.tar.gz.enc'):
        raise StoreError('Invalid products pointer')
    return pointer


def validate_database(reference):
    if not isinstance(reference, dict):
        raise StoreError('Invalid database pointer')
    digest = reference.get('sha256', '')
    if (not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest) or
            type(reference.get('size')) is not int or reference['size'] <= 0 or
            reference.get('asset') != 'state-' + digest[:16] + '.db.enc'):
        raise StoreError('Invalid database pointer')
    return reference


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != 'https':
            raise StoreError('Unsafe products redirect')
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if urllib.parse.urlsplit(req.full_url).netloc != urllib.parse.urlsplit(newurl).netloc:
            redirected.remove_header('Authorization')
        return redirected


class GitHub:
    def __init__(self, repo, token, transport=None, reader=False):
        """`reader`: without a key; a public repository lets everybody read its release files."""
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo or '') or not (token or reader):
            raise StoreError('Products storage credentials unavailable')
        self.repo, self.token = repo, token
        self.transport = transport or urllib.request.build_opener(SafeRedirect()).open
        self.base = 'https://api.github.com/repos/' + repo

    def request(self, method, url, data=None, binary=False, size=None):
        headers = {'Authorization': 'Bearer ' + self.token,
                   # Uploads contain binary bytes but return JSON metadata. Only
                   # a download negotiates an octet-stream response.
                   'Accept': 'application/octet-stream' if binary and method == 'GET' else 'application/vnd.github+json',
                   'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'chilli-state-store'}
        if not self.token:
            del headers['Authorization']
        if data is not None:
            headers['Content-Type'] = 'application/octet-stream' if binary else 'application/json'
            if size is not None:
                headers['Content-Length'] = str(size)
        try:
            return self.transport(urllib.request.Request(url, data=data, headers=headers, method=method),
                                  timeout=120 if binary and method == 'POST' else 45)
        except (OSError, urllib.error.URLError) as exc:
            # Never render a request, URL query, response body or token.
            code = getattr(exc, 'code', None)
            raise (StoreError if code == 404 else StoreAway)('Products API unavailable' + (f' (HTTP {code})' if code else '')) from None

    def json(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        with self.request(method, self.base + path, data) as response:
            raw = response.read()
        return json.loads(raw) if raw else None

    def release(self, create=False):
        try:
            return self.json('GET', '/releases/tags/' + TAG)
        except StoreError as exc:
            if '(HTTP 404)' not in str(exc) or not create:
                raise
        try:
            return self.json('POST', '/releases', {'tag_name': TAG, 'name': 'Encrypted robot state',
                                                 'draft': False, 'prerelease': False})
        except StoreError as exc:
            if '(HTTP 422)' not in str(exc):
                raise
            return self.json('GET', '/releases/tags/' + TAG)

    def assets(self, release_id):
        found = []
        for page in range(1, 101):
            rows = self.json('GET', f'/releases/{int(release_id)}/assets?per_page=100&page={page}')
            found.extend(rows)
            if len(rows) < 100:
                return found
        raise StoreError('Too many products assets')

    def download(self, asset, target):
        with self.request('GET', self.base + '/releases/assets/' + str(int(asset['id'])), binary=True) as response:
            with Path(target).open('wb') as stream:
                for block in iter(lambda: response.read(CHUNK), b''):
                    stream.write(block)


def _publish(path, pointer, client, label):
    """Upload one encrypted file under the name in `pointer`, or find it there whole. The label carries its checksum."""
    if pointer['size'] >= MAX_ASSET_SIZE:
        raise StoreError('Products asset exceeds 2 GB limit')
    release = client.release(create=True)
    assets = client.assets(release['id'])
    existing = next((a for a in assets if a['name'] == pointer['asset']), None)
    if existing is not None and existing.get('state') == 'starter':
        # GitHub can leave a starter after an upstream upload error. It blocks
        # every subsequent POST with 422 until explicitly removed.
        client.json('DELETE', '/releases/assets/' + str(int(existing['id'])))
        existing = None
    if existing is not None:
        # A failed/partial upload must never be accepted just because its name exists.
        if (existing.get('state') != 'uploaded' or existing.get('size') != pointer['size'] or
                not str(existing.get('label')).startswith('sha256:' + pointer['sha256'])):
            raise StoreError('Existing products asset is incomplete')
    else:
        url = ('https://uploads.github.com/repos/' + client.repo + '/releases/' + str(int(release['id'])) +
               '/assets?' + urllib.parse.urlencode({'name': pointer['asset'], 'label': label}))
        with Path(path).open('rb') as stream:
            with client.request('POST', url, stream, binary=True, size=pointer['size']) as response:
                existing = json.loads(response.read())
        if existing.get('state') != 'uploaded' or existing.get('size') != pointer['size']:
            raise StoreError('Products upload incomplete')
    return existing


def publish_archive(archive, client):
    archive = Path(archive)
    pointer = {'sha256': sha256(archive), 'size': archive.stat().st_size}
    pointer['asset'] = 'products-' + pointer['sha256'][:16] + '.tar.gz.enc'
    _publish(archive, validate(pointer), client, 'sha256:' + pointer['sha256'])
    return pointer


def publish_database(path, client, products=''):
    """Upload the encrypted database, read it back, compare. Its label names the products it belongs to."""
    path = Path(path)
    pointer = {'sha256': sha256(path), 'size': path.stat().st_size}
    pointer['asset'] = 'state-' + pointer['sha256'][:16] + '.db.enc'
    asset = _publish(path, validate_database(pointer), client, 'sha256:' + pointer['sha256'] + (' ' + products if products else ''))
    with tempfile.TemporaryDirectory(prefix='state-back-') as folder:
        back = Path(folder) / 'back'
        client.download(asset, back)
        if back.stat().st_size != pointer['size'] or sha256(back) != pointer['sha256']:
            client.json('DELETE', '/releases/assets/' + str(int(asset['id'])))
            raise StoreError('Database upload came back different')
    return pointer


KEEP_STATES, KEEP_PRODUCTS, KEEP_DAYS = 30, 3, 30


def _made(asset):
    try:
        made = dt.datetime.fromisoformat(str(asset.get('created_at')).replace('Z', '+00:00'))
        return made if made.tzinfo else made.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def removable(assets, named, now=None):
    """The release files that no rule keeps. One rule for both kinds: the newest 30 databases and 3 product archives,
    one pair a day for 30 days, one pair a month for ever. The label of a database names its products, so a kept database
    keeps its products too. Whatever is not surely ours, has no readable date or is younger than an hour stays."""
    now = now or dt.datetime.now(dt.timezone.utc)
    ours = [(a, _made(a)) for a in assets if ASSET_NAME.fullmatch(str(a.get('name', '')))]
    ours = sorted((pair for pair in ours if pair[1]), key=lambda pair: (pair[1], int(pair[0]['id'])), reverse=True)
    whole = [pair for pair in ours if pair[0].get('state', 'uploaded') == 'uploaded']
    if not set(named) <= {a['name'] for a, _ in whole}:
        raise StoreError('The release list does not hold the current pair; nothing is removed')
    keep = set(named)
    for start, newest in (('state-', KEEP_STATES), ('products-', KEEP_PRODUCTS)):
        rows, days, months = [pair for pair in whole if pair[0]['name'].startswith(start)], set(), set()
        for number, (asset, made) in enumerate(rows):
            day, month = made.date(), (made.year, made.month)
            if number < newest or (day not in days and (now - made).days < KEEP_DAYS) or month not in months:
                keep.add(asset['name'])
                if start == 'state-':
                    keep.update(word for word in str(asset.get('label') or '').split() if ASSET_NAME.fullmatch(word))
            days.add(day)
            months.add(month)
    return [asset for asset, made in ours if asset['name'] not in keep and now - made > dt.timedelta(hours=1)]


def names_of(pointer):
    """Every release file that this pointer still names. `current` must be there; older ones may be gone already."""
    rows = [pointer, *(pointer.get('previous') or []), pointer.get('last_parts') or {}]
    return {row['asset'] for row in rows if row.get('asset')} | {row['database']['asset'] for row in rows if row.get('database')}


def prune_all(client, pointer, now=None, dry=False):
    """Remove what no rule keeps (`dry`: only name it). Two robots at once are fine: what the other one removed is gone."""
    assets = client.assets(client.release()['id'])
    here = {a.get('name') for a in assets}
    must = {pointer['asset'], *([pointer['database']['asset']] if pointer.get('database') else [])}
    removed = removable(assets, must | (names_of(pointer) & here), now)
    for asset in [] if dry else removed:
        try:
            client.json('DELETE', '/releases/assets/' + str(int(asset['id'])))
        except StoreError as exc:
            if '(HTTP 404)' not in str(exc):
                raise
    return [asset['name'] for asset in removed]


def prune(client, keep=3, current=None):
    """The rule of the products alone, as long as the database is in git (DATABASE_MODE = 'git').

    Run only after the pointer/database commit has been saved successfully."""
    release = client.release()
    assets = [a for a in client.assets(release['id'])
              if re.fullmatch(r'products-[a-f0-9]{16}\.tar\.gz\.enc', a.get('name', ''))]
    assets.sort(key=lambda a: (a.get('name') == current, a.get('created_at', ''), int(a['id'])), reverse=True)
    for asset in assets[keep:]:
        client.json('DELETE', '/releases/assets/' + str(int(asset['id'])))


def patiently(action, *args):
    """Ask again when GitHub does not answer; every other problem is final at once."""
    for attempt in range(1, TRIES + 1):
        try:
            return action(*args)
        except StoreAway:
            if attempt == TRIES:
                raise
            time.sleep(PAUSE * attempt)


def download_checked(pointer, client, target):
    (validate_database if str(pointer.get('asset')).startswith('state-') else validate)(pointer)
    assets = client.assets(client.release()['id'])
    asset = next((a for a in assets if a['name'] == pointer['asset']), None)
    if not asset:
        raise StoreError('Products asset missing')
    temporary = Path(str(target) + '.downloading')
    try:
        try:
            client.download(asset, temporary)
        except (OSError, EOFError) as exc:          # the line broke in the middle of the file
            raise StoreAway('Products download stopped') from exc
        if temporary.stat().st_size != pointer['size'] or sha256(temporary) != pointer['sha256']:
            raise StoreError('Products checksum mismatch')
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def tracked_database(root):
    """True when the committed state holds the database file itself (forms 1 and 2)."""
    return subprocess.run(['git', 'cat-file', '-e', 'HEAD:' + DATABASE], cwd=root, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def fetch_database(reference, client):
    """The checked bytes of a database that lives in the release."""
    if client is None:
        raise StoreAway('Database storage credentials unavailable')
    with tempfile.TemporaryDirectory(prefix='state-get-') as folder:
        target = Path(folder) / 'database'
        patiently(download_checked, validate_database(reference), client, target)
        return target.read_bytes()


def database_at(root, revision, pointer, client=None):
    """The encrypted database of one older save, from git or from the release."""
    try:
        return subprocess.check_output(['git', 'show', revision + ':' + DATABASE], cwd=root, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return fetch_database(pointer.get('database'), client)


def restore_database(root, pointer, client):
    """Put the newest database into place. Raises StoreAway (try later) or StoreError (missing or damaged)."""
    path, reference = Path(root) / DATABASE, (pointer or {}).get('database')
    if not reference or tracked_database(root):
        return 'git'
    validate_database(reference)
    if path.is_file() and path.stat().st_size == reference['size'] and sha256(path) == reference['sha256']:
        return 'here'
    atomic(path, fetch_database(reference, client))
    return 'release'


def previous_snapshots(root, client=None, same_products=False):
    """Read distinct earlier pointer/DB pairs, including exact refs beyond shallow history.

    `same_products`: today's database file is the damaged one, so the last save before it is wanted, whatever its products are."""
    root = Path(root)
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL)
    try:
        current = json.loads((root / POINTER).read_text())
        seen = set() if same_products else {current.get('asset')}
        spoiled, revisions = (current.get('database') or {}).get('sha256'), []
        from tools.last_green import ensure_revision
        for reference in current.get('previous') or []:
            try:
                validate(reference)
                revision = reference.get('revision', '')
            except (StoreError, ValueError, TypeError):
                continue
            if isinstance(revision, str) and re.fullmatch('[a-f0-9]{40}', revision) and reference['asset'] not in seen:
                revisions.append((revision, reference))
        # Legacy pointers lack exact refs. Search bounded available history, but
        # never retry today's damaged asset just because a counter changed.
        if not same_products:
            revisions += [(r, None) for r in git('log', '-n', '50', '--format=%H', '--', POINTER).decode().splitlines()]
        if same_products:           # the newest save first, whatever its products are; then the two named pairs
            revisions = [(r, None) for r in git('log', '-n', '50', '--format=%H', '--', POINTER).decode().splitlines()] + revisions
        for revision, reference in revisions:
            if reference and reference.get('database') and reference['asset'] not in seen:
                # Both files are named here, so the history is not needed (it may be short or new).
                try:
                    database = fetch_database(reference['database'], client)
                except StoreAway:
                    raise
                except StoreError:
                    continue
                seen.add(reference['asset'])
                yield {**{key: reference[key] for key in ('asset', 'sha256', 'size', 'database')}, 'mode': 'release', 'dual': False}, database
                continue
            if reference and not ensure_revision(root, revision):
                continue
            try:
                old = validate(json.loads(git('show', revision + ':' + POINTER)))
                if old.get('asset') in seen:
                    continue
                if reference and any(old.get(key) != reference[key] for key in ('asset', 'sha256', 'size')):
                    continue
                if same_products and (old.get('database') or {}).get('sha256') == spoiled:
                    continue
                database = database_at(root, revision, old, client)
            except StoreAway:
                raise
            except (OSError, ValueError, StoreError, subprocess.CalledProcessError):
                continue
            seen.add((old['asset'], revision) if same_products else old['asset'])
            yield old, database
            if len(seen) >= 3:
                break
    except StoreAway:
        raise
    except (OSError, ValueError, subprocess.CalledProcessError):
        return


def snapshot_references(root, old, new_asset):
    """Carry two distinct paired commit refs across unchanged-archive saves."""
    try:
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root,
                                           stderr=subprocess.DEVNULL).decode().strip()
        committed = json.loads(subprocess.check_output(['git', 'show', 'HEAD:' + POINTER], cwd=root,
                                                        stderr=subprocess.DEVNULL))
    except (OSError, ValueError, subprocess.CalledProcessError):
        revision, committed = '', old
    references = list(committed.get('previous') or [])
    if revision and committed.get('mode') != 'parts' and committed.get('asset') != new_asset:
        references.insert(0, {key: committed[key] for key in ('asset', 'sha256', 'size', 'database') if key in committed})
        references[0]['revision'] = revision
    result, seen = [], {new_asset}
    for reference in references:
        try:
            validate(reference)
            if re.fullmatch('[a-f0-9]{40}', reference.get('revision', '')) and reference['asset'] not in seen:
                result.append(reference)
                seen.add(reference['asset'])
        except (StoreError, ValueError, TypeError):
            continue
        if len(result) == 2:
            break
    return result


def install_previous(root, pointer, database, candidate):
    """Install the verified archive/DB/pointer pair, rolling back file IO failures."""
    database_path = root / 'agent_data.db.enc'
    pointer_path = root / POINTER
    staged_db = root / 'agent_data.db.enc.pair-stage'
    staged_pointer = root / (POINTER + '.pair-stage')
    files = [(candidate, root / ARCHIVE), (staged_db, database_path), (staged_pointer, pointer_path)]
    backed, installed = [], []
    try:
        if any(Path(str(target) + '.pair-backup').exists() for _, target in files):
            raise StoreError('Previous products recovery incomplete; fresh checkout required')
        atomic(staged_db, database)
        atomic(staged_pointer, (json.dumps(pointer, sort_keys=True) + '\n').encode())
        for _, target in files:
            if target.exists():
                backup = Path(str(target) + '.pair-backup')
                os.replace(target, backup)
                backed.append((target, backup))
        for source, target in files:
            os.replace(source, target)
            installed.append(target)
    except OSError:
        for target in installed:
            target.unlink(missing_ok=True)
        for target, backup in reversed(backed):
            os.replace(backup, target)
        raise StoreError('Paired products recovery could not be installed') from None
    else:
        for _, backup in backed:
            backup.unlink(missing_ok=True)
    finally:
        for source, _ in files:
            source.unlink(missing_ok=True)


def parts_of(root, revision, target):
    """Join the parts as one older save holds them (the newest tree may not carry them any more)."""
    from scripts import product_parts
    names = subprocess.run(['git', 'ls-tree', '--name-only', revision, product_parts.PARTS_DIR + '/'], cwd=root,
                           capture_output=True, text=True).stdout.split()
    if not names:
        return False
    with tempfile.TemporaryDirectory(prefix='parts-', dir=Path(target).parent) as folder:
        for name in names:
            with (Path(folder) / Path(name).name).open('wb') as stream:
                subprocess.run(['git', 'show', revision + ':' + name], cwd=root, stdout=stream, stderr=subprocess.DEVNULL, check=True)
        return product_parts.join(str(target), folder)


def restore_archive(root=ROOT, client=None, previous=None):
    """Bring the newest pair into place. An older pair is taken only when a file of the newest one is proven missing
    or damaged; when GitHub just does not answer, this stops and changes nothing (the next run tries again)."""
    root = Path(root)
    pointer_path, archive = root / POINTER, root / ARCHIVE
    pointer = json.loads(pointer_path.read_text()) if pointer_path.exists() else None
    client_for_products = client
    if pointer:
        try:
            restore_database(root, pointer, client)
        except StoreAway:
            raise
        except (StoreError, OSError, ValueError, KeyError, TypeError, AttributeError):
            for old, database in previous if previous is not None else previous_snapshots(root, client, same_products=True):
                candidate = root / (ARCHIVE + '.previous')
                try:
                    patiently(download_checked, old, client, candidate)
                except StoreAway:
                    raise
                except (StoreError, OSError, ValueError, KeyError, TypeError, AttributeError):
                    continue
                install_previous(root, old, database, candidate)
                return 'previous paired snapshot'
            if pointer.get('dual', True) or not pointer.get('last_parts'):
                raise StoreError('No verified database available') from None
            client_for_products = None                      # today's products have no database any more: the retained pair is left
    if pointer and pointer.get('mode') != 'parts' and client_for_products is not None:
        try:
            patiently(download_checked, pointer, client, archive)
            return 'release'
        except StoreAway:
            # Parts of today's archive are as good as the download (checked below). The retained parts of an older save
            # are not: their database can be weeks old, and going back would list, post and answer everything twice.
            if not pointer.get('dual', True):
                raise
        except (StoreError, OSError, ValueError, KeyError, TypeError, AttributeError):
            # Roll back the DB as well: previous products with today's DB is unsafe.
            for old, database in previous if previous is not None else previous_snapshots(root, client):
                candidate = root / (ARCHIVE + '.previous')
                try:
                    patiently(download_checked, old, client, candidate)
                except StoreAway:
                    raise
                except (StoreError, OSError, ValueError, KeyError, TypeError, AttributeError):
                    continue
                install_previous(root, old, database, candidate)
                return 'previous paired snapshot'
    if pointer and not pointer.get('dual', True) and pointer.get('last_parts'):
        # Retained parts belong to an older DB. Restore the exact committed pair,
        # never silently combine yesterday's products with today's database.
        reference = validate(pointer['last_parts'])
        revision = reference.get('revision', '')
        if not re.fullmatch('[a-f0-9]{40}', revision):
            raise StoreError('Invalid retained parts revision')
        from tools.last_green import ensure_revision
        if not ensure_revision(root, revision):
            raise StoreError('Retained parts revision unavailable')
        try:
            old = validate(json.loads(subprocess.check_output(['git', 'show', revision + ':' + POINTER], cwd=root)))
            database = database_at(root, revision, old, client)
        except (OSError, ValueError, subprocess.CalledProcessError):
            raise StoreError('Retained parts pair unavailable') from None
        if any(old[key] != reference[key] for key in ('asset', 'sha256', 'size')):
            raise StoreError('Retained parts pointer mismatch')
        from scripts import product_parts
        candidate = root / (ARCHIVE + '.last-parts')
        try:
            if not (product_parts.join(str(candidate), str(root / product_parts.PARTS_DIR)) or parts_of(root, revision, candidate)):
                raise StoreError('Retained parts unavailable')
            if candidate.stat().st_size != old['size'] or sha256(candidate) != old['sha256']:
                raise StoreError('Retained parts checksum mismatch')
            install_previous(root, old, database, candidate)
        finally:
            candidate.unlink(missing_ok=True)
        return 'last parts paired snapshot'
    from scripts import product_parts
    if product_parts.join(str(archive), str(root / product_parts.PARTS_DIR)):
        if pointer and (sha256(archive) != pointer.get('sha256') or archive.stat().st_size != pointer.get('size')):
            raise StoreError('Fallback parts do not match the database pointer')
        return 'parts'
    if pointer:
        raise StoreError('No verified products snapshot available')
    # Legacy checkout with a single committed encrypted archive.
    if archive.is_file():
        return 'legacy'
    return 'empty'


def prepare_save(root=ROOT, client=None, send=None):
    """Called once per real save, before encrypting the database and committing."""
    root = Path(root)
    path = root / POINTER
    old = json.loads(path.read_text()) if path.exists() else {}
    raw_count = old.get('successful_saves', 0)
    count = raw_count if type(raw_count) is int and raw_count >= 0 else 0
    from scripts import product_parts
    failure = None
    try:
        if client is None:
            raise StoreError('Products storage credentials unavailable')
        pointer = publish_archive(root / ARCHIVE, client)
        pointer.update(mode='release', successful_saves=count + 1, dual=count < DUAL_SAVES)
    except (StoreError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        code = re.search(r'HTTP ([1-5][0-9]{2})', str(exc)) if isinstance(exc, StoreError) else None
        failure = ('HTTP ' + code.group(1) if code else 'asset size limit' if isinstance(exc, StoreError) and '2 GB limit' in str(exc)
                   else 'credentials unavailable' if client is None else 'upload unavailable')
        # A failed upload cannot leave a pointer to an absent asset. Resume parts
        # even after migration, so a temporary Release outage never loses work.
        digest = sha256(root / ARCHIVE)
        if isinstance(exc, StoreAway) and old.get('mode') == 'release' and not old.get('dual', True) and old.get('sha256') == digest:
            # The same products as at the last save: their copy in the release is good already, git needs no parts.
            pointer = {**{key: old[key] for key in ('asset', 'sha256', 'size')}, 'mode': 'release', 'dual': False, 'successful_saves': count}
        else:
            pointer = dict(asset='products-' + digest[:16] + '.tar.gz.enc', sha256=digest,
                           size=(root / ARCHIVE).stat().st_size, mode='parts',
                           successful_saves=0, dual=True)
    pointer['previous'] = snapshot_references(root, old, pointer['asset'])
    pointer['last_parts'] = old.get('last_parts')
    if not pointer['dual'] and old.get('dual', True):
        try:
            revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root,
                                               stderr=subprocess.DEVNULL).decode().strip()
            committed = validate(json.loads(subprocess.check_output(
                ['git', 'show', 'HEAD:' + POINTER], cwd=root, stderr=subprocess.DEVNULL)))
            if committed.get('database'):
                validate_database(committed['database'])            # that save's database is in the release; prune keeps it
            elif not tracked_database(root):
                raise StoreError('No committed database beside the parts')
            pointer['last_parts'] = {key: committed[key] for key in ('asset', 'sha256', 'size', 'database') if key in committed}
            pointer['last_parts']['revision'] = revision
        except (OSError, ValueError, StoreError, subprocess.CalledProcessError):
            # Do not retire dual writes without a committed paired rollback.
            pointer['dual'] = True
    if old.get('database_saves'):
        pointer['database_saves'] = old['database_saves']       # save_database, the next step, goes on counting
    pointer['release_ok'] = failure is None
    pointer['release_error'] = failure
    pointer['migration_notified'] = bool(old.get('migration_notified'))
    pointer['size_notified'] = bool(old.get('size_notified'))
    if pointer['dual']:
        product_parts.split(str(root / ARCHIVE), str(root / product_parts.PARTS_DIR))
    if send and not pointer['dual'] and not pointer['migration_notified']:
        pointer['migration_notified'] = bool(send('Products storage marindi ✅'))
    if send and pointer['size'] > 1_500_000_000 and not pointer['size_notified']:
        pointer['size_notified'] = bool(send('Products backup size ekkuva; old Packs archive check cheyandi.'))
    atomic(path, (json.dumps(pointer, sort_keys=True) + '\n').encode())
    return pointer


def save_database(root=ROOT, client=None, send=None, mode=None, now=None):
    """Called once per real save, after encrypting: the second half of the pair. Returns True when git must keep the file.

    Whatever goes wrong with the release, the database goes into git as before, so a save is never lost."""
    root, mode = Path(root), mode or database_mode()
    path = root / POINTER
    pointer = json.loads(path.read_text())
    old = pointer.pop('database_saves', None) or {}
    pointer.pop('database', None)
    if mode == 'git':
        atomic(path, (json.dumps(pointer, sort_keys=True) + '\n').encode())
        return True
    week = '{}-W{:02}'.format(*(now or dt.datetime.now(dt.timezone.utc)).isocalendar()[:2])
    good = old.get('good') if type(old.get('good')) is int and old['good'] >= 0 else 0
    proven, told, error = old.get('proven') is True, old.get('told') is True, None
    try:
        if client is None:
            raise StoreError('Database storage credentials unavailable')
        pointer['database'] = publish_database(root / DATABASE, client, pointer.get('asset', ''))
        good, told = good + 1, False
        proven = proven or good >= DUAL_SAVES
    except (StoreError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        code = re.search(r'HTTP ([1-5][0-9]{2})', str(exc))
        good, error = 0, 'HTTP ' + code.group(1) if code else 'credentials unavailable' if client is None else 'upload unavailable'
        if send and not told:
            told = bool(send('Database copy GitHub Release ki vellaledu; git lo safe ga save ayindi. Robot malli try chestundi.'))
    in_git = bool(error) or mode == 'both' or not proven or old.get('week') != week
    pointer['database_saves'] = {'good': good, 'proven': proven, 'told': told, 'error': error, 'git': in_git,
                                 'week': week if in_git else old.get('week')}
    atomic(path, (json.dumps(pointer, sort_keys=True) + '\n').encode())
    return in_git


def health_line(root=ROOT):
    """Fixed public-safe wording; never expose API messages or pointer contents."""
    try:
        pointer = json.loads((Path(root) / POINTER).read_text())
        count = max(0, int(pointer.get('successful_saves', 0)))
        if pointer.get('release_ok') is True:
            return 'Products: Release OK; ' + ('dual ' if pointer.get('dual') else 'release ') + str(count)
        error = pointer.get('release_error')
        error = error if error in ('credentials unavailable', 'upload unavailable') or re.fullmatch(r'HTTP [1-5][0-9]{2}', str(error)) else 'not confirmed'
        return 'Products: Release ' + error + '; parts backup'
    except (OSError, ValueError, TypeError):
        return 'Products: storage record ledu'


def storage_line(root=ROOT):
    """Owner health wording; the existing public Products schema remains compatible."""
    try:
        pointer = json.loads((Path(root) / POINTER).read_text())
        if pointer.get('release_ok') is True and pointer.get('mode') == 'release':
            count = pointer.get('successful_saves')
            progress = f'; dual saves {count}/{DUAL_SAVES}' if pointer.get('dual') and type(count) is int else ''
            return 'Storage: release ✅' + progress
        error = pointer.get('release_error')
        reasons = {'credentials unavailable': 'Release access ledu',
                   'upload unavailable': 'Release upload confirm kaaledu',
                   'asset size limit': 'archive 2 GB limit daatindi',
                   'HTTP 403': 'Release write access ledu (403)',
                   'HTTP 401': 'Release access sari ledu (401)',
                   'HTTP 422': 'Release asset incomplete (422)'}
        reason = reasons.get(error, 'Release confirm kaaledu')
        if not pointer.get('release_ok') and 'release_ok' not in pointer:
            reason = 'paata save code; update pending'
        return 'Storage: parts (' + reason + ')'
    except (OSError, ValueError, TypeError):
        return 'Storage: parts (save record ledu)'


def configured_client():
    """Keep credential access inside the existing authenticated transport."""
    try:
        return GitHub(os.environ.get('GITHUB_REPOSITORY'), os.environ.get('GITHUB_TOKEN'))
    except StoreError:
        return None


def authentication_headers(client=None):
    """Return only optional expiry metadata from a read-only repository probe."""
    client = client or configured_client()
    if client is None:
        return {}
    with client.request('GET', client.base) as response:
        value = response.headers.get('GitHub-Authentication-Token-Expiration')
        return {'github-authentication-token-expiration': value} if isinstance(value, str) else {}


def queue_notice(text, db_path=None):
    """A durable card enqueue is acceptance; it need not send immediately."""
    import message_diet
    group = ('Products storage marindi' if text == 'Products storage marindi ✅' else
             'Database copy check' if text.startswith('Database ') else 'Products backup check')
    return message_diet.enqueue(text, db_path=db_path, group=group)


def verify_local(root=ROOT):
    root = Path(root)
    archive = root / ARCHIVE
    if not archive.exists():
        from scripts import product_parts
        product_parts.join(str(archive), str(root / product_parts.PARTS_DIR))
    pointer = root / POINTER
    if pointer.exists():
        value = validate(json.loads(pointer.read_text()))
        if sha256(archive) != value['sha256'] or archive.stat().st_size != value['size']:
            raise StoreError('Local products do not match the database pointer')
    return True


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('restore', 'prepare-save', 'save-database', 'needs-database', 'prune', 'verify-local', 'needs-parts', 'health'))
    parser.add_argument('--dry', action='store_true', help='prune: only name the files that no rule keeps')
    args = parser.parse_args(argv)
    try:
        if args.action == 'health':
            print(health_line())
            return 0
        if args.action == 'needs-database':
            pointer = json.loads((ROOT / POINTER).read_text()) if (ROOT / POINTER).exists() else {}
            return 0 if not pointer.get('database') or (pointer.get('database_saves') or {}).get('git', True) else 1
        if args.action == 'needs-parts':
            pointer = json.loads((ROOT / POINTER).read_text()) if (ROOT / POINTER).exists() else {}
            return 0 if pointer.get('dual', True) or pointer.get('mode') == 'parts' else 1
        if args.action == 'verify-local':
            verify_local()
        else:
            client = configured_client()
            if args.action == 'restore':
                print('Products snapshot: ' + restore_archive(client=client))
            elif args.action == 'prepare-save':
                pointer = prepare_save(client=client, send=queue_notice)
                print(health_line())
            elif args.action == 'save-database':
                print('Database copy: ' + ('git' if save_database(client=client, send=queue_notice) else 'release'))
            elif client is not None:
                pointer = json.loads((ROOT / POINTER).read_text())
                if args.dry or pointer.get('database'):
                    # Until six good saves proved the new way, the list is only made and counted.
                    dry = args.dry or not (pointer.get('database_saves') or {}).get('proven')
                    names = prune_all(client, pointer, dry=dry)
                    print(f"Release files without a rule: {len(names)}" + (' (dry run)' if dry else ' removed'))
                    if args.dry:
                        print('\n'.join(names))
                elif pointer.get('mode') == 'release' and database_mode() == 'git':
                    prune(client, current=pointer['asset'])
        return 0
    except (StoreError, OSError, ValueError, KeyError):
        print('Products snapshot unavailable; refusing an unmatched state save.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
