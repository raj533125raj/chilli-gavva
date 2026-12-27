"""phone_reader.py - one reader for how he really writes, asked before the older ones.

Order in the inbox: 1. a declared word (phone_words)  2. this reader  3. the older readers (owner_commands, talk_intents, plugins, AI) as before.
A word is compared by its sound: "chstnda", "chestunda" and "cestunda" are one word. Every word becomes a meaning (WORDS), and the first rule
(ASKS) whose meanings are all there names the command. Too many unknown words, an address, a quoted or a long text: not for this reader.
Something that would change anything is never done here: read() returns it as an ACTION and the inbox asks him first.
"""
import re

SOUNDS = (('ksh', 'x'), ('chh', 'c'), ('ch', 'c'), ('sh', 's'), ('th', 't'), ('dh', 'd'), ('ph', 'f'), ('bh', 'b'), ('kh', 'k'), ('gh', 'g'), ('jh', 'j'), ('rh', 'r'),
          ('w', 'v'), ('z', 's'), ('q', 'k'), ('ee', 'i'), ('oo', 'u'), ('ou', 'u'), ('ai', 'e'), ('ay', 'e'))
WORDS = {
    'SALE': 'business biznes sold customer customers sals konaledu konaleda konna teesukunnara sale sales sels seyls salse sls ammudu ammakam ammakalu ammudayyayi ammudayyindi ammudayyaya ammindi konnaru konnara konnavallu konnadu konindi buyer buyers',
    'MONEY': 'earn earned dabbu dabbulu money income profit labham sampadincham sampadana sampadinchav earnings revenue',
    'VISIT': 'visitors visitor views chusaru chusara chustunnara chustunnaru chusinavallu',
    'PEOPLE': 'janam andariki',
    'WHO': 'evaru evaraina evariki evarina entamandi',
    'ROBOT': 'robot rbt robo robotu robt robots nuvvu ninnu nuvu bot',
    'SYSTEM': 'system finish purthi dooram complete tayaruga',
    'ALIVE': 'jarugutonda jarugutondi running working jarugutunda jarugutundi nadustonda alive unnava bathike nadustunda nadustunnaya nadustundi silent status bagane baagunda bagunda baaga baagunnava antha anta',
    'WORKS': 'chestunda chestunnav chestunnava chestunnavu chestundi',
    'PROBLEM': 'wrong problem problems tappu tappulu error errors fail failed paadayyinda paadayyindi red issue debba',
    'STOPPED': 'emaindi aagindi aagipoyinda aagipoyindi aagayi aagipoyayi aagipoyina',
    'DID': 'happened chesavo ayipoyinda aipoyinda ayipoyindi chesav chesavu chesindi chesayi chesaru chesaav jarigindi jarigindha jarigindhi ayyindi ayyayi ayyinda ayinda ayyaya ayindi',
    'TODAY': 'poddunnunchi ivala ivaala iyala today iroju eeroju ivvala',
    'DAY': 'roju daily',
    'YESTERDAY': 'ninna nina',
    'TOMORROW': 'repu tomorrow',
    'WEEK': 'days vaaram varam week weekly vaaraniki',
    'EE': 'ee i this gata',
    'REPORT': 'report reports summary',
    'PDF': 'pdf',
    'I': 'nenu naa na naku naaku nen maa',
    'TODO': 'cheyamantav cheyamantavu cheyataniki chyali cheyali cheyyali cheyyaly cheyalsindi cheyalsinavi chesthe cheyala',
    'WHAT': 'em emi enti emiti yem emaina edaina emina enduku ela yela eppudu ekkada ye edi',
    'WORK': 'work pani panulu panlu',
    'THEN': 'tarvata taruvata tarvatha next',
    'NOW': 'ippudu',
    'DECIDE': 'adugutunnava cheppalsinavi decide decision answer valla',
    'WAITING': 'waiting pending aagina',
    'DRAFT': 'draft drafts drft draftlu drafs drftlu approval',
    'SHOP': 'shop store gumroad gumrod gumraod storelo',
    'LIVE': 'live listed',
    'PRODUCT': 'product products prodact items',
    'HOWMANY': 'enni entha enta yenni yentha motham count lekka',
    'LINK': 'link links address',
    'READY': 'ready redy tayaru siddham',
    'PACK': 'pack packs paklu',
    'LISTING': 'listing listng autolist listings',
    'PUT': 'pedutunda pedutunnava pedatavu pettam pettav pettavu pettava pettadam pedatav pedutunnav pettaledu pettama pettadaniki pettala pettali pettaru',
    'ORDER': 'order orders ordr client clients custom contra fiverr adigada',
    'SETUP': 'setup setp connect',
    'LEFT': 'migilindi migilina migilinavi inka',
    'ACCOUNT': 'account accounts akaunt',
    'AMAZON': 'amazon kdp',
    'SITE': 'website site websit web saitu',
    'PINTEREST': 'pinterest pintrest pintrst pins pin pinterst',
    'CHANNEL': 'channel chanel chanal telegram',
    'YOUTUBE': 'youtube utube yt utyub',
    'VIDEO': 'video videos vidio shorts short',
    'INSTA': 'instagram insta instagr',
    'POST': 'post posts posting',
    'IDEA': 'idias idea ideas aidia',
    'NEW': 'kothavi kotha kottha new',
    'TREND': 'market trend trends trending demand vethukutunnaru',
    'PRICE': 'price prices rate rates dhara dharalu prce enta_ki',
    'REVIEW': 'review reviews star stars rating ratings antunnaru',
    'SAMPLE': 'sample samples',
    'SELLING': 'ammutunnam ammutunnama ammutunna', 'BUYING': 'kontunnaru kontaru', 'NOTPUT': 'pettani', 'FREE': 'free', 'HEALTH': 'health', 'AWAY': 'holiday oorlo vacation undanu trip', 'OLD': 'paatha paata',
    'REFUND': 'refund refunds',
    'BACK': 'venakki tirigi',
    'BOOK': 'book books',
    'ALL': 'everything anni andaru motam prathi all',
    'MEME': 'meme memes',
    'PARTNER': 'cheptunnara partner partners cheptaru',
    'MESSAGE': 'message messages',
    'MARKETING': 'marketing promotion chupistunnav',
    'TEAM': 'team teams',
    'CUBE': 'cube cubes',
    'DOCTOR': 'doctor',
    'LAST': 'chivaraga chivari chivara last',
    'RAN': 'nadichindi run',
    'PHOTO': 'photo photos picture pictures',
    'COVER': 'cover covers',
    'DESIGN': 'design designs',
    'FIX': 'baagu bagu repair',
    'HIDDEN': 'kanipinchani kanipinchatledu kanipistunnaya kanapadatle kanapadatledu kanipinchadu',
    'GOOGLE': 'google googl search',
    'COME': 'vastaru ravatledu raavatle raavatledu raavatledhu vastunda vastunnaru vastunnaya raavadam kanipistunnama ekkadinunchi',
    'TRAFFIC': 'traffic trafic',
    'OFFER': 'offer discount',
    'YEAR': 'year samvatsaram',
    'FILE': 'file files',
    'ABOUT': 'gurinchi details vivaralu',
    'READ': 'chaduvu chadavali chudali',
    'REPLY': 'reply answer jawabu',
    'LATE': 'late aalasyam ventane',
    'OTHER': 'shops websites vere itch itchio pothi payhip',
    'PLAY': 'play',
    'VOICE': 'audio matladi voice vois',
    'HELP': 'matladali adagavachu help commands adagochu vadali cheyagalav ardam sahayam',
    'SETTING': 'settings setting quiet',
    'NIGHT': 'raatri ratri night',
    'TIME': 'time',
    # what he wants done
    'APPROVE': 'approve aprove', 'OKAY': 'ok okay oke sare', 'REJECT': 'reject rejct nachaledu', 'NO': 'vaddu voddu', 'STOP': 'aapu aapey aapeyi aagu aapandi stop pettaku aapesey', 'OFF': 'off',
    'ON': 'on', 'START': 'start modalu', 'AGAIN': 'malli', 'REMOVE': 'teesey teeseyi teeseyandi delete remove', 'TAKEBACK': 'teesuko teesukondi', 'UNLIST': 'unlist', 'RELIST': 'relist', 'UNDO': 'undo cancel',
    'CHANGE': 'marchu marchandi tagginchu penchu taggichu marchey', 'DO': 'chey cheye cheyi cheyyi cheyandi pettu pettandi petu cheseyi', 'FIRSTONE': 'modati first', 'THAT': 'adi aa idi',
    # small words that say nothing alone
    '': 'list kada garu anna bro asalu leka konni intaki okasari okesari emem chppu give the is and of so far should update progress any emina page vesava reels pampinchava cheyacha laaga perigaya akkada manam manaki thana ela_unnaru undi unda undhi vundi vundhi unnayi unnaya unnay unnavi vunnayi vunnay unnaru unnara unnav unte untundi lo ki ni ga ku tho nunchi kosam leda ledu leka kaadu cheppu cheppav cheppandi chupinchu chupinchav chupistava '
        'chupinchandi pampu pampandi pampali ivvu ivvandi ivvala kavali kavala okati okka kuda aa na andi babu please mana mee mi naa vachinda vachindi vachaya vachayi vachindha avutunda avtunda avtundi avtayi '
        'chestav cheppali cheppadu cheppocha pampocha open upload teravali dorikinda vastundi vellinda vellaya baita bayata sepu konchem ippativaraku ammadaniki varaku manchidi manchi rojulu percent days '
        'sariga raava raavala raleda ikkada akkada mari kani ayite aithe matrame chala bagundi penchali marchala avvatledu cheppalsinavi istunnam icchara vandala rendo di ante paper sari lanti evariki',
}
# (command, all of these meanings, none of these). The first line that fits wins, so the special ones stand above the general ones.
ASKS = tuple((command, frozenset(need.split()), frozenset(never.split())) for command, need, never in (
    ('/reportpdf', 'PDF', ''), ('/away', 'AWAY', 'PRODUCT SHOP'), ('/voice', 'VOICE', ''), ('/help', 'HELP', ''), ('/health', 'HEALTH', ''), ('/status', 'ALIVE LIVE', 'PRODUCT SHOP'), ('/status', 'ALIVE OKAY', ''), ('/status', 'ROBOT OKAY', ''), ('/status', 'THAT RAN', ''),
    ('/newyear', 'YEAR OFFER', ''), ('/newyear', 'YEAR NEW OFFER', ''),
    ('/refund', 'REFUND', ''), ('/refund', 'MONEY BACK', ''),
    ('/instant', 'REPLY LATE', ''), ('/instant', 'ROBOT LATE', ''),
    ('/voice', 'VOICE', ''),
    ('/settings', 'NIGHT MESSAGE', ''), ('/settings', 'SETTING', ''), ('/settings', 'TIME', 'LAST RAN'),
    ('/shelves', 'PLAY GOOGLE', ''), ('/shelves', 'OTHER', 'PRODUCT IDEA'),
    ('/hidden', 'HIDDEN PRODUCT', ''), ('/hidden', 'HIDDEN SHOP', ''),
    ('/fixes', 'FIX SHOP', ''), ('/fixes', 'FIX PRODUCT', ''), ('/fixes', 'PROBLEM PRODUCT', ''), ('/fixes', 'PROBLEM SHOP', ''),
    ('/doctor', 'DOCTOR', ''), ('/doctor', 'ROBOT FIX', ''),
    ('/accounts', 'ACCOUNT', ''), ('/books', 'BOOK', ''), ('/shelves', 'PLAY', ''), ('/books', 'AMAZON', ''),
    ('/youtube', 'YOUTUBE', ''), ('/channel', 'CHANNEL', ''), ('/instagram', 'INSTA', ''), ('/pinterest', 'PINTEREST', ''), ('/memes', 'MEME', ''), ('/shorts', 'VIDEO', ''),
    ('/google', 'GOOGLE', ''), ('/samples', 'SAMPLE', ''), ('/samples', 'FREE', 'I NOW'), ('/reviews', 'REVIEW', 'DRAFT'),
    ('/orders', 'ORDER', ''),
    ('/traffic', 'TRAFFIC', ''), ('/traffic', 'PEOPLE COME', ''), ('/traffic', 'VISIT WHAT', 'HOWMANY WHO SHOP PRODUCT'),
    ('/traffic', 'COME SHOP', 'PRODUCT'), ('/team', 'MARKETING', ''),
    ('/trends', 'TREND', ''), ('/trends', 'PEOPLE BUYING', ''), ('/ideas', 'IDEA', 'NEW'), ('/next', 'IDEA WHAT', 'DORIKINDA'), ('/ideas', 'IDEA', ''),
    ('/site', 'SITE', ''),
    ('/golive', 'ALL ON', ''), ('/golive', 'READY ON', ''), ('/golive', 'GOLIVE', ''),
    ('/partners', 'PARTNER', ''), ('/partners', 'WHO MESSAGE', ''),
    ('/teams', 'TEAM', ''), ('/teams', 'ALL ROBOT DID', ''), ('/cubes', 'CUBE', ''), ('/cubes', 'ROBOT HOWMANY', 'SYSTEM READY LEFT'), ('/cubes', 'ROBOT WHO', ''),
    ('/setup', 'SETUP', ''),
    ('/list', 'DRAFT', ''), ('/list', 'WAITING HOWMANY', ''), ('/list', 'APPROVE TODO', ''),
    ('/pics', 'DESIGN', ''), ('/pics', 'NEW PHOTO', ''), ('/pictures', 'PHOTO', ''), ('/pictures', 'COVER', ''),
    ('/prices', 'PRICE', ''), ('/prices', 'SELLING HOWMANY', ''), ('/shelves', 'SELLING OTHER', ''), ('/listed', 'SELLING', ''), ('/ready', 'NOTPUT', ''),
    ('/autolist', 'LISTING', ''), ('/autolist', 'TODAY PRODUCT PUT', ''), ('/autolist', 'DAY HOWMANY PUT', ''), ('/autolist', 'TOMORROW HOWMANY PUT', ''), ('/autolist', 'NEW PRODUCT PUT', ''),
    ('/autolist', 'SHOP STOPPED', ''), ('/autolist', 'TODAY PUT', ''), ('/autolist', 'NEW PUT', ''), ('/autolist', 'ROBOT SHOP DAY', ''), ('/ready', 'READY PUT', ''), ('/system', 'SYSTEM READY', ''), ('/system', 'ROBOT LEFT', ''),
    ('/next', 'THEN PRODUCT', ''), ('/next', 'TOMORROW PRODUCT', ''), ('/next', 'NEW PRODUCT', 'SHOP'), ('/next', 'THEN READY', ''),
    ('/ready', 'READY PACK', ''), ('/ready', 'PACK HOWMANY', ''), ('/ready', 'READY SHOP', ''), ('/ready', 'PACK PUT', ''),
    ('/system', 'SYSTEM ROBOT', 'ALIVE'), ('/system', 'READY ROBOT HOWMANY', ''), ('/system', 'LEFT HOWMANY SYSTEM', ''), ('/system', 'ROBOT LEFT WORK', ''), ('/system', 'ROBOT READY', ''), ('/system', 'SYSTEM HOWMANY', ''),
    ('/ready', 'READY', 'ROBOT'),
    ('/money', 'MONEY', ''), ('/money', 'VISIT', ''),
    ('/sales today', 'SALE TODAY', ''), ('/sales', 'SALE', ''),
    ('/listed', 'SHOP', ''), ('/listed', 'PRODUCT', ''), ('/listed', 'LIVE', ''), ('/listed', 'LINK', ''),
    ('/logs', 'LAST RAN', ''), ('/logs', 'ROBOT LAST', ''), ('/logs', 'ROBOT RAN DID', ''),
    ('/doctor', 'PROBLEM', ''), ('/health', 'STOPPED ROBOT WHAT', 'WORKS ALIVE I'), ('/health', 'ROBOT WHAT AYINDA', ''), ('/doctor', 'ROBOT WHAT DID', 'TODAY RAN LAST WORK ALL DAY YESTERDAY WEEK'),
    ('/week', 'WEEK', ''),
    ('/todo', 'I DECIDE', ''), ('/todo', 'DECIDE', ''), ('/todo', 'I WAITING', ''), ('/todo', 'I OKAY', 'TODO'), ('/todo', 'I STOPPED', ''),
    ('/more', 'REPORT', ''), ('/did', 'TODAY DID', 'I'), ('/more', 'EE DAY DID', ''), ('/did', 'DAY DID', ''), ('/more', 'ABOUT LEFT', ''), ('/more', 'YESTERDAY', ''), ('/did', 'TODAY WORK DID', ''),
    ('/doctor', 'STOPPED WHAT', 'I'), ('/status', 'WORK ALIVE', 'I'), ('/today', 'TODO', ''), ('/today', 'I WORK', ''), ('/today', 'WORK WHAT', 'ROBOT WORKS'), ('/today', 'WORK DAY', ''), ('/today', 'WORK', 'ROBOT WORKS DID LEFT'), ('/today', 'WORK TODAY', ''), ('/today', 'THEN WHAT', ''),
    ('/health', 'ROBOT AYINDA', ''),
    ('/status', 'ROBOT', ''), ('/status', 'WORKS', ''), ('/status', 'ALIVE', ''), ('/status', 'SYSTEM', ''), ('/status', 'THAT DID', ''), ('/status', 'THAT RAN', ''),
    ('/help', 'HELP', ''),
))
# meanings that alone do not say what a sentence is about
WEAK = {'WHAT', 'HOWMANY', 'WHO', 'I', 'THAT', 'NOW', 'DO', 'EE', 'DID', 'LEFT', 'NEW', 'ALL', 'DAY', 'TODAY', 'OKAY', 'NO', 'ON', 'START', 'AGAIN', 'TODO', 'THEN', 'MESSAGE', 'TIME', 'READ', 'ABOUT', 'AYINDA', 'FREE', 'OLD', 'CHANGE'}
SHOP_DOWN = re.compile(r'\b(?:shop|store|gumroad)\b.*\b(?:open|pani|work|load)\s+(?:avv?a|chey+a|kaa)\w*(?:ledu|le|ledhu)\b|\b(?:shop|store|gumroad)\s+down\b|\b(?:enduku|yenduku|robot)\b.*\bpani\s+chey+a(?:tledu|tle|tledhu|dam ledu)\b', re.I)
SAID = {'nuvvu evaru': '/help', 'nijama': '/sales', 'nijamga': '/sales', 'anni sariga unnaya': '/health'}          # whole sentences no rule can know
_EXACT, _SOUND, _NUMBERS = {}, {}, {}


