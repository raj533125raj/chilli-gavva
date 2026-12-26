"""Y2-C-2: no test reaches the internet, also a test that empties the environment."""
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from tools import run_tests_chunked, test_net

TESTS = '''
import http.server, os, socket, threading, unittest, urllib.request
from unittest import mock

class Asks(unittest.TestCase):
    def test_outside_is_refused_without_the_environment(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            for go in (lambda: urllib.request.urlopen('https://shop.example/x', timeout=5),
                       lambda: socket.create_connection(('203.0.113.9', 80), 5)):
                with self.assertRaises(OSError):
                    go()

    def test_own_computer_is_open(self):
        server = http.server.HTTPServer(('127.0.0.1', 0), http.server.SimpleHTTPRequestHandler)
        thread = threading.Thread(target=server.handle_request)
        thread.start()
        with urllib.request.urlopen('http://127.0.0.1:%d/' % server.server_port, timeout=5) as answer:
            self.assertEqual(answer.status, 200)
        thread.join()
        server.server_close()
'''


class NoInternet(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        (self.home / 'tests').mkdir()
        (self.home / 'tests' / 'test_asks.py').write_text(TESTS)

    def test_the_lock_refuses_names_and_numbers_and_tells_who_asked(self):
        env = test_net.install({'PATH': os.environ.get('PATH', ''), 'PYTHONPATH': str(self.home)}, self.home / 'watch')
        done = subprocess.run([sys.executable, '-m', 'unittest', 'tests.test_asks'], cwd=self.home, env=env,
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        self.assertEqual(test_net.asked(self.home / 'watch'),
                         {'tests.test_asks.Asks.test_outside_is_refused_without_the_environment': ['shop.example', '203.0.113.9']})

    def test_without_the_lock_file_name_nothing_is_locked(self):
        code = test_net.LOCK + 'print("open")'
        done = subprocess.run([sys.executable, '-c', code], env={'PATH': os.environ.get('PATH', '')}, capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), 'open')

    def test_every_run_of_the_runner_is_locked_and_a_recording_run_still_records(self):
        from tools import test_lanes
        start = {'PYTHONPATH': '/code', 'CHILLI_TEST_CACHE': '/packs'}
        plain = run_tests_chunked._watched(dict(start), str(self.home / 'one'), '/code', False)
        self.assertEqual(plain['CHILLI_TEST_CACHE'], '/packs')
        self.assertTrue(plain['PYTHONPATH'].endswith(os.pathsep + '/code'))
        text = (self.home / 'one/watch/sitecustomize.py').read_text()
        self.assertIn(test_net.LOCK, text)
        self.assertNotIn(test_lanes.RECORDER, text)
        noted = run_tests_chunked._watched(dict(start), str(self.home / 'two'), '/code', True)
        self.assertNotIn('CHILLI_TEST_CACHE', noted)
        self.assertEqual(noted['V6_TOUCH_ROOT'], '/code')
        self.assertIn(test_lanes.RECORDER, (self.home / 'two/watch/sitecustomize.py').read_text())

    def test_a_test_started_by_hand_is_locked_too_and_sees_no_key(self):
        code = ("import os, socket, subprocess, sys, tests\n"
                "ask = 'import socket; socket.create_connection((\"203.0.113.9\", 80), 5)'\n"
                "try:\n    exec(ask)\nexcept OSError as error:\n    print(error.errno)\n"
                "print(subprocess.run([sys.executable, '-c', ask], capture_output=True, text=True).stderr.strip().endswith('(tests stay on this computer)'))\n"
                "print(os.environ.get('TELEGRAM_BOT_TOKEN'), os.path.dirname(os.environ['Y2_NET_FILE']))")
        env = {'PATH': os.environ.get('PATH', ''), 'TELEGRAM_BOT_TOKEN': 'x'}
        done = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).parents[1], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        number, child, rest = done.stdout.strip().split('\n')
        self.assertEqual((number, child), ('101', 'True'))
        token, folder = rest.split(' ', 1)
        self.assertEqual(token, 'None')
        self.assertFalse(Path(folder).exists())                                   # cleaned up at the end

    def test_the_runner_names_the_test(self):
        env = test_net.install({}, self.home / 'watch')
        Path(env['Y2_NET_FILE']).write_text('tests.a.B.test_c\tshop.example\ntests.a.B.test_c\tshop.example\n')
        said = []
        run_tests_chunked._tell_net(str(self.home), said.append)
        self.assertEqual(len(said), 1)
        self.assertIn('INTERNET tests.a.B.test_c asked shop.example', said[0])


class NoKeys(unittest.TestCase):
    def test_a_test_run_never_gets_the_real_keys_of_this_computer(self):
        from tools import run_tests_chunked, test_net
        mine = {'GEMINI_API_KEY_2': 'x', 'TELEGRAM_BOT_TOKEN': 'x', 'telegram_chat_id': 'x', 'DB_KEY': 'x', 'HOME': 'h', 'KEYBOARD': 'k'}
        self.assertEqual(test_net.without_keys(mine), {'HOME': 'h', 'KEYBOARD': 'k'})
        with unittest.mock.patch.dict('os.environ', mine):
            self.assertFalse(set(run_tests_chunked._run_env(None, None, '.')) & {'GEMINI_API_KEY_2', 'TELEGRAM_BOT_TOKEN', 'telegram_chat_id', 'DB_KEY'})


if __name__ == '__main__':
    unittest.main()
