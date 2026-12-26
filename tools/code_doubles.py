"""Which code stands in the repository more than once? (Y2-F-2)

    python3 tools/code_doubles.py [--tests | --robot] [--top 30] [--near]

Two functions are doubles when they do the same steps; the names of their own variables and their explanations do not count.
--near also joins functions whose steps are the same but whose fixed words or numbers differ (these need one more argument).
The last column is what one shared copy would save, in lines.
"""
import argparse
import ast
import hashlib
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SMALL = 5          # shorter functions are cheaper twice than shared


class _Plain(ast.NodeTransformer):
    """The function without its own names and explanations."""

    def __init__(self, own, near):
        self.own, self.near = {name: f'v{i}' for i, name in enumerate(own)}, near

    def visit_Name(self, node):
        return ast.Name(self.own.get(node.id, node.id), node.ctx)

    def visit_arg(self, node):
        return ast.arg(self.own.get(node.arg, node.arg), None)

    def visit_Constant(self, node):
        return ast.Constant(type(node.value).__name__) if self.near else node


def _own_names(node):
    names = []
    for part in ast.walk(node):
        name = part.arg if isinstance(part, ast.arg) else part.id if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store) else None
        if name and name not in names:
            names.append(name)
    return names


def shape(node, near=False):
    """The same text for two functions that do the same steps."""
    body = node.body[1:] if ast.get_docstring(node) and len(node.body) > 1 else node.body
    whole = ast.FunctionDef('f', node.args, body, [], None, None, lineno=1, col_offset=0)
    copy = ast.parse(ast.unparse(whole)).body[0]
    plain = _Plain(_own_names(copy), near).visit(copy)
    return hashlib.sha256(ast.dump(plain).encode()).hexdigest()


def files(which='all', root=ROOT):
    names = subprocess.run(['git', '-C', str(root), 'ls-files', '*.py'], capture_output=True, text=True, check=True).stdout.splitlines()
    keep = {'all': lambda n: True, 'tests': lambda n: n.startswith('tests/'), 'robot': lambda n: not n.startswith('tests/')}[which]
    return [name for name in names if keep(name) and (Path(root) / name).is_file()]


def doubles(names, root=ROOT, near=False):
    """[(lines saved, function name, lines of one copy, [file:line, ...])], the biggest saving first."""
    groups = defaultdict(list)
    for name in names:
        try:
            tree = ast.parse((Path(root) / name).read_text(encoding='utf-8'))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                lines = node.end_lineno - node.lineno + 1
                if lines >= SMALL:
                    groups[shape(node, near)].append((name, node.lineno, node.name, lines))
    rows = []
    for found in groups.values():
        if len(found) > 1:
            lines = [row[3] for row in found]
            rows.append((sum(lines) - max(lines), found[0][2], max(lines), [f'{row[0]}:{row[1]}' for row in found]))
    return sorted(rows, key=lambda row: (-row[0], row[1]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--tests', action='store_true')
    group.add_argument('--robot', action='store_true')
    parser.add_argument('--near', action='store_true')
    parser.add_argument('--top', type=int, default=30)
    args = parser.parse_args(argv)
    rows = doubles(files('tests' if args.tests else 'robot' if args.robot else 'all'), near=args.near)
    print(f'{len(rows)} groups, {sum(row[0] for row in rows)} lines stand there more than once')
    for saved, name, lines, places in rows[:args.top]:
        print(f'{saved:5d}  {name} ({lines} lines, {len(places)} times)  ' + ' '.join(places[:6]) + (' ...' if len(places) > 6 else ''))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
