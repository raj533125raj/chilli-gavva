"""Saved fake output exercises the real failed-step recording and recovery selection."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import red_run_doctor as doctor
import run_failure as failure


class RedDoctor(unittest.TestCase):
    def test_unknown_step_stays_explicit_when_fallback_code_is_running(self):
        for mode in ('current', 'fallback'):
            message = ('Chilli Gavva: run FAILED 2 times in a row.\nRobot code: '+mode+
                       '\nOwner check: '+failure.STEPS['build'])
            text = failure.owner_text(message)
            self.assertIn(failure.STEPS['build'], text)
            self.assertEqual(len(text.splitlines()), 1)
            self.assertNotIn('Auto-fix try', text)

    def test_malformed_or_stale_diagnosis_never_selects_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)/'state.json'
            for facts in ('broken', {'red_diagnosis': 'broken'}, {'red_diagnosis': {'kind': 'api_down'}}):
                state.write_text(json.dumps({'operational_health': facts}))
                self.assertIsNone(doctor.for_summary(state, 'summary'))

    def test_saved_logs_classify_and_route_without_retaining_log_values(self):
        cases = [('tests', 'FAIL: test_case (tests.test_message_diet.MessageDietTests)\nAssertionError: bad', 'test_fail'),
                 ('tests', 'TIMEOUT after 900s', 'time_limit'),
                 ('cycle', 'urllib.error.HTTPError: HTTP Error 503: service unavailable', 'api_down'),
                 ('save', 'fatal: failed to push: non-fast-forward', 'save_error'),
                 ('build', 'unfamiliar failure detail', 'unknown')]
        for step, output, kind in cases:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); summary = root/'failure.txt'; state = root/'robot-failure-state.json'
                log = root/'fake.log'; log.write_text(output)
                with patch('run_failure.subprocess.run', return_value=subprocess.CompletedProcess(['fixture'], 1, log.read_text())), \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(failure.run_step(step, ['fixture'], summary), 1)
                diagnosis = doctor.for_summary(state, failure.read_summary(summary))
                self.assertEqual(diagnosis['kind'], kind)
                stored = json.loads(state.read_text())['operational_health']['red_diagnosis']
                self.assertNotIn(output, json.dumps(stored))
                with patch('autofix_retry.start_request') as request:
                    action = failure.start_autofix(state, summary, failure.read_summary(summary), 2, False, {}, 1000, None)
                    request.assert_not_called()
                if kind == 'unknown':
                    self.assertEqual(action, 'Owner check: '+failure.STEPS[step])
                    text = failure.owner_text('Chilli Gavva: run FAILED 2 times in a row.\n'+action)
                    self.assertIn(failure.STEPS[step], text)
                    self.assertEqual(len(text.splitlines()), 1)
                elif kind != 'test_fail':
                    self.assertEqual(action, 'Recovery: '+diagnosis['action'])
                self.assertIsNone(doctor.for_summary(state, 'different summary'))

    def test_test_failure_wins_over_incidental_api_text_and_permission_is_unknown(self):
        self.assertEqual(doctor.classify('tests', 'FAIL: test_api (tests.test_api.API)\nHTTP Error 503')['kind'], 'test_fail')
        self.assertEqual(doctor.classify('cycle', 'HTTP Error 403: permission denied')['kind'], 'unknown')
        self.assertEqual(doctor.classify('private step', 'odd output')['step'], 'workflow')
