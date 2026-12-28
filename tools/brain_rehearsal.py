"""python3 -m tools.brain_rehearsal - bad weeks for the AI router with stand-in companies: no network, own clock, own database.

Each story lasts DAYS days with 24 runs. Every run asks three questions from our real work and code marks the answers. The same story is played
with the router as it was ('before') and with marks and model watch ('after'). The quality of each stand-in model is made up; what is measured
is what the router does about it.
"""
import argparse
import contextlib
import datetime as dt
import io
import json
import os
import random
import re
import tempfile
import time
import urllib.error
from unittest import mock

import brain_exam
import brain_models
import brain_trace
import guardrails
import llm_provider_state
import llm_router as router

DAYS = 10
START = dt.datetime(2026, 11, 2, tzinfo=dt.timezone.utc)
ENV = {'GROQ_API_KEY': 'stand-in', 'GEMINI_API_KEY': 'stand-in', 'CF_API_TOKEN': 'stand-in', 'CF_ACCOUNT_ID': 'stand-in',
       'GROQ_MODEL_SMALL': 'g-small', 'GROQ_MODEL_LARGE': 'g-large', 'GEMINI_MODEL': 'gemini-a-flash,gemini-b-flash', 'CF_MODEL': '@cf/meta/c-small'}
GOOD = {'g-small': .8, 'g-large': .9, 'gemini-a-flash': .9, 'gemini-b-flash': .85, '@cf/meta/c-small': .55, 'g-new': .9, 'gemini-n-flash': .9, 'g-poor': .2}
STORIES = ('calm', 'model disappears', 'model gets slow', 'nonsense', 'too long', 'company closes', 'two companies close')
_RIGHT = {'form': ['No', 'Yes', '{"score": 40, "verdict": "revise"}', '{"tags": ["budget", "sheet", "money", "month", "plan"]}', '- cover\n- week\n- list', '12', '.xlsx',
                   'costs, notes, tabs', 'Room by Room Cleaning Checklist', 'It has one page. You print it.', 'Pack 31 | PDF | 12 pages', 'B', '2027-03-05']}


def right_answer(task):
    _id, kind, _ask, right = brain_exam.TASKS[task]
    number = int(re.search(r'\d+', task)[0])
    if kind == 'form':
        return (list(_RIGHT['form']) + [row[2] for row in brain_exam._more('form')])[number - 1]
    if kind == 'listing':
        return f'A simple file with {right[0]} parts for {right[1]}s.'
    if kind == 'tenglish':
        return f'Ee roju {right} gurinchi pani ayyindi.'
    return str(right).split('|')[0]


class World:
    """Fake companies behind urllib. `change(day, model)` says what is wrong with a model that day."""
    def __init__(self, story, seed=7):
        self.story, self.rng, self.now, self.calls = story, random.Random(seed), START, 0
        self.by_prompt = {row[2]: task for task, row in brain_exam.TASKS.items()}

    def day(self):
        return (self.now - START).days

    def trouble(self, model):
        late = self.day() >= 3
        first = model in ('g-small', 'g-large')
        return {'model disappears': late and model in ('g-small', 'gemini-a-flash') and 'gone', 'model gets slow': late and first and 'slow', 'nonsense': late and first and 'nonsense',
                'too long': late and first and 'long', 'company closes': late and first and 'closed',
                'two companies close': late and (first or model.startswith('gemini')) and 'closed'}.get(self.story) or ''

    def open(self, req, timeout=30):
        url = req.full_url
        if url.endswith('/models'):
            names = ['g-large', 'g-poor', 'g-new'] if 'groq' in url else ['gemini-b-flash', 'gemini-n-flash', 'gemini-n-pro']
            return io.BytesIO(json.dumps({'data': [{'id': n} for n in names]}).encode())
        self.calls += 1
        body = json.loads(req.data.decode())
        model, prompt = body.get('model') or '@cf/' + url.split('/@cf/')[1], body['messages'][0]['content']
        wrong = self.trouble(model)
        if wrong == 'gone':
            code, detail = (400, 'model_decommissioned') if 'groq' in url else (404, 'NOT_FOUND')
            raise urllib.error.HTTPError(url, code, 'gone', {}, io.BytesIO(json.dumps({'error': {'code': detail}}).encode()))
        if wrong == 'closed':
            raise urllib.error.URLError('closed')
        if wrong == 'slow':
            self.now += dt.timedelta(seconds=timeout)
            raise TimeoutError()
        self.now += dt.timedelta(seconds=1)
        task = self.by_prompt.get(prompt)
        text = right_answer(task) if self.rng.random() < GOOD[model] else 'Sure! Here is what I think about it.'
        text = {'nonsense': 'blue blue blue the', 'long': 'Well, let me explain. ' * 60}.get(wrong, text)
        data = {'success': True, 'result': {'response': text}} if '@cf/' in url else {'choices': [{'message': {'content': text}}]}
        return io.BytesIO(json.dumps(data).encode())


