"""U5-K: a reply draft for each kind of answer a partner place may send. Pure text; the owner copies and sends it.

kind_of(text) -> the kind; draft(kind, row, link, db_path) -> (English reply, short Tenglish note for the owner).
"""
import re

# First match wins, so the narrow kinds stand before the wide ones ("yes, how much does it cost?" is about the price).
KINDS = (
    ('no', r"\bno,? thank|\bnot interested|\bunsubscribe|\bdo not (?:contact|write)|\bdon'?t (?:contact|write)|\bstop (?:writing|contact)|"
           r"\bnot (?:a|the right) fit|\bwe (?:do not|don'?t) accept|\b(?:have to|must|will) (?:pass|decline)|^\s*(?:no|nope)\b(?! problem)"),
    ('paid_place', r'\bsponsor\w*|\bmedia kit|\brate card|\badvertis\w+|\bpaid (?:post|link|placement|mention)|\bour (?:fee|rates?)\b|\binsertion fee'),
    ('swap', r'\bswap\b|\bexchange\b|\blink back|\breciprocal|\bin return\b|\bcross[- ]promot\w+'),
    ('logo', r'\blogo\b|\bcustom\w*|\bwhite[- ]label|\bour (?:own )?(?:brand\w*|colou?rs)\b|\bpersonali[sz]ed?\b'),
    ('article', r'\bguest (?:post|article|blog)|\bwrite (?:an?|the) (?:article|post|piece)|\bcontribut\w+'),
    ('terms', r'\baffiliate|\bcommission|\bpercent\w*|\bpartner (?:link|share|program\w*)|\bhow do i earn|\bpay ?outs?\b'),
    ('price', r'\bhow much|\bprice\w*|\bcosts?\b|\bis it free|\bwhat do you charge'),
    ('sample', r'\bsample|\bfree copy|\btest copy|\bsend (?:it|me|us|the)\b|\bfull (?:pack|copy)|\btry it|\btake a look|\bhave a look'),
    ('who', r'\bwho are you|\babout you|\bwhere (?:are you|did you (?:find|get))|\bhow did you (?:find|get)|\bare you a (?:bot|person|real)'),
    ('problem', r'\b(?:link|page|file|download) (?:is |does |did )?(?:not|n.t|broken|dead)|\bdoesn.t (?:open|work|load)|\bbroken\b|\berror\b|\bcan ?not open|\bcan.t open'),
    ('later', r'\blater\b|\bnext (?:month|week|year|quarter)|\bbusy\b|\bin (?:january|february|march|april)|\bget back to you|\bafter the holidays'),
    ('yes', r'\byes\b|\bsure\b|\bhappy to|\badded\b|\bwill (?:add|include|link)|\bsounds good|\bwe can add|\bgladly\b|\binterested\b|\bof course'),
)
RULES = tuple((name, re.compile(pattern, re.I)) for name, pattern in KINDS)


def kind_of(text):
    text = ' '.join(str(text or '').replace('’', "'").split())
    return next((name for name, rx in RULES if rx.search(text)), 'unclear')


