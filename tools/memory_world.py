"""A stand-in GitHub release store on disk, for rehearsals only (Y1). It never touches the network.

FakeGitHub(folder) is a `transport` for state_store.GitHub: the same addresses and answers, 100 files a page, and a file
survives when the program that made it is killed. Faults: `away` (no answer), `break_after` bytes of an upload or download.
"""
import datetime as dt
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

CHUNK = 1024 * 1024


class Broken(io.RawIOBase):
    """A download whose line breaks after some bytes."""

    def __init__(self, path, limit):
        self.stream, self.left = open(path, 'rb'), limit

    def read(self, size=-1):
        if self.left <= 0:
            raise OSError('the line broke')
        data = self.stream.read(min(self.left, CHUNK if size is None or size < 0 else size))
        self.left -= len(data)
        return data

    def close(self):
        self.stream.close()
        super().close()


class FakeGitHub:
    def __init__(self, folder, now=None, repo=None):
        """`repo`: a local git folder whose HEAD plays the public main branch (commits, contents, raw files)."""
        self.repo = repo
        self.folder, self.now = Path(folder), now or (lambda: dt.datetime.now(dt.timezone.utc))
        self.away, self.break_after, self.calls = False, None, []
        (self.folder / 'files').mkdir(parents=True, exist_ok=True)

    def rows(self):
        found = []
        for path in self.folder.glob('files/*.json'):
            try:
                found.append(json.loads(path.read_text()))
            except (OSError, ValueError):       # another robot removes it at this moment
                continue
        return sorted(found, key=lambda row: row['id'])

    def add(self, name, data=b'', label='', at=None, state='uploaded', size=None):
        """Put a file there directly (made-up history)."""
        number = 1 + max((int(path.stem) for path in self.folder.glob('files/*.json')), default=0)
        while True:
            try:
                handle = os.open(self.folder / f'files/{number}.lock', os.O_CREAT | os.O_EXCL)
                break
            except FileExistsError:             # two robots at once
                number += 1
        os.close(handle)
        (self.folder / f'files/{number}.bin').write_bytes(data)
        row = {'id': number, 'name': name, 'size': len(data) if size is None else size, 'label': label, 'state': state,
               'created_at': (at or self.now()).strftime('%Y-%m-%dT%H:%M:%SZ')}
        self.write(row)
        return row

    def write(self, row):
        fresh = self.folder / f"files/{row['id']}.new"
        fresh.write_text(json.dumps(row))
        os.replace(fresh, self.folder / f"files/{row['id']}.json")

    def remove(self, number):
        self.folder.joinpath(f'files/{number}.json').unlink()
        self.folder.joinpath(f'files/{number}.bin').unlink(missing_ok=True)

    def __call__(self, request, timeout=None):
        url, method = urlsplit(request.full_url), request.method
        query = parse_qs(url.query)
        self.calls.append((method, url.path))
        sys.audit('memory_world.call', method)          # tools/memory_plug.py pulls the plug here too
        if self.away:
            raise OSError('no answer')

        def stop(code):
            raise HTTPError(request.full_url, code, 'stand-in', {}, None)
        if method == 'GET' and re.fullmatch(r'/repos/[^/]+/[^/]+', url.path):
            return self.answer({'size': 1000})
        if self.repo and method == 'GET' and (url.netloc in ('raw.githubusercontent.com', 'codeload.github.com') or re.search(r'/(?:commits/main|contents/.+)$', url.path)):
            return self.main_branch(url, query, stop)
        made = self.folder / 'release.json'
        if method == 'GET' and url.path.endswith('/releases/tags/robot-state'):
            return self.answer({'id': 7}) if made.exists() else stop(404)
        if method == 'POST' and url.path.endswith('/releases'):
            if made.exists():
                stop(422)
            made.write_text('{}')
            return self.answer({'id': 7})
        if method == 'GET' and url.path.endswith('/releases/7/assets'):
            size, page = int(query['per_page'][0]), int(query['page'][0])
            return self.answer(self.rows()[(page - 1) * size:page * size])
        if method == 'POST' and url.netloc == 'uploads.github.com':
            name = query['name'][0]
            if any(row['name'] == name for row in self.rows()):
                stop(422)
            row = self.add(name, label=query.get('label', [''])[0], state='starter')
            size = 0
            with open(self.folder / f"files/{row['id']}.bin", 'wb') as target:
                for block in iter(lambda: request.data.read(CHUNK), b''):
                    if self.break_after is not None and size + len(block) > self.break_after:
                        target.write(block[:self.break_after - size])
                        raise OSError('the line broke')
                    target.write(block)
                    size += len(block)
            row.update(state='uploaded', size=size)
            self.write(row)
            return self.answer(row)
        found = re.search(r'/releases/assets/(\d+)$', url.path)
        if found:
            path = self.folder / f'files/{found[1]}.json'
            if not path.exists():
                stop(404)
            if method == 'DELETE':
                try:
                    self.remove(int(found[1]))
                except FileNotFoundError:       # another robot was faster
                    stop(404)
                return io.BytesIO()
            data = path.with_suffix('.bin')
            return Broken(data, self.break_after) if self.break_after is not None else open(data, 'rb')
        raise AssertionError(f'the stand-in does not know {method} {url.path}')

    def main_branch(self, url, query, stop):
        def git(*args):
            done = subprocess.run(['git', *args], cwd=self.repo, capture_output=True)
            return done.stdout if done.returncode == 0 else stop(404)
        if url.path.endswith('/commits/main'):
            commit, day = git('log', '-1', '--format=%H %cI').decode().split()
            return self.answer({'sha': commit, 'commit': {'committer': {'date': day}}})
        if '/contents/' in url.path:
            name = url.path.split('/contents/')[1]
            return self.answer({'sha': git('rev-parse', f"{query['ref'][0]}:{name}").decode().strip()})
        if url.netloc == 'codeload.github.com':
            _owner, name, _form, commit = url.path.lstrip('/').split('/')
            return io.BytesIO(git('archive', '--format=tar.gz', f'--prefix={name}-{commit}/', commit))
        _owner, _name, commit, name = url.path.lstrip('/').split('/', 3)
        data = git('show', f'{commit}:{name}')
        if self.break_after is not None and len(data) > self.break_after:
            broken = io.BytesIO(data[:self.break_after])
            read = broken.read

            def cut(size=-1):
                block = read(size)
                if not block:
                    raise OSError('the line broke')
                return block
            broken.read = cut
            return broken
        return io.BytesIO(data)

    @staticmethod
    def answer(value):
        return io.BytesIO(json.dumps(value).encode())
