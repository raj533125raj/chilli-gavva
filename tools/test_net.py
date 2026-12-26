"""No test talks to the internet: a lock for the programs of a test run (Y2-C-2).

A test that empties the environment also empties "this is a test", and then the robot really asks other websites: slow,
and red by chance when one of them is down. The lock is loaded into every test program at its start (sitecustomize), so
emptying the environment later does not open it. Its own computer stays allowed; everything else is refused at once,
always in the same way, and written down with the name of the test.
"""
import os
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
