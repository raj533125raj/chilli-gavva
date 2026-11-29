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
    result={'text':message_diet.details(ctx.get('db_path'),ctx.get('now'))}
    if message_diet.notification_hours.local_now(ctx.get('now')).weekday()==6:
        import robot_health
        rows=robot_health.query(ctx.get('db_path'),"SELECT id,rule_text FROM learned_rules WHERE status='proposed' ORDER BY id DESC LIMIT 3")
        if rows:
            result['text']+='\nSunday Proposals:\n'+'\n'.join(f'#{aid}: '+str(rule).replace('\n',' ')[:150] for aid,rule in rows)
            result['keyboard']={'inline_keyboard':[[{'text':f'Approve Rule #{aid}','callback_data':f'imp:a:{aid}'},
                                                    {'text':f'Reject Rule #{aid}','callback_data':f'imp:r:{aid}'}] for aid,rule in rows]}
    return result
