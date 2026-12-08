id: telegram-token
class: telegram_api
match: bot token, getupdates, sendmessage, 409 (another program, unauthorized
auto: log_only

# 14. Telegram Token

Telegram refused the bot (token, or another program reading the same bot).

1. No automatic fix: the owner checks TELEGRAM_BOT_TOKEN and stops any other copy of the bot.
2. The robot keeps working; replies wait until Telegram works again.
