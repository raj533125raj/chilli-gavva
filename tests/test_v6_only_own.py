"""V6: borrowed setups stay, borrowed tests are not played again, and no new test file brings that double back."""
import ast
import glob
import os
import unittest

from tests.only_own import only_own_tests

HERE = os.path.dirname(os.path.abspath(__file__))


class OnlyOwn(unittest.TestCase):
    def test_setup_and_own_tests_stay(self):
        class Lender(unittest.TestCase):
            def setUp(self):
                self.ready = True

            def test_lent(self):
                raise AssertionError('played again')

        @only_own_tests
        class Borrower(Lender):
            def test_mine(self):
                self.assertTrue(self.ready)
        loader = unittest.TestLoader()
        self.assertEqual(loader.getTestCaseNames(Borrower), ['test_mine'])
        self.assertEqual(loader.getTestCaseNames(Lender), ['test_lent'])
        result = unittest.TestResult()
        loader.loadTestsFromTestCase(Borrower).run(result)
        self.assertEqual((result.testsRun, result.wasSuccessful()), (1, True))

    def test_no_file_imports_a_test_class_by_name(self):
        trees = {}
        for path in glob.glob(os.path.join(HERE, 'test_*.py')):
            with open(path, encoding='utf-8') as handle:
                trees[os.path.basename(path)[:-3]] = ast.parse(handle.read())
        with_tests = {(name, item.name) for name, tree in trees.items() for item in tree.body if isinstance(item, ast.ClassDef)
                      and any(isinstance(part, ast.FunctionDef) and part.name.startswith('test') for part in item.body)}
        doubles = []
        for name, tree in trees.items():
            gone = {target.id for item in tree.body if isinstance(item, ast.Delete) for target in item.targets if isinstance(target, ast.Name)}
            for item in tree.body:
                if isinstance(item, ast.ImportFrom) and item.module:
                    doubles += [f'{name}: {alias.name}' for alias in item.names
                                if (item.module.split('.')[-1], alias.name) in with_tests and (alias.asname or alias.name) not in gone]
        self.assertEqual(doubles, [], 'import the file, not the class: its tests are played a second time here')


if __name__ == '__main__':
    unittest.main()