def play(story, new=True, days=DAYS, seed=7):
    """Returns {'right': share of all questions, 'late': share from the first bad day on, 'silent': no answer, 'second_day': share after one day}"""
    world, rng = World(story, seed), random.Random(seed + 1)
    names, rows = list(brain_exam.TASKS), []
    clock = lambda: world.now.timestamp()
    off = [] if new else [mock.patch.object(brain_models, 'order', lambda providers, *a: providers), mock.patch.object(brain_models, 'models', lambda company, names, *a: names)]
    with tempfile.TemporaryDirectory() as folder, contextlib.ExitStack() as stack:
        db = os.path.join(folder, 'world.db')
        for patch in (mock.patch.dict(os.environ, {**ENV, 'CHILLI_TEST': '1'}, clear=True), mock.patch.object(router.urllib.request, 'urlopen', world.open),
                      mock.patch.object(llm_provider_state, 'time', mock.Mock(time=clock)), mock.patch.object(router, '_now', lambda: world.now.replace(tzinfo=None)),
                      mock.patch.object(llm_provider_state, 'request_gap', lambda *a, **k: 0), mock.patch.object(brain_trace, 'utc', lambda now=None: now or world.now),
                      mock.patch.object(guardrails, 'can_call_llm', return_value=True), mock.patch.object(guardrails, 'record_call'), mock.patch.object(guardrails, 'calls_today', return_value=0),
                      mock.patch.object(router, 'GUARD_ENABLED', False), mock.patch.object(router, '_MEM_COOLDOWN', {}), mock.patch.object(router, '_RATE_LIMITED', set()),
                      mock.patch.object(router.time, 'sleep'), contextlib.redirect_stderr(io.StringIO()), *off):
            stack.enter_context(patch)
        if new:
            brain_exam.switch(True, db)
        for hour in range(days * 24):
            world.now = START + dt.timedelta(hours=hour)
            for kind in ('review', 'draft', 'small'):
                task = rng.choice([n for n in names if brain_exam.TASKS[n][1] in brain_models.SHOWS[kind]])
                answer = router.chat(brain_exam.TASKS[task][2], db_path=db, task_kind=kind, size='small', use_cache=False)
                rows.append((hour // 24, brain_exam.mark(task, answer), answer is None))
            if new:
                brain_models.look_for_new(db)
                brain_exam.sit(db)
        marks = {f'{c}/{m}': round(k['all'][0], 2) for (c, m), k in brain_exam.marks(db).items()}
        gone, fresh = brain_models.stopped(db), brain_trace.load('new_models', db, default={})
    share = lambda part: round(sum(r[1] for r in part) / max(1, len(part)), 3)
    return dict(story=story, right=share(rows), late=share([r for r in rows if r[0] >= 3]), after_a_day=share([r for r in rows if r[0] >= 4]), silent=sum(r[2] for r in rows),
                calls=world.calls, by_day=[share([r for r in rows if r[0] == d]) for d in range(days)], marks=marks, stopped=gone, new=fresh)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--days', type=int, default=DAYS)
    parser.add_argument('--story', choices=STORIES)
    args = parser.parse_args(argv)
    for story in [args.story] if args.story else STORIES:
        start, before, after = time.time(), play(story, False, args.days), play(story, True, args.days)
        print(f"{story:22} right from the bad day on: {before['late']:.0%} -> {after['late']:.0%}, no answer {before['silent']} -> {after['silent']}, new models {after['new']}, {time.time() - start:.0f} s", flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
