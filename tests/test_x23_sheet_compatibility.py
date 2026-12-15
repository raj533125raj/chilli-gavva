import datetime as dt
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import zipfile

import sheet_check
import sheet_compatibility as compat
from product_builder import Workbook


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'book.xlsx'
        self.db = str(Path(self.tmp.name) / 'robot.db')
        self.now = dt.datetime(2026, 12, 14, 14, tzinfo=dt.timezone.utc)
        wb = Workbook()
        s = wb.add_sheet('Summary')
        wb.put(s, 1, 0, 'Totals')
        wb.put(s, 2, 1, None, formula='SUM(1,2)')
        wb.save(self.path)

    def append(self, name, body):
        with zipfile.ZipFile(self.path, 'a') as archive:
            archive.writestr(name, body)

    def test_portable_baseline_is_clean(self):
        self.assertEqual(compat.check(self.path), [])

    def test_macros_external_connections_and_unusual_charts(self):
        self.append('xl/vbaProject.bin', b'fixture')
        self.append('xl/externalLinks/externalLink1.xml', '<externalLink/>')
        self.append('xl/connections.xml', '<connections/>')
        self.append('xl/charts/chart1.xml', '<chart xmlns="http://schemas.openxmlformats.org/drawingml/2006/chart"><surface3DChart/></chart>')
        features = {p['feature'] for p in compat.check(self.path)}
        self.assertEqual(features, {'macros', 'external links', 'data connections', 'chart type'})
        self.assertLess(sheet_check.check_pack(self.tmp.name)['score'], 100)

    def test_array_unknown_function_and_range_arithmetic_flagged(self):
        self.append('xl/worksheets/sheet2.xml', '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<sheetData><row r="1"><c r="A1"><f t="array">_xlfn.FILTER(A2:A4,A2:A4&gt;0)</f></c>'
                    '<c r="B1"><f>SUMPRODUCT(A2:A4*(A2:A4&gt;0))</f></c>'
                    '<c r="C1"><f>CUSTOM(A2)</f></c></row></sheetData></worksheet>')
        features = {p['feature'] for p in compat.check(self.path)}
        self.assertEqual(features, {'array formula', 'dynamic array functions', 'array expressions', 'function review'})

    def test_live_failure_uses_existing_evening_event_and_more_only(self):
        import message_diet
        import telegram_inbox
        result = [{'id': 7, 'status': 'live', 'score': 70, 'problems': ['formula'], 'files': []}]
        with mock.patch.object(sheet_check, 'check_all', return_value=result) as check:
            self.assertEqual(sheet_check.daily(self.db, self.tmp.name, self.now), result)
            self.assertIsNone(sheet_check.daily(self.db, self.tmp.name, self.now))
            check.assert_called_once()
        with message_diet.connect(self.db) as conn:
            rows = conn.execute('SELECT category,text FROM message_events').fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], message_diet.EVENING_ONLY)
        self.assertIn('Sheet check: 1 live Packs', rows[0][1])
        morning = message_diet.card('morning', self.db, self.now.replace(hour=3))
        evening = message_diet.card('evening', self.db, self.now)
        self.assertNotIn(message_diet.EVENING_ONLY, morning); self.assertNotIn('Owner choice (/todo)', morning)
        self.assertTrue(message_diet.EVENING_ONLY in evening or 'Owner choice (/todo)' in evening)  # CC-BIG-11 E-1 short card wording
        self.assertLessEqual(len(evening.splitlines()), 5)
        self.assertEqual(evening.count('Next:'), 1)
        handled, response = telegram_inbox.call_plugins('/more', 'fixture', int('1234' '5678'), db_path=self.db, now=self.now)
        self.assertTrue(handled)
        self.assertIn('Sheet check: 1 live Packs', response['text'])
        self.assertEqual(sheet_check.evening_line(self.db, self.now), 'Sheet check: 1 live Packs lo problem undi')

    def test_ready_failures_and_clean_live_pack_are_silent(self):
        import message_diet
        with mock.patch.object(sheet_check, 'check_all', return_value=[
                {'id': 1, 'status': 'ready', 'score': 0}, {'id': 2, 'status': 'live', 'score': 100}]):
            sheet_check.daily(self.db, self.tmp.name, self.now)
        with message_diet.connect(self.db) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM message_events').fetchone()[0], 0)
        self.assertEqual(sheet_check.evening_line(self.db, self.now), '')

    def test_factory_runs_audit_through_existing_hook(self):
        import product_builder as pb
        from types import SimpleNamespace
        from contextlib import ExitStack
        with ExitStack() as stack:
            stack.enter_context(mock.patch.dict('os.environ', {'CHILLI_TEST': '0'}))
            for target, result in {
                'product_pipeline.check_ready_files': [],
                'product_pipeline.complete_missing_kits': {'completed': 0, 'blocked': 0, 'unchecked': 0},
                'product_pipeline.run_pending': [], 'product_builder.rebuild_versions': [],
                'product_builder.build_bundles': [], 'product_builder.add_missing_images': [],
                'product_builder.apply_owner_holds': [], 'product_builder.check_unchecked': [],
                'design_check.daily': None, 'design_review.prepare': [],
                'pack_upgrade.upgrade_live': [], 'pin_designs.prepare': [],
            }.items():
                stack.enter_context(mock.patch(target, return_value=result))
            daily = stack.enter_context(mock.patch.object(sheet_check, 'daily', return_value=[]))
            pb._build_all(SimpleNamespace(db=self.db, max=1))
            daily.assert_called_once_with(self.db)


if __name__ == '__main__':
    unittest.main()
