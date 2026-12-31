"""V5-D: every owner part offers its work to the ONE card of the day through this list (today_card.py shows it).

A task is a plain dict:
  key       fixed name                       words    what it is, in the owner's words (at most 60 letters)
  value     1-6, how much it helps the first sale      minutes  a guess, nobody has timed it
  every     0 = once, n = again after n days steps    [step(...)], shown one at a time
  done      True = the robot itself sees that it is finished (the card closes it)
  finish    command that runs after the last step     group    at most one task of a group in one day
A part returns None while something it needs is missing: a task that cannot be finished today is never shown.
Other chats add work with owner_tasks(db_path, now) -> [task, ...] in one of the OTHERS modules.
"""
import datetime as dt
import re

import gumroad_autolist as auto

OTHERS = ('second_shelves', 'india_desk', 'app_desk')
MAX_MINUTES = 10


def step(say, copy='', link='', taps=(), minutes=2, choices=(), run='', paste='', nxt='', picture=''):
    """say: at most 3 short lines. copy: sent alone. run: robot command whose messages come first. paste: command
    template for '/link <address>'. choices: ((button, command), ...); command '' = only go on."""
    return dict(say=say, copy=copy, link=link, taps=tuple(taps), minutes=minutes, choices=tuple(choices), run=run,
                paste=paste, nxt=nxt, picture=picture)


def task(key, words, value, steps, every=0, done=False, finish='', group='', minutes=None):
    steps = list(steps)
    return dict(key=key, words=words, value=value, steps=steps, every=every, done=bool(done), finish=finish,
                group=group or key, minutes=minutes or sum(s['minutes'] for s in steps) or 1)


def shop_live(db):
    return auto.enabled(db) and any(r['state'] == 'listed' for r in auto.records(db).values())


def site_live(db):
    import site_health
    return site_health.saved(db).get('state') == 'live'


def _day(now):
    return dt.date.fromisoformat(auto.local_day(now))


# ---- one tap in Telegram --------------------------------------------------------------------------------------------
def golive(db, now, products):
    import golive as part
    states = [s for *_x, s in part.states(db)]
    if part.saved(db).get('answered') or 'off' not in states:
        return task('golive', 'Ready panulu ON', 5, [], done=True) if part.saved(db).get('answered') else None
    if not shop_live(db):
        return None
    return task('golive', f"Ready ga unna {states.count('off')} panulu ON cheyadam", 5, [step(
        'Photos, website, videos, thank-you words: okka OK chalu.\nPeru, price, link maaravu; eppudaina OFF cheyochu.',
        minutes=1, picture='golive', choices=((part.BUTTON, '/golive yes'), ('👀 List chupinchu', '/golive')), nxt='button nokkandi.')])


def refund(db, now, products):
    import refund_choice
    if not shop_live(db):
        return None
    return task('refund', 'Refund rule okkati enchukovadam', 4.5, [step(
        'Buyer konemundu "nachakapothe?" ani chustaru. Ippudu page lo rule ledu.\n14 rojulu ante buyer ki dhairyam; konta mandi refund adagochu.',
        minutes=1, choices=(('14 rojulu', '/refund 14'), ('30 rojulu', '/refund 30'), ('Refund ledu', '/refund no')), nxt='okkati nokkandi.')],
        done=refund_choice.state(db).get('want') in refund_choice.CHOICES)


def newyear(db, now, products):
    import newyear_offer
    day = _day(now)
    if not shop_live(db) or not ((day.month, day.day) >= (12, 20) or (day.month, day.day) <= (1, 6)):
        return None
    name, _start, _end = newyear_offer.window(now)
    row = newyear_offer.state(db)
    return task('newyear', 'New Year code ki avunu cheppadam', 4.4, [step(
        'Shop antha okate code, 10 January varaku; tarvata ade aagipotundi.\nPrathi sale lo antha percent takkuva vastundi.', minutes=1,
        choices=(('10 percent', '/newyear yes 10'), ('15 percent', '/newyear yes 15'), ('20 percent', '/newyear yes 20'), ('Vaddu', '/newyear no')), nxt='okkati nokkandi.')],
        done=row.get('name') == name and row.get('state') not in (None, ''))


