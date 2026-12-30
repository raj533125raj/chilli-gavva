"""The rehearsal of the workflow, told like a story a person can read (Y2 endless list).

    python3 tools/test_story.py WORK/workflow-rehearsal.json docs/Y2-STORY.md

tools/workflow_rehearsal.py plays real robot runs without the internet and writes down what happened. This tool only
retells that record: a step that failed, or was left out, is told as such.
"""
import argparse
import json
from pathlib import Path

# (chapter, {step: what a person would say}); a step without words here is told with its own name.
CHAPTERS = (
    ('The robot wakes up', {
        'Check the database key': 'It feels for its key. Without the key it would stop here.',
        'Preserve independent rollback control': 'It puts the way back to older code in a safe place first.',
        'Write image requirements': 'It writes down which picture tools it needs.',
        'Restore verified products snapshot': 'It fetches the parcels it packed last time.',
        'Open the database': 'It unlocks its memory.',
        'AI health check (manual only)': 'It asks every AI helper: are you there?',
        'Secret guard (report)': 'It looks whether a secret lies around in the open.',
        'Skip if the Mac worker is running': "It asks whether the owner's Mac is already doing the work."}),
    ('Is the code good?', {
        'Check whether the full suite is needed': 'It asks: is there new code, and did the test machines answer?',
        'Install test dependencies': 'It gets its tools ready.',
        'Preserve today state and trusted fallback control': 'It puts a copy of today aside, in case the new code is bad.',
        'Run tests first': 'It tries itself out before it touches anything.',
        'Remember complete full test pass': 'All tests passed; it writes that down.',
        'Try new code next to the last good code': 'New code does one round beside the old one, on a copy.',
        'Select current or last green code': 'It decides: work with the new code, or with the last good one.',
        'Unpack private products': 'It opens the parcels.'}),
    ('The work', {
        'Run scheduled recipe (if slot matches now)': 'It looks at the clock: is there a job for this hour?',
        'Run one agent cycle': 'The AI team works for one round.',
        'Check the keys and their end dates': 'It looks whether one of its keys ends soon.',
        'Get the free video tool when a short video is due': 'It fetches the video tool, but only when a video is due.',
        'Telegram inbox (buttons, commands, new draft alerts, daily report)': "It reads the owner's messages and answers.",
        'Export approved content': 'It lays out the texts the owner said yes to.',
        'Check for approved product builds': 'It asks: did the owner approve a new product?',
        'Install free image tools': 'It gets the picture tools, because something must be drawn.',
        'Build product files from approved drafts': 'It builds the approved products.',
        'Pack private products': 'It locks the products into parcels again.',
        'Gumroad autolist and free traffic': 'It looks after the shop and the free pages.'}),
    ('Saving', {
        "Restore current code before saving today's state": 'Whatever code it worked with: it puts the newest code back, so that nothing is lost.',
        'Save state': 'It checks its memory, locks it and saves once.',
        'Record independent save result': 'It notes in a second place that the save worked.',
        'Update the alarm Worker after saved state': 'It tells the alarm clock when to ring next.',
        'Publish listed product pages after saved state': 'It puts the product pages on the website.'}),
    ('Good night', {
        'Weekly rehearsal of accidents': 'Once a week it plays twelve accidents and looks whether it gets up again.',
        'Show the reason codes of this run': 'It says in short codes what went wrong, for anybody who may read this page.',
        'Report minutes to the alarm clock': 'It reports how long it took.',
        'Roll back repeatedly failing new code': 'It asks: did new code fail again and again? Then it would go back.',
        'Update failure counter and alert on a repeated failure': 'It counts failures; a second one in a row would ring the owner.',
        'Remember green code revision': 'It remembers this code as good.'}),
)
WORDS = {'success': '', 'failure': ' **This went wrong.**'}


def known():
    return {step for _chapter, steps in CHAPTERS for step in steps}


def lines(run):
    """The story of one run: [(chapter, [sentences])]. Cache steps and other foreign programs are not played, so not told."""
    played = [step for step in run['steps'] if step['outcome'] != 'skipped']
    out = []
    for chapter, words in CHAPTERS:
        told = [f"- {words[s['name']]}{WORDS.get(s['outcome'], '')} ({s['seconds']:.1f} s)" for s in played if s['name'] in words]
        if told:
            out.append((chapter, told))
    other = [f"- {s['name']}{WORDS.get(s['outcome'], '')} ({s['seconds']:.1f} s)" for s in played if s['name'] not in known()]
    return out + ([('Also', other)] if other else [])


def tell(reports):
    runs = [r for r in reports if r.get('steps')]
    first = runs[0]
    seconds = sum(s.get('seconds', 0) for s in first['steps'])
    out = ['# A run of the robot, told like a story', '',
           'Retold by `tools/test_story.py` from a real rehearsal: the true steps of the workflow, played on one computer without the internet, '
           'with a made-up key and no message to anybody. Seconds are from that computer, not from GitHub.', '',
           f"Runs played: {len(runs)}. Went well: {sum(r['result'] == 'success' for r in runs)}. The first one took {seconds:.0f} seconds without the tests; this is it.", '']
    for chapter, told in lines(first):
        out += [f'## {chapter}', '', *told, '']
    stories = [r for r in reports if 'title' in r]
    if stories:
        mode = {'current': 'works with the new code', 'fallback': 'works with the last good code', 'waiting': 'works with the last good code while it waits for the answer'}
        tests = {'waiting': 'plays no tests', 'red': 'names the failing test', 'fast': 'plays only the short tests', 'full': 'plays all tests itself'}
        out += ['## When somebody pushes new code', '', 'The test machines look at new code in another place, so the robot never stands still for it.', '']
        out += [f"{number}. {row['title'][0].upper() + row['title'][1:]}: it {mode.get(row['mode'], row['mode'])} and {tests.get(row['suite'], row['suite'])}."
                + ('' if row['ok'] else ' **This went wrong.**') for number, row in enumerate(stories, 1)]
        out.append('')
    return '\n'.join(out).rstrip() + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('record', type=Path)
    parser.add_argument('page', type=Path)
    args = parser.parse_args(argv)
    args.page.write_text(tell(json.loads(args.record.read_text(encoding='utf-8'))), encoding='utf-8')
    print(args.page)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
