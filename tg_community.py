"""CXLE-1/2: /drafts community, /drafts email and /affiliate — drafts the owner posts or sends by hand."""
import os
import re

COMMANDS = [{'cmd': '/drafts community', 'category': 'Posts', 'words': ['community drafts', 'email drafts'],
             'help_en': '/drafts community - one full answer a day | /drafts email - follower update drafts (you post them)',
             'help_te': '/drafts community - rojuki oka helpful answer; /drafts email - followers update draft'},
            {'cmd': '/affiliate', 'category': 'Sell', 'words': ['affiliate'],
             'help_en': '/affiliate - Gumroad affiliates guide; /affiliate done after you turn it on',
             'help_te': '/affiliate - Gumroad affiliate guide; ON chesaka /affiliate done'}]
PRIORITY = 2
_DRAFTS = re.compile(r'^/drafts(?:@\w+)?\s+(community|email)\s*$', re.I)
_AFFILIATE = re.compile(r'^/affiliate(?:@\w+)?(?:\s+(done|undo|status))?\s*$', re.I)


def handle(text, ctx):
    text = str(text or '').strip()
    words = text.lower()
    drafts = _DRAFTS.match(text) or (re.fullmatch(r'(community|email) drafts', words) and re.match(r'(\w+)', words))
    affiliate = _AFFILIATE.match(text) or (words == 'affiliate' and _AFFILIATE.match('/affiliate'))
    if not drafts and not affiliate:
        return None
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    if not owner or str(ctx.get('chat_id')) != owner:
        return None
    from marketing import community
    db = ctx.get('db_path')
    if affiliate:
        word = (affiliate[1] or 'status').lower()
        if word in ('done', 'undo'):
            on = community.set_affiliate_done(word == 'done', db)
            return {'text': ('Affiliates ON ani note chesanu ✅ Sunday reminder aagipotundi.' if on else
                             'Affiliate reminder malli ON.') + '\nNext: /affiliate'}
        state = 'ON (owner)' if community.affiliate_done(db) else 'inka OFF'
        return {'text': f'Gumroad affiliates: {state}.\nGuide: docs/AFFILIATE-TENGLISH.md (5 steps, Gumroad lo meere ON cheyali).\n'
                        'Robot settings marchadu, dabbu move cheyadu.\nNext: /affiliate done (ON chesaka)'}
    kind = drafts[1].lower()
    send = ctx.get('send_text')
    if kind == 'community':                                        # U5-J: one full answer a day, ready to copy
        row = community.daily(db, ctx.get('now'))
        if row is None:
            return {'text': 'Anni answers okkasari ichanu ✅ Kothavi raasthe malli vastayi.\nNext: /partners'}
        keys = {'inline_keyboard': [[{'text': f"Open {row['place']}"[:60], 'url': row['url']}]]} if row['url'] else None
        if not callable(send) or send(row['answer'], keyboard=keys) is False:
            return {'text': 'Answer pampaledu, konchem tarvata malli try cheyandi.\nNext: /drafts community'}
        return {'text': f"Ee roju answer {row['number']}/{row['total']} — question: {row['question']}\nPlace: {row['place']}. Rule: {row['rule']}\n"
                        'Ilaanti question akkada unte matrame, mee maatallo marchi meeru post cheyandi. Robot post cheyadu.\nNext: repu /drafts community'}
    rows = community.email_rows(db)
    texts = [community.email_text(r) for r in rows]
    empty = 'Email update drafts inka levu (kotha listing + free sample followers unte chestundi).\nNext: /team plan'
    if not texts:
        return {'text': empty}
    sent = sum(1 for body in texts if callable(send) and send(body) is not False)
    return {'text': f'{sent} email update drafts pampanu. Chadivi, marchi, meere post/send cheyandi.\n'
                    'Robot evariki post leda DM cheyadu.\nNext: /team plan'}
