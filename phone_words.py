"""phone_words.py - a word that the help promises brings exactly its command.

"list", "ee roju", "niyamalu" stand in the help, but older readers of sentences took many of them first. A declared word is now turned into its
command before anybody else reads it. A word whose command changes something never acts: he gets the command to press.
"""
import re

CHANGES = {'/pause': 'Robot pani motham aagutundi.', '/resume': 'Robot malli pani start chestundi.', '/undo': 'Chivari marpu venakki veltundi.',
           '/forget': 'Mana matala gnapakam cheripestanu.', '/restore': 'Paata Draft malli waiting lo ki vastundi.', '/meme': 'Mee tarvata photos meme ga save avtayi.'}
OWN = {'launch checklist', 'launch pampu',          # the older checklist file, which /launch does not show any more
       'today posts', 'ee roju posts'}              # the list of the posts; /post today sends the pictures and texts too
FIRST = {'options': '/menu'}                       # two commands ask for this word
_TABLE = {}


def table():
    """{word: command}; the name of a command itself always wins over a word of another one."""
    if not _TABLE:
        import tg_menu
        entries = [(str(e['cmd']).strip().lower(), e) for e in tg_menu.collect_all_commands()]
        for command, entry in entries:
            for word in entry.get('words') or ():
                word = ' '.join(str(word).lower().split())
                _TABLE.setdefault(word, command)
        for command, _entry in entries:
            _TABLE[command.lstrip('/')] = command
        _TABLE.update(FIRST)
    return _TABLE


def route(text):
    """The command for a declared word, {'text': ...} for a word that would change something, or None (not a declared word)."""
    said = ' '.join(str(text or '').lower().split()).strip(' .!?')
    if not said or said.startswith('/') or said in OWN or said not in table():
        return None
    command, first = table()[said], said.split()[0]
    if command in CHANGES:
        return {'text': f'{CHANGES[command]}\nCheyyala? Command nokkandi, leda vadileyandi.\nNext: {command}'}
    rest = said[len(first):].strip()
    if rest == 'undo' or first == 'undo':
        return {'text': f'Chivariga rasindi venakki teeyala?\nNext: {command} undo'}
    if rest and '/' + first == command and rest in ('today', 'tomorrow', 'week'):
        return f'{command} {rest}'                          # "post tomorrow" is "/post tomorrow"
    if command == '/autoapprove' and said.endswith('status'):
        return '/autoapprove status'
    return command