def sound(word):
    """The word as the ear hears it: letters of one sound are one letter, doubles are single, inner vowels are gone."""
    word = re.sub(r'^y(?=[eai])(?!a[a-z]?$)', '', word.lower())
    for old, new in SOUNDS:
        word = word.replace(old, new)
    word = re.sub(r'(.)\1+', r'\1', word)
    word = re.sub(r'^v(?=[ui]n)', '', word)
    return word


def bones(word):
    heard = sound(word)
    first = {'i': 'e', 'u': 'o'}.get(heard[:1], heard[:1])
    return first + re.sub(r'[aeiouy]', '', heard[1:])


def _tables():
    if not _EXACT:
        for meaning, words in WORDS.items():
            for word in words.split():
                word = word.replace('_', ' ')
                _EXACT.setdefault(sound(word), set()).add(meaning)
                if len(bones(word)) >= 4:
                    _SOUND.setdefault(bones(word), set()).add(meaning)
        import talk_intents
        for number, forms in talk_intents.TELUGU_NUMBERS.items():
            for form in forms:
                _NUMBERS.setdefault(sound(form), number)
    return _EXACT, _SOUND


def meaning(word):
    """The meanings of one word (a set), or None when nobody knows it."""
    exact, by_sound = _tables()
    if sound(word) in exact:
        return exact[sound(word)]
    for ending in ('lu', 'lo', 'ki', 'ni', 'ga', 'la', 'aa', 'a', 'na'):       # "drafts lu", "shoplo", "robotki"
        if len(word) > len(ending) + 2 and word.endswith(ending) and sound(word[:-len(ending)]) in exact:
            return exact[sound(word[:-len(ending)])]
    if bones(word) in by_sound:
        return by_sound[bones(word)]
    if len(sound(word)) >= 7:                                                  # one wrong letter in a long word
        near = [found for known, found in exact.items() if abs(len(known) - len(sound(word))) <= 1 and known[0] == sound(word)[0] and _one_off(known, sound(word))]
        if near and all(found == near[0] for found in near):
            return near[0]
    return None


