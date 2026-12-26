"""Seven simple rules that keep the code small and findable (Y2-G-1). tests/test_y2_code_rules.py asks them before every push.

    python3 tools/code_rules.py            what breaks a rule and is not on the list (0 = nothing)
    python3 tools/code_rules.py --shorter  takes repaired things off the list; it never adds one
    python3 tools/code_rules.py --accept   writes today's state as the list: only for the person who puts several branches together

The list is tools/code-rules.json: what broke a rule on the day the rules began. It may only get shorter.
"""
import argparse
import ast
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = 'tools/code-rules.json'
LONG_FILE, LONG_FUNCTION = 1500, 150
RULES = {
    'nobody uses it': 'No program, workflow or script reaches this file. Connect it or take it out with its test.',
    'table without a limit': 'Rows are written and nothing ever deletes one. Add the table to DEFAULT_LOG_RULES in db_maintenance.py or delete old rows where they are written.',
    'long file': f'Over {LONG_FILE} lines and longer than on the list. Put the new part into its own file.',
    'long function': f'Over {LONG_FUNCTION} lines and longer than on the list. Split it into named steps.',
    'one command, two files': 'Two files answer to the same command; only the first one ever hears it.',
    'step without a time limit': 'A workflow step that hangs would hold the robot for hours. Add timeout-minutes to the step.',
    'test without the robot': 'This test file touches nothing of the robot, so it can never notice a mistake.',
}
# The plug-in loaders find these by their name.
BY_NAME = re.compile(r'(tg_|builder_)\w+')


def tracked(root):
    names = subprocess.run(['git', '-C', str(root), 'ls-files', '-co', '--exclude-standard'], capture_output=True, text=True, check=True).stdout.splitlines()
    return [name for name in names if (Path(root) / name).is_file()]


def unused(names, texts):
    """Robot files that no reachable file even mentions. Careful on purpose: any mention counts as use."""
    robot = {name for name in texts if name.endswith('.py') and not name.startswith('tests/')}
    begins = re.compile(r'[\'"]([a-z][a-z0-9]*_(?:[a-z0-9]+_)*)[\'"*{]')            # 'free_sheets_' + part: a name put together
    stems = defaultdict(set)
    for name in robot:
        stems[Path(name).stem].add(name)
    words = {}
    for name, text in texts.items():
        if not name.startswith('tests/'):
            words[name] = set(re.findall(r'\w+', text))
            for start in set(begins.findall(text)):
                words[name].update(stem for stem in stems if stem.startswith(start))
    reach = {name for name in robot if BY_NAME.fullmatch(Path(name).stem) or name.startswith('tools/') or name.endswith('__init__.py')}
    waiting = [name for name in words if name not in robot] + sorted(reach - {name for name in reach if name.startswith('tools/')})
    seen = set(waiting)
    while waiting:
        for word in words[waiting.pop()] & stems.keys():
            for name in stems[word] - seen:
                seen.add(name)
                waiting.append(name)
    return {name: '' for name in robot - seen - reach}


def tables(texts):
    """Tables that get rows (INSERT) while no code deletes from them, empties them or has a rule for them."""
    made, filled, cut = {}, set(), set()
    for name, text in texts.items():
        if not name.endswith('.py') or name.startswith(('tests/', 'tools/')):
            continue
        for table in re.findall(r'(?i)CREATE TABLE (?:IF NOT EXISTS )?["\'`]?([a-z_0-9]+)', text):
            made.setdefault(table, name)
        filled.update(re.findall(r'(?i)INSERT (?:OR \w+ )?INTO ["\'`]?([a-z_0-9]+)', text))
        cut.update(re.findall(r'(?i)(?:DELETE FROM|DROP TABLE(?: IF EXISTS)?) ["\'`]?([a-z_0-9]+)', text))
        if Path(name).name == 'db_maintenance.py':
            rules = re.search(r'DEFAULT_LOG_RULES.*?=\s*\((.*?)\n\)', text, re.S)
            cut.update(re.findall(r'\(\s*"([a-z_0-9]+)"', rules.group(1) if rules else ''))
    return {table: name for table, name in made.items() if table in filled - cut}


def commands(trees):
    """{command: files} for every command that two COMMANDS lists declare."""
    who = defaultdict(set)
    for name, tree in trees.items():
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.endswith('COMMANDS') for t in node.targets):
                for part in ast.walk(node.value):
                    if isinstance(part, ast.Dict):
                        for key, value in zip(part.keys, part.values):
                            if isinstance(key, ast.Constant) and key.value == 'cmd' and isinstance(value, ast.Constant):
                                who[str(value.value).strip().lower()].add(name)
    return {command: ' + '.join(sorted(names)) for command, names in who.items() if len(names) > 1}


