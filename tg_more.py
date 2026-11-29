"""Owner-requested detail for the two scheduled cards."""
COMMANDS = [{'cmd':'/more','words':['more','vivaram'],
             'help_en':'Show today’s stored robot updates.',
             'help_te':'Ee roju updates vivaram chudandi.'}]

from tg_menu import owner_reply

@owner_reply
def handle(text, ctx):
    if str(text).strip().lower().split('@')[0] not in ('/more','more','vivaram'):
        return None
    import message_diet
    return {'text':message_diet.details(ctx.get('db_path'),ctx.get('now'))}
