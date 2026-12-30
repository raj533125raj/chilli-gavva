"""The question "is a build waiting?" opens no pack that is already recorded as ready, and its answer stays the same."""
import json
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import guardrails
import product_builder
import product_pipeline
import selltest_doctor

STATES = ('ready', 'prepared', 'parked', 'stuck', None)


class WaitingBuilds(unittest.TestCase):
    def world(self, number):
        """Forty approved drafts in every mixture of delivery state, old build row and complete or broken kit."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        db, dice = os.path.join(folder.name, 'x.db'), random.Random(number)
        good, rows = set(), {}
        with product_pipeline.connect(db) as conn:
            conn.execute('CREATE TABLE product_builds (approval_id INTEGER PRIMARY KEY, status TEXT, folder TEXT)')
            for aid in range(1, 41):
                conn.execute("INSERT INTO approvals(id,ts,kind,title,payload,status) VALUES(?,?,?,?,?,'approved')",
                             (aid, '2026-12-01', 'public_draft', f'Budget planner {aid}', json.dumps({'n': aid})))
                state, old = dice.choice(STATES), dice.choice(('built', 'built', 'failed', None))
                if state:
                    conn.execute('INSERT INTO product_deliveries(approval_id,status) VALUES(?,?)', (aid, state))
                if old:
                    conn.execute('INSERT INTO product_builds VALUES(?,?,?)', (aid, old, f'{aid}-pack'))
                if dice.random() < .5:
                    good.add(f'{aid}-pack')
                rows[aid] = (state, old)
        return db, folder.name, good, rows

    def ask(self, db, out, good):
        opened = []

        def look(folder, sample=False):
            opened.append(Path(folder).name)
            return Path(folder).name in good
        with mock.patch.object(selltest_doctor, 'kit_ok', side_effect=look), \
                mock.patch.object(product_builder, 'is_held', return_value=False), \
                mock.patch.object(product_pipeline, 'rotate_queue', side_effect=lambda items, done: (items, done)):
            items, done = product_pipeline.pending(db, out)
        return [item['id'] for item in items], sorted(json.loads(payload)['n'] for _title, payload in done), opened

    def test_same_answer_and_ready_packs_stay_closed(self):
        for number in range(12):
            db, out, good, rows = self.world(number)
            waiting, done, opened = self.ask(db, out, good)
            built = {aid for aid, (state, old) in rows.items()
                     if state in ('ready', 'prepared') or old == 'built' and f'{aid}-pack' in good}
            self.assertEqual(done, sorted(built))
            self.assertEqual(sorted(waiting), sorted(aid for aid, (state, _old) in rows.items()
                                                     if aid not in built and state != 'parked'))
            closed = {f'{aid}-pack' for aid, (state, _old) in rows.items() if state in ('ready', 'prepared')}
            self.assertFalse(closed & set(opened))
            self.assertTrue(opened, 'an old build without a delivery row is still looked at')


if __name__ == '__main__':
    unittest.main()
