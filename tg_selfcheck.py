"""Owner entry point for the same isolated daily Telegram check."""
from tg_menu import owner_reply
COMMANDS = [{'cmd':'/selfcheck','words':['selfcheck','self check'],
             'help_en':'Check every owner command safely', 'help_te':'Owner commands anni check cheyandi'}]


@owner_reply
def handle(text, ctx):
    if str(text).strip().lower() not in {'/selfcheck','selfcheck','self check'}:
        return None
    import os
    if os.environ.get("CHILLI_SELFCHECK") == "1":
        return {"text":"Self-check ippudu nadusthondi.\nNext: /status"}
    import phone_later
    import telegram_selfcheck as check
    phone_later.ask(['selfcheck'], ctx.get('db_path'))      # playing every command takes long: the robot run does it
    return {'text':check.line(ctx.get('db_path'))+'\nKotha check robot next round lo chestundi.\nNext: /status'}
