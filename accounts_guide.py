"""V5-C: accounts, one by one, best first. The robot only explains; every login, password, code, bank and tax box is filled in by the
owner on the site itself.

guide(key)            why, what must lie next to him, the steps with exact links and words to paste, the pages we read
tasks(db, now)        the ONE account that is open now, as a task for the card (today_tasks); the next one comes after "done" or "never"
/accounts (tg_today)  the list; /accounts youtube puts another one first
"""
import json
import re

import gumroad_autolist as auto

KEY = 'accounts_guide'          # {'done': {key: day}, 'first': key, 'note': {key: text}}
READ = '24 December 2026'
PRIVATE = 'Password, code, bank, tax: aa site lo matrame rayandi. Ikkada eppudu pampakandi.'
SHOP = 'Chilli Gavva Planners'
ABOUT = 'Printable planners, trackers and spreadsheets for home, study and small shops. Clear pages, simple steps, nothing to install.'
CONTRA_TEXT = ('I build custom spreadsheets, resumes and printable planners.\n\nYou tell me what you need in your own words. I answer with a numbered list of what I '
               'understood and at most five questions. After your yes I build the file and check it against that list.\n\nGood for: orders and stock of a small shop, '
               'lessons and payments, rent, a budget, log books, a clean resume with a cover letter.\n\nI use my own software, which was made with AI help. If you want '
               'work without any AI, please tell me first.')


ONLY_THERE = 'Password, code, bank, tax: aa site lo matrame rayandi, ikkada kaadu.'
_SECRET = re.compile(r'\b(?:login|sign up|bank|tax|ID photo|code|phone number|payment|wallet|password)\b', re.I)


def s(say, minutes, copy='', link='', taps=(), paste='', nxt='', picture=''):
    """One step; where a password, code, bank or tax box comes, the step itself says where it belongs."""
    import today_tasks
    if _SECRET.search(say + ' ' + ' '.join(taps)) and 'matrame' not in say:
        lines = say.split('\n')
        say = '\n'.join(lines[:2] + [' '.join(lines[2:] + [ONLY_THERE])])
    return today_tasks.step(say, copy, link, taps, minutes, paste=paste, nxt=nxt, picture=picture)


ORDER = ('kdp', 'contra', 'youtube', 'notion', 'gplay', 'facebook', 'linkedin', 'fabrica', 'kofi', 'behance')         # Pinterest has its own task: the robot checks each of its four steps
NAMES = {'kdp': 'Amazon KDP (paper books)', 'contra': 'Contra (custom orders)', 'youtube': 'YouTube channel', 'notion': 'Notion marketplace',
         'gplay': 'Google Play Books', 'pinterest': 'Pinterest', 'facebook': 'Facebook page', 'linkedin': 'LinkedIn page',
         'fabrica': 'Creative Fabrica', 'kofi': 'Ko-fi', 'behance': 'Behance'}
VALUE = {'kdp': 3.8, 'contra': 3.6, 'youtube': 2.4, 'notion': 1.8, 'gplay': 1.5, 'facebook': 1.4, 'linkedin': 1.3, 'fabrica': 1.2, 'kofi': 1.1, 'behance': 1.0}
WHY = {'kdp': '20 books ready ga unnayi. Account unte ne upload cheyagalam.',
       'contra': 'Evaraina "naaku file chesi pettandi" ani adigite ikkada order istaru.',
       'youtube': 'Ready videos ki oka chotu. Free.',
       'notion': 'Notion vade vallu templates ikkade vethukutaru.',
       'gplay': 'Rendo book shop. India nunchi e-book matrame ammochu.',
       'facebook': 'Mana posts ki oka chotu; mee sontha profile vere ga untundi.',
       'linkedin': 'Chinna shops, udyogam vethikevallu ikkada untaru.',
       'fabrica': 'Printables kosam ne vache pedda market. Vaallu chusi avunu leda kaadu antaru.',
       'kofi': 'Inko chinna store. India ki dabbu vastundo mundu chudali.',
       'behance': 'Mana photos ni design vaallu chustaru. Idi chupinchadaniki, ammadaniki kaadu.'}
NEED = {'kdp': 'laptop, ID card, bank passbook, PAN, phone',
        'contra': 'Gmail, oka photo leda logo, bank details',
        'youtube': 'Gmail, phone',
        'notion': 'laptop, Notion login',
        'gplay': 'Gmail, bank details, PAN',
        'facebook': 'mee Facebook login, logo photo',
        'linkedin': 'laptop, mee LinkedIn login, logo photo',
        'fabrica': 'Gmail, mana store address',
        'kofi': 'Gmail, PayPal unte adi',
        'behance': 'Gmail, 3 product photos'}