def samples(db, now, products):
    import sample_plan
    if not shop_live(db):
        return None
    return task('samples', 'Free samples ON', 3, [step(
        'Konni pages free ga isthe buyer mundu chusi nammutaru.\nRobot ade chestundi; meeru avunu ante chalu.', minutes=1,
        choices=(('✅ Samples ON', '/samples on'),), nxt='button nokkandi.')], done=auto.get(sample_plan.SWITCH, False, db) is True)


def prices(db, now, products):
    import price_advice
    if not shop_live(db) or not any(r['state'] == 'go' for r in price_advice.table(db, products)):
        return None
    import tg_prices
    return task('prices', 'Prices table chudadam', 3.5, [step(
        'Paina picture lo ippati price, kotha price unnayi.\nRojuki 3 products matrame marustanu; venakki kuda pettochu.', run='/prices',
        choices=((tg_prices.YES, tg_prices.YES), (tg_prices.KEEP, tg_prices.KEEP)), nxt='okkati nokkandi.')], every=30)


def second(db, now, products):
    import next_step
    if not shop_live(db):
        return None
    return task('second', 'Rendo pack line ON', 2.2, [step(
        'File chivari page lo "next idi vadandi" ani okka line untundi.\nKonna vallaki inko pack gurthu vastundi.', minutes=1,
        choices=(('✅ Line ON', '/second on'),), nxt='button nokkandi.')], done=next_step.is_on(db))


def thanks_code(db, now, products):
    import receipts
    import second_pack
    if not shop_live(db) or not receipts.is_on(db):              # without the thank-you words nobody would see the code
        return None
    return task('thanks_code', 'Konna vallaki thank-you code', 2, [step(
        'Oka pack konna vallaki matrame, rendo pack ki chinna taggimpu.\nReceipt lo matrame kanipistundi, page lo kaadu.', minutes=1,
        choices=tuple((f'{p} percent', f'/second yes {p}') for p in second_pack.PERCENTS), nxt='okkati nokkandi.')],
        done=not second_pack.ended(db, now) and second_pack.state(db).get('state') in ('yes', 'sending', 'ready'))


def extras(db, now, products):
    import shop_extras
    if not shop_live(db):
        return None
    return task('extras', 'Product page lo chinna table', 2, [step(
        'Tabs enni, pages enni, format enti: buyer ki okka chuputhone telustundi.\nNumbers mana files nunchi ne vastayi.', minutes=1,
        choices=(('✅ Table ON', '/extras facts on'),), nxt='button nokkandi.')], done=auto.get(shop_extras.FACTS, '', db) == 'on')


def shelf(db, now, products):
    import shelf as part
    if not shop_live(db) or not part.doubles(db, products, now):
        return None
    import tg_shelf
    return task('shelf', 'Okate laaga unna products', 2.3, [step(
        'Ade peru rendu sarlu kanipisthe buyer confuse avutaru.', run='/shelf',
        choices=((tg_shelf.OFF, tg_shelf.OFF), (tg_shelf.KEEP, tg_shelf.KEEP)), nxt='okkati nokkandi.')], every=7)


# ---- customers first ------------------------------------------------------------------------------------------------
def orders(db, now, products):
    import order_desk
    rows = [r for r in order_desk.every(db) if r['state'] in ('open', 'building', 'ready') or r['state'] == 'paid' and not r['thanked']]
    if not rows:
        return None
    rows.sort(key=lambda r: ('ready', 'building', 'open', 'paid').index(r['state']))
    row = rows[0]
    word = {'ready': 'files pampadam', 'building': 'files build cheyadam', 'open': 'files build cheyadam', 'paid': 'thank you cheppadam'}[row['state']]
    run = f"/order {row['id']}" + {'ready': '', 'building': ' build', 'open': ' build', 'paid': ' thanks'}[row['state']]
    after = (('✅ Client ki pampanu', f"/order {row['id']} sent"),) if row['state'] == 'ready' else ()
    return task(f"order:{row['id']}:{row['state']}", f"Order {row['id']}: {word}", 6, [step(
        'Client wait chestunnaru. Paina vachina message client ki forward cheyandi.', run=run, minutes=5, choices=after,
        nxt='pampaka button nokkandi.')], group='orders')


