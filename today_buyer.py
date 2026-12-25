"""V5 endless list: a buyer wrote. Which kind of message it is, a ready English answer to copy, and what the owner does. Nothing is sent by the robot.

No promise about money: a refund is his own choice in Gumroad, the rule on the page decides. No case is answered with a made-up fact."""
import re

KINDS = {                                                                  # key: (words, what it is, answer in English, what he does)
    'refund': (r'refund|money back|return my|cancel (?:my )?(?:order|purchase)', 'Dabbu venakki adugutunnaru',
               'Hello! Thank you for writing. I am sorry the file was not right for you. I am looking at your order now and will answer you today.',
               'Gumroad → Sales → aa order → Refund meere nokkali. Mee rule chusi ivvala vaddaa ani meere cheppandi.'),
    'open': (r"can(?:'|no)?t open|cannot open|won'?t open|not opening|corrupt|blank file|does(?:n't| not) work", 'File teravatledu',
             'Hello! I am sorry about that. Which file is it, and do you open it on a phone or a computer? Please unzip the download first: on a phone tap the file, on a computer right-click and choose Extract. If it still does not open, tell me the file name and I will check it today.',
             'Vaallu cheppina file peru ikkada pampandi; nenu file chustanu.'),
    'missing': (r'did(?:n\'t| not) (?:get|receive)|no (?:email|download)|where is my (?:file|order|download)|lost (?:the )?link', 'File raaledu antunnaru',
                'Hello! Your download link is in the e-mail receipt from Gumroad. Please look in the spam folder too. If you cannot find it, tell me and I will send the receipt again.',
                'Gumroad → Sales → aa order → "Resend receipt" nokkandi.'),
    'custom': (r'custom|can you (?:make|build|create|change)|personali[sz]e|special order|quote', 'Custom pani adugutunnaru',
               'Hello! Thank you for asking. Please tell me in your own words what the file should do, who will use it, and which program you have. I will answer with a numbered list before anything starts.',
               'Vaalla message motham ila pampandi: /order (message ikkada paste)'),
    'use': (r'how (?:do|can|to)|where do i|instructions|formula|edit the', 'Ela vadalo adugutunnaru',
            'Hello! Thank you for your message. Please open the START HERE file first, the steps are there in order. Which step are you at? Tell me and I will explain it.',
            'Vaallu ye step daggara aagaro ikkada pampandi.'),
    'rights': (r'commercial|resell|resale|licen[cs]e|share with|print shop', 'Vadukune hakku adugutunnaru',
               'Hello! Thank you for asking first. The license text in your download says what is allowed. Please tell me what you would like to do and I will check it for you.',
               'License file lo unnade cheppandi; kottaga emi oppukokandi.'),
    'thanks': (r'thank|love (?:it|this)|great|awesome|perfect', 'Thanks cheptunnaru 🎉',
               'Thank you so much for telling me! It means a lot. If you wish, an honest rating on the product page helps other people decide.',
               'Paina unna answer pampithe chalu, inkemi vaddu. Vaalla maatalu vaallani adagakunda ekkada pettakandi.')}
_HIS = {'refund': r'(?:buyer|customer|konna vaallu|evaro)?.*\b(?:refund|dabbu venakki|money back)\b.*\b(?:adigaru|adugutunnaru|adigadu|adigindi|kavali anta|antunnaru)\b',
        'missing': r'.*\b(?:file|link|download)\b.*\braaledu\b.*\b(?:anta|antunnaru|annaru)\b', 'open': r'.*\bfile\b.*\b(?:teravatledu|open avvatledu)\b.*',
        'custom': r'.*\bcustom\b.*\b(?:adigaru|adugutunnaru|kavali anta)\b.*', 'thanks': r'(?:buyer|customer)\b.*\b(?:thanks|baagundi)\b.*'}
_PASTED = re.compile(r'(?:buyer|customer)\s*(?:message|mail|annaru|said|wrote)?\s*[:\-]\s*(.{8,1500})', re.I | re.S)


def kind(text):
    """Order matters: money first, thanks last (a "thank you, but it does not open" is no thanks)."""
    low = str(text or '').lower().replace('’', "'")
    return next((key for key, row in KINDS.items() if re.search(r'\b(?:' + row[0] + r')', low)), '')


def find(raw):
    """The kind for 'buyer: <pasted message>' or for his own sentence; '' = not about a buyer."""
    pasted = _PASTED.fullmatch(str(raw or '').strip())
    if pasted:
        return kind(pasted[1]) or 'other'
    line = ' '.join(str(raw or '').lower().split())
    return next((key for key, words in _HIS.items() if re.fullmatch(words, line)), '') if len(line) <= 120 else ''


def answer(raw):
    """(what it is and what he does, English text to copy or '') or None."""
    key = find(raw)
    if not key:
        return None
    if key == 'other':
        return 'Ee message enti ante naaku kachitam ga teliyadu.\nDabbu, date, promise emi ivvakandi.\nNext: /question 1 pakkana aa message paste cheyandi (1 = Pack number).', ''
    _words, what, english, todo = KINDS[key]
    return f'{what}. Paina answer copy chesi vaallaki pampandi.\n{todo}\nNext: pampaka /today', english


FIRST_SALE = (                                                             # the first sale day, from the message to the thank-you
    ('Modati sale! 🎉 Mundu nijam ga chudandi.', 'Gumroad → Sales lo aa order undali. Test order aithe lekka kaadu.', 'https://gumroad.com/customers'),
    ('Buyer ki file vellinda?', 'Aa order meeda nokkandi: "Resend receipt" button unte file vellindi. Emi nokkakkarledu.', 'https://gumroad.com/customers'),
    ('Thank-you pampala?', 'Meeru mundu message pampakkarledu. Vaallu rasthe "buyer: ..." ani ikkada paste cheyandi; answer nene rasi istanu.', ''),
    ('Dabbu eppudu?', 'Gumroad → Payouts lo date untundi. Adi vaallu pampistaru, nenu kaadu.', 'https://gumroad.com/payouts'),
    ('Ippudu emi marchakandi.', 'Price, peru, photos ade unchandi. Ekkada nunchi vacharo telisthe /money lo untundi.', ''))


def first_sale(n=1):
    n = min(max(1, n), len(FIRST_SALE))
    title, what, link = FIRST_SALE[n - 1]
    return f'{n}/{len(FIRST_SALE)} {title}\n{what}' + (f'\n{link}' if link else '') + '\nNext: ' + (f'/today sale {n + 1}' if n < len(FIRST_SALE) else '/today')
