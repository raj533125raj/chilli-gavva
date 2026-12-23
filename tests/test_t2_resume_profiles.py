"""T2-D-1: the five resume kits have their own people, letters, pages and buyers: no kit is a copy of another."""
import itertools
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

import deep_docs
import doc_depth
import resume_profiles

# Share of equal sentences that two kits may have. The general help (checks, 20 basic questions, empty letters, short
# emails, how the tracker works) is the same good advice in each kit; what a buyer pays for must be its own.
LIMIT_ALL, LIMIT_OWN = 0.50, 0.05
OWN = ('-example.docx', 'cover-letters-examples.docx', 'word-bank.docx')


def sentences(folder, only=None):
    """Every sentence of six or more words of the buyer files (one paper size)."""
    import truth_check
    found = set()
    with zipfile.ZipFile(next(Path(folder).glob('*-layouts.zip'))) as archive:
        pages = [[text for _style, text in doc_depth.docx_paragraphs(archive.read(name))] for name in archive.namelist()
                 if name.startswith('A4/') and (not only or name.endswith(only))]
    if not only:
        pages += [[' '.join(t for *_r, t in page['items']) for page in truth_check._pdf_pages(path)] for path in Path(folder).glob('*-A4.pdf')]
    for texts in pages:
        for text in texts:
            for part in re.split(r'(?<=[.!?:])\s+', text):
                words = re.findall(r'[a-z0-9]+', part.lower())
                if len(words) >= 6:
                    found.add(' '.join(words))
    return found


class Profiles(unittest.TestCase):
    def test_each_live_pack_finds_its_buyer(self):
        for number, name, key in ((30, 'Single Column Resume for Job Seekers', 'general'),
                                  (56, 'Job Set', 'professional'), (58, 'Resume Builder Pro for Job Seekers', 'builder'),
                                  (89, 'Skill Showcase Visual Resume', 'showcase'), (90, 'Remote Resume Pack', 'remote'),
                                  (57, 'Social Media Optimizer Toolkit', 'social'), (700, 'ATS Resume Bundle', 'general')):
            self.assertEqual(resume_profiles.key_for({'approval_id': number, 'name': name}), key)
        self.assertEqual(resume_profiles.key_for({'name': 'x', 'resume_profile': 'remote'}), 'remote')

    def test_kits_are_deep_and_not_copies(self):
        texts, own, names = {}, {}, {}
        with tempfile.TemporaryDirectory() as temp:
            for key in resume_profiles.PROFILES:
                folder = Path(temp) / key
                folder.mkdir()
                deep_docs.build_resume(str(folder), {'name': f'Kit {key}', 'short_name': f'kit-{key}', 'resume_profile': key})
                self.assertEqual(doc_depth.problems(folder, 'resume'), [], key)
                texts[key] = sentences(folder)
                own[key] = sentences(folder, OWN)
                names[key] = {person[1] for person in deep_docs.PEOPLE[key]}
        for one, two in itertools.combinations(texts, 2):
            share, own_share = (len(sets[one] & sets[two]) / min(len(sets[one]), len(sets[two])) for sets in (texts, own))
            if __name__ == '__main__':
                print(f'same sentences {one} / {two}: all {share:.0%}, own part {own_share:.1%}')
            self.assertLess(share, LIMIT_ALL, (one, two))
            self.assertLess(own_share, LIMIT_OWN, (one, two))
            self.assertFalse(names[one] & names[two])

    def test_each_kit_shows_what_its_name_says(self):
        def headings(key):
            return ' '.join(section[1].lower() for person in deep_docs.PEOPLE[key] for section in person[4])
        for word in ('skill matrix', 'timeline', 'portfolio', 'awards'):
            self.assertIn(word, headings('showcase'))
        self.assertIn('remote', headings('remote'))


if __name__ == '__main__':
    unittest.main()
