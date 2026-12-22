#!/usr/bin/env python3
"""Print a conservative end-of-project inventory with sizes; never delete anything."""
import argparse
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def git_text(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True,
                            env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'), check=False)
    return result.stdout.strip() if result.returncode == 0 else ''


def identity(root):
    """Compare origins without printing or retaining credentials/query strings."""
    raw = git_text(root, 'config', '--get', 'remote.origin.url')
    if not raw:
        return ''
    if '://' in raw:
        url = urlsplit(raw)
        key = (url.hostname or '').lower() + '/' + url.path.strip('/')
    elif re.match(r'[^/]+@[^:]+:', raw):
        host, path = raw.split(':', 1)
        key = host.split('@', 1)[1].lower() + '/' + path.strip('/')
    else:
        key = str((Path(root) / raw).resolve())
    return key.removesuffix('.git')


def office(path):
    return any(part.lower().startswith('binny-') or 'office' in part.lower() for part in Path(path).parts)


def size_bytes(path):
    """Logical file bytes, no symlink following; report unreadable entries honestly."""
    total, errors = 0, 0
    stack = [Path(path)]
    while stack:
        item = stack.pop()
        try:
            info = item.lstat()
            if stat.S_ISLNK(info.st_mode):
                continue
            if stat.S_ISDIR(info.st_mode):
                with os.scandir(item) as entries:
                    stack.extend(Path(e.path) for e in entries)
            elif stat.S_ISREG(info.st_mode):
                total += info.st_size
        except OSError:
            errors += 1
    return total, errors


def inventory(project_root=ROOT, scan_dirs=None):
    root = Path(project_root).resolve()
    defaults = (root.parent, tempfile.gettempdir(), '/private/tmp') if sys.platform == 'darwin' else (root.parent, tempfile.gettempdir())
    roots = sorted({Path(p).resolve() for p in (scan_dirs if scan_dirs is not None else defaults)})
    records = {root: ('KEEP', 'current project checkout')}
    source = identity(root)
    # Git's own worktree registry is authoritative, including worktrees outside Documents.
    raw = git_text(root, 'worktree', 'list', '--porcelain', '-z')
    for field in raw.split('\0'):
        if field.startswith('worktree '):
            path = Path(field[len('worktree '):])
            if not path.is_symlink() and not office(path):
                resolved = path.resolve()
                records.setdefault(resolved, ('REVIEW', 'registered project worktree'))
    for folder in roots:
        try:
            children = list(folder.iterdir())
        except OSError:
            continue
        for path in children:
            name = path.name.lower()
            if office(path) or not name.startswith(('wt-', 'chilli-gavva', 'x26-', 'x26_', 'chilli-ci-parity-cx')):
                continue  # Do not stat unrelated private temporary entries.
            try:
                if path.is_symlink():
                    continue
                is_dir, is_file = path.is_dir(), path.is_file()
            except OSError:
                if name.endswith(('.bundle', '.log', '-checks', '-evidence', '-fixed')):
                    records.setdefault(path.resolve(), ('REVIEW', 'project evidence; entry unreadable'))
                continue
            if is_dir and name.startswith(('wt-', 'chilli-gavva')) and source and identity(path) == source:
                records.setdefault(path.resolve(), ('REVIEW', 'same-origin project checkout'))
            # Narrow project-specific names; no unrelated generic logs or archives.
            if (name.startswith(('x26-', 'x26_', 'chilli-ci-parity-cx', 'wt-cx')) and
                    (is_file and path.suffix in ('.bundle', '.log') or
                     is_dir and (name.endswith(('-checks', '-fixed', '-evidence')) or name == 'chilli-ci-parity-cx'))):
                records.setdefault(path.resolve(), ('REVIEW', 'project bundle/check evidence'))
    output = []
    for path, (action, reason) in sorted(records.items(), key=lambda item: str(item[0])):
        # Current source, its ancestors and its children are never removal candidates.
        if path == root or path in root.parents or root in path.parents:
            action = 'KEEP'
            reason = 'current project checkout or containing/contained path'
        # Avoid counting an evidence file twice when its entire checkout is listed.
        if any(parent in records for parent in path.parents):
            continue
        total, errors = size_bytes(path)
        output.append(dict(path=str(path), action=action, reason=reason, bytes=total, unreadable=errors))
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-root', type=Path, default=ROOT)
    parser.add_argument('--scan-dir', type=Path, action='append', help='Top-level evidence/checkout directory to inspect (repeatable)')
    args = parser.parse_args(argv)
    rows = inventory(args.project_root, args.scan_dir)
    print('READ ONLY — nothing deleted. REVIEW means owner review after the project ends.')
    print('Logical bytes exclude symlinks; unreadable entries make a size incomplete. No reclaimable-space promise.')
    for row in rows:
        suffix = f"; INCOMPLETE ({row['unreadable']} unreadable entries)" if row['unreadable'] else ''
        print(f"{row['action']}\t{row['bytes']} bytes\t{row['path']}\t{row['reason']}{suffix}")
    print('Review rows:', sum(row['action'] == 'REVIEW' for row in rows))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
