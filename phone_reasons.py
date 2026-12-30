"""phone_reasons.py - every reason the robot can give for something that did not happen, as one plain sentence and one honest time.

say('API timeout leda network ledu') -> 'Shop daari dorakaledu. Tarvata round lo malli adugutanu.'
The first group that fits speaks. tests/test_y3_reasons.py reads the source code: a new reason without a group makes it red.
"""
import re

SOON, TOMORROW, HIM, NEVER = 'Tarvata round lo malli chustanu.', 'Repu malli chestanu.', '', 'Idi vadilesi vere pack teesukuntanu.'
GROUPS = (                                         # (what the code says, what happened, what comes now)
    (r'token ledu|HTTP 401|HTTP 403|permission|access was refused', 'Shop thaalam pani cheyatledu.', 'Idi meere: /gumroad nokkandi.'),
    (r'Price (?:ee darilo maaradu|sari ledu)', 'Price ila maarchakudadu.', 'Meere cheppali: /prices nokkandi.'),
    (r'Shop slow ga undi', 'Shop ippudu slow ga undi.', SOON),
    (r'HTTP 429|rate limit', 'Shop "konchem aagu" ani cheppindi.', SOON),
    (r'timeout|network|HTTP 5\d\d|timed out|connection could not', 'Shop daari dorakaledu.', SOON),
    (r'slots vadesam|daily limit|Daily AI call cap', 'Ee roju lekka ayipoyindi.', TOMORROW),
    (r'OFF leda robot pause|robot pause lo undi|Autolist OFF', 'Robot listing OFF lo undi.', 'ON cheyali ante /autolist on.'),
    (r'success confirm|read-?back|response sari|confirm kaaledu|field ledu|fields? (?:sari )?lev?du|pagination|published=false|public link ledu|record save|ETag|file_url|'
     r'result robot malli|list chadavaledu|response could not be read', 'Shop answer sariga raaledu, pettano ledo telusukovali.', SOON),
    (r'Product id|Store draft|Listed record|Listed paid parent|Paid parent|parent required', 'Shop lo aa product dorakaledu.', SOON),
    (r'private data|nested files|symlink|Private listing profile buyer|amounts|amount', 'File lo bayataki vellakudanidi kanipinchindi, anduke aapanu.', NEVER),
    (r'(?i:cover|image|preview|picture)|upload part', 'Product photo sariga raaledu.', 'Kotha photo chesi repu malli chestanu.'),
    (r'Title safety|title same|Title pack lo|Title:|named like|too long|title', 'Product peru sariga ledu, leda inko product ki ade undi.', 'Peru marchi repu malli chestanu.'),
    (r'tags?\b|Categories|Taxonomy|search tags|Tag 2-20', 'Vethike maatalu sariga levu.', 'Marchi repu malli chestanu.'),
    (r'Launch offer|Offer codes|offer profile', 'Taggimpu code sariga raaledu.', SOON),
    (r'[Bb]undle|member', 'Packs kalipina set lo okati ready ga ledu.', TOMORROW),
    (r'[Ss]ample|Full version', 'Free sample sariga ledu.', TOMORROW),
    (r'NOT FOR SALE|not_for_sale|hold lo undi|^held|Owner hold', 'Idi ammakudadu ani pakkana pettam.', NEVER),
    (r'Council malli no|Checker did not pass|council_rejected|Low score', 'AI team ki idi nachaledu.', NEVER),
    (r'no reply from the model|AI (?:reply|kosam|down)|waiting_ai|AI provider', 'AI ippudu answer ivvatledu.', SOON),
    (r'encryption|disk full|archive|encrypted|database', 'Files daachukovadam aagindi.', SOON),
    (r'text files tho match|promises|Promises|truth|Truth|have only|not in the files|proof from the files', 'Page lo cheppinadi file lo ledu.', 'Sari chesi repu malli chestanu.'),
    (r'SELLABLE|[Bb]uyer[ -](?:check|ready|ZIP)|quality|READY|ready kavali|no longer ready|Ready pack ledu|ready pack ledu|kotha pack ledu|Pack ledu', 'Buyer ki ivvadaniki inka ready kaaledu.',
     'Baagu chestunna; repu malli chustanu.'),
    (r'already try ayyindi|2 sarlu fail', 'Ee roju ki try chesesanu.', TOMORROW),
    (r'maarindi|malli check cheyali', 'Madhyalo file maarindi.', SOON),
    (r'[Ll]isting (?:fields|copy|text|request|profile)|text sari|[Pp]rofile|price_cents|Pack files|files purthi|Upload f|Pack number|API URL|Upload|Create draft', 'Product details purthi ga levu.',
     'Purthi chesi repu malli chestanu.'),
    (r'inka run|jaragaledu|not started|madhyalo aagindi|before it finished', 'Aa pani vantu inka raaledu.', SOON),
    (r'needs_fix|rebuild|damaged file|retry|failed|fail|Unsupported|feasibility|cheyyalemu|build cheyyaledu', 'File tayaru cheyadam lo tappu vachindi.', 'Malli chestunna; repu chudandi.'),
    (r'required (?:file|Python module)|setup problem|could not (?:load|finish)|check failed|unexpected type|value could not|workflow', 'Robot lopala oka pani aagindi.', SOON),
)
_GROUPS = [(re.compile(pattern), what, then) for pattern, what, then in GROUPS]
UNKNOWN = ('Oka pani aagindi, karanam robot rasukundi.', SOON)


def group(reason):
    """(what happened, what comes now) or None when nobody has written a sentence for this reason."""
    text = str(reason or '').strip()
    return next(((what, then) for pattern, what, then in _GROUPS if text and pattern.search(text)), None)


def say(reason):
    return ' '.join(part for part in group(reason) or UNKNOWN if part)
