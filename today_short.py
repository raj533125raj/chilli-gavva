"""V5 endless list: "I have only two minutes": the best open step that takes two minutes, or the two-minute beginning of a longer one.
The long step stays open; a beginning is never counted as done."""
import re

ASKS = re.compile(r'(?:naa\s+daggara\s+|naaku\s+)?(?:2|rendu|two)\s*(?:nimishal[aeu]*|min(?:ute)?s?)(?:\s+(?:matrame|undi|unnayi|pani|only))*|time\s+(?:takkuva|ledu)(?:\s+undi)?|/today\s+short', re.I)
BEGIN = {                                                                  # the step that is open and long -> what two minutes bring
    'account:kdp': 'Bank passbook, PAN, ID card teesi laptop pakkana pettandi. Repu form nimpadam sagam time avutundi.',
    'account:contra': 'Mee photo leda logo okati phone lo enchukondi, aa photo tho ne profile modalavutundi.',
    'account:notion': 'Notion lo login pani chestonda chudandi. Anthe; import repu laptop lo.',
    'account:gplay': 'Bank passbook lo peru ela undo chusukondi; form lo ade spelling rayali.',
    'account:behance': 'Mana product photos lo meeku nachina 3 enchukondi.',
    'community': 'Ee roju answer okkasari chadavandi. Mee sontha maata okati cherchali anipisthe gurtu pettukondi.',
    'books': 'Ee roju book cover okkasari chudandi. Peru lo spelling tappu unte ikkada cheppandi.',
    'pinterest': 'Phone lo Pinterest terichi login ayyara chudandi. Anthe.'}
GENERAL = 'Page terichi login ayyara chudandi. Anthe; migilindi repu.'


def reply(ctx):
    import today_card as card
    db, now, home = ctx.get('db_path'), ctx.get('now'), ctx.get('products_dir')
    rows = card.open_tasks(db, now, home)
    if not rows:
        return {'text': 'Ippudu mee pani emi ledu ✅\nNext: /today repu chudandi.'}
    for row in rows:
        n = card.position(row, db)
        if row['steps'][n]['minutes'] <= 2:
            return card.show(row, ctx, '2 nimishala pani:')
    row = rows[0]
    return {'text': f"{row['words']}: 2 nimishallo idi chalu.\n{BEGIN.get(row['key'], GENERAL)}\nPani alage open untundi, tick pettaledu.\nNext: time unnappudu /today"}