SOURCES = {'kdp': ('kdp.amazon.com/en_US/help/topic/G200620010', 'kdp.amazon.com/en_US/help/topic/G201274690'),
           'contra': ('contra.com/faq/independents/services', 'contra.com/policies/terms'),
           'youtube': ('support.google.com/youtube/answer/1646861', 'support.google.com/youtube/answer/9722880'),
           'notion': ('notion.com/help/selling-on-marketplace', 'notion.com/help/template-gallery-guidelines-and-terms'),
           'facebook': ('messenger.com/help/104002523024878',),
           'linkedin': ('linkedin.com/help/linkedin/answer/a543852',),
           'fabrica': ('help.creativefabrica.com/hc/en-us/articles/360015099500-How-can-I-open-a-store', 'creativefabrica.com/the-artistry/designer-stories/how-to-open-a-store-on-creative-fabrica/'),
           'kofi': ('help.ko-fi.com/hc/en-us/articles/360009712917-Ko-fi-Shop-Sell-digital-physical-products',),
           'behance': ('behance.net/blog/sell-downloadable-assets-on-behance',),
           'gplay': ('support.google.com/books/partner/answer/3250840', 'support.google.com/books/partner/table/6052428'),
           'pinterest': ('help.pinterest.com/en/business/article/claim-your-website',)}


