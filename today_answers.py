"""V5-J-1: the questions the owner asks most, answered from what is saved right now: one true sentence, one reason or number, one next tap.
A thing nobody counted is said to be unknown. tg_today asks answer(text) only for a sentence that is one of these questions."""
import datetime as dt
import re

import gumroad_autolist as auto

UNKNOWN = 'teliyadu (inka evaru lekka pettaledu)'


def _count(sql, db, args=()):
    try:
        with auto.connect(db) as conn:
            return conn.execute(sql, args).fetchone()[0]
    except Exception:
        return None


def _span(now, days):
    day = dt.date.fromisoformat(auto.local_day(now))
    return (day - dt.timedelta(days=days - 1)).isoformat(), day.isoformat()


def _say(first, second='', nxt='/today'):
    return '\n'.join([x for x in (first, second) if x] + ['Next: ' + nxt])


def pending(db, now, home):
    import auto_approve
    n = len(auto_approve.split_waiting(db)[0])
    return _say(f'{n} drafts mee OK kosam unnayi.' if n else 'Mee OK kosam drafts emi levu ✅', '', '/list' if n else '/today')


def waiting(db, now, home):
    import today_card
    rows = today_card.open_tasks(db, now, home)
    return _say(f'{len(rows)} panulu unnayi. Modatidi: {rows[0]["words"]}.' if rows else 'Mee kosam pani emi ledu ✅')


def sales(db, now, home, days=0):
    import money_card
    if not days:
        import sales_question
        return sales_question.reply(db, now)['text']
    n = money_card.sales(*_span(now, days), db)['count']
    when = 'Ee roju' if days == 1 else f'Ee {days} rojullo'
    return _say(f'{when} sales: {n}.' if n is not None else f'{when} sales {UNKNOWN}.', '', '/money')


def visitors(db, now, home, days=7):
    import money_card
    n = money_card.visitors(*_span(now, days), db)[0]
    if n is None:
        return _say(f'Enta mandi chusaro {UNKNOWN}.', 'Gumroad → Analytics lo number undi; adi ikkada pampochu.', '/keep 0 views 83 (mee number rayandi)')
    return _say(f'Ee {days} rojullo {n} sarlu mana pages chusaru.', '', '/money')


def why_no_sales(db, now, home):
    import money_card
    import sales_question
    import weekly_score
    if sales_question.real_sales(db):
        return sales_question.reply(db, now)['text']
    seen = money_card.visitors(*_span(now, 7), db)[0]
    first = f'Ee vaaram {seen} sarlu matrame chusaru; chusevaallu takkuva unte sale raadu.' if seen is not None and seen < 100 else \
        f'Ee vaaram {seen} sarlu chusaru kani konaledu.' if seen is not None else 'Enta mandi chusaro lekka ledu, kabatti kachitanga cheppalenu.'
    words, _where = weekly_score.blocker(db, now, None)
    return _say(first, f'Ippudu addu undedi: {words}.' if words else 'Setup lo pedda addu kanipinchatledu; janam ni teesukuravali.', '/today')


def money_when(db, now, home):
    import sales_question
    n = sales_question.real_sales(db)
    if not n:
        import weekly_score
        if not weekly_score._has_sales_data(db):
            return _say('Gumroad sales robot inka chadavaledu, kabatti dabbu gurinchi teliyadu.', 'Gumroad → Payouts page lo date, amount untayi.', 'https://gumroad.com/payouts')
        return _say('Inka sale avvaledu, kabatti vachhe dabbu ledu.', 'Sale ayyaka Gumroad mee bank ki pampistundi; date Gumroad → Payouts lo untundi.')
    return _say(f'{n} sales ayyayi. Dabbu Gumroad pampistundi, nenu kaadu.', 'Eppudu vastundo Gumroad → Payouts page lo chudandi.', 'https://gumroad.com/payouts')


def listed(db, now, home):
    import tg_listed
    n = len(tg_listed.listed_ids(db))
    return _say(f'Store lo {n} products unnayi.', f'Ee roju kothaga {auto.listed_today(db, now)} pettanu.', '/listed')


def why_not_listed(db, now, home):
    import ready_queue
    why = ready_queue.why_not_listed(db, now)
    return _say(f'Ee roju kotha product pettaledu: {why}.' if why else f'Ee roju {auto.listed_today(db, now)} products pettanu ✅', '', '/autolist status')


