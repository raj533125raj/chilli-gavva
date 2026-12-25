"""V6: every shop answer ends in a value or in a clean stop, and a stumble of the shop never makes a second product."""
import http.client
import io
import json
import unittest
from urllib import error

import gumroad_api
from tools import shop_answers

DRAFT = {'name': 'Plan', 'description': 'A plan.', 'price': 0, 'file_url': 'https://files.example.com/zip', 'permalink': 'pack-7'}


class Shop:
    """Answers one after another; an int is an error of the shop."""
    def __init__(self, *answers):
        self.answers, self.calls, self.waits = list(answers), [], []
        self.client = gumroad_api.Client('fixture', opener=self.open, sleep=self.waits.append)

    def open(self, request, timeout=None):
        self.calls.append((request.get_method(), request.full_url.rsplit('/', 1)[-1]))
        answer = self.answers.pop(0)
        if isinstance(answer, int):
            raise error.HTTPError(request.full_url, answer, 'x', {}, io.BytesIO(b''))
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(json.dumps(dict(answer, success=True)).encode())


class ShopAnswers(unittest.TestCase):
    def test_random_answers_stop_cleanly(self):
        self.assertEqual(shop_answers.play(400, seed=11)['found'], {})

    def test_a_cut_off_answer_is_the_robots_own_error(self):
        for lost in (http.client.IncompleteRead(b'{'), http.client.BadStatusLine('x')):
            with self.assertRaises(gumroad_api.APIError) as caught:
                Shop(lost).client.enable('p1')
            self.assertFalse(caught.exception.refused)      # it may have worked

    def test_a_draft_that_was_made_all_the_same_is_taken(self):
        there = {'id': 'p9', 'name': 'Plan', 'custom_permalink': 'pack-7', 'published': False}
        shop = Shop(504, {'products': [{'id': 'p1', 'name': 'Other'}, there]})
        self.assertEqual(shop.client.create_product(**DRAFT)['id'], 'p9')
        self.assertEqual([method for method, _path in shop.calls], ['POST', 'GET'])

    def test_a_draft_that_is_surely_not_there_is_asked_for_again(self):
        shop = Shop(503, {'products': []}, {'product': {'id': 'p2'}})
        self.assertEqual(shop.client.create_product(**DRAFT)['id'], 'p2')
        self.assertEqual([method for method, _path in shop.calls], ['POST', 'GET', 'POST'])

    def test_when_nobody_can_tell_nothing_is_made_again(self):
        live = {'id': 'p9', 'name': 'Plan', 'custom_permalink': 'pack-7', 'published': True}
        for answer in (404, {'products': [live]}, {'products': [dict(live, name='Another')]}):
            shop = Shop(502, answer)
            with self.assertRaises(gumroad_api.APIError) as caught:
                shop.client.create_product(**DRAFT)
            self.assertEqual(caught.exception.status, 502)
            self.assertEqual([method for method, _path in shop.calls], ['POST', 'GET'])

    def test_too_many_requests_is_still_tried_again(self):
        shop = Shop(429, {'product': {'id': 'p3'}})
        self.assertEqual(shop.client.create_product(**DRAFT)['id'], 'p3')
        self.assertEqual(shop.waits, [1])

    def test_a_cover_is_never_added_twice(self):
        shop = Shop(500)
        with self.assertRaises(gumroad_api.APIError):
            shop.client.add_cover('p1', 'https://files.example.com/c.png')
        self.assertEqual(len(shop.calls), 1)

    def test_the_owner_reads_plain_words_and_the_record_keeps_the_exact_ones(self):
        import gumroad_autolist
        sent = []
        gumroad_autolist.report('Pack #7: Upload ETag ledu\nNext: /autolist status', sent.append)
        self.assertEqual(sent, ['Pack #7: Gumroad sari aina answer ivvaledu\nNext: /autolist status'])
        self.assertEqual(gumroad_api.plain('Pack check fail ayindi; /ready chudandi'), 'Pack check fail ayindi; /ready chudandi')
        for reason in ('API limit vachindi (429)', 'API timeout leda network ledu', 'API response sari ledu',
                       'Products pagination limit vachindi', 'Offer codes response sari ledu', 'Upload part numbers sari levu'):
            self.assertNotRegex(gumroad_api.plain(reason), r'API|ETag|field|pagination|response|429')


if __name__ == '__main__':
    unittest.main()
