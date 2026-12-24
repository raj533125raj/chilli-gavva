"""U3-F / E-2: 20 guides for January searches, and no two pages of the site answer the same phrase."""
import calendar
import datetime as dt
import itertools
import re
import unittest

import calendar_pages
import cowork_gate
import free_printables
import free_tools
import holidays_2027
import pin_words_guides
import site_articles
import site_extras

GUIDES = {
    'which-2027-holidays-fall-on-a-weekend': 'calendar-2027', 'how-to-plan-2027-long-weekends': 'calendar-2027-maker',
    'no-spend-month-rules-that-are-easy-to-keep': 'no-spend-month-tracker', '52-week-savings-challenge-amounts': '52-week-savings-chart',
    'how-to-make-a-bill-calendar': 'bill-calendar-maker', 'which-months-have-three-paychecks-in-2027': 'calendar-2027',
    'how-to-show-a-gap-on-a-resume': 'resume-keyword-match', 'how-long-to-wait-for-a-reply-after-an-interview': 'job-application-list',
    'thank-you-email-after-an-interview': 'job-application-list', 'how-to-write-a-payment-reminder-for-an-invoice': 'invoice-due-date',
    'how-to-number-invoices': 'invoice-number-helper', 'study-plan-for-exams-in-four-weeks': 'exam-countdown-plan',
    'how-to-study-for-two-exams-in-one-week': 'study-hours-planner', 'habit-ideas-that-fit-a-yes-or-no-box': 'habit-grid',
    'how-to-make-a-chore-chart-for-the-family': 'chore-chart-maker', 'how-to-plan-a-week-of-dinners-with-one-shopping-list': 'meal-plan-maker',
    'how-to-write-goals-for-2027-on-one-page': 'goal-page', 'how-to-make-a-weekly-schedule-you-can-follow': 'weekly-schedule-maker',
    'weekly-cleaning-schedule-one-small-job-a-day': 'cleaning-list', 'semester-planner-write-every-date-in-one-hour': 'study-timetable'}
SHORT = {i['slug']: i['short'] for i in free_tools.TOOLS + free_printables.PRINTABLES}
SMALL = set('a an the your you my our to for in on of and or with when what how do does did should is are it that this from at by one free '
            'printable pdf simple easy make set up start plan into before after each every which'.split())


def phrase(title):
    """The words people search for: the title without small words, in one form."""
    words = re.findall(r'[a-z0-9]+', re.sub(r'\(.*?\)', '', title.lower()))
    return {re.sub(r'(?<=[a-z]{3})s$', '', w) for w in words if w not in SMALL}


class Guides(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.articles = {a['slug']: a for a in site_articles.load()}

    def test_twenty_guides_are_true_and_useful(self):
        self.assertEqual(len(GUIDES), 20)
        for slug, item in GUIDES.items():
            article = self.articles[slug]
            self.assertEqual(cowork_gate.title_problems(article['title']), [], slug)
            self.assertEqual(cowork_gate.clean(article['body'])[1], [], slug)
            self.assertLessEqual(len(article['title']), 60, slug)
            self.assertTrue(80 <= len(article['meta']) <= 155, slug)
            self.assertGreaterEqual(len(article['body'].split()), 300, slug)
            self.assertEqual(article['body'].count('ur free ' + SHORT[item]), 1, slug)
            self.assertEqual(len(re.findall(r'\]\(product:pack-\d+\)', article['body'])), 1, slug)
            first = article['body'].split('\n\n')[0]                              # the answer comes first
            self.assertFalse(first.startswith('#'), slug)
            self.assertLess(len(first.split()), 65, slug)
            self.assertGreaterEqual(len(re.findall(r'^- ', article['body'], re.M)), 3, slug)      # an example or a small table
            self.assertIn(slug, pin_words_guides.GUIDES)

    def test_the_facts(self):
        text = self.articles['which-2027-holidays-fall-on-a-weekend']['body']
        moved = [h for h in holidays_2027.holidays('us', 2027) if h.kind == 'off']
        for h in moved:
            self.assertIn(f'{h.day:%A} {h.day.day} {h.day:%B}', text)
        self.assertEqual(text.count('day off on'), len(moved))
        text = self.articles['which-months-have-three-paychecks-in-2027']['body']
        for first in (dt.date(2027, 1, 1), dt.date(2027, 1, 8)):
            days = [first + dt.timedelta(14 * n) for n in range(30) if (first + dt.timedelta(14 * n)).year == 2027]
            for month in range(1, 13):
                mine = [d.day for d in days if d.month == month]
                if len(mine) > 2:
                    self.assertIn(f'- {calendar.month_name[month]}: {mine[0]}, {mine[1]} and {mine[2]}', text)
            self.assertIn(f'{len(days)} paydays', text)
        text = self.articles['52-week-savings-challenge-amounts']['body']
        for a in (1, 14, 27, 40):
            self.assertIn(f'- Weeks {a} to {a + 12}: {sum(range(a, a + 13))}', text)
        self.assertEqual((sum(range(1, 53)), sum(range(1, 53)) / 52), (1378, 26.5))

    def test_no_owner_notes_on_any_page(self):
        for slug, article in self.articles.items():
            self.assertNotRegex(article['title'], r'^[A-Z]-?\d+ ', slug)
            self.assertNotIn('Tenglish', article['body'], slug)

    def test_two_pages_never_fight_for_the_same_phrase(self):
        titles = {'blog/' + s: a['title'] for s, a in self.articles.items()}
        titles.update({'tools/' + t['slug']: t['title'] for t in free_tools.TOOLS})
        titles.update({'printables/' + p['slug']: p['title'] for p in free_printables.PRINTABLES})
        titles['calendar-2027'] = 'Printable 2027 Calendars With Holidays'
        titles.update({f'calendar-2027/{s}': f'{s} 2027 Calendar' for s in calendar_pages.SLUGS})
        for (a, x), (b, y) in itertools.combinations([(k, phrase(v)) for k, v in titles.items()], 2):
            self.assertLess(len(x & y) / len(x | y), 0.7, (titles[a], titles[b]))


if __name__ == '__main__':
    unittest.main()
