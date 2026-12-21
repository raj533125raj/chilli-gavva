"""Recorded times reorder launches while preserving every test and isolation unit."""
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from tools import run_tests_chunked as runner


class Schedule(unittest.TestCase):
    def test_whole_module_history_covers_new_class_and_method_splits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'times.json'
            path.write_text(json.dumps({'chunks': [
                {'modules': ['tests.whole'], 'seconds': 30},
                {'modules': ['tests.split'], 'seconds': 100}]}))
            chunks = [['tests.whole'], ['tests.split.First'],
                      ['tests.split.Second.test_method'], ['tests.split_lookalike']]
            self.assertEqual(runner.schedule_order(chunks, path), [1, 2, 0, 3])
            path.write_text(json.dumps({'chunks': [
                {'modules': ['tests.whole'], 'seconds': 30},
                {'modules': ['tests.split'], 'seconds': 100},
                {'modules': ['tests.split.First'], 'seconds': 1}]}))
            self.assertEqual(runner.schedule_order(chunks, path), [2, 0, 1, 3])

    def test_fresh_ci_uses_measured_history_and_local_report_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'tools').mkdir()
            seed = root/'tools'/'test-chunk-times.json'
            seed.write_text(json.dumps({'chunks': [
                {'modules': ['tests.slow'], 'seconds': 20},
                {'modules': ['tests.fast'], 'seconds': 2}]}))
            report = root/'latest.json'
            chunks = [['tests.fast'], ['tests.slow'], ['tests.new']]
            with patch.object(runner, 'ROOT', root):
                self.assertEqual(runner.schedule_order(chunks, report), [1, 0, 2])
                report.write_text('broken')
                self.assertEqual(runner.schedule_order(chunks, report), [1, 0, 2])
                report.write_text(json.dumps({'chunks': [
                    {'modules': ['tests.fast'], 'seconds': 30}]}))
                self.assertEqual(runner.schedule_order(chunks, report), [0, 1, 2])

    def test_longest_first_and_unknown_stable_every_chunk_once(self):
        chunks = [['tests.fast'], ['tests.long'], ['tests.unknown'], ['tests.medium']]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'chunk-times.json'
            path.write_text(json.dumps({'chunks': [{'modules': ['tests.long'], 'seconds': 90},
                                                    {'modules': ['tests.medium'], 'seconds': 30}]}))
            order = runner.schedule_order(chunks, path)
            self.assertEqual(order, [1, 3, 0, 2])
            self.assertEqual(sorted(order), list(range(len(chunks))))
            path.write_text('broken')
            self.assertEqual(runner.schedule_order(chunks, path), [0, 1, 2, 3])

    def test_cached_sweeps_keep_both_entire_modules_and_other_chunks(self):
        chunks = [['tests.test_ocg_all_commands_real_packs'], ['tests.other'], ['tests.test_och_secret_sweep']]
        combined = runner.split_slow_chunks(chunks)
        self.assertEqual(combined, [['tests.test_ocg_all_commands_real_packs', 'tests.test_och_secret_sweep'], ['tests.other']])
        self.assertCountEqual([m for c in combined for m in c], [m for c in chunks for m in c])
