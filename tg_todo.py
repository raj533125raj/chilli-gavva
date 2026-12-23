"""CC-BIG-11 F-1: /todo — everything waiting for the owner in ONE list with Yes / No buttons (owner_todo)."""
import re

from tg_menu import owner_reply

# The /menu entry is shared with /more (tg_more) so the one-page /menu stays under its 3800-character limit.
COMMANDS = [{'cmd': '/todo', 'words': ['todo', 'naa pani'], 'help_en': 'The 5 things waiting for you, with buttons (/todo all: every one)', 'help_te': 'Mee kosam waiting'}]
_DONE = re.compile(r'todo done (upgrade|board|hold|store|follower|unclear)\s+#?(\d+)')
_DONE_ALL = re.compile(r'todo done (upgrade|store|follower) all')   # S1-I-1: every row of one kind
_DONE_PROFILE = re.compile(r'todo done profile sections')   # W6-A-2: one row, no number
_DONE_OUTSIDE = re.compile(r'todo done outside')   # W6-H-1: this week's outside check, one row
_DONE_DOCTOR = re.compile(r'todo done notes (\d+)')   # W6-J-1: one Doctor proposal by its number
_DONE_RD = re.compile(r'todo (yes|no) rd (\d+)')   # W6-K-1: one R&D scout idea, approve or reject
_HANDS = re.compile(r'todo (yes|no) hands (\d+)')   # P4-H-1: the Captain right-hand proposal (record only)
_WELCOME = re.compile(r'todo (yes|no) welcome')   # Q4-D-1: the buyer channel's pinned welcome post draft
_ARTICLES = re.compile(r'todo (yes|no) articles|todo articles')   # S1-F-1: one answer for all website articles
_DONE_PINS = re.compile(r'todo done pins rss')   # P3-A-1: Pinterest RSS feeds connected, one row
_DONE_HEALTH = re.compile(r'todo done health (page|cover|sample|title|year)')   # Q2-A-1: one store-health row
_DONE_DIRS = re.compile(r'todo done dirs')   # Q3-G-1: this free place is done, the next one shows


