"""Parse the actual workflow and check secret boundaries, order, and outage saving."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest
try:
    import yaml
except ImportError:
    yaml=None

ROOT=Path(__file__).resolve().parents[1]
WORKFLOW=ROOT/'.github/workflows/agent.yml'
RUBY=shutil.which('ruby')


def parse_workflow():
    if yaml is not None:return yaml.safe_load(WORKFLOW.read_text())
    return json.loads(subprocess.check_output([RUBY,'-rpsych','-rjson','-e',
        'puts JSON.generate(Psych.safe_load(File.read(ARGV[0]), aliases: true))',str(WORKFLOW)],text=True))


@unittest.skipUnless(yaml is not None or RUBY,'PyYAML or system Ruby YAML parser required')
class Workflow(unittest.TestCase):
    def setUp(self):
        self.tree=parse_workflow();self.steps=self.tree['jobs']['cycle']['steps']
        self.names=[s.get('name','') for s in self.steps]
        self.auto=next(s for s in self.steps if s.get('id')=='autolist')
    def test_tests_finish_before_real_packs_and_auto_before_save(self):
        self.assertLess(self.names.index('Run tests first'),self.names.index('Unpack private products'))
        self.assertLess(self.names.index('Unpack private products'),self.names.index('Run one agent cycle'))
        self.assertLess(self.names.index('Pack private products'),self.names.index('Gumroad autolist and free traffic'))
        self.assertLess(self.names.index('Gumroad autolist and free traffic'),self.names.index('Save state'))
        self.assertLess(self.names.index('Save state'),self.names.index('Publish listed product pages after saved state'))
    def test_new_credentials_exist_only_in_the_autolist_step(self):
        names={'GUMROAD_ACCESS_TOKEN','PINTEREST_ACCESS_TOKEN','PINTEREST_BOARD_ID'}
        self.assertTrue(names<=self.auto['env'].keys())
        self.assertEqual(self.auto['env']['PINTEREST_BOARD_ID'],'${{ vars.PINTEREST_BOARD_ID }}')
        for job in self.tree['jobs'].values():
            self.assertFalse(names & set(job.get('env',{})))
            for step in job.get('steps',[]):
                if step is not self.auto:self.assertFalse(names & set(step.get('env',{})),step.get('name'))
        self.assertFalse(names & set(self.tree.get('env',{})))
    def test_manual_probe_and_outage_keep_safe_save_reachable(self):
        events=self.tree.get('on') or self.tree.get(True) or self.tree.get('true')
        self.assertEqual(events['workflow_dispatch']['inputs']['gumroad_probe']['default'],'no')
        self.assertIs(self.auto['continue-on-error'],True)
        self.assertIn('set +e',self.auto['run']);self.assertIn('timeout 300s python3 gumroad_autolist.py probe',self.auto['run'])
        self.assertIn('timeout 300s python3 gumroad_autolist.py run',self.auto['run'])
        self.assertLess(self.auto['run'].index('gumroad_autolist.py run'),self.auto['run'].index('secret_guard.py --save'))
        self.assertIn('safe=true',self.auto['run']);self.assertIn('exit "$action_rc"',self.auto['run'])
        save=self.steps[self.names.index('Save state')]
        self.assertNotIn('autolist.outcome',save.get('if',''))
        self.assertIn('steps.autolist.outputs.safe',save['run'])
    def test_changed_shell_blocks_parse(self):
        for name in ('Gumroad autolist and free traffic','Save state','Publish listed product pages after saved state'):
            step=self.steps[self.names.index(name)]
            result=subprocess.run(['bash','-n'],input=step['run'],text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)


class AlwaysAvailableSourceCheck(unittest.TestCase):
    def test_order_and_secret_uses_even_without_optional_yaml_parser(self):
        text=WORKFLOW.read_text()
        self.assertLess(text.index('- name: Run tests first'),text.index('- name: Unpack private products'))
        self.assertEqual(text.count('secrets.GUMROAD_ACCESS_TOKEN'),1)
        self.assertEqual(text.count('secrets.PINTEREST_ACCESS_TOKEN'),1)
        self.assertEqual(text.count('vars.PINTEREST_BOARD_ID'),1)
