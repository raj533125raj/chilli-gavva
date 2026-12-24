"""Saved state writers must never truncate their destination, even on a crash."""
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import atomic_state
import scheduler
import state_store

ROOT=Path(__file__).resolve().parents[1]


NAMES={'STATUS_PATH','LOCK_DIR','POINTER','_lock_path'}
KEYS=('status.json','.scheduler_locks','products.version')


def names_saved_state(tree):
    return any(isinstance(n,ast.Name) and n.id in NAMES or isinstance(n,ast.Attribute) and n.attr in NAMES or
               isinstance(n,ast.Constant) and isinstance(n.value,str) and any(key in n.value for key in KEYS) for n in ast.walk(tree))


def unsafe_writes(source):
    """Track saved-path literals and aliases into direct open/write calls."""
    tree=ast.parse(source)
    if not names_saved_state(tree):return []   # nothing to follow: every trail starts at one of these names
    if any(isinstance(n, (ast.FunctionDef, ast.ClassDef)) for n in tree.body):
        global_lines=[ast.unparse(n) for n in tree.body if isinstance(n,(ast.Assign,ast.AnnAssign))]
        results=[]
        for node in tree.body:
            if isinstance(node,(ast.FunctionDef,ast.ClassDef)):
                results.extend(unsafe_writes('\n'.join(global_lines + [ast.unparse(n) for n in node.body])))
        return results
    tainted=set(NAMES)
    def sensitive(node):
        return any(isinstance(n,ast.Name) and n.id in tainted or
            isinstance(n,ast.Attribute) and n.attr in tainted or
            isinstance(n,ast.Constant) and isinstance(n.value,str) and any(
                key in n.value for key in KEYS)
            for n in ast.walk(node))
    for _ in range(6):
        for node in ast.walk(tree):
            if isinstance(node,(ast.Assign,ast.AnnAssign)) and node.value is not None and sensitive(node.value):
                targets=node.targets if isinstance(node,ast.Assign) else [node.target]
                for target in targets:
                    tainted.update(n.id for n in ast.walk(target) if isinstance(n,ast.Name))
    violations=[]
    for node in ast.walk(tree):
        if not isinstance(node,ast.Call):continue
        name=node.func.attr if isinstance(node.func,ast.Attribute) else getattr(node.func,'id','')
        if name not in {'open','write_text','write_bytes'}:continue
        if name != 'open' and not isinstance(node.func,ast.Attribute):continue
        target=node.func.value if isinstance(node.func,ast.Attribute) else (node.args[0] if node.args else ast.Constant(None))
        if not sensitive(target):continue
        mode_index=0 if isinstance(node.func,ast.Attribute) else 1
        modes=node.args[mode_index:mode_index+1]+[k.value for k in node.keywords if k.arg=='mode']
        if name!='open' or any(isinstance(m,ast.Constant) and isinstance(m.value,str) and any(c in m.value for c in 'wax+') for m in modes):
            violations.append(node.lineno)
    return violations


class AtomicSavedState(unittest.TestCase):
    def test_all_production_sources_have_no_direct_saved_path_writes(self):
        for path in ROOT.rglob('*.py'):
            if any(part.startswith('.') for part in path.relative_to(ROOT).parts) or path.relative_to(ROOT).parts[0] in {'tests','tools'}:continue
            with self.subTest(path=path.name):self.assertEqual(unsafe_writes(path.read_text()),[])

    def test_guard_catches_new_writers_and_aliases(self):
        for source in ("p=Path('web/data/status.json'); p.write_text('{}')",
                       "p = root / 'products.version'; q=p; q.open('wb')",
                       "path=_lock_path('night','day'); open(path, mode='w')"):
            self.assertTrue(unsafe_writes(source))
        self.assertFalse(unsafe_writes("p=Path('web/data/status.json'); p.open('r')"))

    def test_crash_and_replace_error_preserve_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'status.json';path.write_text('{"old":true}')
            with self.assertRaises(RuntimeError):
                with atomic_state.writer(path) as stream:
                    stream.write('{');raise RuntimeError('crash')
            with patch.object(atomic_state.os,'replace',side_effect=OSError('disk error')):
                with self.assertRaises(OSError):atomic_state.write_text(path,'{}')
            self.assertEqual(json.loads(path.read_text()),{'old':True})
            self.assertEqual(list(Path(tmp).iterdir()),[path])

    def test_actual_locks_and_pointer_replace_valid_contents(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(scheduler,'LOCK_DIR',tmp):
            lock=Path(scheduler._acquire_lock('night','2026-11-29'))
            self.assertTrue(lock.read_text())
            pointer=Path(tmp)/'products.version'
            state_store.atomic(pointer,b'{"version":1}')
            self.assertEqual(json.loads(pointer.read_text()),{'version':1})


if __name__=='__main__':unittest.main()
