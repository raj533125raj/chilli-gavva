"""Draws docs/ROBOT-MAP.md from the code itself: the steps of a run, the parts of the robot, who uses whom (Y2-F-4).

    python3 tools/code_map.py            writes docs/ROBOT-MAP.md
    python3 tools/code_map.py --check    only says what changed since the map was drawn (0 = nothing)

The words at the top of the map come from HEAD below; everything else is read from agent.yml and the Python files.
"""
import argparse
import ast
import fnmatch
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
MAP, PAGES = 'docs/ROBOT-MAP.md', 'docs/parts'

# Which file belongs to which part: the first pattern that fits wins. A new file finds its part by the first word of its name.
PARTS = (
    ('Tests and code check', 'Tries every change before it may run; keeps the last good code.',
     'tests/* tools/ci_* tools/test_* tools/code_* code_* tools/run_tests_chunked tools/last_green tools/lane_proof tools/candidate_preflight tools/*rehearsal '
     'tools/fallback_mix_check test_cache'),
    ('Memory', 'Keeps what the robot knows: the locked database, the private packs, one safe save per run.',
     'state_* atomic_state save_check sanitize_state daily_receipts db_* maintenance backup_* tg_dbcare scripts/db_crypt scripts/product_parts tools/room '
     'tools/saved_state_check memory_* tools/memory_*'),
    ('Never stops', 'Starts every run, watches time and failures, repairs or goes back to older code.',
     'run_failure red_run_doctor doctor* autofix* cycle_safety always_on cloud_runner worker_daemon export_status deploy_worker security_watch secret_guard '
     'guardrails health_check runtime_health robot_health run_facts chores scheduler rest_window tools/auto_rollback tools/autofix_drill tools/plan_b '
     'tools/bad_days tools/robot_* safety_* tools/safety_* system_gates tg_system'),
    ('AI team', 'Asks the free AI helpers, writes drafts, lets the council judge them, checks every claim.',
     'llm_* agent_* auto_approve product_council council_* checker qa_checklist draft_* improver* learning_loop workforce cubes robot_cubes tg_cubes stage_gate '
     'engine scout rd_scout trend* web_fetcher topic_* niche_* season idea_scoring title_* injection_guard prompt_guard claim_check truth_check tools/word_check '
     'tools/council_audit brain_* tools/brain_* office* marketing/* marketing_*'),
    ('Shop', 'Lists, repairs and updates products in the shop; pictures, pins, videos and visits; all behind switches.',
     'gumroad_* listing_* live_* file_upgrade file_facts store_* sales_* sale_sources money_* price_* receipts refund_choice aftersale_drafts review_* keep_or_stop '
     'golive tg_golive selltest* sell_* product_pipeline product_repair product_counts product_qa_* promise_check buyer_* dup_check bundle_builder hidden_* repair_holds '
     'replacement_delivery shelf shop_* second_* next_step newyear_offer traffic_switches robot_visits supply ready_* publisher public_* channel_* cowork_* '
     'pinterest_* pin_* instagram_* youtube_* meme_* social_* partners order_desk kdp_* tools/sell_* tools/supply_sim tools/month_rehearsal tools/shop_answers '
     'switch_* carousel_maker reel_frames short* launch_* upload_pack order_* gig_* service_intake shelf_* partner_* support_kit post_planner catalog_sheet make_marketing '
     'make_next paper_desk ab_results weekly_score verification_paste page_calendar pins_today'),
    ("Owner's phone", 'Reads the buttons and words of the owner, writes the morning and evening card.',
     'telegram_* control_inbox webhook_inbox status_card notify message_diet daily_report report* ops_report teams_report card_* notification_hours owner_* today_* '
     'voice_* tg_* talk_intents chat* media_brain accounts_guide newer_code tools/phone_* tools/sixty_days tools/message_day_count tools/owner_* tools/instant_* '
     'phone_* away_*'),
    ('Website', 'Builds the free public website, its pages, tools and samples.',
     'site_* listed_site free_* template_* answer_* es_pages which_pages blog_* seo_* content_* newsletter app_* tools/site_* serve start web/* sitemap_builder utm google_verification landing_page page_links gift_guide faq_builder '
     'keyword_bank which_* sample_* custom_page tool_builder tools/make_*'),
    ('Products', 'Turns an approved draft into real files: planners, workbooks, books, pictures.',
     'builder_* product_* pdf_* deep_* planner_* *_specs* proven_* book_* ebook_* india_* mockups* cover* design_* premium_* money_sheets format_* pack_* '
     'xlsx* docx* fonts* resume_* sheet_* es_sheets notion_* calendar_* holidays_* january_* new_year_plan newyear_planner year_fresh seasonal_queue '
     'start_kits depth_gate doc_depth example_pages image_optimize'),
    ('Hand tools', 'Programs a person starts: checks, rehearsals and one-time imports.', 'tools/* scripts/*'),
    ('Small helpers', 'Everything else.', '*'),
)

