id: telegram-429
class: telegram_429
match: telegram 429, retry after, flood
auto: backoff_task

# 10. Telegram 429

Telegram asked the bot to slow down.

1. Wait for the 'retry after' time; the inbox already does this per message.
2. Cards are already merged (max 5 lines); do not send extra copies.
