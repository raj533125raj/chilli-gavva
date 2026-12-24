"""U4-F-2, H-2 and I: words the owner can paste: Facebook page and posts, LinkedIn posts, invitations, answers to comments.

Rules: nothing invented (no reviews, numbers of buyers, prices), no promise, no pushing. {site} and {channel} are filled in when they
really exist; a text whose place does not exist is left out. An answer says only what is true for every product, and otherwise
points to the product page.
"""
import re

FACEBOOK = [('Page name', 'Chilli Gavva Planners'), ('Category', 'Digital creator'),
            ('Bio', 'Planners, budget sheets and lists. One page, one idea at a time.'),
            ('About', 'We make small planners, budget sheets and lists you can print or fill in on a screen. Here you see how a page is used, line by line. '
                      'The entries in our examples are made up. Nothing here is financial, tax or legal advice.')]
FACEBOOK_POSTS = [
    'What is the first thing you write on a new week page? For many people it is the thing they moved from last week.',
    'Yearly bills feel big because they come all at once. Write down the yearly cost, divide it by twelve, and look at the small number instead.',
    'A habit page with two habits gets filled in. A habit page with twelve habits gets forgotten. Start with two.',
    'Small test for tonight: write down every bill you can remember, with its day. The one you forgot is the one worth finding.',
    'We put a few pages to print on our site, free, no sign-up: week planner, bill list, habit grid, study timetable. {site}',
    'Sunday reset in three steps: empty your head onto paper, pick three things, give each one a day.',
    'If you are looking for work: one line for each application. Company, role, day you sent it, day you ask again. That is the whole system.',
    'Exam coming up? Write the date first and count the weeks back. Leave the last week free for repeating.',
    'Paper or phone for your lists? Which one lasted longer than a month for you?',
    'Running a small shop? List the hours of one normal week, the unpaid ones too. Then look at your rate again.',
    'Cleaning in small pieces: a few ticks a day, one bigger job a week. We made a page for it, free to print. {site}',
    'One debt, twenty boxes. Every time a twentieth is paid, colour one. It is only a chart, but you see where you are.',
    'A missed day in a habit tracker is one empty box. Nothing else. Go on with the next one.',
    'We show one small planning idea a day in our Telegram channel. If that is useful to you: {channel}']
LINKEDIN = [
    'A job search needs one simple tool: a list with five columns.\n\nCompany. Role. Day sent. Day to ask again. Status.\n\nIt does not make applications better. '
    'It stops the moment when someone calls and you have to guess which role it is about.\n\nWhat do you write down when you apply?',
    'Before you change your resume for a job, read the ad once with a pen.\n\nMark the tasks, not the adjectives. Then check: where in your resume does someone see that you have done this task?\n\n'
    'If you have done it and it is missing, add it. If you have not done it, leave it out.',
    'Three stories cover a surprising number of interview questions:\n\n1. A problem you solved\n2. A day that went wrong, and what you did\n3. A time you worked with someone difficult\n\n'
    'Write each one in five lines. Real ones only. Then you can listen to the question instead of searching for words.',
    'A small habit for a long job search: decide the follow-up day at the moment you send the application.\n\nNot "soon". A date.\n\nOn that day you write two polite sentences or you close the line. Both are fine.',
    'We made a one-page list for job applications: company, role, follow-up day, status. It is free to print, no e-mail needed.\n\n{site}\n\nIf a column is missing for your field, tell me which one.']
