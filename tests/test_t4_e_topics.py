"""T4-E: topic pages have their own text and only things that belong to them; a thin topic is not made."""
import re
import unittest

import site_extras
import topic_pages
from tests.test_t4_a_extras import BASE, MODELS, Site, model


def ctx(models=(), items=(), guides=()):
    return {'base': BASE, 'models': list(models), 'items': list(items), 'guides': list(guides), 'skip': set(), 'db': None}


class Topics(Site):
    def test_own_text_is_long_enough_and_not_shared(self):
        self.assertEqual(set(topic_pages.PAGES), set(site_extras.TOPICS))
        seen = set()
        for slug, page in topic_pages.PAGES.items():
            self.assertTrue(topic_pages.MIN_WORDS <= topic_pages.own_words(slug) <= topic_pages.MAX_WORDS, slug)
            self.assertLessEqual(len(page['title']), 60)
            self.assertLessEqual(len(page['desc']), 155)
            for part in page['parts']:
                for text in part[1:]:
                    self.assertNotIn(text, seen)
                    seen.add(text)

    def test_page_shows_only_its_own_things(self):
        self.build()
        debt = (self.site / 'debt-payoff' / 'index.html').read_text()
        main = debt[debt.index('<main>'):debt.index('<section class="next">')]      # U3-G: the list after it leads to other topics
        self.assertIn('/tools/debt-payoff-calculator/', main)
        self.assertIn('/printables/debt-payoff-chart/', main)
        self.assertIn('/listed-2/', main)
        self.assertNotIn('/listed-1/', main)
        self.assertNotIn('budget-50-30-20', main)
        self.assertIn('utm_medium=topic&amp;utm_campaign=debt-payoff', main)
        self.assertEqual(main.count('<h1'), 1)

    def test_thin_topic_is_not_made(self):
        self.assertIsNone(topic_pages.topic_page(ctx(MODELS), 'students'))
        self.assertIsNone(topic_pages.topic_page(ctx([model(n, f'Debt list {n}') for n in range(5)]), 'debt-payoff'))   # packs only

    def test_guides_page_needs_three_guides_and_sorts_them(self):
        self.assertNotIn(BASE + '/guides/', self.build())
        for n, title in enumerate(('How to plan a debt payoff', 'A weekly study plan', 'Pets and paper', 'A budget in one hour')):
            folder = self.site / 'blog' / f'g{n}'
            folder.mkdir(parents=True)
            (folder / 'index.html').write_text(f'<html><head><title>{title}</title></head><body></body></html>')
        site_extras_ctx = ctx(guides=[])
        site_extras_ctx.pop('guides')
        site_extras_ctx.update(site=self.site, db=self.db)
        self.assertEqual(topic_pages.guides_page(site_extras_ctx), BASE + '/guides/')
        text = (self.site / 'guides' / 'index.html').read_text()
        main = text[text.index('<main>'):]
        for head, title in (('Debt payoff', 'How to plan a debt payoff'), ('Students', 'A weekly study plan'), ('More guides', 'Pets and paper')):
            self.assertRegex(main, re.escape(f'<h2>{head}</h2><ul><li>') + '<a[^>]+>' + title)


if __name__ == '__main__':
    unittest.main()
