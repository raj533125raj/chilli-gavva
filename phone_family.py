"""phone_family.py - commands with the same job are one family: the head answers, its relatives are buttons in plain words.

All 131 commands and their words keep working. He only has to know the twelve of /help; from there the buttons lead him.
docs/Y3-FAMILIES.md is written from this table (python phone_family.py)."""
HEADS = {   # head: (job, ((button, command), ...)); only commands that read, never one that changes something
    '/status': ('Robot ela undi', (('📅 Ee vaaram', '/week'), ('🩺 Baagunda?', '/health'), ('🏁 System entha ayindi', '/system'))),
    '/sales': ('Sales', (('💰 Chusinavaallu, konnavaallu', '/money'), ('🏪 Shop lo unnavi', '/listed'))),
    '/listed': ('Shop lo unnavi', (('📈 Sales', '/sales'), ('🔧 Baagu cheyalsinavi', '/fixes'), ('👻 Kanipinchanivi', '/hidden'))),
    '/autolist': ('Shop lo pettadam', (('📦 Ready packs', '/ready'), ('🏪 Shop lo unnavi', '/listed'))),
    '/ready': ('Ready packs', (('🏪 Shop lo unnavi', '/listed'), ('🤖 Robot listing', '/autolist'))),
    '/week': ('Ee vaaram', (('📊 Ippudu', '/status'), ('👥 Teams', '/teams'), ('📈 Sales', '/sales'))),
    '/health': ('Robot baagunda', (('🧾 Chivari pani', '/logs'), ('🩺 Tappulu', '/doctor'), ('🗄 Gnapakam', '/dbcare'))),
    '/team': ('Janam ki chupinchadam', (('📌 Pinterest', '/pinterest'), ('📣 Channel', '/channel'), ('🎬 Videos', '/shorts'))),
    '/site': ('Website', (('🔎 Google', '/google'), ('🚦 Janam vache daarulu', '/traffic'))),
    '/next': ('Tarvata chese products', (('💡 Ideas', '/ideas'), ('🔥 Janam vethukutunnavi', '/trends'))),
    '/orders': ('Clients, buyers', (('⭐ Ratings', '/reviews'), ('📈 Sales', '/sales'))),
}
ALSO = {    # relatives that need no button of their own: they are reached by /find, by their word or from the relative named here
    '/status': ('/pipeline', '/ops', '/dashboard', '/selfcheck'), '/week': ('/reportpdf',), '/ready': ('/packs', '/preflight', '/sell', '/upload', '/kit', '/listnext'),
    '/site': ('/sitelook', '/verifytag', '/seo', '/seokit', '/keywords', '/lint', '/dup'),
    '/team': ('/instagram', '/insta', '/carousel', '/reel', '/pins', '/boards', '/youtube', '/weekpack', '/post', '/posted', '/india', '/meme', '/memes', '/memechannel'),
    '/listed': ('/shelf', '/shoppage', '/unlist', '/relist', '/keep'), '/next': ('/rd',),
    '/autolist': ('/autofiles', '/samples', '/bundle', '/receipt', '/refund', '/second', '/extras', '/newyear', '/prices'), '/orders': ('/order', '/question', '/faq')}
PRESS = 'go:'
ALLOWED = {command for _job, buttons in HEADS.values() for _label, command in buttons}


def buttons(command):
    """[[(label, data)], ...] of the relatives of a head, or None."""
    return [[(label, PRESS + to)] for label, to in HEADS[command][1]] if command in HEADS else None


def pressed(data):
    """The command of a family button, or '' (old, foreign or changed data does nothing)."""
    command = str(data or '')[len(PRESS):] if str(data or '').startswith(PRESS) else ''
    return command if command in ALLOWED else ''


def table():
    lines = ['# Commands with the same job', '', f'{len(HEADS)} heads. The head answers and shows its relatives as buttons; every old command and word still works.', '',
             '| Head | Job | Buttons under the answer | Reached by word, /find or the relatives |', '|---|---|---|---|']
    for head, (job, relatives) in HEADS.items():
        lines.append(f"| {head} | {job} | {', '.join(f'{label} ({to})' for label, to in relatives)} | {', '.join(ALSO.get(head, ()))} |")
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    print(table(), end='')