def _one_off(a, b):
    if len(a) == len(b):
        wrong = [n for n in range(len(a)) if a[n] != b[n]]
        return len(wrong) == 1 or len(wrong) == 2 and wrong[1] == wrong[0] + 1 and a[wrong[0]] == b[wrong[1]] and a[wrong[1]] == b[wrong[0]]
    short, long_ = sorted((a, b), key=len)
    return any(long_[:n] + long_[n + 1:] == short for n in range(len(long_)))


def numbers(words):
    """Digits and spoken numbers up to 999: "rendu vandala nalugu" is 204."""
    _tables()
    out, hundred, last = [], None, None
    for word in words:
        if re.fullmatch(r'#?\d{1,6}', word):
            out.append(int(word.lstrip('#')))
            continue
        value = _NUMBERS.get(sound(word))
        if sound(word) in ('vandala', 'vanda', 'vandalu'):
            hundred, last = (last or 1) * 100, None
            if out and out[-1] == hundred // 100:
                out.pop()
            out.append(hundred)
        elif value is not None:
            if hundred is not None:
                out[-1] = hundred + value
                hundred = None
            else:
                out.append(value)
                last = value
    return out


def tokens(text):
    text = str(text or '').lower().replace("'", '')
    for apart, one in (('you tube', 'youtube'), ('gum road', 'gumroad'), ('web site', 'website'), ('pin terest', 'pinterest'), ('insta gram', 'instagram')):      # an ear writes two words
        text = text.replace(apart, one)
    return re.findall(r'#?\d+|[a-z]+', text)