TEXTS = {
    'yes': ('Thank you, that helps. This is the link to use:\n{link}\n\nThe page may be described in your own words. If you want a picture for it, I can send one in the '
            'size you need. Could you tell me when it is online? Then I will make sure that the address stays the same.',
            'Vaallu OK annaru. Link pettaka /partners listed {n} <page link> pampandi.'),
    'price': ('Thank you for asking. The current price is on the product page, so that you always see the right one:\n{link}\n\nFor your test you pay nothing. '
              'If you want to look at the files first, I will send you a free full copy. The free tools and printables on our site stay free for your readers.',
              'Price page lo undi, message lo amount raayoddu.'),
    'sample': ('With pleasure. I will send you a link that makes the full pack free for you. It works once and is only for you.\n\nPlease look at it calmly. '
               'If something is unclear or does not work, I would like to hear that too. You decide freely if you write about it, and if you do, please mention that the copy was free.',
               'Mundu free link cheyandi: Gumroad → Checkout → Discounts → New discount → ee okka product, 100, Limit quantity 1. Aa link kuda pampandi.'),
    'article': ('Yes, I can. I have three finished articles that you may print as they are:\n1. How to plan for bills that come once a year\n2. A job search list that takes ten minutes a week\n'
                '3. Planning a study week that leaves room for life\n\nTell me which one fits, and I will send the text. It has one link to a free page, and you may shorten it. '
                'I will not offer the same article to a second site.',
                'Article text: docs/U5-GUEST-ARTICLES.md. Okka article okka site ki matrame.'),
    'no': ('Thank you for the clear answer. I will not write again. I wish you a good year.',
           'Ee place ki malli emi pampakandi. Robot kuda gurthu cheyadu.'),
    'who': ('Fair question. Chilli Gavva is a small shop for printable planners and spreadsheets, run from India. We use software to prepare the files, and a person answers this mail. '
            'I found your page through a normal web search for the topic and read it before I wrote. You can see everything we make here:\n{link}',
            'Nijam matrame cheppandi; mee peru raayala vadda anedi mee ishtam.'),
    'swap': ('Thank you for the idea. We do not trade links, because our readers should only see pages that help them. If you have a page that fits one of our guides, send it to me. '
             'I will read it and link to it when it is useful, without asking for a link from you.',
             'Link marpidi Google rules ki manchidi kaadu, anduke mariyada ga vaddu antunnam.'),
    'logo': ('That may be possible. To give you a clear answer I need four things: which file you like, what should change (name, colours, logo, texts), how many people will use it, '
             'and the day you need it. The logo must be your own. Then I will tell you what we can do and by when. Nothing is agreed before you say yes to that.',
             'Idi custom order: valla answer vachaka aa details lead ki pampandi.'),
    'paid_place': ('Thank you for the details. We do not pay for links or posts at the moment. If you think the free page helps your readers, you may link to it at any time without asking. '
                   'If not, that is completely fine.',
                   'Dabbu adigaru. Mana rule: links ki dabbu ivvam.'),
    'terms': ('Thank you for your interest. {share} You get your own link, and the shop counts a sale when a reader buys through it within thirty days. '
              'A refunded sale does not count. Two rules matter to us: tell your readers that it is a partner link, and promise nothing that the files do not do.{signup}',
              '{share_note}'),
    'problem': ('Thank you for telling me, and sorry for the trouble. Could you write which device and which program you used, and what you saw? I will check the page and the file today and send you a '
                'working version. The address was:\n{link}',
                'Mundu aa link meere open chesi chudandi; tarvata /question <Pack number> <problem> pampandi.'),
    'later': ('Of course, there is no hurry. I will not send reminders. Whenever it suits you, the link is here:\n{link}\n\nIf you need another size or a picture for the page, just answer this mail.',
              'Vaalle tarvata raastaru; meeru malli adagoddu.'),
    'unclear': ('Thank you for your answer. I want to be sure that I understand you correctly: would you like the link for your page, a free copy to test, or something else? '
                'One word is enough, and a no is fine as well.',
                'Vaalla maata clear ga ledu, anduke okka chinna question.'),
}


def draft(kind, row, link, db_path=None):
    import partners
    text, note = TEXTS[kind]
    link = link or ''
    share = signup = ''
    if kind == 'terms':
        value, page = partners.percent(db_path), partners.signup_link(db_path)
        share = f'Partners get {value} percent of what a buyer pays for our packs.' if value else 'I will send you the exact share before you decide anything.'
        signup = f'\n\nYou can sign up here:\n{page}' if page else ''
        note = ('Share meere cheppinde vadanu.' if value else 'Mundu share decide cheyandi: /partners share <1-75>.')
    body = text.format(link=link, share=share, signup=signup)
    return f"Hello,\n\n{body}\n\nKind regards,\nChilli Gavva", note.format(n=row['n'])
