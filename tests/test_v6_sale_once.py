"""V6-H-1: when Telegram shows a sale but its answer gets lost, the owner does not hear of the same sale every day."""
import datetime as dt
import io
import json
import unittest
from unittest import mock

import gumroad_sales
import message_diet
import notify
from tests import test_x23_sale_sources as fixture


class SaleOnce(unittest.TestCase):
    setUp = fixture.SaleSourceTests.setUp

    def play(self, days, answers, other_message_on=()):
        """The texts that reached the phone. answers[day] = 'ok' | 'lost' (shown, answer lost) | 'down' (not shown)."""
        phone = []
        self.client.list_sales.return_value = {'sales': [self.sale]}
        for day in range(days):
            now = self.now + dt.timedelta(days=day)

            def post(request, timeout=None):
                if answers[day] == 'down':
                    raise OSError('no way')
                phone.append(json.loads(request.data)['text'])
                if answers[day] == 'lost':
                    raise TimeoutError()
                return io.BytesIO(b'{"ok": true}')
            with mock.patch('urllib.request.urlopen', post), mock.patch.object(notify, '_telegram_configured', return_value=(True, '1:x', '1')):
                send = lambda text: notify.send(text, self.db, now)
                gumroad_sales.watch(self.db, now, self.client, send)
                gumroad_sales.watch(self.db, now + dt.timedelta(minutes=30), self.client, send)
                if day in other_message_on:
                    message_diet.dispatch(f'Card {day}', send, self.db, now + dt.timedelta(hours=1), kind='evening')
        return [text for text in phone if text.startswith('Sale vachindi')]

    def test_a_lost_answer_brings_one_marked_reminder(self):
        told = self.play(5, ['lost', 'lost', 'lost', 'ok', 'ok'], other_message_on=(3,))
        self.assertEqual(len(told), 2, told)
        self.assertNotIn(gumroad_sales.MAYBE, told[0])
        self.assertIn(gumroad_sales.MAYBE, told[1])
        self.assertTrue(told[1].splitlines()[-1].startswith('Next:'))
        self.assertLessEqual(len(told[1].splitlines()), 5)

    def test_a_message_that_surely_did_not_arrive_is_tried_again(self):
        self.assertEqual(len(self.play(3, ['down', 'ok', 'ok'])), 1)


if __name__ == '__main__':
    unittest.main()
