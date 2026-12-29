"""Owner-only Pinterest setup; no token entry or direct Telegram API calls."""
import os
import re
from tg_menu import owner_reply

COMMANDS=[{'cmd':'/pinterest','words':['pinterest'],'category':'Sell',
           'help_en':'Pinterest one-time setup guide','help_te':'Pinterest setup: /pinterest start, 4 chinna steps.'}]
STATE_KEY='pinterest_start'      # U3-D: {'business': True, 'claim': True}


def guide():
    return ('Pinterest Business account create/convert cheyandi → developers.pinterest.com → My apps → app create cheyandi.\n'
            'Public posting kosam approved production access + OAuth token kavali; Trial Pins creator ki maatrame kanipinchavachu.\n'
            'OAuth scopes: boards:read, boards:write, pins:read, pins:write. Read-only test token posting ki saripodu.\n'
            'GitHub repository → Settings → Secrets and variables → Actions → Secrets → New repository secret: PINTEREST_ACCESS_TOKEN.\n'
            'Actions → Variables → New repository variable: PINTEREST_BOARD_ID; mee own board ID ivvandi.\n'
            'Probe OK + /autolist on unte robot niche Boards create chesi 11 checked Pins nunchi rojuki max 5 attempts chestundi.\n'
            'Verified Site page unte aa link, lekapothe listed Gumroad link vadutundi. /autolist off tho posting aaguthundi.\n'
            'Next: /autolist status')


def progress(db_path=None):
    """U3-D: which of the 4 steps are done: [('business', bool), ('tag', bool), ('claim', bool), ('feeds', bool)]."""
    import google_verification
    import gumroad_autolist as auto
    import owner_todo
    told=auto.get(STATE_KEY,{},db_path) or {}
    feeds=('pinsrss','connect') in owner_todo._done(db_path)
    claim=feeds or bool(told.get('claim'))
    tag=claim or bool(google_verification.pinterest_meta(db_path))
    return [('business',tag or bool(told.get('business'))),('tag',tag),('claim',claim),('feeds',feeds)]


def tag_live(db_path=None):
    import google_verification
    import site_launch_check
    return bool(google_verification.pinterest_meta(db_path)) and (site_launch_check.saved(db_path).get('verify') or {}).get('pinterest')=='live'


def _buttons(*rows):
    return {'inline_keyboard':[[{'text':t,'callback_data':c} for t,c in rows]]}


def start(db_path=None,feed=0):
    """U3-D-1/2: the one step that is next, at most 5 lines, exact taps."""
    import gumroad_autolist as auto
    import pinterest_rss
    import selltest_site
    done=dict(progress(db_path))
    if not done['business']:
        return {'text':'Pinterest 1/4: business account (free)\nSettings → Account management → Convert to a business account → Convert account\n'
                       'Kotha account: computer lo pinterest.com → Sign up → Create a business account\nAlready business aithe direct ga Done.\nNext: ayyaka Done nokkandi.',
                'keyboard':_buttons(('Done','Pinterest done business'))}
    if not done['tag']:
        auto.put('setup_verification_engine','pinterest',db_path)
        return {'text':'Pinterest 2/4: mana site claim\nSettings → Link to Pinterest → Websites: Claim → "Add HTML tag" kindha box nokkandi (copy avutundi)\n'
                       'Aa <meta ...> tag motham ikkada paste cheyandi.\n'
                       'Next: tag paste cheyandi.'}
    if not done['claim']:
        if not tag_live(db_path):
            return {'text':'Pinterest 3/4: tag save ayyindi, site lo inka live kaaledu.\nLIVE ayyaka nene message pampistanu.\n'
                           'Next: emi cheyakkarledu; message varaku wait cheyandi.'}
        return {'text':'Pinterest 3/4: tag LIVE ✅\nClaim page lo Continue → ee address paste → Verify\n'
                       'Copy: '+selltest_site.base_url(db_path)+'/\nNext: Verify ayyaka Done nokkandi.',
                'keyboard':_buttons(('Done','Pinterest done claim'))}
    if done['feeds']:
        return {'text':'Pinterest 4/4 ✅ anni ayyayi. Feeds lo rooju kotha pins vastayi.\nNext: emi cheyakkarledu.'}
    feeds=pinterest_rss.live_feeds(db_path)
    if not feeds:
        return {'text':'Pinterest 4/4: feed links website lo inka open avvatledu.\nNext: repu /pinterest start malli pampandi.'}
    feed=max(0,min(int(feed),len(feeds)-1))
    row=feeds[feed]
    last=feed==len(feeds)-1
    buttons=([] if not feed else [('Back',f'Pinterest feed {feed}')])+([('Anni ayyayi','Pinterest done feeds')] if last else [('Next board',f'Pinterest feed {feed+2}')])
    return {'text':f"Pinterest 4/4: board {feed+1}/{len(feeds)}\nSettings → Create Pins in bulk → Auto-publish → Connect RSS feed\n"
                   f"Copy: {row['url']}\nBoard peru: {row['board']} (lekapothe Create board nokkandi)\n"
                   'Next: Save ayyaka '+('Anni ayyayi' if last else 'Next board')+' nokkandi.','keyboard':_buttons(*buttons)}


