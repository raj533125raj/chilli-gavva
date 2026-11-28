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


class StoreError(Exception):
    pass


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(CHUNK), b''):
            digest.update(block)
    return digest.hexdigest()


def atomic(path, data):
    path = Path(path)
    temporary = path.with_name(path.name + '.state-tmp')
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def validate(pointer):
    if not isinstance(pointer, dict):
        raise StoreError('Invalid products pointer')
    digest = pointer.get('sha256', '')
    if (not re.fullmatch('[a-f0-9]{64}', digest) or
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
                   'Accept': 'application/octet-stream' if binary else 'application/vnd.github+json',
                   'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'chilli-state-store'}
        if data is not None:
            headers['Content-Type'] = 'application/octet-stream' if binary else 'application/json'
            if size is not None:
                headers['Content-Length'] = str(size)
        try:
            return self.transport(urllib.request.Request(url, data=data, headers=headers, method=method), timeout=45)
        except (OSError, urllib.error.URLError) as exc:
            # Never render a request, URL query, response body or token.
            code = getattr(exc, 'code', None)
            raise StoreError('Products API unavailable' + (f' (HTTP {code})' if code else '')) from None

    def json(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        with self.request(method, self.base + path, data) as response:
            raw = response.read()
        return json.loads(raw) if raw else None

    def release(self):
        try:
            return self.json('GET', '/releases/tags/' + TAG)
        except StoreError as exc:
            if '(HTTP 404)' not in str(exc):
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
    release = client.release()
    assets = client.assets(release['id'])
    existing = next((a for a in assets if a['name'] == pointer['asset']), None)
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
    """Return only pointer + encrypted DB pairs from the SAME prior Git commit."""
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, stderr=subprocess.DEVNULL)
    try:
        revisions = git('log', '-n', '4', '--format=%H', '--', POINTER).decode().splitlines()
        current = (Path(root) / POINTER).read_bytes()
        for revision in revisions:
            raw = git('show', revision + ':' + POINTER)
            if raw == current:
                continue
            yield json.loads(raw), git('show', revision + ':agent_data.db.enc')
    except (OSError, ValueError, subprocess.CalledProcessError):
        return


def restore_archive(root=ROOT, client=None, previous=None):
    root = Path(root)
    pointer_path, archive = root / POINTER, root / ARCHIVE
    pointer = json.loads(pointer_path.read_text()) if pointer_path.exists() else None
    if pointer and pointer.get('mode') != 'parts' and client is not None:
        try:
            download_checked(pointer, client, archive)
            return 'release'
        except (StoreError, OSError, ValueError):
            # Roll back the DB as well: previous products with today's DB is unsafe.
            for old, database in previous if previous is not None else previous_snapshots(root):
                try:
                    download_checked(old, client, archive)
                    atomic(root / 'agent_data.db.enc', database)
                    atomic(pointer_path, (json.dumps(old, sort_keys=True) + '\n').encode())
                    return 'previous paired snapshot'
                except (StoreError, OSError, ValueError):
                    continue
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
