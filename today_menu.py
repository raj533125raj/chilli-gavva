"""V5-F-1: /help that a person can read: ten everyday commands first, then pages by topic, then a search. Every command has one spoken sentence.
tg_menu calls page(words). A new command of another chat that has no sentence here still shows up, with its own help text."""
import re

LIMIT, ROWS = 4000, 11                     # Telegram allows 4096 letters; at most 11 commands on one page

FIRST = ('/today', '/todo', '/list', '/sales', '/listed', '/orders', '/autolist', '/golive', '/setup', '/accounts', '/status', '/find')     # a dozen, no more
TOPICS = {                                 # word to type: (title, other words that find it)
    'roju': ('Roju panulu', ('daily', 'pani', 'everyday')),
    'ammakam': ('Store, sales', ('shop', 'store', 'sale', 'gumroad', 'dabbu')),
    'buyers': ('Buyers, orders', ('buyer', 'customer', 'client', 'order')),
    'packs': ('Files, photos', ('pack', 'files', 'photos', 'product')),
    'janam': ('Janam ki chupinchadam', ('marketing', 'social', 'posts', 'video', 'videos')),
    'google': ('Website, Google', ('website', 'search', 'site', 'seo')),
    'drafts': ('Drafts', ('draft', 'approve')),
    'reports': ('Lekkalu, reports', ('report', 'lekka', 'numbers')),
    'robot': ('Robot settings', ('settings', 'setting', 'health'))}

