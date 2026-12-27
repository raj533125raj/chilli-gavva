import ast
import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import owner_talk
import owner_words
import telegram_inbox as inbox
import tg_menu

ROOT = Path(__file__).resolve().parents[1]


def owner_templates(path):
    """Scan output literals, excluding docstrings and backward-compatible input aliases."""
    tree = ast.parse(path.read_text())
    parents = {child:parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    for node in ast.walk(tree):
        if not isinstance(node,ast.Constant) or not isinstance(node.value,str):
            continue
        current, alias = node, False
        while current in parents:
            parent = parents[current]
            if isinstance(parent,ast.Expr) and isinstance(parent.value,ast.Constant):
                alias = True  # module/function documentation
            if isinstance(parent,ast.Compare):
                alias = True
            if isinstance(parent,(ast.FunctionDef,ast.AsyncFunctionDef)) and parent.name.startswith(('parse','_parse','match','_match')):
                alias = True
            if isinstance(parent,ast.Call) and isinstance(parent.func,ast.Attribute) and parent.func.attr in ('match','search','fullmatch','compile','sub','startswith','endswith'):
                alias = True
            if isinstance(parent,ast.Dict):
                for key,value in zip(parent.keys,parent.values):
                    if isinstance(key,ast.Constant) and key.value=='words' and current is value:
                        alias = True
            current = parent
        if not alias:
            yield node.lineno,node.value


class OwnerWords(unittest.TestCase):
    def test_every_owner_template_has_spoken_words(self):
        paths = list(ROOT.glob('tg_*.py'))+[ROOT/name for name in (
            'telegram_inbox.py','phone_base.py','phone_office.py','phone_crash.py','phone_drafts.py','phone_status.py','phone_packs.py',
            'daily_report.py','message_diet.py','notify.py','owner_talk.py',
            'listing_lint.py','pin_ready.py','carousel_maker.py','selltest_site.py','builder_eventplanner.py')]
        checked = 0
        failures = []
        for path in paths:
            for line,text in owner_templates(path):
                checked += 1
                match = owner_words.BANNED.search(text)
                if match:
                    failures.append(f'{path.name}:{line} {match[0]}')
        self.assertGreater(checked,1000)
        self.assertEqual(failures,[])
        worker = (ROOT/'deploy/cloudflare_alarm_worker.js').read_text()
        self.assertIsNone(owner_words.BANNED.search(worker))

    def test_twenty_rendered_robot_answers(self):
        questions = ['Promises enti','Doctor enti','autolist enti','sell test enti','drafts enni',
                     'Pack enti','Council enti','Sample enti','door bell enti','listed enni',
                     'sales enni','robot ela undi','outputs simple ga ela cheyali','last input edit chesa',
                     'Pin enti','Store enti','approval enti','needs fix enti','AI enduku down','em cheyali ippudu']
        with tempfile.TemporaryDirectory() as temp:
            ctx = dict(db_path=str(Path(temp)/'db'),products_dir=str(Path(temp)/'products'),
                       now=dt.datetime(2026,12,5,7,tzinfo=dt.timezone.utc))
            for question in questions:
                with self.subTest(question=question):
                    text = owner_talk.rule_answer(question,ctx)
                    self.assertIsNotNone(text)
                    page = tg_menu.owner_reply_pages(text)[0]
                    self.assertIsNone(owner_words.BANNED.search(page))
                    self.assertLessEqual(len(page.splitlines()),5)
                    self.assertLessEqual(page.count('Next:'),1)
                    rows = [line.strip().lower() for line in page.splitlines() if line.strip()]
                    self.assertEqual(len(rows),len(set(rows)))

    def test_legacy_aliases_are_accepted_but_not_emitted(self):
        self.assertEqual(owner_words.clean('Udaharanalu: vivaralu prakaram sambandhinchina'),
                         'ila: details batti gurinchi')
        self.assertEqual(owner_words.clean('Sare.\nSare.\nNext: /status\nNext: /doctor'),
                         'Sare.\nNext: /status; /doctor')

    def test_full_registry_talk_pages_keep_every_example_in_five_lines(self):
        import tg_talk
        with tempfile.TemporaryDirectory() as temp:
            ctx = dict(db_path=str(Path(temp)/'db'),products_dir=str(Path(temp)/'products'),send_text=lambda *a,**k:True)
            pages=[]
            ctx['send_text'] = lambda text,keyboard=None: pages.append(text) or True
            with patch.object(inbox,'build_plugin_ctx',return_value=ctx):
                handled, reply = inbox.call_plugins('/talk','unused',str(int('1234' '5678')),db_path=ctx['db_path'])
            self.assertTrue(handled)
            pages += [reply['text']]
            combined='\n'.join(pages)
            for phrase in tg_talk.EXAMPLES:
                self.assertIn(phrase,combined)
            for page in pages:
                self.assertLessEqual(len(page.splitlines()),5)
                self.assertIsNone(owner_words.BANNED.search(page))

    def test_actual_core_cards_and_exported_help_obey_line_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            db=str(Path(temp)/'db')
            for command in ('help','status','list','today','pipeline'):
                with self.subTest(command=command):
                    text=inbox.handle_command(command,[],db)
                    self.assertLessEqual(len(text.splitlines()),5)
                    self.assertLessEqual(text.count('Next:'),1)
                    self.assertIsNone(owner_words.BANNED.search(text))
            self.assertEqual(inbox.handle_command('help',[],db),inbox.HELP)

    def test_inline_actions_are_all_retained_with_one_marker_and_repeated_sentences_removed(self):
        text=owner_words.clean('Mana Pack ready ga undi. Mana Pack ready ga undi.\nNext: /status Next: /doctor')
        self.assertEqual(text.count('Mana Pack ready ga undi.'),1)
        self.assertEqual(text.count('Next:'),1)
        self.assertIn('/status; /doctor',text)
