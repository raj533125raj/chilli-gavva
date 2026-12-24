"""U5-B: the short message for one partner place, and its single reminder. Pure text, nothing is sent from here.

Rules: 60-90 words; the real page by name and one true detail read on it; ONE offer and ONE link; no praise, no pushing,
no money, no numbers of buyers. Title and detail of each site are in partners_list.json.
"""
import re

# id -> (what it is, what the reader does with it)
OFFERS = {
    'debt-payoff-calculator': ('a free debt payoff calculator', 'It runs smallest-first and highest-rate-first with the same numbers and shows both dates.'),
    'sinking-fund-calculator': ('a free sinking fund calculator', 'People enter a yearly bill and its month, and see what to put aside until then.'),
    'rent-and-bills-split': ('a free rent and bills split tool', 'It shares the costs of a home equally or by income.'),
    'savings-goal-date': ('a free savings goal date tool', 'It shows the month in which a goal is reached at a steady amount.'),
    'invoice-due-date': ('a free invoice due date tool', 'It gives the exact due day and writes three friendly reminder texts.'),
    'invoice-late-fee': ('a free invoice late fee tool', 'It does the sum for a late payment and nothing more.'),
    'freelance-hourly-rate': ('a free hourly rate tool for freelancers', 'It starts with the income someone needs and counts unpaid hours too.'),
    'budget-50-30-20': ('a free 50/30/20 budget tool', 'It turns one monthly income into three simple groups.'),
    'resume-keyword-match': ('a free resume keyword match tool', 'It shows which words of a job ad are missing in a resume.'),
    'study-hours-planner': ('a free study hours planner', 'It turns an exam date and a topic list into hours for each day.'),
    'study-timetable-maker': ('a free study timetable maker', 'It spreads the subjects evenly over the free hours of a week.'),
    'calendar-2027-maker': ('a free 2027 calendar maker', 'It prints the year or one month, starting on Sunday or Monday.'),
    'calendar-2027': ('a free printable 2027 calendar', 'It is one page in A4 and US Letter, for a wall or a binder.'),
    'monthly-budget': ('a free one-page monthly budget sheet', 'It has room for the plan and for what was really spent.'),
    'habit-grid': ('a free one-page habit grid', 'One line for each habit and one box for each day of the month.'),
    'week-planner': ('a free one-page week planner', 'It has a box for each day and one for things that can wait.'),
    'debt-payoff-chart': ('a free debt payoff chart to colour in', 'Each step on the page stands for a small part of the balance.'),
    '52-week-savings-chart': ('a free 52-week savings chart', 'It is one page with a box for every week of the year.'),
    'bill-list': ('a free one-page bill list', 'It keeps names, due days and a paid tick in one place.'),
    'job-application-list': ('a free one-page job application list', 'It has one line for each application, with a follow-up date.'),
    'study-timetable': ('a free printable study timetable', 'It is one page for a full week in A4 and US Letter.'),
    'goal-page': ('a free one-page goal sheet', 'It splits one goal into small steps with dates.'),
    'cleaning-list': ('a free printable cleaning list', 'It puts the small daily, weekly and monthly jobs on one page.'),
    'packing-list': ('a free printable packing list', 'It is one page with tick boxes and empty lines.'),
    'pack-165': ('our budget bundle', 'It puts four budget packs into one download.'),
    'pack-17': ('our home maintenance budget spreadsheet', 'It is made for the yearly upkeep of a home.'),
    'pack-56': ('our job kit with a tracker, a cover letter and a resume', 'The files are plain and easy to edit.'),
    'pack-13': ('our invoice tracker for freelancers', 'It keeps every invoice in one list and shows the overdue ones.'),
    'pack-15': ('our stock and order tracker for small shops', 'It keeps stock and orders in one file and marks what runs low.'),
    'pack-223': ('our set-aside tracker for freelancers', 'It keeps payments received and the part put aside in one file.'),
    'pack-16': ('our textbook cost tracker for students', 'It lists courses, books and what they cost.'),
    'pack-167': ('our student bundle', 'It puts three student packs into one download.'),
}
# What a group gets when a free page is not online: the first pack that is in the shop.
PACK_FOR = {'budget': ('pack-165', 'pack-17'), 'jobs': ('pack-56',), 'business': ('pack-13', 'pack-15'), 'students': ('pack-167', 'pack-16')}

# Seven wordings in every shared pool. The place number, written with base 7 digits, chooses one of each (a polynomial code),
# so two places have at most two of the five pool sentences in common, plus the line that says what the offer does.
WHO = ('I run Chilli Gavva, a small shop for printable planners and spreadsheets.',
       'My small shop, Chilli Gavva, makes planners and simple spreadsheets.',
       'I make simple planners and spreadsheets at a small shop called Chilli Gavva.',
       'Chilli Gavva is my small shop for planners, printables and spreadsheets.',
       'I am writing from Chilli Gavva, a small planner and spreadsheet shop.',
       'My shop is called Chilli Gavva, and it makes plain planners and spreadsheets.',
       'I look after Chilli Gavva, a small online shop for planners and spreadsheets.')
GIVE = {
    'free': ('We have {what} that you may link to.', 'You are welcome to link to {what} from us.', 'We made {what}, and your readers can use it.',
             'Maybe {what} fits next to it.', 'I would like to suggest {what} for that page.', 'Your readers may find {what} from us useful there.',
             'For readers who want to try it at once, we have {what}.'),
    'try': ('I would like to send you {what}, the full pack, free to test.', 'You can have {what} free of charge and look at it calmly.',
            'May I send you a free full copy of {what}?', 'If you want to test {what}, I will send the full files free.',
            'I can give you {what} as a free test copy.', 'Would you like to try {what}? The full copy is free for you.',
            'For a closer look, I can send you {what} free.'),
    'share': ('You could earn a share when readers buy {what} through your own link.', 'We offer partners a share of each sale of {what}.',
              'With your own partner link you would get a share of sales of {what}.', 'Partners who recommend {what} get a share of each sale.',
              'If you recommend {what} with your own link, you get a share.', 'There is a partner share for {what}, if that interests you.',
              'You can get your own partner link for {what}.')}