HEAD = '''# Robot map

Drawn from the code by `tools/code_map.py`; do not edit by hand, run the tool again.

**In one sentence:** every three hours GitHub starts one run; the run opens the locked memory, checks the code, lets the AI team work,
answers the owner on Telegram, builds approved products, looks after the shop and the website, and locks the memory again.

- The owner decides on Telegram: a draft is built only after a yes, every selling switch starts OFF, and `/pause` stops everything.
- Private: the locked database and packs (`*.enc`), keys, buyers. Public: this code and the website. `secret_guard.py` looks before anything leaves.
- Words: [ROBOT-GLOSSARY.md](ROBOT-GLOSSARY.md). All documents: [README.md](README.md).
'''


def files(root=ROOT):
    names = subprocess.run(['git', '-C', str(root), 'ls-files', '*.py'], capture_output=True, text=True, check=True).stdout.splitlines()
    return [name for name in names if (Path(root) / name).is_file()]


def part_of(name):
    stem = name[:-3] if name.endswith('.py') else name
    return next(part for part, _words, patterns in PARTS if any(fnmatch.fnmatch(stem, pattern) for pattern in patterns.split()))


def purpose(tree):
    """The first sentence a file says about itself, without its own name."""
    text = ' '.join((ast.get_docstring(tree) or '').split('\n\n')[0].split())
    text = re.sub(r'^[\w./]+\.py\s*(?:\u2014|-|:)\s*', '', text)
    text = re.sub(r'^[A-Z]+\d*(?:-[A-Z]*\d*)*:\s*', '', text)
    text = re.sub(r'(?:[$\u20ac\u00a3\u20b9]|Rs\.?\s?)\s?\d[\d,.]*', 'free' if '$0' in text else 'an amount', text)      # no money amounts in public documents
    text = re.split(r'(?<=[a-z)])[.:;]\s', text)[0].rstrip('.:')
    return text[:117].rsplit(' ', 1)[0] + ' ...' if len(text) > 120 else text


def read(root=ROOT):
    """{file: {part, lines, purpose, uses}}; uses = robot files named in an import anywhere in the file."""
    names = files(root)
    modules = {name[:-3].replace('/', '.').removesuffix('.__init__'): name for name in names}
    found = {}
    for name in names:
        text = (Path(root) / name).read_text(encoding='utf-8')
        tree, uses = ast.parse(text), set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                uses.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                uses.add(node.module)
                uses.update(f'{node.module}.{alias.name}' for alias in node.names)
        found[name] = {'part': part_of(name), 'lines': text.count('\n'), 'purpose': purpose(tree),
                       'uses': sorted({modules[use] for use in uses if use in modules} - {name})}
    return found


