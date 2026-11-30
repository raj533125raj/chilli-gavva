"""CXLE-1/2: /drafts community, /drafts email and /affiliate — drafts the owner posts or sends by hand."""
import os
import re

COMMANDS = [{'cmd': '/drafts community', 'category': 'Posts', 'words': ['community drafts', 'email drafts'],
             'help_en': '/drafts community | /drafts email - helpful answer and follower update drafts (you post them)',
             'help_te': '/drafts community - ee vaaram 3 helpful answers; /drafts email - followers update draft'},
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
    if kind == 'community':
        rows = community.community_rows(db)
        texts = [community.community_text(r) for r in rows]
        empty = 'Community drafts inka levu (Sunday robot 3 chestundi).\nNext: /team plan'
    else:
        rows = community.email_rows(db)
        texts = [community.email_text(r) for r in rows]
        empty = 'Email update drafts inka levu (kotha listing + free sample followers unte chestundi).\nNext: /team plan'
    if not texts:
        return {'text': empty}
    sent = sum(1 for body in texts if callable(send) and send(body) is not False)
    what = 'community answer drafts' if kind == 'community' else 'email update drafts'
    return {'text': f'{sent} {what} pampanu. Chadivi, marchi, meere post/send cheyandi.\n'
                    'Robot evariki post leda DM cheyadu.\nNext: /team plan'}