def running(db, now, home):
    import cycle_safety
    import guardrails
    import message_diet
    if not guardrails.automation_allowed(db):
        return _say('Robot aagi undi (pause).', 'Malli nadavali ante kinda command.', '/resume')
    if cycle_safety.paused(db):
        return _say('Robot nadustundi kani save avvatledu, anduke kotha panulu aapanu.', '', '/health')
    card = message_diet.last_card(db)
    seen = ''
    if card:
        when = dt.datetime.fromisoformat(card[1]).astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))
        seen = f'Chivari card {when:%d %b %H:%M} ki pampanu.'
    return _say('Robot ON lo undi; ee reply kuda ade ichindi ✅', seen, '/health')


def did_today(db, now, home):
    day = auto.local_day(now)
    built = _count("SELECT COUNT(*) FROM product_builds WHERE substr(ts,1,10)=?", db, (day,))
    parts = [f'store lo {auto.listed_today(db, now)} products pettanu']
    if built is not None:
        parts.append(f'{built} packs tayaru chesanu')
    return _say('Ee roju ' + ', '.join(parts) + '.', '', '/more')


def packs(db, now, home):
    import ready_queue
    try:
        counts = ready_queue.counts(db, home, now)
        n = counts.get('ready') if isinstance(counts, dict) else counts[0]
    except Exception:
        n = None
    return _say(f'Store ki vellataniki {n} packs ready ga unnayi.' if n is not None else 'Ready packs lekka ippudu raaledu.', '', '/packs')


def website(db, now, home):
    import site_health
    state = site_health.saved(db).get('state')
    return _say('Website online undi ✅') if state == 'live' else _say(
        'Website inka online ledu.' if state else 'Website online undo ledo robot inka chudaledu.', 'Okka switch veyali, 2 nimishalu.', '/setup site')


def channel(db, now, home):
    import public_channel
    name = public_channel.username(db)
    return _say(f'Channel connect ayyindi ✅ {name}', '', '/channel status') if name else _say('Channel inka connect avvaledu.', '', '/setup channel')


def pinterest(db, now, home):
    import tg_pinterest
    steps = tg_pinterest.progress(db)
    done = sum(bool(ok) for _n, ok in steps)
    return _say(f'Pinterest {done}/{len(steps)} steps ayyayi' + (' ✅' if done == len(steps) else '.'), '', '/pinterest start' if done < len(steps) else '/today')


def books(db, now, home):
    import kdp_desk
    rows = [r for r in kdp_desk.rows(db).values() if r.get('uploaded_at')]
    left = kdp_desk.left_this_week(db, now)
    return _say(f'Amazon ki {len(rows)} books pettaru.', f'Ee vaaram inka {left} pettochu.', '/books' if rows else '/accounts kdp')


def orders(db, now, home):
    import order_desk
    rows = [r for r in order_desk.every(db) if r['state'] in ('open', 'building', 'ready')]
    return _say(f'{len(rows)} client orders nadustunnayi.' if rows else 'Client orders ippudu emi levu.', '', '/orders' if rows else '/order (message vasthe ikkada paste cheyandi)')


def partners(db, now, home):
    import partners as desk
    rows = desk.log(db).values()
    sent, back = sum(bool(r['sent_day']) for r in rows), sum(bool(r['answer_day']) for r in rows)
    return _say(f'{sent} messages pampincharu, {back} answers vachayi.' if sent else 'Partners ki inka message pampaledu.', '', '/partners')


def reviews(db, now, home):
    import review_start
    rows = review_start.rows(db)
    n = len(rows)
    return _say(f'Free copies ichina products: {n}.' if n else 'Ratings kosam inka evariki free copy ivvaledu.', 'Ratings nenu rayanu, konna vaallu matrame rayali.', '/reviews')


def refund(db, now, home):
    import refund_choice
    want = refund_choice.state(db).get('want')
    return _say(f'Refund rule: {want if want == "no" else str(want) + " rojulu"}.' if want else 'Refund rule inka enchukoledu.', '', '/refund')


def errors(db, now, home):
    import guardrails
    import robot_health
    try:
        score = robot_health.snapshot(db, now)['score']
    except Exception:
        score = None
    first = f'Robot health {score}/100.' if score is not None else 'Robot health lekka ippudu raaledu.'
    return _say(first, '' if guardrails.automation_allowed(db) else 'Robot pause lo undi.', '/doctor')