# ---- outside Telegram, once -----------------------------------------------------------------------------------------
SETUP = {'site': ('Website online pettadam', 5, 2), 'hidden': ('Products store lo kanipinchela cheyadam', 4.3, 3),
         'bio': ('Store lo mana gurinchi rayadam', 4.2, 2), 'channel': ('Telegram channel pettadam', 3.4, 3),
         'google': ('Google ki mana site cheppadam', 3.3, 3), 'bing': ('Bing ki mana site cheppadam', 2, 2)}
SETUP_WHY = {'site': 'Website unte ne free pages, Pinterest, Google anni pani chestayi.', 'hidden': 'Ivi buyers ki store page lo kanipinchatledu.',
             'bio': 'Kotha buyer modata chadivedi ide.', 'channel': 'Kotha pack vachinappudu mana sontha channel lo cheppochu.',
             'google': 'Evaraina Google lo vethikithe mana page kanipinchali.', 'bing': 'Google lo pettinadi Bing okka click tho teesukuntundi.'}


SETUP_TAPS = {'site': ('Build and deployment', 'Source', 'GitHub Actions'), 'channel': ('New Message', 'New Channel', 'Public Channel', 'Create'),
              'google': ('Add property', 'URL prefix', 'HTML tag'), 'bing': ('Import from Google Search Console', 'Import'), 'bio': ('Profile', 'Bio', 'Save'),
              'hidden': ('Profile', 'Products section', 'Save')}


def setup_steps(row):
    """The text of /setup, cut into: what to do, the link, the words to copy."""
    say, link, copies = [], '', []
    for line in row['text'].split('\n'):
        if line.startswith('Copy: '):
            copies.append(line[6:].split(' — http')[0])
        elif re.fullmatch(r'https?://\S+', line.strip()):
            link = line.strip()
        else:
            say.append(line.strip())
    words, _value, minutes = SETUP[row['key']]
    if row['key'] == 'site':                                               # /setup shows the address to look at later; here only the click counts
        say, copies = ['Page lo "Source" ane chota "GitHub Actions" enchukondi; adi okkate chalu.'], []
    paste = 'aa tag ni ikkade paste cheyandi.' if row['key'] == 'google' else ''
    return [step('\n'.join([SETUP_WHY[row['key']]] + say)[:600], copy='\n'.join(copies), link=link, taps=SETUP_TAPS[row['key']], minutes=minutes, nxt=paste)]


def setup(db, now, products):
    import owner_setup
    out = []
    for row in owner_setup.steps(db):
        if row['key'] not in SETUP:
            continue                                                       # pins = the task "pinterest"
        if not row['done'] and (not row.get('ready', True) or owner_setup.robots_turn(row, db)):
            continue
        words, value, _minutes = SETUP[row['key']]
        finish = {'bio': 'Setup done bio', 'bing': 'Setup done bing'}.get(row['key'], '')
        out.append(task('setup:' + row['key'], words, value, setup_steps(row), done=row['done'], finish=finish,
                        group='search' if row['key'] in ('google', 'bing') else ''))
    return out


