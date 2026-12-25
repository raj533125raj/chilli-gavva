"""V5-K: the whole path as the owner sees it, drawn from the real answers of the card engine (temporary database, sample shop).

    python3 tools/phone_pictures.py            # docs/v5-pictures/*.png"""
import datetime as dt
import os
import re
import sys
import tempfile
from pathlib import Path
from unittest import mock

os.environ.setdefault('CHILLI_TEST', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
OUT = ROOT / 'docs' / 'v5-pictures'
WIDE, SIDE, PAD = 860, 28, 24
PAPER, MINE, HIS, INK, SOFT, KEY = '#dfe7ea', '#ffffff', '#d5f0c8', '#1c2a33', '#6b7a84', '#4f7f9f'


def bubble(draw, y, text, mine, fonts):
    """One message; returns the next y. mine = from the robot."""
    from today_pictures import _wrap
    room = lambda word: [word[i:i + 40] for i in range(0, len(word), 40)] or ['']  # noqa: E731   a long address goes on the next line
    text = '\n'.join(' '.join(p for w in line.split(' ') for p in room(w)) for line in str(text).split('\n'))
    lines = [part for line in str(text).split('\n') for part in (_wrap(draw, line, fonts[0], WIDE - 230) or [''])]
    wide = int(max(draw.textlength(x, fonts[0]) for x in lines)) + 2 * PAD
    tall = len(lines) * 40 + 2 * 18
    x = SIDE if mine else WIDE - SIDE - wide
    draw.rounded_rectangle((x, y, x + wide, y + tall), 22, fill=MINE if mine else HIS)
    for n, line in enumerate(lines):
        draw.text((x + PAD, y + 16 + n * 40), line, INK, fonts[0])
    return y + tall + 16


def photo(image, draw, y, path):
    from PIL import Image
    with Image.open(path) as shown:
        shown = shown.convert('RGB')
        shown.thumbnail((430, 330))
        draw.rounded_rectangle((SIDE, y, SIDE + shown.width + 16, y + shown.height + 16), 18, fill=MINE)
        image.paste(shown, (SIDE + 8, y + 8))
        return y + shown.height + 32


def keys(draw, y, rows, fonts):
    """The buttons under the writing line."""
    for row in rows:
        wide = (WIDE - 2 * SIDE - 12 * (len(row) - 1)) / len(row)
        for n, label in enumerate(row):
            x = SIDE + n * (wide + 12)
            draw.rounded_rectangle((x, y, x + wide, y + 62), 14, fill=KEY)
            text = clean(label)
            while draw.textlength(text, fonts[1]) > wide - 16:
                text = text[:-2].rstrip() + '…' if not text.endswith('…') else text[:-3].rstrip() + '…'
            draw.text((x + wide / 2, y + 31), text, 'white', fonts[1], anchor='mm')
        y += 74
    return y


def clean(text):
    """The drawing font has no colour emoji."""
    text = re.sub(r'https?://github\.com/\S+', 'github.com/(mana project)', str(text)).replace('➜', '→')      # no account names in a picture
    keep = re.sub(r'(^|\s)" ', r'\1"', ''.join(c for c in text if ord(c) < 0x2190 or c in '→'))
    return '\n'.join(' '.join(line.split()) for line in keep.replace('\ufe0f', '').split('\n')).strip()


def screen(name, title, talk):
    """talk: [('him' | 'robot' | 'photo' | 'keys', what)]"""
    from PIL import Image, ImageDraw

    from today_pictures import _font
    fonts = _font(29), _font(26)
    image = Image.new('RGB', (WIDE, 4000), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDE, 84), fill='#ffffff')
    draw.text((SIDE, 24), title, INK, _font(32))
    y = 108
    for who, what in talk:
        if who == 'photo':
            y = photo(image, draw, y, what)
        elif who == 'keys':
            y = keys(draw, y + 8, what, fonts)
        else:
            y = bubble(draw, y, clean(what), who == 'robot', fonts)
    OUT.mkdir(parents=True, exist_ok=True)
    image.crop((0, 0, WIDE, y + 20)).quantize(64).save(OUT / name, optimize=True)
    return OUT / name


class Phone:
    """The sample owner: his presses and everything the robot sends back."""
    def __init__(self, home):
        import sixty_days
        with mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=sixty_days.CHAT):
            self.owner = sixty_days.Owner('good', home)
        self.folder, self.count, self.talk = Path(home), 0, []

    def _photo(self, path, **_more):
        self.count += 1
        kept = self.folder / f'shot-{self.count}.png'
        kept.write_bytes(Path(path).read_bytes())
        self.talk.append(('photo', kept))
        return True

    def _text(self, text, keyboard=None, **_more):
        self.talk.append(('robot', text))
        self.last = keyboard if isinstance(keyboard, list) else None
        return True

    def ctx(self):
        return dict(self.owner.ctx(), send_photo=self._photo, send_text=self._text, send_media_group=lambda paths, **k: [self._photo(p) for p in paths[:1]] and True)

    def say(self, text):
        import tg_today
        self.talk.append(('him', text))
        self.last = None
        found = tg_today.handle(text, self.ctx())
        if found and found.get('text'):
            self._text(found['text'], found.get('keyboard'))

    def cut(self):
        out, self.talk = self.talk + ([('keys', self.last)] if self.last else []), []
        return out


def main():
    import accounts_guide  # noqa: F401
    import sixty_days
    import today_card as card
    made = []
    with tempfile.TemporaryDirectory(prefix='phone-') as home, mock.patch.dict(os.environ, TELEGRAM_CHAT_ID=sixty_days.CHAT):
        phone = Phone(home)
        him = phone.owner
        db = him.db
        card.run(db, him.now, send=lambda t, k: phone._text(t, k), products_dir=home)
        made.append(screen('1-first-question.png', 'Day 1, morning', phone.cut()))
        phone.say(card.YES)
        phone.cut()
        him.now += dt.timedelta(days=1)
        card.run(db, him.now, send=lambda t, k: phone._text(t, k), products_dir=home)
        made.append(screen('2-morning-card.png', 'Next morning: one card', phone.cut()))
        number = 0
        phone.say(card.START)
        for _ in range(12):
            row, n = card.current(db, him.now, home)
            if row is None or number == 3:
                break
            step = row['steps'][n]
            choices = [label for label, _c in step['choices'] if not label.startswith('👀')]
            before = row['key']
            made_talk = phone.cut()
            if n == 0 and number < 3:
                number += 1
                made.append(screen(f'{number + 2}-task-{number}.png', f'Task {number}', made_talk))
            phone.say('/link ' + him.address(row) if step['paste'] else choices[0] if choices else next(b for r in phone.last or [] for b in r if b.startswith(card.DONE)) if phone.last else card.DONE)
            after, _m = card.current(db, him.now, home)
            if after is None or after['key'] != before and number == 3:
                break
        made.append(screen('6-all-done.png', 'After the last task', phone.cut()))
        phone.say('/accounts')
        first = phone.cut()
        phone.say('/accounts contra')
        made.append(screen('7-accounts.png', 'Accounts, one at a time', first + phone.cut()))
        phone.say('enta mandi chusaru?')
        phone.say('claim ante enti?')
        made.append(screen('8-questions.png', 'He asks, it answers', phone.cut()))
        him.now += dt.timedelta(days=5)
        phone.say('/today week')
        made.append(screen('9-sunday.png', 'Sunday', phone.cut()))
    for path in made:
        print(path.relative_to(ROOT), path.stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