def functions(node, before=''):
    """(name, lines) of every function, the inner ones too. Only blocks are opened, never expressions: that keeps it quick."""
    for field in ('body', 'orelse', 'finalbody', 'handlers'):
        for child in getattr(node, field, None) or ():
            own = before
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not isinstance(child, ast.ClassDef):
                    yield before + child.name, child.end_lineno - child.lineno + 1
                own += child.name + '.'
            yield from functions(child, own)


def may_be_long(text):
    """False only when no function can be over the limit: the next def that is not deeper comes sooner."""
    rows = [(number, len(line) - len(line.lstrip())) for number, line in enumerate(text.split('\n')) if re.match(r'\s*(async )?(def|class) ', line)]
    total = text.count('\n') + 1
    for place, (number, deep) in enumerate(rows):
        after = next((other for other, depth in rows[place + 1:] if depth <= deep), total)
        if after - number > LONG_FUNCTION:
            return True
    return False


def steps(texts):
    """Every workflow step without timeout-minutes. The job's own limit (hours) does not count."""
    found = {}
    for name, text in texts.items():
        if not name.startswith('.github/workflows/'):
            continue
        job = ''
        for block in re.split(r'\n(?=  [\w-]+:|      - )', text):
            first = block.split('\n')[0]
            if re.match(r'  [\w-]+:', first):
                job = first.strip().rstrip(':')
            elif first.startswith('      - ') and re.search(r'(?m)^(?:      - |        )(?:run|uses):', block):
                label = re.search(r'(?m)^(?:      - |        )(?:name|uses): *(.+)', block)
                if not re.search(r'(?m)^(?:      - |        )timeout-minutes:', block):
                    found[f"{Path(name).name}: {job}: {label.group(1).strip() if label else 'a step without a name'}"] = ''
    return found


def found(root=ROOT):
    """{rule: {place: number of lines or a word about it}}"""
    names = tracked(root)
    texts = {name: (Path(root) / name).read_text(encoding='utf-8') for name in names
             if name.endswith('.py') or (Path(name).suffix in ('.yml', '.yaml', '.sh', '.json', '.html', '.js', '.toml', '.plist', '.command', '')
                                         and not name.startswith(('docs/', 'site_assets/', 'products')) and (Path(root) / name).stat().st_size < 400_000)}
    trees = {name: ast.parse(text) for name, text in texts.items() if name.endswith('.py') and not name.startswith('tests/') and ('COMMANDS' in text or may_be_long(text))}
    known = {Path(name).stem for name in names if not name.startswith('docs/')}
    result = {rule: {} for rule in RULES}
    result['nobody uses it'] = unused(names, texts)
    result['table without a limit'] = tables(texts)
    result['test without the robot'] = {name: '' for name, text in texts.items() if re.match(r'tests/test_\w+\.py$', name)
                                        and not (known - {Path(name).stem}) & set(re.findall(r'\w+', text))}
    result['long file'] = {name: lines for name, text in texts.items() if name.endswith('.py') and not name.startswith('tests/')
                           and (lines := text.count('\n')) > LONG_FILE}
    for name, tree in trees.items():
        result['long function'].update({f'{name}: {own}': lines for own, lines in functions(tree) if lines > LONG_FUNCTION})
    result['one command, two files'] = commands(trees)
    result['step without a time limit'] = steps(texts)
    return result


def new(now, allowed):
    """[(rule, place, number)] that is not on the list, or longer than the list says."""
    out = []
    for rule, places in now.items():
        known = allowed.get(rule, {})
        out += [(rule, place, value) for place, value in sorted(places.items())
                if place not in known or isinstance(value, int) and value > known[place]]
    return out


def shorter(now, allowed):
    """The list without what is repaired; numbers only go down."""
    return {rule: {place: min(value, now[rule][place]) if isinstance(value, int) else value
                   for place, value in places.items() if place in now.get(rule, {})} for rule, places in allowed.items()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--shorter', action='store_true')
    parser.add_argument('--accept', action='store_true')
    args = parser.parse_args(argv)
    path, now = ROOT / LIST, found()
    allowed = json.loads(path.read_text()) if path.exists() else {}
    if args.accept or args.shorter:
        path.write_text(json.dumps(now if args.accept else shorter(now, allowed), indent=1, sort_keys=True) + '\n')
    rows = new(now, allowed)
    for rule, place, value in rows:
        print(f'{rule}: {place} {value}\n    {RULES[rule]}')
    print(f'{len(rows)} new, {sum(map(len, allowed.values()))} on the list.')
    return int(bool(rows) and not args.accept)


if __name__ == '__main__':
    raise SystemExit(main())