def _steps(key):
    if key == 'kdp':
        return [
            s('Laptop lo kdp.amazon.com teravandi → Sign up.\nAmazon account undi ante ade login saripotundi.', 3, link='https://kdp.amazon.com', taps=('Sign up', 'Create your Amazon account')),
            s('Paina mee peru → Your Account → Your Identity.\nBank lo unna peru laage rayandi; pen name ikkada kaadu.\nID photo leda selfie adagochu.', 5, link='https://kdp.amazon.com/account',
              taps=('Your Account', 'Your Identity')),
            s('Getting Paid teravandi → Add a bank account nokkandi.\nPeru bank passbook lo unnatte undali, lekapothe payment tirigi potundi.', 5, link='https://kdp.amazon.com/account', taps=('Your Account', 'Getting Paid', 'Add a bank account')),
            s('Tax Information → Complete Tax Profile nokkandi. Nijam ga unnade rayandi.\nDoubt unte aapi, mee tax person ni adagandi; nenu tax salaha ivvanu.', 8, link='https://kdp.amazon.com/account',
              taps=('Your Account', 'Tax Information', 'Complete Tax Profile')),
            s('Your Account lo moodu bhagalu "complete" ani unnaya chudandi.\nBank check ki konni rojulu pattochu; adi tappu kaadu.', 2, link='https://kdp.amazon.com/account', taps=('Your Account', 'Complete'))]
    if key == 'contra':
        return [
            s('contra.com teravandi → Sign up → freelancer (independent) enchukondi.\nGmail tho login cheyochu.', 3, link='https://contra.com', taps=('Sign up', "I'm a freelancer")),
            s('Edit profile teravandi. Paina text ni About lo paste cheyandi.\nPeru: mee peru leda ' + SHOP + '.', 3, copy=CONTRA_TEXT, taps=('Profile', 'Edit profile', 'About')),
            s('Services → Add service. Paina title, text paste cheyandi.\nPrice meere rayandi. Paina picture kuda pettandi.', 6, copy='@gig', taps=('Services', 'Add service', 'Publish'), picture='gig'),
            s('Wallet teravandi: mee desham lo bank ki pampagalara chudandi.\nIndia gurinchi list lo undi, kani mee bank ki pani chestundo nenu check cheyaledu.', 4, taps=('Wallet', 'Add payout account')),
            s('Mee profile page address copy cheyandi (browser paina).\nAdi vasthe mana website lo kuda "Made for you" page modalavutundi.', 1, paste='/order link {}',
              nxt='/link rasi, pakkana aa address paste chesi pampandi.')]
    if key == 'youtube':
        return [
            s('youtube.com teravandi, mee Gmail tho login ayyara chudandi.', 1, link='https://www.youtube.com', taps=('Sign in',)),
            s('youtube.com/channel_switcher teravandi → Create a channel nokkandi.\nIlaa chesthe mee sontha Gmail peru kanipinchadu.', 2, copy=SHOP, link='https://www.youtube.com/channel_switcher', taps=('Create a channel', 'Name', 'Create channel')),
            s('YouTube Studio → Customization → Description lo paina text paste cheyandi → Publish.', 3, copy=ABOUT, link='https://studio.youtube.com', taps=('Customization', 'Description', 'Publish')),
            s('Studio → Settings → Channel → Feature eligibility → Verify phone number.\nCode ni YouTube lo matrame rayandi.', 3, link='https://studio.youtube.com', taps=('Settings', 'Channel', 'Feature eligibility', 'Verify phone number'))]
    if key == 'notion':
        import notion_shelf
        page = notion_shelf.page('student')
        return [
            s('Mundu mana Notion pack ni mee Notion lo okkasari import cheyali.\nNotion → Settings → Import → pack ZIP. HOW_TO_IMPORT file lo steps unnayi.', 10, link='https://www.notion.so', taps=('Settings', 'Import', 'ZIP file')),
            s('Page → Share → Publish → "Duplicate as template" ON.\nPage lo links anni ade page lopala undali.', 3, taps=('Share', 'Publish', 'Duplicate as template')),
            s('Profile teravandi. Photo, chinna bio pettandi.\nPhone number, address rayakandi.', 3, copy=ABOUT, link='https://app.notion.com/profile'),
            s('Templates → Start a New Template. Paina text paste cheyandi.\nIndia nunchi direct payment ledu; "Sell with" lo mana store link pettali.', 8, copy=f"{page['title']}\n\n{page['short']}\n\n{page['full']}",
              link='https://app.notion.com/profile/templates', taps=('Start a New Template', 'Paid template', 'Sell with', 'Submit for review'))]
    if key == 'gplay':
        return [
            s('play.google.com/books/publish → Get started nokkandi. Desham India, mee peru, address rayandi.\nPublisher name lo paina peru paste cheyandi.', 4, copy=SHOP, link='https://play.google.com/books/publish', taps=('Get started', 'Country: India', 'Publisher name')),
            s('Payment Center → Add a Payment Profile nokkandi.\nPeru, address, bank details meere rayandi.', 6, link='https://play.google.com/books/publish', taps=('Payment Center', 'Add a Payment Profile')),
            s('Tax information adigite nijam rayandi. Doubt unte tax person ni adagandi.\nIdi lekapothe dollar sales dabbu Google aaputundi.', 6, link='https://play.google.com/books/publish', taps=('Payment Center', 'Payment profile', 'Tax information')),
            s('Account ready. Book pettadam ippude vaddu; files ready ayyaka nene adugutanu.', 1)]
    if key == 'facebook':
        return [
            s('Facebook app → Menu → Pages → Create nokkandi.\nRendu rakalu chupisthe Public page ane daanni nokkandi, adi andariki kanipistundi.', 2, link='https://www.facebook.com/pages/create', taps=('Menu', 'Pages', 'Create', 'Public page')),
            s('Page name lo paina peru paste cheyandi.\nCategory lo "Shopping & retail" ani vethiki enchukondi. Tarvata marchochu.', 2, copy=SHOP, taps=('Page name', 'Category', 'Create Page')),
            s('Bio lo paina text paste cheyandi.\nPhone number, WhatsApp adigite Skip nokkandi.', 2, copy=ABOUT, taps=('Bio', 'Skip', 'Done'))]
    if key == 'linkedin':
        return [
            s('Laptop lo linkedin.com teravandi → For Business → Create a Company Page → Company.\nPhone app lo ee button undakapovachu.', 2, link='https://www.linkedin.com/company/setup/new/', taps=('For Business', 'Create a Company Page', 'Company')),
            s('Name lo paina peru paste cheyandi. Size: chinnadi enchukondi.\nCompany e-mail kavali ani adigite aapeyandi; adi mana daggara ledu.', 3, copy=SHOP, taps=('Name', 'Organization size', 'Organization type', 'Create page')),
            s('About lo paina text paste cheyandi → Save.\nUdyogulu, clients gurinchi emi rayakandi; nijam ga unnade rayali.', 2, copy=ABOUT, taps=('Edit page', 'About', 'Save'))]
    if key == 'fabrica':
        return [
            s('creativefabrica.com teravandi → Sign up. Idi free account.\nCard details adigite aapeyandi, ivvakkarledu.', 3, link='https://www.creativefabrica.com', taps=('Sign up',)),
            s('My Account → "Turn my account into a Designer Account" nokkandi.\nAkkada mana store address adugutaru; adi mee daggara undi, pettandi.', 3, link='https://www.creativefabrica.com/my-account/', taps=('My Account', 'Turn my account into a Designer Account')),
            s('Enduku ammali ani adigite paina text paste cheyandi → Submit.\nStore meede ani chupinchamani adagochu; vaallu cheppinatte cheyandi.', 3, copy=ABOUT, taps=('Designer Request', 'Submit')),
            s('Answer e-mail lo vastundi. Kaadu ante 2 nelala tarvata malli adagochu.\nEmi files pettakandi; avunu vachaka nene chepta.', 1)]
    if key == 'kofi':
        return [
            s('ko-fi.com teravandi → Sign up. Idi free ga istaru.\nPeru lo paina peru paste cheyandi.', 3, copy=SHOP, link='https://ko-fi.com', taps=('Sign up', 'Name')),
            s('Settings → Payment lo PayPal leda Stripe adugutundi. Password, bank details akkada matrame rayandi.\nIndia ki dabbu vastundo nenu check cheyaledu; kudarakapothe ikkade aapeyandi.', 4, taps=('Settings', 'Payment', 'Connect PayPal')),
            s('Page lo About lo paina text paste cheyandi.\nProducts ippude pettakandi; dabbu daari pani chesaka matrame.', 2, copy=ABOUT, taps=('Edit page', 'About', 'Save'))]
    if key == 'behance':
        return [
            s('behance.net teravandi → Sign up. Gmail tho cheyochu.\nPeru lo paina peru paste cheyandi.', 3, copy=SHOP, link='https://www.behance.net', taps=('Sign up', 'Name')),
            s('Create a Project → 3 product photos pettandi → Publish.\nMana photos matrame. "Attach Files" muttukokandi, adi ammadaniki.', 5, taps=('Create a Project', 'Image', 'Publish'), picture='gig')]
    raise KeyError(key)


