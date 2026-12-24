"""V5-C-2: "the page is different": a simple help for the step that is open, then a photo. The owner is never stuck: the step waits, the day goes on."""
import re

GENERAL = 'Page paina unna 3 geetalu leda mee photo nokkandi: menu akkada daagi untundi.'


def words_of(step):
    """The word the owner has to look for."""
    if step['taps']:
        return step['taps'][-1].split(':')[0]
    found = re.findall(r'→ ([^→.\n]{3,40})', step['say'])
    return found[-1].strip() if found else ''


def first(row, n):
    step = row['steps'][n]
    look = words_of(step)
    line = f'Page lo ee maata vethakandi: "{look}".' if look else 'Page ni okkasari malli teravandi; login ayyara chudandi.'
    return f"{row['words']}: site lo perlu appudappudu marutayi.\n{line}\n{GENERAL}\nInka kudarakapothe page photo teesi ikkada pampandi.\nNext: photo pampandi leda \"Tarvata\" nokkandi."


def photo(stuck, message, db_path=None, now=None):
    """Remember the photo for the next look; returns the words for the owner."""
    import gumroad_autolist as auto
    rows = auto.get('today_photos', [], db_path) or []
    rows.append({'key': stuck.get('key'), 'step': stuck.get('step'), 'day': auto.local_day(now), 'file': (message.get('photo') or [{}])[-1].get('file_id', '')})
    auto.put('today_photos', rows[-20:], db_path)
    return 'Photo vachindi ✅ Ee step ni 2 rojulu pakkana pettanu, meeru aagakkarledu.'