def accounts(db, now, home):
    import accounts_guide
    keys = ('pinterest',) + accounts_guide.ORDER
    done = [accounts_guide.NAMES[k].split(' (')[0] for k in keys if accounts_guide.finished(k, db)]
    return _say(f'{len(done)}/{len(keys)} accounts ayyayi' + (': ' + ', '.join(done) if done else '') + '.', '', '/accounts')


def my_time(db, now, home):
    import today_week
    minutes, count, _names = today_week.work(db, now)
    return _say(f'Ee 7 rojullo {count} panulu, daadapu {minutes} nimishalu (naa lekka).' if count else 'Ee 7 rojullo card nunchi panulu avvaledu.', '', '/today week')


def switches(db, now, home):
    import golive
    rows = golive.states(db)
    on = sum(r['state'] == 'on' if isinstance(r, dict) else r[-1] == 'on' for r in rows)
    return _say(f'{on}/{len(rows)} switches ON lo unnayi.', '', '/golive')


def is_safe(db, now, home):
    return _say('Dabbu, bank, password nenu muttukonu. Price mee OK lekunda marchanu.',
                'Rojuki 3 products matrame marustanu, 2 kothavi matrame pedatanu.', '/undo (chivari pani venakki)')


def newyear(db, now, home):
    import newyear_offer
    if newyear_offer.active(db, now):
        return _say('New Year code ippudu nadustondi ✅', '', '/newyear')
    yes = newyear_offer.state(db).get('percent')
    return _say('New Year code ki mee avunu undi, rojulu vachaka modalavutundi.' if yes else 'New Year code ippudu ledu.', '', '/newyear')


def videos(db, now, home):
    n = _count("SELECT COUNT(*) FROM shorts_sent WHERE state='sent'", db)
    w = _count("SELECT COUNT(*) FROM social_week WHERE state IN ('sent','done')", db)
    if n is None and w is None:
        return _say('Videos inka emi pampaledu.', '', '/shorts')
    return _say(f'{(n or 0) + (w or 0)} videos ee chat ki vachayi.', '', '/shorts')


def best(db, now, home):
    import money_card
    import tg_listed
    found = money_card.sales(*_span(now, 30), db)
    top = found['best']
    if found['count'] is None:
        return _say(f'Edi ekkuva ammindo {UNKNOWN}.', '', '/money')
    if not top:
        return _say('30 rojullo sale avvaledu, kabatti best product cheppalenu.', '', '/money')
    title = next((r.get('title') for r in tg_listed.listed_rows(db) if r.get('id') == top[0]), '') if hasattr(tg_listed, 'listed_rows') else ''
    return _say(f'Ekkuva ammindi Pack #{top[0]} {title}: {top[1]} sales.', '', '/money')


def off(what, nxt):
    return lambda db, now, home: _say(what, '', nxt)