OPEN_PAGE = {
    'free': ('No sign-up is needed.', 'It opens without an account.', 'Nobody has to leave an address.', 'There is nothing to sign up for.', 'It works without a sign-up.',
             'The page asks for no account.', 'It is open to everybody, without a form.'),
    'try': ('You decide freely if you write about it.', 'There is no duty to write about it.', 'An honest no is fine as well.', 'You owe us nothing for it.',
            'Please say openly what does not work.', 'If you write about it, please mention that the copy was free.', 'What you say about it is up to you.'),
    'share': ('Partners tell their readers that it is a partner link.', 'We only ask for an open note about the partner link.', 'Our rules are short: no spam, and an open note about the link.',
              'The link has to be marked as a partner link.', 'Please tell readers openly that it is a partner link.', 'An open word to your readers about the link is part of it.',
              'We want readers to know that it is a partner link.')}
END = ('If it does not fit, simply ignore this note.', 'If it is not for you, no answer is needed.', 'A short yes or no is enough.',
       'Questions are welcome, and so is a no.', 'If you have your own rules for suggestions, I will follow them.',
       'Thank you for reading this far.', 'Tell me if you need another format.')
BYE = ('Kind regards,', 'Kind wishes,', 'Many thanks,', 'Friendly greetings,', 'With kind regards,', 'Thank you,', 'Warm regards,')
BANNED = re.compile(r'\b(love|amazing|awesome|fantastic|incredible|best|huge fan|great (?:blog|site|article)|guarantee\w*|limited time|hurry|act now|last chance|5[- ]star|five[- ]star)\b', re.I)
LOW, HIGH = 60, 90


def words(text):
    """Words a person reads: the link does not count."""
    return len(re.findall(r"[^\s]*\w[^\s]*", re.sub(r'https?://\S+', '', text)))


def sentences(text):
    """The message in sentences, without greeting, link and name (for the test of similar messages)."""
    body = re.sub(r'https?://\S+', '', text)
    lines = [l.strip() for l in body.splitlines() if l.strip()]
    return [s for l in lines for s in re.split(r'(?<=[.!?])\s+(?=[A-Z])', l) if s]


def short_title(title, limit=9):
    """The page's own title; a long one ends at its first natural break, never in the middle of a phrase."""
    title = ' '.join(str(title).split())
    if len(title.split()) <= limit:
        return title
    for mark in (' | ', ' – ', ' — ', ' - ', ': ', ' ('):
        head = title.split(mark)[0]
        if 2 <= len(head.split()) <= limit + 3:
            return head
    return title


def offer_for(row, offer='', kind=''):
    offer = offer or row['offer']
    kind = kind or row.get('kind') or ('try' if offer.startswith('pack-') else 'free')
    if offer.startswith('pack-') and kind == 'free':
        kind = 'try'
    if not offer.startswith('pack-'):
        kind = 'free'
    return offer, kind


def first_line(row):
    form = ('Your page "{t}" {d}.', 'I read your page "{t}". It {d}.', 'On your site I read "{t}", which {d}.')[int(row['n']) % 3]
    return form.format(t=short_title(row['page_title']), d=str(row['detail']).strip().rstrip('.'))


def message(row, link, offer='', kind=''):
    """The full text to copy. The same place always gets the same words (chosen by its permanent number)."""
    offer, kind = offer_for(row, offer, kind)
    what, does = OFFERS[offer]
    i = int(row['n']) - 1
    a, b, c = i % 7, i // 7 % 7, i // 49 % 7
    who, give, free, end, bye = (pool[(a + b * t + c * t * t) % 7] for t, pool in enumerate((WHO, GIVE[kind], OPEN_PAGE[kind], END, BYE), 1))
    give = give.format(what=what)
    found = []
    for last in ([free, end], [end], [free], []):
        for middle in ([give, does], [give]):
            text = (f"Hello {row['site']} team,\n\n{first_line(row)} {who}\n\n" + ' '.join(middle) + f'\n{link}\n\n'
                    + (' '.join(last) + '\n\n' if last else '') + bye + '\nChilli Gavva')
            if LOW <= words(text) <= HIGH:
                found.append(text)
    if not found:
        raise ValueError(f"message for {row['site']} is not {LOW}-{HIGH} words")
    return found[0]


def subject(row, offer='', kind=''):
    offer, kind = offer_for(row, offer, kind)
    what = re.sub(r'^(a|our) ', '', OFFERS[offer][0])
    return {'free': 'Suggestion for your page: ', 'try': 'Test copy: ', 'share': 'Partner link: '}[kind] + what


def reminder(row, link, offer='', kind=''):
    """The one reminder after 7 days: short, and it says that no other one follows."""
    offer, _kind = offer_for(row, offer, kind)
    last = ('This is my only reminder.', 'I will not write again about it.', 'After this note I will not ask again.')[int(row['n']) % 3]
    return (f"Hello {row['site']} team,\n\nLast week I wrote about {OFFERS[offer][0]} for your page \"{short_title(row['page_title'])}\". "
            f"Here is the link once more:\n{link}\n\n{last} A short no is fine too.\n\nKind regards,\nChilli Gavva")
