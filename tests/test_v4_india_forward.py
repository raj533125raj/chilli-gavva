"""V4-F, V4-G: pictures, texts and films to forward. No clock, no network, no browser."""
import re
import unittest

import india_film_list as films
import india_forward as forward


class Forward(unittest.TestCase):
    def test_sixteen_people_two_pictures_three_texts(self):
        self.assertEqual(len(forward.PEOPLE), 16)
        for person, (_who, page, texts) in forward.PEOPLE.items():
            self.assertEqual(set(texts), set(forward.LANGUAGES))
            for language in forward.LANGUAGES:
                words = forward.text(person, language, forward.link(person, 'https://example.test'))
                self.assertIn(f'https://example.test/india/{page}/', words)
                self.assertLess(len(words), 420)
                self.assertNotRegex(words.lower(), r'₹|rs\.? ?\d|guarantee|best |100 ?%')
                self.assertTrue(forward.picture(person, language).is_file(), person)
            self.assertRegex(texts['te'], '[\u0c00-\u0c7f]')
            self.assertRegex(texts['hi'], '[\u0900-\u097f]')
            self.assertTrue(re.search('free', texts['en']))

    def test_the_pictures_are_square_and_light(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('needs Pillow')
        files = sorted(forward.FORWARD.glob('*.jpg'))
        self.assertEqual(len(files), 32)
        for path in files:
            self.assertLess(path.stat().st_size, 220_000)
            with Image.open(path) as picture:
                self.assertEqual(picture.size, (1080, 1080), path.name)

    def test_every_link_leads_to_a_page_that_is_made(self):
        import india_pages
        slugs = {row[0] for row in india_pages.PAGES.values()} | {india_pages.CALENDAR[0], india_pages.EXAM[0]}
        self.assertLessEqual({row[1] for row in forward.PEOPLE.values()}, slugs)

    def test_twenty_silent_films(self):
        self.assertEqual(len(films.FILMS), 20)
        if not films.STORE.is_dir():
            self.skipTest('the films are made on a Mac and stay outside git')
        for name in films.FILMS:
            data = (films.STORE / f'{name}.mp4').read_bytes()
            self.assertLess(len(data), 1_500_000)
            self.assertIn(b'avc1', data)
            self.assertNotIn(b'mp4a', data, 'a film has no sound track')


if __name__ == '__main__':
    unittest.main()
