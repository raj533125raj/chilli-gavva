"""No test talks to the internet: a lock for the programs of a test run (Y2-C-2).

A test that empties the environment also empties "this is a test", and then the robot really asks other websites: slow,
and red by chance when one of them is down. The lock is loaded into every test program at its start (sitecustomize), so
emptying the environment later does not open it. Its own computer stays allowed; everything else is refused at once,
always in the same way, and written down with the name of the test.
"""
import os
import re
from pathlib import Path

LOCK = r'''
import os, sys
def _y2_no_net():
    out = os.environ.get("Y2_NET_FILE")
    if not out:
        return
    names = {"socket.connect": 1, "socket.getaddrinfo": 0, "socket.gethostbyname": 0, "socket.sendto": 1}
    def who():
        frame = sys._getframe(2)
        while frame:
            owner = frame.f_locals.get("self")
            if hasattr(owner, "_testMethodName") and hasattr(owner, "id"):
                try:
                    return owner.id()
                except Exception:
                    return "?"
            frame = frame.f_back
        return "? (thread or start of a file)"
    def hook(event, args):
        place = names.get(event)
        if place is None:
            return
        host = args[place]
        if isinstance(host, tuple):
            host = host[0]
        elif place:
            return                       # a socket file of this computer
        if isinstance(host, (bytes, bytearray)):
            host = bytes(host).decode("ascii", "replace")
        if not host or host in ("localhost", "::1", "0.0.0.0", "::") or str(host).startswith("127."):
            return
        handle = os.open(out, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(handle, (who() + "\t" + str(host)[:80] + "\n").encode("utf-8", "replace"))
        finally:
            os.close(handle)
        raise OSError(101, "Network is unreachable (tests stay on this computer)")
    sys.addaudithook(hook)
_y2_no_net()
'''

# Tests save their pictures faster: the same pixels, files about 4 % bigger, less than half the time. Pillow's
# `optimize=True` tries every way to pack a picture; a buyer's file is worth that, a test is not, so the word is taken
# away again just before saving. The full run of the night (the one that writes the map) saves the real way.
QUICK = r'''
import sys as _y2_sys
class _Y2Quick:
    """Waits until Pillow's PNG part is loaded; a test without pictures pays nothing."""
    NAME = "PIL.PngImagePlugin"
    def find_spec(self, name, path=None, target=None):
        if name != self.NAME:
            return None
        _y2_sys.meta_path.remove(self)
        import importlib.util
        spec = importlib.util.find_spec(name)
        if spec is None or spec.loader is None:
            return spec
        load = spec.loader.exec_module
        def exec_module(module):
            load(module)
            from PIL import Image
            slow = Image.SAVE["PNG"]
            def save(im, fp, filename, *more, **words):
                if im.encoderinfo.get("optimize"):
                    im.encoderinfo["optimize"] = False
                return slow(im, fp, filename, *more, **words)
            Image.register_save("PNG", save)
        spec.loader.exec_module = exec_module
        return spec
_y2_sys.meta_path.insert(0, _Y2Quick())
'''


def without_keys(env):
    """The same settings without any real key, token or chat number of this computer: a test brings its own made-up ones."""
    return {name: value for name, value in env.items() if not re.search(r'(?i)(KEY(_\d+)?|TOKEN|SECRET|PASSWORD|CHAT_ID|ACCOUNT_ID)$', name)}


def install(env, folder, more=''):
    """The same environment with the lock in it. `folder` is a private folder of the test run."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'sitecustomize.py').write_text(LOCK + more)
    paths = [str(folder)] + [part for part in env.get('PYTHONPATH', '').split(os.pathsep) if part]
    return dict(env, PYTHONPATH=os.pathsep.join(paths), Y2_NET_FILE=str(folder / 'asked.txt'))


def asked(folder):
    """{test: [addresses]} of everybody who tried the internet."""
    result = {}
    try:
        lines = (Path(folder) / 'asked.txt').read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return {}
    for line in lines:
        name, _tab, host = line.partition('\t')
        if host and host not in result.setdefault(name, []):
            result[name].append(host)
    return result