SAY = {
    # roju
    '/today': ('roju', 'Ee roju mee pani okko step ga chepta'), '/todo': ('roju', 'Mee avunu / kaadu kosam emi waiting undo chupista'),
    '/more': ('roju', 'Card lo pattanivi anni ikkada untayi'), '/next': ('roju', 'Tarvata edi cheste manchido 3 ideas istanu'),
    '/accounts': ('roju', 'Amazon, YouTube lanti accounts ela teravalo chepta'), '/golive': ('roju', 'Ready ga unnavi anni okka OK tho ON avtayi'),
    '/setup': ('roju', 'Okkasari cheyalsina setup lo migilindi chupista'), '/menu': ('roju', 'Anni commands perlu okka chota chupista'),
    '/help': ('roju', 'Edi enduku pani chestundo chepta'), '/away': ('roju', 'Konni rojulu bayata unte anni nene chusukunta'), '/find': ('roju', 'Oka maata isthe commands, products, mee panulu vethukuta'), '/talk': ('roju', 'Commands lekunda mamuluga matladochu'),
    '/voice': ('roju', 'Mee voice tho kuda adagochu, ON / OFF'), '/undo': ('roju', 'Chivari ga chesindi 10 nimishala lo venakki teesukovachu'),
    '/forget': ('roju', 'Mana paatha maatalu anni marchipota'),
    # ammakam
    '/sales': ('ammakam', 'Enni sales ayyayo chupista'), '/money': ('ammakam', 'Mana shop ni enta mandi chusaru, enta mandi konaru'),
    '/autolist': ('ammakam', 'Robot products ni store lo pettadam ON / OFF'), '/unlist': ('ammakam', 'Okka product ni store nunchi teesestanu'),
    '/relist': ('ammakam', 'Teesesina product ni malli store lo pedatanu'), '/listed': ('ammakam', 'Store lo unna products anni chupista'),
    '/prices': ('ammakam', 'Prices table chusi okka OK tho marchochu'), '/refund': ('ammakam', 'Buyer ki dabbu tirigi iche rule okati enchukondi'),
    '/receipt': ('ammakam', 'Konna vaallaki thank-you cheppadam lo robot ON / OFF'), '/newyear': ('ammakam', 'New Year takkuva price code ki avunu cheppochu'),
    '/second': ('ammakam', 'Konna vaallaki inko pack gurinchi cheppadam ON / OFF'), '/extras': ('ammakam', 'Product page lo facts table, code link ON / OFF'),
    '/samples': ('ammakam', 'Free samples ichi asalu pack ki teesukuravadam'), '/bundle': ('ammakam', '2-4 packs kalipi okka pack ga cheyochu'),
    '/shelf': ('ammakam', 'Oke laaga unna packs lo edi unchalo cheppochu'), '/keep': ('ammakam', 'Ammudu avvani pack ni unchala, marchala chepta'),
    '/hidden': ('ammakam', 'Store page lo kanipinchani products chupista'), '/fixes': ('ammakam', 'Store lo emi baagu cheyalo, enduko chepta'),
    '/shoppage': ('ammakam', 'Store home page ki rendu photos pettadam ON / OFF'), '/affiliate': ('ammakam', 'Mana pack ni vere vaallu ammithe vaallaki vaata'),
    '/gumroad': ('ammakam', 'Gumroad connect cheyadam ela ani chepta'), '/books': ('ammakam', 'Amazon paper books files, link, sale anni ikkada'),
    '/shelves': ('ammakam', 'Vere shops lo pettadaniki files, maatalu ista'),
    # buyers
    '/order': ('buyers', 'Client message ni ikkada paste cheste reply raasi ista'), '/orders': ('buyers', 'Mee client orders ekkada unnayo chupista'),
    '/question': ('buyers', 'Buyer adigina prashna ikkada save cheyochu'), '/reviews': ('buyers', 'Modati nijamaina ratings ela adagalo chepta'),
    '/buyercheck': ('buyers', 'Buyer laaga okkasari konu chusi check cheyochu'), '/buyerready': ('buyers', 'Buyer ki ready kaani pack aagela ON / OFF'),
    '/faq': ('buyers', 'Oka pack gurinchi buyers adige prashnalu, answers'), '/instant': ('buyers', 'Meeru adagagane reply vachela ON / OFF'),
    # packs
    '/packs': ('packs', 'Tayaru ga unna packs list chupista'), '/pack': ('packs', 'Okka pack gurinchi motham chupista'),
    '/ready': ('packs', 'Edi ammadaniki ready ga undo, edi ledo chepta'), '/preflight': ('packs', 'Store lo pettemundu okka pack ni check chesta'),
    '/upload': ('packs', 'Mee chetho store lo pettadaniki files pampista'), '/sell': ('packs', 'Okka pack ki kavalsina anni okesari pampista'),
    '/listnext': ('packs', 'Tarvata pack maatalu okkokkati copy cheyochu'), '/files': ('packs', 'Okka pack files ee chat ki pampista'),
    '/shopday': ('packs', 'Shop lo em marindi, robot emi sari chestundo chepta'),
    '/salesfile': ('ammakam', 'Accountant kosam sales files rendu pampista'),
    '/autofiles': ('packs', 'Manchi files ni store lo robot marchadam ON / OFF'), '/covers': ('packs', 'Okka pack cover photos anni pampista'),
    '/pictures': ('packs', 'Okka pack photos ee chat ki pampista'), '/pics': ('packs', 'Kotha photo, paatha photo chusi avunu cheppochu'),
    '/kit': ('packs', 'Store lo pettalsina maatalu okka file lo ista'), '/storekit': ('packs', 'Store page maatalu, photos tayaru chesi ista'),
    '/assets': ('packs', 'Mee logo, photo lanti files list chupista'), '/asset': ('packs', 'Mee file okati choodochu leda teeseyochu'),
    '/versions': ('packs', 'Okka pack lo emi marindo chupista'), '/lint': ('packs', 'Pack page maatalu rules ki saripoyayo chusta'),
    '/launch': ('packs', 'Kotha pack ki roju emi cheyalo list ista'),
    '/yearplanners': ('packs', 'Kotha year planners rojuki okati tayaru cheyadam ON / OFF'),
    '/apps': ('packs', 'Internet lekunda nadiche apps tayaru cheyadam ON / OFF'), '/landing': ('packs', 'Okka pack web page file ga pampista'),
    # janam
    '/partners': ('janam', 'Mana gurinchi cheppagala vaallaki message ista'), '/pinterest': ('janam', 'Pinterest lo kanipinchela 4 chinna steps'),
    '/pins': ('janam', 'Okka pack Pinterest photos pampista'), '/boards': ('janam', 'Pinterest lo edi ekkada pettalo chupista'),
    '/channel': ('janam', 'Mana Telegram channel connect cheyochu'), '/shorts': ('janam', 'Roju okka chinna video ee chat ki vastundi'),
    '/weekpack': ('janam', 'Vaaraniki 7 videos, maatalu tho vastayi'), '/youtube': ('janam', 'Videos ni YouTube lo robot pettadam ON / OFF'),
    '/insta': ('janam', 'Instagram ki pictures, maatalu ista'),
    '/india': ('janam', 'India lo telisina vaallaki pampagala photo, maata ista'), '/instagram': ('janam', 'Instagram lo robot post cheyadam ON / OFF'),
    '/carousel': ('janam', 'Instagram ki jaripe photos set ista'), '/reel': ('janam', 'Reel ki kavalsina photos, maatalu ista'),
    '/blog': ('janam', 'Okka pack gurinchi article file ga ista'), '/post': ('janam', 'Ee roju emi post cheyalo chupista'),
    '/posted': ('janam', 'Post chesaka ayyindi ani cheppandi'), '/team': ('janam', 'Marketing robots lo edi ON undo chupista'),
    '/drafts community': ('janam', 'Roju okariki helpful answer raasi ista'), '/meme': ('janam', 'Photo ki ee maata rasthe meme ga save chesta'),
    '/memes': ('janam', 'Meme channel ON / OFF, rojuki enni'), '/memechannel': ('janam', 'Memes ki vere channel peru cheppochu'),
    '/ab': ('janam', 'Rendu perlu lo edi baaga pani chesindo rasukondi'), '/marketing': ('janam', 'Okka pack marketing files anni pampista'),
    '/traffic': ('janam', 'Janam vache 4 daarulu ON / OFF chupista'),
    # google
    '/site': ('google', 'Mana website online unda chupista'), '/sitelook': ('google', 'Website ki kotha look pettadam ON / OFF'),
    '/google': ('google', 'Google ki mana website cheppadam ela'), '/verifytag': ('google', 'Google icchina tag ikkada pampochu'),
    '/seo': ('google', 'Google lo dorakadaniki okka pack marks chupista'), '/seokit': ('google', 'Janam vethike maatalu okka file lo ista'),
    '/keywords': ('google', 'Ekkuva vethike 20 maatalu chupista'), '/dup': ('google', 'Rendu packs oke laaga unnaya chusta'),
    # drafts
    '/list': ('drafts', 'Mee OK kosam unna drafts chupista'), '/view': ('drafts', 'Okka draft motham chadavochu'),
    '/approve': ('drafts', 'Aa draft ki OK cheppochu'), '/reject': ('drafts', 'Aa draft voddu ani cheppochu'),
    '/decide': ('drafts', 'Drafts okkokkati ga buttons tho chudochu'), '/autoapprove': ('drafts', 'Manchi drafts ki robot OK cheppadam ON / OFF'),
    '/restore': ('drafts', 'Time ayipoyina draft ni malli teesukuravochu'), '/rules': ('drafts', 'Robot nerchukunna rules chupista'),
    # reports
    '/why': ('reports', 'Okka product katha, shop lo ki enduku raaledo chepta'), '/did': ('reports', 'Ee roju, ee vaaram nenu em chesano chepta'),
    '/keys': ('reports', 'Robot keys enni rojulu pani chestayo chupista'), '/gone': ('reports', 'Shop lo delete ayina products chupista, malli pettachu'),
    '/status': ('reports', 'Robot ippudu emi chestondo chupista'), '/system': ('reports', 'Robot enta varaku tayaru ayindo kolichi chupista'), '/pipeline': ('reports', 'Packs ekkada varaku vachayo chupista'),
    '/week': ('reports', 'Ee vaaram emi jarigindo chepta'), '/reportpdf': ('reports', 'Vaaram report PDF ga pampista'),
    '/ops': ('reports', 'Robot enni sarlu nadichindo, aagindo chupista'), '/dashboard': ('reports', 'Anni lekkalu okka web file lo ista'),
    '/calendar': ('reports', 'Posts eppudo phone calendar file ga ista'), '/ideas': ('reports', 'Kotha product ideas, marks tho'),
    '/trends': ('reports', 'Janam ippudu emi vethukutunnaro chupista'), '/teams': ('reports', 'Prathi robot team emi chesindo chupista'),
    '/rd': ('reports', 'Vaaraniki okasari kotha ideas; avunu / kaadu cheppochu'),
    # robot
    '/health': ('robot', 'Robot anni bhagalu baaga unnaya chusta'), '/doctor': ('robot', 'Robot lo tappu unte enduko chepta'),
    '/logs': ('robot', 'Robot chivari sari emi chesindo chupista'), '/pause': ('robot', 'Robot ni ippude aapochu'),
    '/resume': ('robot', 'Aapina robot ni malli modalu pettochu'), '/settings': ('robot', 'Robot time ni, quiet hours ni marchochu'),
    '/cubes': ('robot', 'Prathi robot bhagam ela undo chupista'), '/cube': ('robot', 'Okka robot bhagam ON / OFF cheyochu'),
    '/dbcare': ('robot', 'Robot memory lo emaina tappu unda chusta'), '/selfcheck': ('robot', 'Anni commands pani chestunnaya chusta'),
    '/selltest': ('robot', '14 rojula ammakam test ela ani chepta'), '/office': ('robot', 'Mana office rooms, robots anni chupista'),
    '/paper': ('robot', 'Dabbu lekunda paper trading ON / OFF')}


