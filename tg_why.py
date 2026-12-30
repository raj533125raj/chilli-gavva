"""/why 57: the story of one product and the one thing that is missing. /did, /did week: what the robot did, against yesterday or last week."""
import re

COMMANDS = [{'cmd': '/why', 'category': 'Reports', 'words': ['why', 'enduku'], 'help_en': '/why 57 - the story of one product; /why - why nothing was listed today',
             'help_te': '/why 57: aa product katha, emi migilindo'},
            {'cmd': '/did', 'category': 'Reports', 'words': ['em chesav', 'emi chesav', 'what did you do'], 'help_en': '/did - what the robot did today; /did week',
             'help_te': '/did: ee roju em chesano; /did week: ee vaaram'}]
_WHY = re.compile(r'^(?:/why(?:@\w+)?|why|enduku)(?:\s+#?(\d{1,9}))?\s*\??$', re.I)
_SAID = re.compile(r'^(?:(?:pack|product|draft)\s+)?#?(\d{1,9})\s+(?:enduku|yenduku|why)\b.*$|^(?:why|enduku|yenduku)\s+(?:is\s+)?(?:pack|product|draft)?\s*#?(\d{1,9})\b.*$|'
                   r'^(?:pack|product)\s+#?(\d{1,9})\s+(?:em ayyindi|emi ayyindi|ekkada varaku|katha)\s*\??$', re.I)
_THIS = re.compile(r'^(?:why is (?:this|it) not listed|(?:idi|adi)\s+enduku\s+(?:pettaledu|list avvaledu|shop lo ledu))\s*\??$', re.I)
_DID = re.compile(r'^(?:/did(?:@\w+)?|(?:nuvvu\s+)?emi? chesav|what did you do)(?:\s+(today|ee roju|week|this week|ee vaaram))?\s*\??$', re.I)


def handle(text, ctx):
    said = ' '.join(str(text or '').split())
    db, now = ctx.get('db_path'), ctx.get('now')
    did = _DID.match(said)
    if did:
        import phone_story
        return {'text': phone_story.did(7 if re.search(r'week|vaaram', did.group(1) or '', re.I) else 1, db, now)}
    why, told = _WHY.match(said), _SAID.match(said)
    number = why and why.group(1) or told and next((g for g in told.groups() if g), None)
    if _THIS.match(said):                                 # "this" = the product he saw last (phone_ask)
        import phone_ask
        found = phone_ask.refer('adi cheppu', db)
        number = (re.findall(r'\d+', found[1]) or [None])[-1] if found else None
        if not number:
            return {'text': 'Ye product? Number tho adagandi, ila: /why 57\nNext: /ready'}
    if number:
        import phone_story
        return {'text': phone_story.product(int(number), db, now)}
    if why:
        import gumroad_autolist as auto
        import phone_reasons
        import ready_queue
        reason = ready_queue.why_not_listed(db, now)
        return {'text': (f'Ee roju kotha product pettaledu. {phone_reasons.say(reason)}' if reason else f'Ee roju {auto.listed_today(db, now)} products pettanu ✅')
                + '\nOkka product gurinchi: /why 57 laaga.\nNext: /did'}
    return None
