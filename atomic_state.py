"""Durable same-directory replacement for saved JSON, pointers and lock contents."""
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile


@contextmanager
def writer(path, mode='w', **kwargs):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode=mode, dir=path.parent,
            prefix=path.name + '.', suffix='.tmp', delete=False, **kwargs) as stream:
        temporary = Path(stream.name)
        try:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        temporary.unlink(missing_ok=True)


def write_bytes(path, data):
    with writer(path, 'wb') as stream:
        stream.write(data)


def write_text(path, text):
    with writer(path, encoding='utf-8') as stream:
        stream.write(text)