def pinterest(db, now, products):
    """The four steps of /pinterest start: always the ONE that is open now; nothing while the robot has to publish first."""
    import pinterest_rss
    import tg_pinterest
    ticks = dict(tg_pinterest.progress(db))
    if ticks['feeds']:
        return task('pinterest', 'Pinterest', 4, [], done=True)
    if not site_live(db):
        return None
    if ticks['tag'] and not ticks['claim'] and not tg_pinterest.tag_live(db):
        return None                                                        # the robot puts the tag on the site first
    feeds = pinterest_rss.live_feeds(db)
    if ticks['claim'] and not feeds:
        return None
    import selltest_site
    now_open = next(k for k in ('business', 'tag', 'claim', 'feeds') if not ticks[k])
    number = ('business', 'tag', 'claim', 'feeds').index(now_open) + 1
    if now_open == 'feeds':
        steps = [step(f"Settings → Create Pins in bulk → Auto-publish → Connect RSS feed.\nPaina address paste cheyandi. Board peru: {f['board']}.", copy=f['url'],
                      link='https://www.pinterest.com/settings/bulk-create-pins', taps=('Settings', 'Create Pins in bulk', 'Auto-publish', 'Connect RSS feed'), minutes=2)
                 for f in feeds]
    else:
        steps = [{'business': step('Business account free. Ikkadane pins chustaru.\nAccount undi ante: Settings → Account management → Convert to a business account.\nLeda kotha account: pinterest.com → Sign up → Create a business account.',
                                   link='https://www.pinterest.com/business/create/', taps=('Settings', 'Account management', 'Convert to a business account', 'Convert account'), minutes=4),
                  'tag': step('Settings → Link to Pinterest → Websites pakkana Claim → "Add HTML tag" kinda box nokkandi: copy avutundi.\nAdi copy ayithe ikkade paste cheyandi.', link='https://www.pinterest.com/settings/claim',
                              taps=('Settings', 'Link to Pinterest', 'Websites: Claim', 'Add HTML tag'), minutes=3, nxt='<meta ...> ani modalayyedi motham ikkada paste cheyandi.'),
                  'claim': step('Mana tag site lo undi ✅\nAde Claim page lo Continue → paina address paste → Verify.', copy=selltest_site.base_url(db) + '/',
                                link='https://www.pinterest.com/settings/claim', taps=('Settings', 'Link to Pinterest', 'Continue', 'Verify'), minutes=2)}[now_open]]
    return task('pinterest', f'Pinterest, bhagam {number}/4', 4, steps, finish='Pinterest done ' + now_open if now_open != 'tag' else '')


def affiliate(db, now, products):
    import partners
    if not shop_live(db):
        return None
    return task('affiliate', 'Partner link pettadam', 2, [step(
        'Vere vallu mana pack ammithe vallaki share; sale lekapothe emi ivvakkarledu.\nGumroad → Affiliates → Affiliate Signup Form → products, percent → Affiliate link copy.',
        link='https://gumroad.com/affiliates', taps=('Affiliates', 'Affiliate Signup Form', 'Affiliate products', 'Affiliate link: copy'), minutes=4,
        paste='/partners link {}', nxt='/link rasi, pakkana aa address paste chesi pampandi.')], done=bool(partners.signup_link(db)))


def accounts(db, now, products):
    import accounts_guide
    return accounts_guide.tasks(db, now)


# ---- again and again ------------------------------------------------------------------------------------------------
def partners(db, now, products):
    import partners as part
    if not part.load() or not shop_live(db):
        return None
    done = part.log(db)
    rows = [(r, w) for r, w in part.today(db, now) if not part.is_done(r, w, done) and part.text_for(r, w, db)][:2]
    if not rows:
        return None
    first = rows[0][0]['n']
    numbers = ' '.join(str(r['n']) for r, _w in rows)
    choices = ((f'✅ {len(rows)} pampanu' if len(rows) > 1 else '✅ Pampanu', f'/partners sent {numbers}'),)
    if len(rows) > 1:
        choices += (('1 matrame pampanu', f'/partners sent {first}'),)
    return task('partners', f'{len(rows)} blogs ki message pampadam', 3.9, [step(
        'Paina message: long press → copy. "Open" nokki akkada paste → send.\nLogin adigithe vadileyandi.', run=f'/partners {len(rows)}',
        minutes=2 * len(rows), choices=choices, nxt='pampaka button nokkandi.')], every=1)


def place(db, now, products):
    from marketing import directories
    entry = directories.today(db, now)
    if entry is None:
        return None
    return task('place', f"Free place lo mana link: {entry['name']}"[:60], 3, [step(
        f"{entry['note']}\nPaina text akkada paste cheyandi. Login meere cheyali."[:420], copy=entry['paste'], link=entry['url'], minutes=3,
        choices=(('✅ Pettanu', '/partners place done'), ('Ee site oddu', '/partners place skip')), nxt='pettaka button nokkandi.')], every=2)