NOT_MINE = re.compile(r'https?://|t\.me/|[<>@:=`"/]|\d+\s*-\s*\d+', re.I)
OFFICE = re.compile(r'\b(?:theme|room|rooms|office|mute|desk|zoom|dark|light|rename|avatar|sound|music|quiet \d)\b', re.I)


def understand(text):
    """(set of meanings, numbers, share of known words)"""
    words = tokens(text)
    got, known, plain = set(), 0, 0
    joined = {('ee', 'roju'): 'TODAY', ('entha', 'mandi'): 'WHO', ('enta', 'mandi'): 'WHO', ('enta', 'ki'): 'PRICE', ('new', 'year'): 'YEAR', ('naa', 'ok'): 'I', ('go', 'live'): 'GOLIVE'}
    for one, two in zip(words, words[1:]):
        if (one, two) in joined:
            got.add(joined[one, two])
    for word in words:
        if word == 'golive':
            got.add('GOLIVE')
            known += 1
            plain += 1
            continue
        if word.lstrip('#').isdigit() or _NUMBERS and sound(word) in _NUMBERS:
            known += 1
            plain += 1
            continue
        plain += 1
        found = meaning(word)
        if found is None:
            continue
        known += 1
        got |= {m for m in found if m}
        if sound(word) in (sound('ayinda'), sound('ayyinda')):
            got.add('AYINDA')
        if sound(word) in (sound('dorikinda'), sound('dorikaya')):
            got.add('DORIKINDA')
    return got, numbers(words), known / plain if plain else 0