Q = lambda *texts: texts  # noqa: E731
# (function, questions as he writes them). A question matches when its words are the same after norm(); 60+ in all.
QUESTIONS = [
    (pending, Q('pending enni', 'pending entha', 'drafts enni pending', 'naa ok kosam emi unnayi')),
    (waiting, Q('naa pani emi migilindi', 'inka enni panulu', 'nenu emi cheyali inka', 'migilina panulu enni')),
    (lambda d, n, h: sales(d, n, h, 1), Q('ee roju sale ayyinda', 'ivala sale ayyinda', 'ee roju emaina ammudu ayyinda')),
    (lambda d, n, h: sales(d, n, h, 7), Q('ee vaaram sales enni', 'vaaram lo enni ammudayyayi')),
    (lambda d, n, h: sales(d, n, h, 30), Q('ee nela sales enni', 'nela lo enni ammudayyayi')),
    (visitors, Q('enta mandi chusaru', 'evaraina chustunnara', 'visitors enta mandi', 'views enni')),
    (why_no_sales, Q('enduku sales levu', 'sales enduku levu', 'enduku evaru konatledu', 'sale enduku avvatledu', 'why no sales')),
    (money_when, Q('dabbu eppudu vastundi', 'money eppudu vastundi', 'naa dabbu eppudu', 'bank ki dabbu eppudu')),
    (listed, Q('store lo enni unnayi', 'enni products unnayi', 'enni products live')),
    (why_not_listed, Q('kotha product enduku pettaledu', 'listing enduku avvaledu', 'ee roju product pettava')),
    (running, Q('robot nadustonda', 'robot pani chestonda', 'robot on lo unda', 'is it running', 'bathike unnava')),
    (did_today, Q('ee roju emi chesav', 'ivala emi chesav', 'robot emi chesindi')),
    (packs, Q('packs enni ready', 'enni packs ready', 'ready packs enni')),
    (website, Q('website unda', 'website online unda', 'site live unda', 'mana website pani chestonda')),
    (channel, Q('channel connect ayyinda', 'channel unda', 'telegram channel ready na')),
    (pinterest, Q('pinterest ayyinda', 'pinterest ekkada varaku', 'pinterest pani chestonda')),
    (books, Q('amazon books enni', 'amazon lo enni pettamu', 'books ekkada varaku')),
    (orders, Q('orders unnaya', 'client pani unda', 'custom pani unda')),
    (partners, Q('partners reply iccharu aa', 'enni messages pampincha', 'partners ekkada varaku')),
    (reviews, Q('reviews enni', 'ratings vachaya', 'reviews vachaya')),
    (refund, Q('refund rule enti', 'refund entha', 'refund enni rojulu')),
    (errors, Q('problem emaina unda', 'errors unnaya', 'anni baagunnaya')),
    (accounts, Q('accounts enni ayyayi', 'ye accounts ayyayi', 'accounts ekkada varaku')),
    (my_time, Q('nenu enta time pettanu', 'naa time entha ayyindi')),
    (switches, Q('emi on lo unnayi', 'enni on lo unnayi', 'emi off lo undi')),
    (is_safe, Q('idi safe aa', 'naa dabbu safe aa', 'nuvvu dabbu teesukuntava')),
    (newyear, Q('new year code on lo unda', 'offer nadustonda', 'offer unda')),
    (videos, Q('videos enni vachayi', 'enni videos ayyayi')),
    (best, Q('edi ekkuva ammindi', 'best product edi', 'ye pack baaga ammindi')),
    (off('Emi avvadu. Panulu alage untayi; aapina daggare malli modalavutundi.', '/today'), Q('ee roju cheyyakapothe emavutundi', 'nenu cheyyakapothe emavutundi')),
    (off('Prathi pani lo modata free daari ne chepta. Dabbu adige page vasthe aagandi, nannu adagandi.', '/today'), Q('dabbu kattala', 'idi free aa', 'nenu dabbu pettala')),
]
_SAME = {'vachindaa': 'vachinda', 'ayyindaa': 'ayyinda', 'aindha': 'ayyinda', 'ayinda': 'ayyinda', 'ayindha': 'ayyinda', 'ayyindha': 'ayyinda', 'undaa': 'unda', 'undha': 'unda',
         'entha': 'enta', 'yentha': 'enta', 'yenni': 'enni', 'eni': 'enni', 'eeroju': 'ee roju', 'ivvala': 'ivala', 'levuu': 'levu', 'em': 'emi', 'yemi': 'emi',
         'yenduku': 'enduku', 'endhuku': 'enduku', 'vasthundi': 'vastundi', 'vasthayi': 'vastayi', 'nadustondha': 'nadustonda', 'nadusthonda': 'nadustonda',
         'chesthonda': 'chestonda', 'chestundha': 'chestonda', 'yekkada': 'ekkada', 'konadam': 'konatledu', 'avvatle': 'avvatledu'}
_FILL = {'asalu', 'please', 'bro', 'anna', 'andi', 'sir', 'cheppu', 'cheppandi', 'ippudu', 'mana', 'mari', 'naaku', 'ippati', 'varaku!'}


def norm(text):
    words = re.sub(r"[^\w\s]", ' ', str(text or '').lower()).split()
    words = ' '.join(_SAME.get(w, w) for w in words).split()
    return ' '.join(w for w in words if w not in _FILL)


_FIND = {norm(q): fn for fn, questions in QUESTIONS for q in questions}


def answer(text, db_path=None, now=None, products_dir=None):
    """The live answer to one of these questions, or None."""
    fn = _FIND.get(norm(text)) if len(str(text or '')) <= 80 else None
    return fn(db_path, now, products_dir) if fn else None
