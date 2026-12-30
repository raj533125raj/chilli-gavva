"""python3 -m tools.brain_replay - 200 ideas in order: how often does the firm make the same mistake again?

Three writers get the same 200 ideas: one without lessons, one with the old niche rules, one with brain_memory. The stand-in writer has fixed
bad habits (each belongs to a kind of job or a kind of buyer) and the critic says each time what was wrong, in changing words. What is REALLY
measured is whether the right lesson was in front of the writer (`shown`). How well an AI obeys a lesson it sees is an assumption (`obeys`).
"""
import argparse
import datetime as dt
import json
import os
import random
import tempfile

import brain_memory
import council_learning

START = dt.datetime(2026, 9, 1, 8, tzinfo=dt.timezone.utc)
BUYERS = ('nurses', 'teachers', 'freelancers', 'landlords', 'new parents', 'bakers', 'dog walkers', 'students', 'photographers', 'gardeners')
JOBS = ('invoice tracker spreadsheet', 'budget sheet', 'meal planner pdf', 'cleaning checklist', 'client contract template', 'habit tracker', 'wedding planner',
        'inventory sheet', 'study timetable', 'travel packing list')
# (word of the idea that wakes the habit, four ways a critic says it)
HABITS = (
    ('invoice', ('No example invoice number is shown', 'Invoice example rows are empty', 'The buyer sees no filled invoice example', 'Add one filled example invoice')),
    ('budget', ('Promises a chart that the sheet does not have', 'The chart in the text is not in the file', 'Remove the chart promise or build the chart', 'Listing names charts, file has none')),
    ('meal', ('No shopping list page', 'Shopping list is promised but absent', 'Meal pages lack the shopping list', 'Add the shopping list page')),
    ('contract', ('Reads like legal advice', 'Sounds like a lawyer wrote it, say it is only a sample', 'Legal promise in the text', 'Say clearly that this is no legal advice')),
    ('wedding', ('Guest table has too few rows', 'Only ten guest rows, buyers need more', 'Guest rows are too few', 'Give the guest list more rows')),
    ('inventory', ('Reorder column has no formula', 'The reorder formula is not there', 'Low stock formula is absent', 'Add a working reorder formula')),
    ('study', ('Dates are fixed to one school year', 'Fixed dates make the timetable old next year', 'Use undated weeks, not one school year', 'School year dates are fixed')),
    ('landlords', ('Buyer has several flats, page has room for one', 'Only one flat fits on the page', 'Room for one flat only', 'Make space for more flats')),
    ('dog', ('Vet phone field is absent', 'No place for the vet phone number', 'Add a field for the vet phone', 'Vet contact is not on the page')),
    ('photographers', ('Shot list is not named', 'The shot list is absent', 'No shot list for the photo day', 'Add the shot list')),
)


def ideas(count=200, seed=4):
    rng = random.Random(seed)
    pairs = [(b, j) for b in BUYERS for j in JOBS]
    found = []
    while len(found) < count:
        rng.shuffle(pairs)
        found += [f"{rng.choice(('Simple', 'Weekly', 'Printable', 'Monthly', 'Quick'))} {j} for {b}" for b, j in pairs]
    return found[:count]


def play(way, obeys=1.0, count=200, seed=4):
    """way: 'none', 'niche' (before Y4) or 'memory'. Returns what was measured."""
    rng = random.Random(seed + 1)
    met, out = set(), dict(way=way, again=0, first=0, shown=0, chances=0, lines=0, fitting=0)
    with tempfile.TemporaryDirectory() as folder:
        db = os.path.join(folder, 'replay.db')
        for number, idea in enumerate(ideas(count, seed)):
            now = START + dt.timedelta(hours=8 * number)
            habits = [i for i, (word, _) in enumerate(HABITS) if word in idea]
            if way == 'memory':
                lessons = [f['lesson'] for f in brain_memory.recall('writer', idea, db, now)]
            else:
                lessons = council_learning.rules(idea, '', db) if way == 'niche' else []
            told = {i for i, (_, said) in enumerate(HABITS) for line in lessons if line in said}
            out['lines'] += len(lessons)
            out['fitting'] += sum(any(line in HABITS[i][1] for i in habits) for line in lessons)
            for habit in habits:
                if habit in met:
                    out['chances'] += 1
                    out['shown'] += habit in told
                    if habit in told and rng.random() < obeys:
                        continue
                    out['again'] += 1
                else:
                    out['first'] += 1
                    met.add(habit)
                reason = rng.choice(HABITS[habit][1])
                if way == 'memory':
                    brain_memory.learn('writer', idea, reason, 'council', f'draft #{number + 1}', db, now)
                elif way == 'niche':
                    council_learning.remember(idea, '', reason, db)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--count', type=int, default=200)
    parser.add_argument('--obeys', type=float, default=0.7, help='share of shown lessons that an AI follows (assumption)')
    args = parser.parse_args(argv)
    for way in ('none', 'niche', 'memory'):
        print(json.dumps(play(way, args.obeys, args.count)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
