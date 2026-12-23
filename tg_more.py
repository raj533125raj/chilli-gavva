"""Owner-requested detail for the two scheduled cards."""
COMMANDS = [{'cmd':'/more','words':['more','vivaram'],
             'help_en':'Today’s stored robot updates.',
             'help_te':'Ee roju details.'}]

from tg_menu import owner_reply

@owner_reply
def handle(text, ctx):
    word=' '.join(str(text).strip().lower().split('@')[0].split())
    if word in ('/more sunday','more sunday'):   # B11-E-1: the Sunday extras that left the card
        import message_diet
        return {'text':message_diet.sunday_details(ctx.get('db_path'),ctx.get('now'))}
    if word in ('/more newyear','more newyear','/more new year','more new year'):   # S1-K-1
        import new_year_plan
        return {'text':new_year_plan.text(ctx.get('db_path'),ctx.get('products_dir'),ctx.get('now'))}
    if word not in ('/more','more','vivaram'):
        return None
    import message_diet
    result={'text':message_diet.details(ctx.get('db_path'),ctx.get('now'))}
    try:   # P3-F-1: one monthly free-earning line
        import earning_digest
        line=earning_digest.more_line(ctx.get('db_path'))
        if line:result['text']+='\n'+line
    except Exception:
        pass
    if message_diet.notification_hours.local_now(ctx.get('now')).weekday()==6:
        import robot_health
        rows=robot_health.query(ctx.get('db_path'),"SELECT id,rule_text FROM learned_rules WHERE status='proposed' ORDER BY id DESC LIMIT 3")
        if rows:
            result['text']+='\nSunday Proposals:\n'+'\n'.join(f'#{aid}: '+str(rule).replace('\n',' ')[:150] for aid,rule in rows)
            result['keyboard']={'inline_keyboard':[[{'text':f'Approve Rule #{aid}','callback_data':f'imp:a:{aid}'},
                                                    {'text':f'Reject Rule #{aid}','callback_data':f'imp:r:{aid}'}] for aid,rule in rows]}
    return result
