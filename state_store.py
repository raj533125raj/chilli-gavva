"""Stream encrypted product snapshots to official GitHub Release assets.

Only encrypted bytes leave the runner. A pointer is written only after upload
succeeds; downloads are verified before replacing any local file. Recovery from
an older pointer restores its committed encrypted database at the same time.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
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


class StoreError(Exception):
    pass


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


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != 'https':
            raise StoreError('Unsafe products redirect')
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if urllib.parse.urlsplit(req.full_url).netloc != urllib.parse.urlsplit(newurl).netloc:
            redirected.remove_header('Authorization')
        return redirected


class GitHub:
    def __init__(self, repo, token, transport=None):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo or '') or not token:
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
            raise StoreError('Products API unavailable' + (f' (HTTP {code})' if code else '')) from None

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


def publish_archive(archive, client):
    archive = Path(archive)
    pointer = {'sha256': sha256(archive), 'size': archive.stat().st_size}
    pointer['asset'] = 'products-' + pointer['sha256'][:16] + '.tar.gz.enc'
    validate(pointer)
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
                existing.get('label') != 'sha256:' + pointer['sha256']):
            raise StoreError('Existing products asset is incomplete')
    else:
        url = ('https://uploads.github.com/repos/' + client.repo + '/releases/' + str(int(release['id'])) +
               '/assets?' + urllib.parse.urlencode({'name': pointer['asset'], 'label': 'sha256:' + pointer['sha256']}))
        with archive.open('rb') as stream:
            with client.request('POST', url, stream, binary=True, size=pointer['size']) as response:
                existing = json.loads(response.read())
        if existing.get('state') != 'uploaded' or existing.get('size') != pointer['size']:
            raise StoreError('Products upload incomplete')
    return pointer


def prune(client, keep=3, current=None):
    """Run only after the pointer/database commit has been saved successfully."""
    release = client.release()
    assets = [a for a in client.assets(release['id'])
              if re.fullmatch(r'products-[a-f0-9]{16}\.tar\.gz\.enc', a.get('name', ''))]
    assets.sort(key=lambda a: (a.get('name') == current, a.get('created_at', ''), int(a['id'])), reverse=True)
    for asset in assets[keep:]:
        client.json('DELETE', '/releases/assets/' + str(int(asset['id'])))


def download_checked(pointer, client, target):
    validate(pointer)
    assets = client.assets(client.release()['id'])
    asset = next((a for a in assets if a['name'] == pointer['asset']), None)
    if not asset:
        raise StoreError('Products asset missing')
    temporary = Path(str(target) + '.downloading')
    try:
        client.download(asset, temporary)
        if temporary.stat().st_size != pointer['size'] or sha256(temporary) != pointer['sha256']:
            raise StoreError('Products checksum mismatch')
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def previous_snapshots(root):
    """Read distinct earlier pointer/DB pairs, including exact refs beyond shallow history."""
    root = Path(root)
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL)
    try:
        current = json.loads((root / POINTER).read_text())
        seen = {current.get('asset')}
        revisions = []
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
        revisions += [(r, None) for r in git('log', '-n', '50', '--format=%H', '--', POINTER).decode().splitlines()]
        for revision, reference in revisions:
            if reference and not ensure_revision(root, revision):
                continue
            try:
                old = validate(json.loads(git('show', revision + ':' + POINTER)))
                if old.get('asset') in seen:
                    continue
                if reference and any(old.get(key) != reference[key] for key in ('asset', 'sha256', 'size')):
                    continue
                database = git('show', revision + ':agent_data.db.enc')
            except (OSError, ValueError, StoreError, subprocess.CalledProcessError):
                continue
            seen.add(old.get('asset'))
            yield old, database
            if len(seen) >= 3:
                break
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
        references.insert(0, {key: committed[key] for key in ('asset', 'sha256', 'size')})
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


def restore_archive(root=ROOT, client=None, previous=None):
    root = Path(root)
    pointer_path, archive = root / POINTER, root / ARCHIVE
    pointer = json.loads(pointer_path.read_text()) if pointer_path.exists() else None
    if pointer and pointer.get('mode') != 'parts' and client is not None:
        try:
            download_checked(pointer, client, archive)
            return 'release'
        except (StoreError, OSError, ValueError, KeyError, TypeError, AttributeError):
            # Roll back the DB as well: previous products with today's DB is unsafe.
            for old, database in previous if previous is not None else previous_snapshots(root):
                candidate = root / (ARCHIVE + '.previous')
                try:
                    download_checked(old, client, candidate)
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
            database = subprocess.check_output(['git', 'show', revision + ':agent_data.db.enc'], cwd=root)
        except (OSError, ValueError, subprocess.CalledProcessError):
            raise StoreError('Retained parts pair unavailable') from None
        if any(old[key] != reference[key] for key in ('asset', 'sha256', 'size')):
            raise StoreError('Retained parts pointer mismatch')
        from scripts import product_parts
        candidate = root / (ARCHIVE + '.last-parts')
        try:
            if not product_parts.join(str(candidate), str(root / product_parts.PARTS_DIR)):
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
            subprocess.check_output(['git', 'cat-file', '-e', 'HEAD:agent_data.db.enc'],
                                    cwd=root, stderr=subprocess.DEVNULL)
            pointer['last_parts'] = {key: committed[key] for key in ('asset', 'sha256', 'size')}
            pointer['last_parts']['revision'] = revision
        except (OSError, ValueError, StoreError, subprocess.CalledProcessError):
            # Do not retire dual writes without a committed paired rollback.
            pointer['dual'] = True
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
    group = 'Products storage marindi' if text == 'Products storage marindi ✅' else 'Products backup check'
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
    parser.add_argument('action', choices=('restore', 'prepare-save', 'prune', 'verify-local', 'needs-parts', 'health'))
    args = parser.parse_args(argv)
    try:
        if args.action == 'health':
            print(health_line())
            return 0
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
            elif client is not None:
                pointer = json.loads((ROOT / POINTER).read_text())
                if pointer.get('mode') == 'release':
                    prune(client, current=pointer['asset'])
        return 0
    except (StoreError, OSError, ValueError, KeyError):
        print('Products snapshot unavailable; refusing an unmatched state save.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