def reviews(db, now, products):
    import review_start
    have = review_start.rows(db)
    listed = sorted(a for a, r in auto.records(db).items() if r['state'] == 'listed')
    if not shop_live(db) or len(have) >= review_start.GOAL or not listed:
        return None
    aid = have[-1]['aid'] if have else listed[0]
    title = str(review_start.title_of(aid, db) or f'Pack {aid}')[:40]
    return task('reviews', 'Modati honest ratings kosam free copies', 4, [
        step(f'Pack: {title}. Gumroad → Checkout → Discounts → New discount.\nEe okka product, 100 percent, Limit quantity 10 → Add discount.\nAa code unna link copy cheyandi.',
             link='https://gumroad.com/checkout/discounts', taps=('Checkout', 'Discounts', 'New discount', 'Limit quantity: 10'), minutes=3,
             paste=f'/reviews start {aid} ' + '{}', nxt='/link rasi, pakkana aa address paste chesi pampandi.'),
        step('Paina modati message ni oka group leda partner ki pampandi.\nMee intlo vallaki pampakandi. Stars ivvandi ani adagakandi, adi rule.', minutes=2,
             choices=(('✅ Group ki pampanu', f'/reviews sent {aid} 10 group'),), nxt='pampaka button nokkandi.')], every=7)


def books(db, now, products):
    import accounts_guide
    import kdp_desk
    if kdp_desk.note('quiet', db_path=db) == 'yes' or not accounts_guide.finished('kdp', db) and not any(r.get('uploaded_at') for r in kdp_desk.rows(db).values()):
        return None
    todo = kdp_desk.book_calendar(db, now)
    if not todo or not kdp_desk.left_this_week(db, now):
        return None
    row = todo[0]
    return task(f"book:{row['n']}", f"Amazon ki book: {row['title']}"[:60], 3.9, [step(
        'Laptop lo cheyali. ZIP teravandi: UPLOAD.txt lo prathi box ki answer varusaga undi.\nKDP → Create → Paperback; copy, paste, Launch Previewer, Publish.', run=f"/books {row['n']}",
        link='https://kdp.amazon.com/en_US/bookshelf', taps=('Create', 'Paperback', 'Save and Continue', 'Publish'), minutes=10,
        choices=(('✅ Publish nokkanu', f"/books {row['n']} done"),), nxt='Publish nokkaka button nokkandi.')], group='account')


def community(db, now, products):
    if not shop_live(db):
        return None
    return task('community', 'Okariki helpful answer ivvadam', 2.5, [step(
        'Ilaanti question akkada unte matrame, mee maatallo marchi post cheyandi.\nMana shop link pettakandi.', run='/drafts community', minutes=5)], every=2)


def videos(db, now, products):
    import accounts_guide
    import social_week
    waiting = social_week.rows(db, "state='sent'")
    if waiting:
        return task('videos', f'{len(waiting)} videos schedule cheyadam', 2.4, [step(
            'Paina chat lo videos, title, description unnayi.\nYouTube Studio → Create → Upload → Schedule. Okka sari 7 pettochu.', link='https://studio.youtube.com',
            taps=('Create', 'Upload videos', 'Visibility', 'Schedule'), minutes=10, choices=(('✅ Anni pettanu', '/week done'),), nxt='ayyaka button nokkandi.')], every=1, group='social')
    if not accounts_guide.finished('youtube', db):
        return None
    if social_week.is_on(db):
        if not social_week.work_left(db, now):
            return None
        return task('videos_send', 'Ee vaaram 7 videos teppinchukovadam', 2.4, [step(
            'Daadapu 30 messages vastayi: video, title, description, tags.\nMeeku time unnappude nokkandi.', minutes=1,
            choices=(('📥 Ippudu pampu', '/week videos'),), nxt='button nokkandi.')], every=1, group='social')
    return task('videos_on', 'Vaaraniki 7 ready videos ON', 2.4, [step(
        'Videos, titles, descriptions ee chat ki vastayi. Upload meere chestaru.', minutes=1, choices=(('✅ Videos ON', '/week on'),), nxt='button nokkandi.')], group='social')


def keep(db, now, products):
    import keep_or_stop
    act = [r for r in keep_or_stop.rows(db) if r['action'] not in ('early', 'keep', 'bundle')]
    if not act:
        return None
    row = act[0]
    words, command = keep_or_stop.step(row)
    return task(f"keep:{row['aid']}:{row['action']}", f"#{row['aid']}: {words}"[:60], 2.6, [step(
        f"{row['title'][:40]}: chustunnaru kani konatledu.\nIdi try cheddama?", minutes=1, choices=(('✅ Avunu, cheyyi', command),), nxt='button nokkandi.')], group='keep')


