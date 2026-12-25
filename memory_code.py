"""memory_code.py - the robot's code as one small archive for the copies outside GitHub (Y1-F, Y1-G).

Everything that is committed except the encrypted database and products, which travel as their own files; the schedule locks
and the numbers of the website stay in. The same code always gives the same bytes, so a copy can share them with the last one.
"""
import gzip
from pathlib import PurePosixPath
import re
import tarfile

NAME = 'code.tar.gz'
OWN_FILES = ('agent_data.db', 'products.tar.gz.enc', 'products.version')


def pack(stream, target):
    """Read one tar stream (git archive, or GitHub's own archive with a folder around it), write the small one."""
    count = 0
    with open(target, 'wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', compresslevel=1, mtime=0) as squeezed, \
            tarfile.open(fileobj=squeezed, mode='w|') as out, tarfile.open(fileobj=stream, mode='r|*') as source:
        for entry in source:
            path = PurePosixPath(entry.name)
            if path.parts and re.fullmatch(r'.+-[0-9a-f]{40}', path.parts[0]):
                path = PurePosixPath(*path.parts[1:])       # GitHub's archive: <repository>-<commit>/...
            if not entry.isfile() or not path.parts or path.parts[0].startswith(OWN_FILES):
                continue
            fresh = tarfile.TarInfo(str(path))
            fresh.size, fresh.mode = entry.size, 0o755 if entry.mode & 0o100 else 0o644
            out.addfile(fresh, source.extractfile(entry))
            count += 1
    if not count:
        raise ValueError('the code archive is empty')
    return count


def unpack(archive, folder):
    """Put the code into a folder; a name that leaves the folder or is no plain file stops everything."""
    count = 0
    with tarfile.open(archive, 'r:gz') as source:
        for entry in source:
            path = PurePosixPath(entry.name)
            if not entry.isfile() or path.is_absolute() or '..' in path.parts:
                raise ValueError('unsafe name in the code archive')
            source.extract(entry, folder, filter='data')
            count += 1
    return count