def steps(root=ROOT):
    """[(name, program files, when, minutes)] of one robot run, in order."""
    from tools import workflow_rehearsal
    rows = []
    for step in workflow_rehearsal.workflow_jobs(Path(root) / '.github/workflows/agent.yml')['cycle']['steps']:
        run, uses = str(step.get('run') or ''), str(step.get('uses') or '')
        programs = [name for name in dict.fromkeys(re.findall(r'(?:^|[\s"/])((?:tools/|scripts/)?[a-z_0-9]+\.py)\b', run)) if name != 'run_failure.py']
        programs = list(dict.fromkeys(name if (Path(root) / name).is_file() else 'tools/' + name for name in programs))      # a copy kept outside the checkout
        when = str(step.get('if') or '')
        word = ('always' if 'always()' in when else 'unless stopped' if '!cancelled()' in when and 'gate' not in when else 'by hand only' if 'inputs.health' in when else
                'when needed' if re.search(r'needed|suite|store ==|outcome|green|full_pass|safe ==', when) else 'every run')
        name = str(step.get('name') or {'checkout': 'Get the code', 'setup-python': 'Get Python'}.get(uses.split('/')[-1].split('@')[0], uses))
        known = [name for name in programs if (Path(root) / name).is_file()]
        rows.append((name, known or (['GitHub cache'] if 'cache' in uses else []), word, step.get('timeout-minutes') or ''))
    return rows


def slug(part):
    return re.sub(r'[^a-z]+', '-', part.lower().replace("'", '')).strip('-')


def facts(root, found):
    """{file: {commands, tables, tests}}: what the owner can type, what is remembered, which test files open the file."""
    out = {name: {'commands': set(), 'tables': set(), 'tests': set()} for name in found}
    for name, row in found.items():
        for use in row['uses'] if name.startswith('tests/') else ():
            out[use]['tests'].add(name)
        if name.startswith(('tests/', 'tools/')):
            continue
        text = (Path(root) / name).read_text(encoding='utf-8')
        out[name]['tables'].update(re.findall(r'(?i)CREATE TABLE (?:IF NOT EXISTS )?(?!IF )["\'`]?([a-z_0-9]+)', text))
        for node in ast.parse(text).body if 'COMMANDS' in text else ():
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.endswith('COMMANDS') for t in node.targets):
                out[name]['commands'].update(str(value.value) for part in ast.walk(node.value) if isinstance(part, ast.Dict)
                                             for key, value in zip(part.keys, part.values) if isinstance(key, ast.Constant) and key.value == 'cmd' and isinstance(value, ast.Constant))
    return out


def pages(root=ROOT):
    """{file name: text}: one page for every part of the robot, all from the code."""
    found, rows = read(root), steps(root)
    known, out = facts(root, found), {}
    for part, words, _patterns in PARTS:
        mine = sorted(name for name, row in found.items() if row['part'] == part and not name.startswith('tests/'))
        users = {name: sum(name in row['uses'] for other, row in found.items() if not other.startswith('tests/')) for name in mine}
        tests = {test for name in mine for test in known[name]['tests']}
        bare = [name for name in mine if not known[name]['tests'] and not name.endswith('__init__.py')]
        tables = {table: name for name in mine for table in known[name]['tables']}
        said = sorted({command for name in mine for command in known[name]['commands']})
        inside = [(number, name, programs) for number, (name, programs, _when, _limit) in enumerate(rows, 1) if set(programs) & set(mine)]
        text = [f'# {part}', '', words, '', 'Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).', '', '## In numbers', '',
                '| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |', '|---|---|---|---|---|',
                f'| {len(mine)} | {sum(found[n]["lines"] for n in mine):,} | {len(tests)} | {len(bare)} | {len(tables)} |', '', '## When it works in a run', '']
        text += [f'- Step {number}, {name}: ' + ', '.join(f'`{p}`' for p in programs if p in mine) for number, name, programs in inside] or ['No step starts it directly; other parts call it.']
        text += ['', '## The files to read first', '', '| File | Lines | Used by | Test files | What it says about itself |', '|---|---|---|---|---|']
        text += [f'| `{n}` | {found[n]["lines"]:,} | {users[n]} | {len(known[n]["tests"])} | {clean(found[n]["purpose"])} |' for n in sorted(mine, key=lambda n: (-users[n], n))[:12]]
        if said:
            text += ['', '## What the owner can type', '', ' '.join(f'`{command if command.startswith("/") else "/" + command}`' for command in said)]
        if tables:
            text += ['', '## What it remembers', '', '| Table | Made in |', '|---|---|'] + [f'| `{table}` | `{name}` |' for table, name in sorted(tables.items())]
        if bare:
            text += ['', '## Files that no test opens by name', '', 'They may still be played on the way to something else.', ''] + [f'- `{name}`, {found[name]["lines"]:,} lines' for name in bare]
        big = sorted((n for n in mine if found[n]['lines'] > 1000), key=lambda n: -found[n]['lines'])
        if big:
            text += ['', '## Big files, over 1,000 lines', '', ', '.join(f'`{n}` {found[n]["lines"]:,}' for n in big) + '.']
        out[slug(part) + '.md'] = '\n'.join(text) + '\n'
    return out