def _question(text):
    """A question never becomes an action: a question mark, a question word or a verb with the asking end."""
    return bool(re.search(r'\?|\b(?:enduku|ela|yela|eppudu|enni|entha|enta|emaina|edaina|evaru|evaraina|enti|emiti|em|emi)\b', text.lower())
                or any(re.search(r'(?:nda|yaa?|nnava|ala|ocha|leda|ledha)$', w) and len(w) > 3 and not w.startswith('vanda') for w in tokens(text)))


def action(text, got, found):
    """The exact command for something that changes, or ''."""
    if _question(text) or 'TODO' in got and 'DO' not in got:
        return ''
    number, wants_off, wants_on = found[0] if found else None, got & {'STOP', 'OFF', 'NO'}, got & {'ON', 'START'}
    done = got & {'DO', 'CHANGE', 'REMOVE', 'TAKEBACK'} or wants_off or wants_on
    if 'YEAR' in got and got & {'OFFER', 'NEW'} and (done or number):
        return f'/newyear yes {number}' if number else '/newyear'
    if 'REFUND' in got and done:
        return f'/refund {number}' if number else '/refund'
    if 'UNLIST' in got or 'REMOVE' in got and got & {'SHOP', 'PRODUCT', 'PACK'} and 'DRAFT' not in got:
        return f'/unlist {number}' if number else '/listed'
    if 'RELIST' in got or 'AGAIN' in got and 'SHOP' in got and got & {'DO'}:
        return f'/relist {number}' if number else '/listed'
    if 'PRICE' in got and done:
        return '/prices'
    for meaning_, on, off in (('CHANNEL', '/channel', '/channel off'), ('VIDEO', '/shorts daily on', '/shorts daily off'), ('YOUTUBE', '/youtube on', '/youtube off'),
                              ('INSTA', '/instagram on', '/instagram off'), ('PINTEREST', '/pinterest', '/pinterest'), ('SAMPLE', '/samples on', '/samples off'),
                              ('SITE', '/site auto on', '/site auto off'), ('LISTING', '/autolist on', '/autolist off')):
        if meaning_ in got and done:
            return off if wants_off else on
    if 'STOP' in got and got & {'PRODUCT', 'NEW'}:
        return '/autolist off'
    if number and {'DRAFT', 'UNDO'} <= got:
        return f'/reject {number}'
    if 'OLD' in got and 'CHANGE' in got:
        return '/undo'
    if got & {'REJECT'} or number and (got & {'NO'} or 'DRAFT' in got and 'REMOVE' in got):
        return f'/reject {number}' if number else '/list'
    if 'APPROVE' in got or 'OKAY' in got and (number or got & {'DRAFT', 'ALL', 'FIRSTONE'} and got & {'DO', 'ALL', 'DRAFT'}):
        return f'/approve {number}' if number and 'FIRSTONE' not in got else '/approve'
    if got & {'UNDO', 'TAKEBACK'}:
        return '/undo'
    if wants_off and not got & {'NO', 'NIGHT'} and not number and got <= {'STOP', 'OFF', 'ROBOT', 'WORK', 'ALL', 'NOW', 'DO', 'YOU', 'SHOP'}:
        return '/pause'
    if (wants_on or 'AGAIN' in got) and got & {'ROBOT', 'AGAIN'} and got <= {'ON', 'START', 'AGAIN', 'ROBOT', 'WORK', 'DO', 'NOW'} and got & {'ON', 'START', 'DO'}:
        return '/resume'
    return ''