def tag_answer(parsed,db_path=None,now=None):
    """A plain answer for a wrong or an old claim tag; '' = a new good tag, save it."""
    import google_verification
    import gumroad_autolist as auto
    if parsed is None:
        return ('Idi full Pinterest tag kaadu. Claim page lo "Add HTML tag" enchukoni <meta name="p:domain_verify" ...> motham copy cheyandi; '
                'HTML file vaddu.\nNext: aa tag ni ikkada paste cheyandi.')
    if parsed[1]==auto.get(google_verification.PINTEREST_KEY,'',db_path):
        if tag_live(db_path):
            return ('Ee tag already site lo LIVE undi ✅. Pinterest lo Verify nokkandi.\n'
                    'Next: Verify fail aithe Pinterest lo kotha tag copy chesi pampandi.')
        return 'Ee tag already save ayyindi; site lo live avvadam migilindi.\nNext: emi cheyakkarledu; LIVE ayyaka message pampistanu.'
    told=dict(auto.get(STATE_KEY,{},db_path) or {},business=True,claim=False)      # a new tag = a new claim
    auto.put(STATE_KEY,told,db_path)
    return ''


def handle(text,ctx):
    turn=re.fullmatch(r'/pinterest(?:@\w+)?\s+(on|off)',' '.join(str(text).split()),re.I)
    if turn:
        owner=os.environ.get('TELEGRAM_CHAT_ID','').strip()
        if not owner or str(ctx.get('chat_id'))!=owner:return None
        import pinterest_api
        on=turn[1].lower()=='on'
        pinterest_api.set_on(on,ctx.get('db_path'))
        return {'text':'Pinterest '+('ON ✅ rojuki 5 pins varaku.' if on else 'OFF; kotha pins vellavu.')+'\nNext: '+('/golive door 1' if on else '/pinterest on')}
    found=re.fullmatch(r'/?pinterest(?:@\w+)?\s+(start|done (?:business|claim|feeds)|feed \d{1,2})',' '.join(str(text).split()),re.I)
    if not found:return _guide(text,ctx)
    owner=os.environ.get('TELEGRAM_CHAT_ID','').strip()
    if not owner or str(ctx.get('chat_id'))!=owner:return None
    import gumroad_autolist as auto
    db,word=ctx.get('db_path'),found[1].lower()
    if word=='done feeds':
        import owner_todo
        owner_todo.mark_done('pinsrss','connect',db,ctx.get('now'))
    elif word=='done claim' and not tag_live(db):pass      # an old button: the step is still open
    elif word.startswith('done '):
        auto.put(STATE_KEY,dict(auto.get(STATE_KEY,{},db) or {},**{word[5:]:True}),db)
    return start(db,int(word[5:])-1 if word.startswith('feed ') else 0)


@owner_reply
def _guide(text,ctx):
    if not re.fullmatch(r'/?pinterest(?:@\w+)?(?:\s+(?:guide|rss))?',str(text).strip(),re.I):return None
    owner=os.environ.get('TELEGRAM_CHAT_ID','').strip()
    if not owner or str(ctx.get('chat_id'))!=owner:return None
    if str(text).strip().lower().endswith('rss'):   # P3-A-1: token lekunda RSS auto-publish clicks
        import pinterest_rss
        return {'text':pinterest_rss.owner_steps(ctx.get('db_path'))+'\nNext: Todo done pins rss'}
    return {'text':guide()}