def _commands(rows=None):
    """[(cmd, topic, sentence, words, how to type it)] of everything that exists now."""
    if rows is None:
        import tg_menu
        rows = tg_menu.collect_all_commands()
    out = []
    for row in rows:
        cmd = row['cmd']
        topic, say = SAY.get(cmd, ('', ''))
        own = ' '.join(str(row.get('help_te') or row.get('help_en') or '').split())
        topic = topic or {'Sell': 'ammakam', 'Packs': 'packs', 'Posts': 'janam', 'Drafts': 'drafts', 'Reports': 'reports'}.get(row.get('category'), 'robot')
        out.append((cmd, topic, say or own[:70] or cmd.lstrip('/'), [str(w).lower() for w in row.get('words') or []], own))
    return out


def _row(row):
    return f'{row[0]} — {row[2]}'


def _buttons(extra=()):
    names = [f'/help {t}' for t in TOPICS]
    return ([list(extra)] if extra else []) + [names[i:i + 3] for i in range(0, len(names), 3)]


def first_page(rows=None):
    found = {r[0]: r for r in _commands(rows)}
    lines = ['Roju kavalsinavi:'] + [_row(found[c]) for c in FIRST if c in found]
    return {'text': '\n'.join(lines + ['Migilinavi topic ga: kinda buttons. Leda oka maata: /find pinterest', 'Next: /today']),
            'keyboard': _buttons()}