def theirs(raw, db_path=None, now=None, products=None):
    """Sentences for which an older part has a better answer than a whole command: the real sales count, a setting, a counted fact."""
    import sales_question
    import talk_intents
    import tg_settings
    if sales_question.asks(raw) and not re.search(r'\b(?:clients?|custom|contra|fiverr|pending)\b', raw, re.I):
        return True
    if tg_settings.parse_setting_request(raw):
        return True
    old = talk_intents.detect(raw)
    if old and old['confidence'] >= .9 and old['command'] == 'next' and (read(raw) or ('', ''))[1] == '/today':
        return True                                       # "em cheyali ippudu" has an answer of its own
    names = {w for w in tokens(raw) if w in ('sell', 'kit', 'upload', 'marketing', 'pins', 'carousel', 'reel', 'blog', 'landing', 'launch', 'faq', 'lint', 'seo', 'versions', 'preflight', 'sale')}
    return bool(names and numbers(tokens(raw)))           # "pack 3 marketing", "sale pack 3 Gumroad"


def read(text):
    """('ask', command) for a question, ('do', command) for something that would change, or None: not for this reader."""
    raw = ' '.join(str(text or '').split())
    if not raw or raw.startswith('/') or len(raw) > 120 or NOT_MINE.search(raw) or OFFICE.search(raw):
        return None
    if SHOP_DOWN.search(raw):
        return 'ask', '/doctor'                           # what is wrong now, not the list of products
    _tables()
    whole = ' '.join(tokens(raw))
    if whole in SAID:
        return 'ask', SAID[whole]
    got, found, share = understand(raw)
    if not got or share < (.5 if got - WEAK else .6) or len(tokens(raw)) > 12:
        return None
    wanted = action(raw, got, found)
    if wanted:
        return 'do', wanted
    number = next((n for n in found if n > 9), None)
    if found and len(found) == 1 and re.search(r'\b(?:enduku|yenduku|why)\b', raw, re.I) and (found[0] > 9 or got & {'PACK', 'PRODUCT', 'SHOP', 'PUT', 'DRAFT', 'LISTING'}):
        return 'ask', f'/why {found[0]}'
    if number is not None and len(found) == 1:
        if 'DRAFT' in got:
            return 'ask', f'/view {number}'
        if 'FILE' in got:
            return 'ask', f'/files {number}'
        if 'COVER' in got:
            return 'ask', f'/covers {number}'
        if got & {'PACK', 'ABOUT'} or not got - {'WHAT', 'THAT'}:
            return 'ask', f'/pack {number}'
    if found and got & {'PACK', 'FILE', 'COVER', 'DRAFT'} and not got & {'READY', 'HOWMANY'}:
        return None                                       # "pack 3 files pampu": the older readers know these forms well
    if got <= {'OKAY', 'THAT', 'DO', 'ON', 'I', 'WHAT', 'NEW', 'ALL', 'NOW', 'EE', 'DAY', 'WHO', 'AGAIN', 'AYINDA', 'HOWMANY', 'LEFT', 'DID', 'TODAY', 'READ'} and not (
            {'TODAY', 'DID'} <= got or {'EE', 'DAY', 'DID'} <= got or {'THAT', 'AYINDA'} <= got or {'I', 'OKAY'} <= got and len(tokens(raw)) > 2):
        return None                                       # nothing in it says what it is about
    for command, need, never in ASKS:
        if need <= got and not never & got:
            return 'ask', command
    return None
