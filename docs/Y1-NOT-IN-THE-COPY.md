# What is NOT in the copies

The copies (Mac, chat, GitHub) hold: all code, the database, all products, the schedule, the numbers of the website.
They do not hold what is below. After `tools/memory_rebuild.py` do the parts in this order. A test compares the names here
with the names that the workflows really use, so nothing can be missing without a red test.

## 1. Keys (GitHub → repository → Settings → Secrets and variables → Actions)

GitHub never shows a saved key again. Keep every "must" key in a password app today, not on the day of the accident.

| Name | Kind | Without it | Where a new one comes from |
|---|---|---|---|
| DB_KEY | must | no copy can be opened, ever; nobody can make a new one | only from your own note (docs/Y1-KEY-TENGLISH.md) |
| TELEGRAM_BOT_TOKEN | must | the robot cannot write to you | Telegram: @BotFather, the command mybots, your bot, API Token |
| TELEGRAM_CHAT_ID | must | the robot does not know your chat | write to the new bot, then /start; docs/CLOUD_SETUP.md |
| GUMROAD_ACCESS_TOKEN | must | no listing, no sales numbers | Gumroad: Settings, Advanced, your application, access token |
| GEMINI_API_KEY | must (one AI is enough) | no new drafts | aistudio.google.com, Get API key |
| GEMINI_API_KEY_2 | may | less free AI per day | the same page, second key |
| GEMINI_AUTOFIX_KEY | may | no automatic repair | the same page, own key |
| GROQ_API_KEY | may | one AI helper less | docs/GROQ_SETUP.md |
| OPENROUTER_API_KEY | may | one AI helper less | openrouter.ai, Keys |
| NVIDIA_API_KEY | may | one AI helper less | build.nvidia.com, API key |
| ALWAYS_ON_URL | may | GitHub alone starts the robot, often late | address of the alarm worker, see part 3 |
| ALWAYS_ON_SECRET | may | the same | choose a new long word; the same one in the worker |
| CONTROL_SIGNING_KEY | may | the control page stays closed | choose a new long word |
| CF_ACCOUNT_ID | may | the alarm worker is not updated | Cloudflare: Workers, Account ID |
| CF_API_TOKEN | may | the same | Cloudflare: My Profile, API Tokens |
| CF_KV_NAMESPACE_ID | may | the same | Cloudflare: Workers, KV |
| PINTEREST_ACCESS_TOKEN | may | no pins through the official way | docs/PINTEREST-SETUP-TENGLISH.md |
| INSTAGRAM_ACCESS_TOKEN | may | no Instagram drafts | Meta for developers, your app |
| INSTAGRAM_ACCOUNT_ID | may | the same | the same page |
| YOUTUBE_CLIENT_ID | may | no videos | Google Cloud console, Credentials |
| YOUTUBE_CLIENT_SECRET | may | the same | the same page |
| YOUTUBE_REFRESH_TOKEN | may | the same | sign in once more with the two above |
| GITHUB_TOKEN | nothing to do | GitHub gives it to every run by itself | — |

Variables (the second tab of the same page), all "may": GEMINI_MODEL, GITHUB_MODELS, OPENROUTER_MODEL, PINTEREST_BOARD_ID.

## 2. Settings of the repository

1. Settings → Actions → General: allow all actions; Workflow permissions: read and write.
2. Settings → Pages: Source "GitHub Actions".
3. Repository public (free minutes and free Pages); Actions tab: press "I understand my workflows, enable them".
4. A new account name changes the address of the website. Search the code for the old name before the first run.

## 3. Outside GitHub

1. Alarm clock: Cloudflare worker (deploy/cloudflare_alarm_worker.js). A new repository name goes into GITHUB_REPO there.
2. Telegram: the bot, the public channel and who may post in it live at Telegram, not in the copies.
3. Gumroad: products, buyers, payouts and pictures live at Gumroad, not in the copies.
4. Google Search Console and other site checks: confirm the website again when its address changed.
5. The old git history (which code was changed when) is not in the Mac and chat copies; the robot does not need it.
