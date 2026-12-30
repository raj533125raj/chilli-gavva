"""phone_cannot.py - questions the robot cannot or may not answer: it says so, and it says who can.

Better one honest "not me" than a sales report under a question about tax. No advice on tax, law, health or money, no guess about the future,
nothing about a buyer, never a password. Only clear words count; everything else goes on to the readers."""
import re

W = r'\b(?:%s)\b'
ANSWERS = (   # (words that must be there, words that must be there too or '', what he reads, the next step)
    (r'otp|password|passcode|pin number|cvv|atm pin|verification code', '', 'Password, OTP, PIN: ivi naaku teliyavu, adaganu kuda. Evaru adigina ivvakandi.\nMarchipothe aa site lo "Forgot password" nokkandi.', 'emi ikkada pampakandi'),
    (r'gst|income tax|tax|itr|tds|pan card|auditor', '', 'Tax gurinchi nenu cheppakudadu, tappu cheppe avakasam undi.\nMee tax person (CA) ki teliyali. Sales lekka kavali ante nenu istanu.', '/sales'),
    (r'lawyer|court|legal|copyright|trademark|police|case', '', 'Law vishayam nenu cheppalenu.\nLawyer ni adagandi. Evaraina mee product meeda complaint pampithe aa message ikkada pettandi, product ni shop nunchi teeyachu.', '/listed'),
    (r'jwaram|noppi|doctor ni|hospital|mandulu|tablet vesuko\w*|bp|sugar', '', 'Arogyam gurinchi naaku teliyadu; doctor ni adagandi 🙏\nShop pani nenu chusukuntanu.', '/away 3 (rest teesukondi)'),
    (r'invest\w*|bitcoin|crypto|shares?|stocks?|mutual funds?|loans?|appu|gold konala', 'cheyala|konala|kavali|ela|lo|konocha|petti\w*|pettala|teesukov\w*', 'Mee dabbu ekkada pettali ani nenu cheppakudadu.\nBank leda SEBI registered advisor ni adagandi.', '/money (mana shop lekka)'),
    (r'account|channel|bot|profile', 'block\w*|ban\w*|suspend\w*|close\w*|delete ayy\w*|poyindi|hack\w*', 'Ayyo. Aa account ni nenu open cheyalenu; mee peru meeda undi.\nAa site lo Help / Support → "appeal" pampandi. Appati varaku robot vere panulu chestundi.', '/accounts'),
    (r'buyers?|customers?|konna vallu', r'peru|phone|number|email|mail|address|evaru|ekkada untaru', 'Buyer details nenu choodanu, daachanu kuda.\nGumroad → Sales page lo meeru matrame chudochu. Vaallaki messages meere pampali.', '/sales'),
    (r'(?:naa|na)\s+phone|sim|phone number', r'poyindi|poyi\w*|marchanu|marchaanu|maarindi|dongili\w*', 'Kotha phone lo ade number tho Telegram login avvandi; nenu ikkade untanu.\nPaata phone poyi unte Telegram → Settings → Devices lo paata daanni teeseyandi.', 'login ayyaka /status'),
    (r'bill|invoice|charge\w*', r'github|cloudflare|vachindi|kattala|pay', 'Robot ki dabbu khaarchu undakudadu.\nBill vachina site lo Billing page chudandi; emi kattakandi, aa page photo ikkada pampandi.', 'photo pampandi'),
    (r'dabbu|money|payout|payment|amount', r'(?:eppudu|yeppudu).*|bank.*|padutundi|raaledu', 'Dabbu Gumroad pampistundi, nenu kaadu; date naaku kanipinchadu.\nGumroad → Payouts page lo date, amount untayi.', 'https://gumroad.com/payouts'),
    (r'repu|vache vaaram|vache nela|next month|ee nela|future|eppudu', r'sale vastunda|sales vastaya|sale vastundi|sampadistam|sampadistanu|ammudu pothundi|entha vastundi|ammudu avutunda', 'Rabothe sales evaru cheppaleru, nenu kuda. Oohinchi cheppanu.\nIppati nijamaina lekka chupinchagalanu.', '/sales'),
    (r'weather|varsham vastunda|cricket|match score|cinema|movie|pm evaru|cm evaru|election|news enti|joke', '', 'Idi naaku teliyadu; nenu mana shop pani matrame chustanu.\nGoogle ni adagandi.', '/help (nenu cheyagaligevi)'),
)
FEAST = ('happy|shubh|subhakankshalu|shubhakankshalu|pandaga|pandagalu|sankranti|sankranthi|bhogi|kanuma|ugadi|diwali|deepavali|dasara|dussehra|holi|ramzan|eid|christmas|new year|vinayaka chavithi|'
         'birthday|ee ?roju|ivala|repu|meeku|neeku|andariki|mana|maa|maaku|kada|ani|ga|undi|naa|na')
FEAST_NAME = re.compile(r'\b(?:pandaga\w*|sankranth?i|bhogi|kanuma|ugadi|diwali|deepavali|dasara|dussehra|holi|ramzan|eid|christmas|new year|vinayaka chavithi|birthday|su?h?ubhakankshalu)\b', re.I)
LIFE = (      # his own day: nothing is changed, he only hears what he can do
    (re.compile(rf'^(?:(?:{FEAST})[\s!.,🎉🙏]*)+$', re.I), FEAST_NAME, 'Subhakankshalu 🎉 Ee roju meeru emi cheyakkarledu.\nShop pani nenu chusukuntanu.', 'emi cheyakkarledu; malli kavali ante /today'),
    (re.compile(r'^(?!.*\b(?:ela|raatri|ratri|night)\b).*\b(?:messages?|disturb|notifications?|cards?)\b', re.I), re.compile(r'\b(?:vadd?h?u|pampaku|pampakandi|raakudadu|cheyaku|cheyakandi)\b', re.I),
     'Sari. Kinda unna line pampithe rendu rojulu roju cards raavu.\nSale, robot aagipovadam, buyer waiting: ivi matrame cheptanu.', '/away 2'),
    (re.compile(r"\b(?:(?:pani )?chey+ale+nu|time ledu|khaa?li ledu|busy ga|oorlo lenu|oori ki|(?:ooru|oori|uru) (?:ki )?(?:vel|pothu|potu)\w*|ooriki|prayanam|rest kavali|alasata|alisipoya\w*)\b", re.I), None,
     'Parledu 🙏 Ee roju meeru emi cheyakkarledu, robot pani aagadu.\nRoju cards kuda vaddante kinda unna line pampandi.', '/away 3'),
)

_ANSWERS = [(re.compile(W % one, re.I), re.compile(W % two, re.I) if two else None, said, nxt) for one, two, said, nxt in ANSWERS]


def answer(text):
    """The honest answer, or None. Commands, links and long texts are not for this list."""
    said = ' '.join(str(text or '').split())
    if not said or said.startswith('/') or len(said) > 160 or '://' in said or re.match(r'(?:buyer|client)\s*:', said, re.I):
        return None
    for one, two, words, nxt in (*LIFE, *_ANSWERS):
        if one.search(said) and (two is None or two.search(said)):
            return f'{words}\nNext: {nxt}'
    return None
