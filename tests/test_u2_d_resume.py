"""U2-D: a resume holds the client's facts and nothing else; missing facts become questions."""
import datetime as dt
import re
import tempfile
import unittest
from pathlib import Path

import order_build
import order_check
import order_read
import order_resume

DAY = dt.date(2026, 12, 24)
PEOPLE = ["""My name is Ines Park. I live in Cardiff. Phone 555-0144, name@example.com
I worked at Blue Door Cafe as a barista from 2020 to 2023. I made about 150 drinks a day. I opened the shop alone at 6 every morning.
Since 2023 I am a receptionist at Hillside Dental, I answer the phone and plan 40 visits a day.
I studied hotel management at Cardiff College, 2020.
Skills: booking software, Excel, calm on the phone
Languages: English, Welsh
Please apply for: Office assistant at Northgate School. US Letter.""",
"""CV please. Omar Field
omar - name@example.com - 555-0145 - Dublin
EXPERIENCE
Electrician | Field & Sons | 2015 - 2021
* wired 30 new homes
* trained 2 apprentices
Site electrician | Harbour Build | 2021 - present
* checks every panel before handover
EDUCATION
Electrical installation level 3, Dublin Technical School, 2015
CERTIFICATES
Safe pass, 2024
HOBBIES
sailing, chess""",
"""I am Tara Wells, 19, never had a job. I helped at the animal shelter every weekend since 2024. I finished Easton School in 2025. Good with animals, patient, driving licence. I want to become a vet assistant.""",
"""Name: José Álvarez
Email: name@example.com
Work: Cocinero en Casa Luna, 2018 - 2024
Skills: paella, cuchillos
Make it modern please. How long does it take?"""]


def build(text, folder, day=DAY):
    order = order_read.read(text, day, 'resume')
    return order, order_build.build(order, folder, day)


class Facts(unittest.TestCase):
    def test_no_word_that_the_client_did_not_write(self):
        for text in PEOPLE:
            person = order_resume.read(text)
            self.assertEqual(order_resume.foreign_words(person, text), [], text[:40])

    def test_an_invented_fact_is_found(self):
        person = order_resume.read(PEOPLE[1])
        person['sections'][0][2][0][3].append('Managed 12 people.')
        self.assertEqual(order_resume.foreign_words(person, PEOPLE[1]), ['12', 'managed', 'people'])
        with tempfile.TemporaryDirectory() as temp:
            order = order_read.read(PEOPLE[1], DAY, 'resume')
            order['spec']['person'] = person
            built = order_build.build(order, temp, DAY)
            result = order_check.check(order, temp, built, PEOPLE[1])
        self.assertFalse(result['ok'])
        self.assertFalse(next(r for r in result['rows'] if r['text'].startswith('Every line'))['ok'])

    def test_newest_job_first_and_honest_titles(self):
        ines, tara = order_resume.read(PEOPLE[0]), order_resume.read(PEOPLE[2])
        self.assertEqual((ines['headline'], [j[0] for j in ines['sections'][0][2]]), ('Receptionist', ['Receptionist', 'Barista']))
        self.assertEqual(tara['headline'], '')                                       # helping out is not turned into a job title
        self.assertEqual(ines['targets'], [{'role': 'Office assistant', 'firm': 'Northgate School'}])

    def test_wishes_and_questions_are_not_printed(self):
        person = order_resume.read(PEOPLE[3])
        self.assertNotIn('How long', ' '.join(order_resume.lines(person)))
        self.assertEqual(len(person['left']), 2)

    def test_missing_facts_are_asked_never_filled(self):
        person = order_resume.read('I need a resume. I was a waiter for 6 years.')
        self.assertEqual(len(order_resume.ask(person)), 5)
        with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
            build('I need a resume. I was a waiter for 6 years.', temp)


class Files(unittest.TestCase):
    def test_two_layouts_and_a_letter_all_proven(self):
        for text in PEOPLE:
            with tempfile.TemporaryDirectory() as temp:
                order, built = build(text, temp)
                result = order_check.check(order, temp, built, text)
                self.assertEqual([r for r in result['rows'] + result['extra'] if not r['ok']], [], text[:40])
                self.assertEqual(sum('resume-' in f and f.endswith('.docx') for f in built['files']), 2)
                self.assertEqual(sum('letter' in f for f in built['files']), 2 if order['spec']['person']['targets'] else 0)
                self.assertEqual(built['facts']['pages'], 1)

    def test_letter_holds_only_glue_and_facts(self):
        text = PEOPLE[0]
        person = order_resume.read(text)
        glue = set(re.findall(r'[a-z]+', ' '.join(order_resume.GLUE.values()).lower()))
        said = set(re.findall(r'[a-z0-9]+', text.lower()))
        words = {w for part in order_resume.letter(person, person['targets'][0]) for w in re.findall(r'[a-z0-9]+', (part[1] if isinstance(part, tuple) else part).lower())}
        self.assertEqual(words - glue - said, set())

    def test_one_column_and_no_table_in_the_word_file(self):
        import zipfile
        with tempfile.TemporaryDirectory() as temp:
            _order, built = build(PEOPLE[1], temp)
            for name in built['files']:
                if name.endswith('.docx'):
                    xml = zipfile.ZipFile(Path(temp) / name).read('word/document.xml').decode()
                    self.assertNotRegex(xml, r'<w:tbl>|<w:drawing>|<w:txbxContent>')


if __name__ == '__main__':
    unittest.main()
