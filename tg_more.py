"""Owner-requested detail for the two scheduled cards."""
# B11-F-1: /todo (tg_todo) shares this menu entry so the one-page /menu stays under its limit.
COMMANDS = [{'cmd':'/more','words':['more','vivaram','todo','/todo'],
             'help_en':'Today’s stored robot updates; /todo = everything waiting for you.',
             'help_te':'Ee roju details; /todo = mee kosam waiting.'}]

from tg_menu import owner_reply

@owner_reply
def handle(text, ctx):
    word=' '.join(str(text).strip().lower().split('@')[0].split())
    if word in ('/more sunday','more sunday'):   # B11-E-1: the Sunday extras that left the card
        import message_diet
        return {'text':message_diet.sunday_details(ctx.get('db_path'),ctx.get('now'))}
    if word in ('/todo','todo'):   # lead fix push132: /todo shares this menu entry; answer it here too
        import tg_todo
        return tg_todo.handle(text, ctx)
    if word not in ('/more','more','vivaram'):
        return None
    import message_diet
    result={'text':message_diet.details(ctx.get('db_path'),ctx.get('now'))}
    if message_diet.notification_hours.local_now(ctx.get('now')).weekday()==6:
        import robot_health
        rows=robot_health.query(ctx.get('db_path'),"SELECT id,rule_text FROM learned_rules WHERE status='proposed' ORDER BY id DESC LIMIT 3")
        if rows:
            result['text']+='\nSunday Proposals:\n'+'\n'.join(f'#{aid}: '+str(rule).replace('\n',' ')[:150] for aid,rule in rows)
            result['keyboard']={'inline_keyboard':[[{'text':f'Approve Rule #{aid}','callback_data':f'imp:a:{aid}'},
                                                    {'text':f'Reject Rule #{aid}','callback_data':f'imp:r:{aid}'}] for aid,rule in rows]}
    return result