INVITES = [
    ('Telugu', 'Hi andariki 🙂 Budget, planner, checklist pages gurinchi oka chinna Telegram channel start chesam. Rojuki oka idea matrame. Nachithe join avvandi: {channel}'),
    ('Telugu', 'Free ga print cheskune week planner, bill list, habit page ikkada unnayi. Sign-up emi ledu: {site}'),
    ('Telugu', 'Exams unna pillalaki: oka page study timetable. Free, print chesi vadandi: {site}'),
    ('Telugu', 'Kotha year ki oka page goal sheet chesam. Oka goal, nalugu chinna steps. Free: {site}'),
    ('Hindi', 'Namaste 🙂 Humne planner aur budget pages ka ek chhota Telegram channel shuru kiya hai. Din mein sirf ek idea. Pasand aaye to join karein: {channel}'),
    ('Hindi', 'Ghar ke bills ek page par: har bill ek baar, har mahine ek tick. Free hai, print kar lijiye: {site}'),
    ('Hindi', 'Naukri dhoondh rahe hain? Har application ki ek line: company, role, follow-up ka din. Free page yahan hai: {site}'),
    ('English', 'Hi all, we started a small Telegram channel with one planning idea a day: budgets, study weeks, simple lists. Join if it is useful to you: {channel}'),
    ('English', 'A few free pages to print: week planner, bill list, habit grid, study timetable. No sign-up: {site}'),
    ('English', 'If anyone is counting study weeks right now: here is a one-page timetable, free to print: {site}')]
GROUPS = [('Family, friends groups', 'okkasari, mee maatallo'), ('Apartment / colony group', 'bill list, cleaning list; mundu admin ni adagandi'),
          ('Students, parents group', 'study timetable matrame'), ('Job search group', 'application list matrame; promotion allow aithe'),
          ('Small business / freelancers group', 'group rules lo links allow aithe matrame')]
# (words that find it, likely comment, answer)
ANSWERS = [
    ('link where', 'Where is the link?', 'It is on our profile page, the first link there.'),
    ('link click', 'The link in the description does not work', 'Links under short videos cannot be tapped, sorry. The one on our profile page can.'),
    ('free', 'Is it free?', 'The pages marked "free page" are free to print. The bigger files have their price on the product page.'),
    ('price much cost', 'How much is it?', 'The price is on the product page, always the current one.'),
    ('sheets google', 'Does it work in Google Sheets?', 'It depends on the file. The product page says which programs are supported. Tell me which one you mean and I will look it up.'),
    ('excel', 'Does it work in Excel?', 'If it is a spreadsheet file (.xlsx): yes, that is an Excel file. The product page lists what is inside.'),
    ('phone mobile', 'Can I use it on my phone?', 'You can open the pages on a phone. Typing into a big sheet is easier on a computer or tablet.'),
    ('print size paper a4 letter', 'Which paper size?', 'The free pages come as A4 and US Letter. Print them at 100 percent.'),
    ('app', 'Which app is this?', 'No app, it is a normal sheet or a page to print. The video only shows it faster than real life.'),
    ('sign email account', 'Do I need to sign up?', 'Not for the free pages. Open, print, done.'),
    ('real numbers data', 'Are these your real numbers?', 'No, all entries in the videos are made up to show the idea.'),
    ('ai fake generated', 'Is this AI?', 'We use AI help while making things, and the page in the video is a real file. The handwriting is drawn by our own program.'),
    ('handwriting font', 'What font is that handwriting?', 'It is not a font, our program draws it line by line.'),
    ('refund return', 'Can I get a refund?', 'Please look at the refund note on the product page. If a file does not open, write to us through the shop and we will help.'),
    ('open download broken', 'My file does not open', 'Sorry about that. Please write to us through the shop message with the file name, so we can check that exact file.'),
    ('sell resell license', 'Can I resell this?', 'No, the files are for your own use. The licence note is in the download.'),
    ('share friend family', 'Can I share it with a friend?', 'Please send them the link to the free page, then they get the newest one.'),
    ('language telugu hindi', 'Is there a version in my language?', 'Right now the pages are in English. Which language would you like?'),
    ('change edit customize', 'Can I change the categories?', 'In a sheet you can type over the names. A PDF page is for printing and writing by hand.'),
    ('tutorial how use', 'How do I use it?', 'Start with one line today. The instructions are in the download.'),
    ('music sound', 'Why is there no sound?', 'We keep the videos quiet on purpose, so you can watch anywhere.'),
    ('fast slow', 'Too fast!', 'Thanks, noted. You can hold the video to pause it.'),
    ('mistake wrong sum error', 'The total is wrong', 'Thanks for looking closely. Which second of the video? I will check it.'),
    ('debt advice', 'Which debt should I pay first?', 'I cannot give advice for your case. The free calculator shows both common orders with your own numbers.'),
    ('tax', 'Can I use it for taxes?', 'It helps you keep records in one place. It is not tax advice, so please check with someone who knows your rules.'),
    ('guarantee work really', 'Does this really work?', 'It is only a page. It helps you see things in one place, the doing is still yours.'),
    ('time minutes long', 'How long does it take each day?', 'That depends on you. One line is enough for most days.'),
    ('start late', 'Is it too late to start?', 'No. Start on the row of today and leave the others empty.'),
    ('new next request', 'Can you make one for ...?', 'Good idea, thank you. What are the three things it must have?'),
    ('calendar 2027', 'Do you have a 2027 calendar?', 'Yes, a free one-page calendar for 2027 is on our site.'),
    ('student study', 'Is there something for students?', 'Yes, a free study timetable for the week. The link is on our profile.'),
    ('job resume', 'Do you have something for job search?', 'Yes, a free list for your applications: company, role, follow-up day, status.'),
    ('small business invoice', 'I have a small shop, which one fits?', 'Tell me what you want to keep track of and I will say if we have it.'),
    ('love nice great thanks', 'Love this!', 'Thank you! Which page would you fill in first?'),
    ('bot spam', 'Is this a bot?', 'A small shop with a lot of automation, and a person who reads the comments.'),
    ('scam trust safe', 'Is this a scam?', 'Fair question. Try a free page first, it needs no account and no e-mail.'),
    ('useless boring rude', 'This is useless', 'Fair enough, not every page is for everyone. What do you use instead?'),
    ('stupid rude paper pen', 'Just use a blank paper', 'A blank paper works well too. Some people like the lines already there.'),
    ('copy stole', 'You copied this', 'We draw our pages ourselves. If you see something that looks like yours, please send us the link and we will look at it.'),
    ('insult rude swear', '(insult)', '(Answer iyyakandi. Hide leda Block nokkandi.)')]


