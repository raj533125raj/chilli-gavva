"""Final integration regressions found by full post-save parity."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import tg_menu
import secret_guard


class FinalRegressions(unittest.TestCase):
    def test_greeting_stays_one_card_when_plugins_grow(self):
        commands=list(tg_menu.BUILTIN_COMMANDS)+[
            dict(cmd='/extra'+str(n),category='Sell',help_te='Additional setup command details') for n in range(150)]
        with tempfile.TemporaryDirectory() as temp,patch.object(tg_menu,'collect_all_commands',return_value=commands):
            reply=tg_menu.handle('hi',{'db_path':str(Path(temp)/'robot.db')})
        pages=tg_menu.owner_reply_pages(reply['text'])
        self.assertEqual(len(pages),1)
        self.assertIn('Namaste',pages[0]);self.assertIn('/list',pages[0]);self.assertIn('/menu',pages[0])

    def test_direct_file_scan_never_decodes_encrypted_parts_or_pointer(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in ('products.tar.gz.enc.parts/part-000','products.version.state-tmp'):
                path=Path(temp)/name;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text('gsk_'+'z'*24)
                self.assertEqual(secret_guard.scan_file(str(path)),[])

    def test_duplicate_comparison_ignores_only_required_new_metadata(self):
        import auto_approve
        from tests.test_cxgb_honesty import GOOD
        changed=GOOD.replace('6 pages','11 pages').replace('Portrait','Landscape').replace('Personal use only','Personal use')
        self.assertEqual(auto_approve._shingles(GOOD),auto_approve._shingles(changed))
        self.assertEqual(auto_approve.jaccard_similarity(auto_approve._shingles(GOOD),auto_approve._shingles(changed)),1)
        self.assertEqual(auto_approve.MAX_SHINGLE_SIMILARITY,0.45)

    def test_invalid_writer_does_not_stop_next_task_or_claim_ai_outage(self):
        import workforce
        import guardrails
        from tests.test_cxgb_honesty import GOOD, REJECTIONS
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'robot.db')
            bad=workforce.enqueue('draft',{'topic':'BadPlanner'},db_path=db)
            good=workforce.enqueue('draft',{'topic':'GoodPlanner'},db_path=db)
            def ai(prompt,size=None):
                return REJECTIONS[1]+'\n'+GOOD if 'BadPlanner' in prompt else GOOD
            with patch.object(workforce,'_alert_ai_down') as alert:
                result=workforce.run_once(max_tasks=2,db_path=db,llm=ai)
            self.assertEqual(result,{'status':'ok','ran':1,'failed':1})
            alert.assert_not_called()
            with workforce.connect(db) as conn:
                rows=conn.execute("SELECT id,status,error,attempts FROM tasks WHERE kind='draft' ORDER BY id").fetchall()
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM tasks WHERE kind='review' AND status='queued'").fetchone()[0],1)
            self.assertEqual([(r[0],r[1],r[3]) for r in rows],[(bad,'failed',1),(good,'done',1)])
            self.assertIn('authority',rows[0][2])
            self.assertEqual(len(guardrails.pending(db)),1)
