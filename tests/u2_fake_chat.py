"""A Telegram chat for tests: real plugin route, nothing leaves the machine."""
import datetime as dt
import os
import shutil
import tempfile
from pathlib import Path
from unittest import mock

import telegram_inbox
import tg_orders

OWNER = '900100'


class Chat:
    def __init__(self, test=None, day=dt.datetime(2026, 12, 24, 9, tzinfo=dt.timezone.utc)):
        self.home = Path(tempfile.mkdtemp())
        self.db, self.now = str(self.home / 'orders.db'), day
        self.texts, self.files, self.photos, self.store = [], [], [], {}
        self.kept = self.home / 'kept'
        self.kept.mkdir()
        if test:
            test.addCleanup(self.close)

    def close(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def _keep(self, bag, path):
        target = self.kept / f'{len(self.files) + len(self.photos):03d}-{Path(path).name}'
        shutil.copyfile(path, target)
        bag.append(target)
        return True

    def say(self, text, file=None, chat=OWNER):
        """What the owner types (or a file with this caption). Returns the robot's own reply; client messages are in self.texts."""
        self.texts, self.files, self.photos = [], [], []
        message = {'text': text}
        if file:
            self.store[str(file)] = Path(file).read_bytes()
            message = {'caption': text, 'document': {'file_id': str(file), 'file_name': Path(file).name}}

        def fetch(_token, file_id, dest, max_bytes=0):
            Path(dest).write_bytes(self.store[file_id])
            return True
        with mock.patch.dict(os.environ, {'TELEGRAM_CHAT_ID': OWNER}), \
                mock.patch.object(telegram_inbox, 'send_text', lambda _t, _c, value, buttons=None, keyboard=None: self.texts.append(telegram_inbox._scrub_outgoing(value)) or True), \
                mock.patch.object(telegram_inbox, 'send_document', lambda _t, _c, path, caption='': self._keep(self.files, path)), \
                mock.patch.object(telegram_inbox, 'send_photo', lambda _t, _c, path, caption='': self._keep(self.photos, path)), \
                mock.patch.object(telegram_inbox, 'download_telegram_file_to_path', fetch):
            handled, reply = telegram_inbox.call_plugins(text, 'x', chat, db_path=self.db, now=self.now, plugins=[tg_orders], message=message)
        return telegram_inbox._scrub_outgoing(reply['text']) if handled and reply else ''

    def later(self, **time):
        self.now += dt.timedelta(**time)