def places(db_path=None):
    """{'site': address or '', 'channel': address or ''}"""
    import public_channel
    import selltest_site
    import social_week
    site = selltest_site.base_url(db_path).rstrip('/') + '/printables/?utm_source={from_}&utm_medium=social&utm_campaign=post' if social_week.site_live(db_path) else ''
    return {'site': site, 'channel': public_channel.link(db_path)}


def filled(text, db_path=None, source='facebook'):
    """The text with its link, or '' when that place does not exist (yet)."""
    found = places(db_path)
    for name in re.findall(r'\{(site|channel)\}', text):
        if not found[name]:
            return ''
        text = text.replace('{' + name + '}', found[name].replace('{from_}', source))
    return text


def answers(words='', db_path=None):
    """All (question, answer) pairs, or the best ones for a comment."""
    import social_week
    live = social_week.site_live(db_path)
    rows = [r for r in ANSWERS if live or not re.search(r'\bfree\b|our site', r[2])]
    want = set(re.findall(r'[a-z0-9]{2,}', words.lower())) - {'the', 'is', 'it', 'this', 'do', 'does', 'can', 'you', 'to', 'in', 'my', 'for', 'and'}
    if not words:
        return [r[1:] for r in rows]
    scored = [(len(want & set(r[0].split())) * 2 + len(want & set(re.findall(r'[a-z0-9]{2,}', r[1].lower()))), -n, r[1:]) for n, r in enumerate(rows)]
    return [r for score, _n, r in sorted(scored, reverse=True)[:1] if score]


def problems():
    """[(text, what is wrong)] for every public text."""
    import cowork_gate
    import sell_ready
    every = [t for _n, t in FACEBOOK] + FACEBOOK_POSTS + LINKEDIN + [t for lang, t in INVITES if lang == 'English'] + [a for _w, _q, a in ANSWERS[:-1]]
    out = []
    for text in every:
        plain = re.sub(r'\{\w+\}', '', text)
        bad = [p for s in re.split(r'(?<=[.!?:])\s+|\n+', plain) if s.strip() for p in cowork_gate.sentence_problems(s)]
        out += [(text[:60], b) for b in bad + (['money'] if sell_ready.check_money_text(plain) else [])]
    return out
