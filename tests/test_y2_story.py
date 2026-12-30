"""Y2 endless list: the story of a run tells every step of today's workflow, and never hides a failure."""
import unittest

from tools import test_story, workflow_rehearsal


def step(name, outcome='success'):
    return {'name': name, 'outcome': outcome, 'seconds': 1.0}


class Story(unittest.TestCase):
    def test_every_step_with_words_is_in_the_workflow(self):
        steps = workflow_rehearsal.workflow_jobs(workflow_rehearsal.ROOT / '.github/workflows/agent.yml')['cycle']['steps']
        self.assertEqual(test_story.known() - {s.get('name') for s in steps}, set())
        self.assertEqual({s['name'] for s in steps if 'run' in s} - test_story.known(), set())

    def test_failed_skipped_and_unknown_steps_are_told_honestly(self):
        run = {'result': 'failure', 'steps': [step('Open the database'), step('Save state', 'failure'), step('Run tests first', 'skipped'), step('Something new')]}
        text = test_story.tell([run, dict(title='nobody answered', mode='current', suite='full', ok=False)])
        self.assertIn('It unlocks its memory. (1.0 s)', text)
        self.assertIn('saves once. **This went wrong.**', text)
        self.assertNotIn('tries itself out', text)
        self.assertIn('- Something new (1.0 s)', text)
        self.assertIn('Runs played: 1. Went well: 0.', text)
        self.assertIn('Nobody answered: it works with the new code and plays all tests itself. **This went wrong.**', text)


if __name__ == '__main__':
    unittest.main()
