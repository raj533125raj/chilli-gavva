"""T5-I/J: /newyear (one shop code, only after the owner's yes) and /samples (which products get a free sample next)."""
import os
import re

COMMANDS = [{'cmd': '/newyear', 'category': 'Sell', 'words': ['newyear'],
             'help_en': '/newyear yes 15 - one New Year code for the shop, 26 Dec to 10 Jan; /newyear stop',
             'help_te': '/newyear yes 15 - shop antha okate New Year code; /newyear stop'},
            {'cmd': '/samples', 'category': 'Sell', 'words': ['samples'],
             'help_en': '/samples on|off - the next 8 products, January kit first that get a free sample',
             'help_te': '/samples on - free January kit, tarvata 8 products ki free sample'}]
NEWYEAR = re.compile(r'/?newyear(?:@\w+)?(?:\s+(?:yes\s+(\d{1,2})%?|(stop|status)))?', re.I)
SAMPLES = re.compile(r'/?samples(?:@\w+)?(?:\s+(on|off|status))?', re.I)


def handle(text, ctx):
    words = ' '.join(str(text or '').split())
    offer, samples = NEWYEAR.fullmatch(words), SAMPLES.fullmatch(words)
    if not offer and not samples:
        return None
    import notify
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip() or notify._telegram_configured()[2]
    if not owner or str(ctx.get('chat_id')) != str(owner):
        return None
    db, now = ctx.get('db_path'), ctx.get('now')
    if samples:
        import gumroad_autolist as auto
        import sample_plan
        if (samples[1] or '').lower() in ('on', 'off'):
            auto.put(sample_plan.SWITCH, samples[1].lower() == 'on', db)
        return {'text': sample_plan.card_text(db, now)}
    import newyear_offer
    if offer[1]:
        try:
            if not newyear_offer.say_yes(offer[1], db, now):
                return {'text': 'Okate code untundi; mundu paatadi aapali.\nNext: /newyear stop'}
        except ValueError:
            return {'text': 'Ee percent ledu; 10, 15, 20, 25 lo okati.\nNext: /newyear yes 15'}
    elif (offer[2] or '').lower() == 'stop':
        newyear_offer.stop(db)
    return {'text': newyear_offer.card_text(db, now)}