def clean(text):
    return text.replace('|', '/').replace('`', '').replace('<', '(').replace('>', ')')


def draw(root=ROOT):
    found, out = read(root), [HEAD]
    rows = steps(root)
    out.append(f'\n## One run: {len(rows)} steps\n\n| # | Step | Program | Runs | Limit, minutes |\n|---|---|---|---|---|')
    out += [f'| {i} | {name} | {", ".join(f"`{p}`" if p.endswith(".py") else p for p in programs)} | {when} | {limit} |'
            for i, (name, programs, when, limit) in enumerate(rows, 1)]
    robot = {name: row for name, row in found.items() if not name.startswith('tests/')}
    used = Counter(use for row in robot.values() for use in row['uses'])
    out.append('\n## The parts\n\n| Part | What it does | Files | Lines | Most used files |\n|---|---|---|---|---|')
    for part, words, _patterns in PARTS:
        mine = [name for name in robot if robot[name]['part'] == part]
        top = sorted(mine, key=lambda name: (-used[name], name))[:4]
        out.append(f'| [{part}](parts/{slug(part)}.md) | {words} | {len(mine)} | {sum(robot[n]["lines"] for n in mine):,} | {", ".join(f"`{n}` ({used[n]})" for n in top)} |')
    tests = [name for name in found if name.startswith('tests/')]
    out.append(f'\nPlus {len(tests)} test files with {sum(found[n]["lines"] for n in tests):,} lines. The number behind a file: how many files use it.')
    edges = defaultdict(int)
    for row in robot.values():
        for use in row['uses']:
            if use in robot and robot[use]['part'] != row['part']:
                edges[row['part'], robot[use]['part']] += 1
    short = {part: f'P{i}' for i, (part, _w, _p) in enumerate(PARTS)}
    strong = sorted(edges.items(), key=lambda item: (-item[1], item[0]))[:16]
    out.append('\n## Who uses whom\n\nThe 16 strongest links between parts; the number counts the files that are used.\n\n```mermaid\nflowchart LR')
    out += [f'  {short[p]}["{p}"]' for p in short if any(p in pair for pair, _n in strong)]
    out += [f'  {short[a]} -->|{n}| {short[b]}' for (a, b), n in strong]
    out.append('```\n\n## Every file\n')
    for part, _words, _patterns in PARTS:
        mine = sorted(name for name in robot if robot[name]['part'] == part)
        out.append(f'<details><summary>{part}: {len(mine)} files</summary>\n\n| File | Lines | What it says about itself |\n|---|---|---|')
        out += [f'| `{n}` | {robot[n]["lines"]} | {clean(robot[n]["purpose"])} |' for n in mine]
        out.append('\n</details>\n')
    return '\n'.join(out).rstrip() + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    text, path = draw(), ROOT / MAP
    if args.check:
        old = set(path.read_text(encoding='utf-8').splitlines()) if path.is_file() else set()
        new = set(text.splitlines())
        print(f'{len(new - old)} lines are new, {len(old - new)} are old')
        return int(new != old)
    path.write_text(text, encoding='utf-8')
    (ROOT / PAGES).mkdir(exist_ok=True)
    for name, page in pages().items():
        (ROOT / PAGES / name).write_text(page, encoding='utf-8')
    print(f'{MAP}: {text.count(chr(10))} lines')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