def guide(key):
    return dict(key=key, name=NAMES[key], why=WHY[key], need=NEED[key], steps=_steps(key), sources=SOURCES[key], read=READ)


def gig_text():
    import gig_pages
    gig = gig_pages.GIGS[0]
    return gig['title'] + '\n\n' + gig['description']


def picture(name):
    """A ready picture for one step ('' = none)."""
    import gig_pages
    found = sorted(gig_pages.FOLDER.glob('*sheet*.jpg')) + sorted(gig_pages.FOLDER.glob('*spread*.jpg')) + sorted(gig_pages.FOLDER.glob('*.jpg')) if name == 'gig' else []
    return str(found[0]) if found else ''


def state(db_path=None):
    row = auto.get(KEY, {}, db_path)
    return row if isinstance(row, dict) else {}


def _save(db_path, **fields):
    auto.put(KEY, dict(state(db_path), **fields), db_path)


def finished(key, db_path=None):
    if key == 'pinterest':
        import tg_pinterest
        return all(done for _name, done in tg_pinterest.progress(db_path))
    if key == 'kdp':
        import kdp_desk
        if any(r.get('uploaded_at') for r in kdp_desk.rows(db_path).values()):
            return True                                     # a book is with Amazon: the account works
    return key in (state(db_path).get('done') or {})


def mark(key, db_path=None, now=None, done=True):
    if key not in ORDER:
        return False
    rows = dict(state(db_path).get('done') or {})
    if done:
        rows[key] = auto.local_day(now)
    else:
        rows.pop(key, None)
    _save(db_path, done=rows, first='' if state(db_path).get('first') == key else state(db_path).get('first', ''))
    return True


def choose(key, db_path=None):
    """The owner wants this account first."""
    if key not in ORDER:
        return False
    _save(db_path, first=key)
    return True


def tasks(db_path=None, now=None):
    """[finished accounts..., the one open account]. "Never" lives in today_card."""
    import today_card
    import today_tasks
    never = today_card.never(db_path)
    first = state(db_path).get('first')
    out, open_one = [], None
    for key in sorted(ORDER, key=lambda k: (k != first, ORDER.index(k))):
        name = 'account:' + key
        if finished(key, db_path):
            out.append(today_tasks.task(name, NAMES[key], VALUE[key], [], done=True))
        elif name not in never and open_one is None:
            steps = _steps(key)
            head = f"{WHY[key]}\nIvi mee pakkana pettukondi: {NEED[key]}.\n"
            steps[0] = dict(steps[0], say=head + steps[0]['say'].split('\n')[0] + ' ' + ONLY_THERE)
            for row in steps:
                if row['copy'] == '@gig':
                    row.update(copy=gig_text(), picture=picture('gig'))
            open_one = today_tasks.task(name, 'Account: ' + NAMES[key], VALUE[key] + (1 if key == first else 0), steps, finish='Account done ' + key, group='account')
    return out + ([open_one] if open_one else [])


def list_text(db_path=None):
    """At most 5 lines for /accounts."""
    never = __import__('today_card').never(db_path)
    marks = []
    for key in ('pinterest',) + ORDER:
        mark_ = '✅' if finished(key, db_path) else '🚫' if 'account:' + key in never else '⬜'
        marks.append(f'{mark_} {NAMES[key]}')
    return ('Accounts, okkokkati ga:\n' + ' · '.join(marks[:6]) + '\n' + ' · '.join(marks[6:]) + '\n' + PRIVATE
            + '\nNext: /today (leda okati mundu kavali ante: /accounts youtube)')


if __name__ == '__main__':
    print(json.dumps({k: guide(k) for k in ORDER}, ensure_ascii=False, indent=1))
