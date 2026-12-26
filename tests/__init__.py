"""A test started by hand (python -m unittest tests.test_x) gets the same protection as one started by the test tool:
no internet, and no real key of this computer (tools/test_net.py)."""
import atexit
import os
import shutil
import tempfile

if not os.environ.get('Y2_NET_FILE'):
    from tools import test_net

    _folder = tempfile.mkdtemp(prefix='tests-lock-')
    atexit.register(shutil.rmtree, _folder, ignore_errors=True)
    _safe = test_net.install(test_net.without_keys(os.environ), _folder)
    for _name in set(os.environ) - set(_safe):
        del os.environ[_name]
    os.environ.update(_safe)                       # programs that a test starts are locked too
    exec(test_net.LOCK, {})
