"""Owner notification hours; explicit command replies remain available all night."""
import datetime as dt

IST=dt.timezone(dt.timedelta(hours=5,minutes=30))


def local_now(now=None):
    if isinstance(now,(int,float)):
        now=dt.datetime.fromtimestamp(now,dt.timezone.utc)
    now=now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:now=now.replace(tzinfo=dt.timezone.utc)
    return now.astimezone(IST)


def quiet(now=None):
    local=local_now(now)
    minute=local.hour*60+local.minute
    return minute<480 or minute>=1320          # Y3: 22:00 to 08:00; only a sale is told (message_diet.dispatch)


def urgent(text):
    import telegram_diagnostics
    text=str(text or '')
    return (text.startswith(('Auto-fix pani chesindi','Chilli Gavva: run FAILED','Cloudflare token ki'))
            or telegram_diagnostics.looks_like_error(text))