@owner_reply
def handle(text, ctx):
    word = ' '.join(str(text or '').strip().lower().split('@')[0].split())
    import owner_todo
    if word in ('/todo all', 'todo all', 'naa pani anni'):
        return owner_todo.reply_all(ctx.get('db_path'), ctx.get('now'))
    if word in ('/todo', 'todo', 'naa pani', 'waiting list'):
        return owner_todo.reply(ctx.get('db_path'), ctx.get('now'))
    if word in ('/todo robot', 'todo robot'):   # S1-I-1
        return owner_todo.reply_robot(ctx.get('db_path'), ctx.get('now'))
    bulk = _DONE_ALL.fullmatch(word)
    if bulk:
        n = owner_todo.done_all(bulk.group(1), ctx.get('db_path'), ctx.get('now'))
        return {'text': f'Sari, {n} rows ni /todo nunchi teesesanu; store lo emi maarchaledu.\nNext: /todo'}
    if _DONE_OUTSIDE.fullmatch(word):
        owner_todo.mark_done('outside', 'week', ctx.get('db_path'), ctx.get('now'))
        return {'text': 'Sari, store check ni /todo nunchi teesesanu; inkemi maarchaledu.\nNext: /todo'}
    rd = _DONE_RD.fullmatch(word)
    if rd:
        import rd_scout
        approve = rd.group(1) == 'yes'
        item = rd_scout.decide(int(rd.group(2)), approve, ctx.get('db_path'), ctx.get('now'))
        if item:
            verb = 'approve' if approve else 'reject'
            return {'text': f"Sari, R&D #{rd.group(2)} {verb} chesanu; code maarchaledu.\nNext: /todo"}
        return {'text': f"R&D #{rd.group(2)} open ga ledu.\nNext: /todo"}
    welcome = _WELCOME.fullmatch(word)
    if welcome:
        import channel_welcome
        if not channel_welcome.decide(welcome.group(1) == 'yes', ctx.get('db_path'), ctx.get('now')):
            return {'text': 'Welcome post draft ippudu ledu.\nNext: /todo'}
        if welcome.group(1) == 'yes':
            return {'text': 'Sari, welcome post OK. Channel set + Autolist ON ayyaka okkasari post chesi pin chestanu.\nNext: /todo'}
        return {'text': 'Sari, welcome post pampanu.\nNext: /todo'}
    articles = _ARTICLES.fullmatch(word)
    if articles:
        import site_articles
        if not articles.group(1):
            return {'text': site_articles.titles_text(ctx.get('db_path'))}
        site_articles.set_plan(articles.group(1) == 'yes', ctx.get('db_path'))
        if articles.group(1) == 'yes':
            return {'text': 'Sari ✅ rooju 3 articles publish chestanu: truth check ayyaka, live product link tho.\n'
                            'Next: Todo no articles (aapadaniki)'}
        return {'text': 'Sari, kotha articles publish cheyyanu; ippatike live unnavi alage untayi.\nNext: Todo yes articles (malli start)'}
    hand = _HANDS.fullmatch(word)
    if hand:
        from marketing import hands
        command = hands.decide(int(hand.group(2)), hand.group(1) == 'yes', ctx.get('db_path'), ctx.get('now'))
        if command is None:
            return {'text': f"Marketing #{hand.group(2)} open ga ledu.\nNext: /todo"}
        if command:
            return {'text': f"Sari, Marketing #{hand.group(2)} approve chesanu; switch nenu marchanu.\nNext: {command}"}
        return {'text': f"Sari, Marketing #{hand.group(2)} reject chesanu.\nNext: /todo"}
    doctor = _DONE_DOCTOR.fullmatch(word)
    if doctor:
        import doctor_proposals
        if doctor_proposals.close(doctor.group(1), ctx.get('db_path')):
            return {'text': f"Sari, Doctor #{doctor.group(1)} ni /todo nunchi teesesanu; code maarchaledu.\nNext: /todo"}
        return {'text': f"Doctor #{doctor.group(1)} open ga ledu.\nNext: /todo"}
    if _DONE_PINS.fullmatch(word):
        owner_todo.mark_done('pinsrss', 'connect', ctx.get('db_path'), ctx.get('now'))
        return {'text': 'Sari, Pinterest RSS ni /todo nunchi teesesanu; inkemi maarchaledu.\nNext: /todo'}
    health = _DONE_HEALTH.fullmatch(word)
    if health:
        import store_health
        key = store_health.current_key(health.group(1), ctx.get('db_path'))
        if not key:
            return {'text': 'Aa store health row ippudu ledu.\nNext: /todo'}
        owner_todo.mark_done('health', key, ctx.get('db_path'), ctx.get('now'))
        return {'text': 'Sari, store health row ni /todo nunchi teesesanu; repu check malli chustundi.\nNext: /todo'}
    if _DONE_DIRS.fullmatch(word):
        from marketing import directories
        n = directories.mark_done(ctx.get('db_path'))
        return {'text': f"Sari, {n}/{len(directories.PLACES)} free places ayyayi; next place /todo lo.\nNext: /todo"}
    if _DONE_PROFILE.fullmatch(word):
        owner_todo.mark_done('profile', 'sections', ctx.get('db_path'), ctx.get('now'))
        return {'text': 'Sari, profile sections ni /todo nunchi teesesanu; inkemi maarchaledu.\nNext: /todo'}
    match = _DONE.fullmatch(word)
    if match and match.group(1) == 'store':   # Q2-F-1: exactly the parts shown now are done
        import listing_repairs
        listing_repairs.close_store_items(int(match.group(2)), ctx.get('db_path'), ctx.get('now'))
        return {'text': f'Sari, #{match.group(2)} page pani /todo nunchi teesesanu; inkemi maarchaledu.\nNext: /todo'}
    if match and match.group(1) == 'unclear':   # R1-A-3: the owner cleaned it on the store; the robot leaves this Pack alone
        import gumroad_autolist
        gumroad_autolist.owner_settled(int(match.group(2)), ctx.get('db_path'))
        return {'text': f'Sari, #{match.group(2)} ni /todo nunchi teesesanu; ee Pack ni robot malli list cheyadu.\nNext: /todo'}
    if match:
        owner_todo.mark_done(match.group(1), match.group(2), ctx.get('db_path'), ctx.get('now'))
        return {'text': f'Sari, #{match.group(2)} ni /todo nunchi teesesanu; inkemi maarchaledu.\nNext: /todo'}
    return None