TODO_OWN = ('golive', 'articles', 'autofiles', 'dirs', 'follower', 'rd', 'hands', 'welcome')     # these have their own task, or do not bring a buyer
TODO_FILES = ('upgrade', 'store')                                                               # "yes" only sends files: the owner still has to paste them


def todo(db, now, products):
    import owner_todo
    out = []
    for item, more in owner_todo._grouped(owner_todo.items(db, now)):
        kind = item['kind']
        if kind in TODO_OWN or item.get('auto'):
            continue
        name = item['what'][:150]
        words = {'hidden': 'Store lo kanipinchani product', 'unclear': 'Gumroad lo okka product check', 'upgrade': 'Kotha file Gumroad lo pettadam', 'designs': 'Kotha pictures ki OK',
                 'store': 'Gumroad page lo okka marpu', 'offshop': 'Okka product gurinchi decision', 'draft': 'Okka Draft gurinchi decision', 'board': 'Okka Pack gurinchi decision',
                 'health': 'Store page lo okka repair'}.get(kind, owner_todo.KIND_WORDS.get(kind, kind))
        say = name + '\n' + str(item['why'])[:260] + (f'\nInka {more} ilaantivi unnayi.' if more else '')
        if kind in TODO_FILES:
            steps, finish = [step(say, run=item['yes'], link='https://gumroad.com/products', minutes=3)], item['no']
        else:
            steps, finish = [step(say, minutes=1, choices=(('👍 Avunu', item['yes']), ('👎 Ila unchu', item['no'])), nxt='okkati nokkandi.')], ''
        out.append(task(f"todo:{kind}:{item['key']}", words, item['value'] / 25, steps, finish=finish, group='todo:' + kind))
    return out


PARTS = (golive, refund, newyear, orders, setup, pinterest, reviews, partners, books, accounts, prices, samples, place, keep, community, videos, second, thanks_code,
         extras, shelf, affiliate, todo)


def valid(row):
    """A task of another chat is shown only when the card can really use it."""
    try:
        good = bool(re.fullmatch(r'[a-z0-9_:.-]{2,60}', row['key'])) and 0 < len(row['words']) <= 80 and 1 <= int(row['minutes']) and row['value'] <= 6
        return good and (row.get('done') or bool(row['steps']) and all(s['say'].strip() and s['minutes'] >= 0 for s in row['steps']))
    except (KeyError, TypeError, ValueError):
        return False


def _other(raw):
    """Fill in what another chat may leave out: {'key','words','minutes','first' or 'steps', 'ready', 'done', 'value', 'every'}."""
    if not raw.get('ready', True) and not raw.get('done'):
        return None
    first = raw.get('first', '')
    steps = [step(**s) if isinstance(s, dict) else step(str(s)) for s in raw.get('steps') or ([first] if first else [])]
    return task(raw['key'], raw['words'], raw.get('value', 2), steps, raw.get('every', 0), raw.get('done', False), raw.get('finish', ''), raw.get('group', ''), raw.get('minutes'))


def collect(db_path=None, now=None, products_dir=None, problems=None):
    """Every task that exists now (also the finished ones). A broken part never hides the others."""
    import importlib
    import importlib.util
    out, seen = [], set()

    def add(rows):
        for row in rows if isinstance(rows, list) else [rows]:
            if row and row.get('key') not in seen and valid(row):
                seen.add(row['key'])
                out.append(row)
    for part in PARTS:
        try:
            add(part(db_path, now, products_dir))
        except Exception as exc:
            if problems is not None:
                problems.append((part.__name__, type(exc).__name__ + ': ' + str(exc)[:80]))
    for name in OTHERS:
        try:
            if importlib.util.find_spec(name) and hasattr(importlib.import_module(name), 'owner_tasks'):
                for row in importlib.import_module(name).owner_tasks(db_path, now) or []:
                    if isinstance(row, dict) and row.get('key') and row.get('words'):      # one bad row never hides the good ones
                        add(_other(row))
        except Exception as exc:
            if problems is not None:
                problems.append((name, type(exc).__name__ + ': ' + str(exc)[:80]))
    return out
