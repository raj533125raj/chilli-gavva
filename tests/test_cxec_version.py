from pathlib import Path
import unittest
import deploy_worker as d
import daily_report
import tests.test_cxo_alarm_worker as cxo_alarm_worker_tests
from tests.test_cxde_workflow_order import parse_workflow, yaml, RUBY
from tests.only_own import only_own_tests


@only_own_tests
class Version(cxo_alarm_worker_tests.AlarmButtonTests):
    def test_version_public_and_only_short_hash(self):
        self.run_case(r"""
const response=await worker.handle(new Request('https://clock.example/version'),env,now,fetchFn);
assert.equal(response.status,200);
assert.match((await response.text()).trim(),/^[0-9a-f]{12}$/);
assert.equal(calls.length,0);
""")
    def test_embedded_version_matches_normalized_code_and_changes_with_source(self):
        source=(Path(d.__file__).parent/'deploy/cloudflare_alarm_worker.js').read_text()
        self.assertIn('const CODE_HASH = "'+d.source_version(source)+'";',source)
        self.assertNotEqual(d.source_version(source),d.source_version(source+'\n// change\n'))
        self.assertEqual(d.versioned_source(d.versioned_source(source)),d.versioned_source(source))
    def test_report_compares_actual_worker_hash(self):
        self.assertEqual(daily_report.door_bell_line({'code_hash':d.source_version()}),'Door bell: latest ✅')
        self.assertEqual(daily_report.door_bell_line({'code_hash':'old'}),'Door bell: old ⚠️; update inka kaaledu')
    @unittest.skipUnless(yaml is not None or RUBY,'YAML parser required')
    def test_deploy_is_after_save_with_local_credentials_and_outage_tolerance(self):
        tree=parse_workflow();steps=tree['jobs']['cycle']['steps']
        names=[s.get('name') for s in steps]
        index=next(i for i,s in enumerate(steps) if s.get('id')=='worker_deploy')
        step=steps[index]
        self.assertGreater(index,names.index('Save state'))
        self.assertTrue(step['continue-on-error'])
        self.assertEqual(step['run'],'python3 deploy_worker.py')
        self.assertIn('CF_API_TOKEN',step['env']);self.assertIn('CF_ACCOUNT_ID',step['env'])
        self.assertFalse(tree.get('env'));self.assertFalse(tree['jobs']['cycle'].get('env'))