def topic_page(topic, number=1, rows=None):
    mine = [r for r in _commands(rows) if r[1] == topic]
    order = list(SAY)
    mine.sort(key=lambda r: order.index(r[0]) if r[0] in SAY else len(order))
    pages = max(1, -(-len(mine) // ROWS))
    number = min(max(1, number), pages)
    shown = mine[(number - 1) * ROWS:number * ROWS]
    more = number < pages
    head = TOPICS[topic][0] + (f' ({number}/{pages})' if pages > 1 else '') + ':'
    nxt = f'/help {topic} {number + 1} (migilinavi)' if more else 'kavalsina command nokkandi.'
    return {'text': '\n'.join([head] + [_row(r) for r in shown] + ['Next: ' + nxt])[:LIMIT],
            'keyboard': _buttons([f'/help {topic} {number + 1}'] if more else [])}


def one(row, rows=None):
    """One command: what it is good for, how to type it, what is near it."""
    near = [r[0] for r in _commands(rows) if r[1] == row[1] and r[0] != row[0]][:3]
    lines = [_row(row)]
    if re.search(r'/\w+ \S', row[4]):
        lines.append('Ela rayali: ' + row[4][:300])
    return {'text': '\n'.join(lines + ['Ide topic lo: ' + ' · '.join(near)] * bool(near) + [f'Next: {row[0]}'])}


def _topic(word):
    return next((t for t, (_title, also) in TOPICS.items() if word == t or word in also), '')


def search(words, rows=None):
    """Commands whose name, words or sentence hold the word; best first. [] = nothing."""
    word = words.lower().strip().lstrip('/')
    found = []
    for row in _commands(rows):
        name = row[0].lstrip('/').lower()
        score = 0 if name == word else 1 if word in row[3] else 2 if name.startswith(word) else 3 if word in name or any(word in w for w in row[3]) \
            else 4 if re.search(r'\b' + re.escape(word), (row[2] + ' ' + row[4]).lower()) else None
        if score is not None:
            found.append((score, row))
    return [row for _score, row in sorted(found, key=lambda x: x[0])]


def page(words='', rows=None):
    """The answer to /help <words>; None = nothing found (tg_menu then offers the nearest command)."""
    words = ' '.join(str(words or '').lower().split())
    if not words:
        return first_page(rows)
    match = re.fullmatch(r'(\w+)(?:\s+(\d{1,2}))?', words)
    if match and match[1] in TOPICS:
        return topic_page(match[1], int(match[2] or 1), rows)
    found = search(words, rows)
    exact = [r for r in found if r[0].lstrip('/').lower() == words.lstrip('/')]
    if exact or len(found) == 1:
        first = (exact or found)[0]
        others = [r for r in found if r is not first][:3]
        answer = one(first, rows)
        if others:                                             # "/help pinterest": the command itself and what else is about it
            lines = answer['text'].split('\n')
            answer['text'] = '\n'.join([x for x in lines[:-1] if not x.startswith('Ide topic')] + ['Inka: ' + r[0] + ' — ' + r[2] for r in others] + lines[-1:])
        return answer
    if match and _topic(match[1]):
        return topic_page(_topic(match[1]), int(match[2] or 1), rows)
    if found:
        return {'text': '\n'.join([f'"{words[:30]}" gurinchi:'] + [_row(r) for r in found[:8]] + [f'Next: {found[0][0]}'])}
    return None
