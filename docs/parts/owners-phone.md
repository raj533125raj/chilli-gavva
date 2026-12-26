# Owner's phone

Reads the buttons and words of the owner, writes the morning and evening card.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 130 | 28,894 | 387 | 22 | 16 |

## When it works in a run

- Step 30, Get the free video tool when a short video is due: `tg_shorts.py`
- Step 31, Telegram inbox (buttons, commands, new draft alerts, daily report): `telegram_inbox.py`
- Step 39, Save state: `status_card.py`

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `notify.py` | 155 | 67 | 20 | Notification module — alerts when approvals pile up or errors occur |
| `tg_listed.py` | 360 | 60 | 77 | Telegram plugin |
| `tg_menu.py` | 648 | 52 | 15 | Telegram Plugin for Greetings, Menu, and Help |
| `message_diet.py` | 650 | 37 | 70 | One owner message budget shared by every automatic Telegram transport |
| `telegram_inbox.py` | 3,214 | 31 | 192 | Telegram inbox |
| `notification_hours.py` | 25 | 23 | 8 | Owner notification hours |
| `owner_todo.py` | 566 | 13 | 26 | CC-BIG-11 F-1 / F-2: /todo — ONE list of everything waiting for the owner, most valuable first, max 5 shown |
| `owner_titles.py` | 63 | 11 | 3 | One word-safe buyer title for every owner-facing product surface |
| `today_card.py` | 516 | 11 | 6 | ONE card a day |
| `daily_report.py` | 486 | 8 | 38 | one short Telegram health report a day, plus a weekly letter on Sundays |
| `owner_private.py` | 9 | 8 | 4 | Explicit private-owner text |
| `telegram_diagnostics.py` | 340 | 8 | 6 | Count Telegram outcomes using a closed vocabulary |

## What the owner can type

`/ab` `/accounts` `/affiliate` `/approve` `/apps` `/asset` `/assets` `/autoapprove` `/autofiles` `/autolist` `/blog` `/boards` `/books` `/bundle` `/buyercheck` `/buyerready` `/calendar` `/carousel` `/channel` `/covers` `/cubes` `/dashboard` `/decide` `/doctor` `/drafts community` `/dup` `/extras` `/faq` `/files` `/fixes` `/google` `/gumroad` `/health` `/help` `/hidden` `/ideas` `/india` `/insta` `/instagram` `/instant` `/keep` `/keywords` `/kit` `/landing` `/launch` `/lint` `/list` `/listed` `/listnext` `/logs` `/marketing` `/meme` `/memechannel` `/memes` `/menu` `/money` `/more` `/newyear` `/next` `/office` `/ops` `/order` `/orders` `/pack` `/packs` `/paper` `/partners` `/pause` `/pics` `/pictures` `/pins` `/pinterest` `/pipeline` `/post` `/posted` `/preflight` `/prices` `/question` `/rd` `/ready` `/receipt` `/reel` `/refund` `/reject` `/relist` `/reportpdf` `/restore` `/resume` `/reviews` `/rules` `/sales` `/samples` `/second` `/selfcheck` `/sell` `/selltest` `/seo` `/seokit` `/settings` `/setup` `/shelf` `/shelves` `/shoppage` `/shorts` `/site` `/sitelook` `/status` `/storekit` `/talk` `/team` `/teams` `/today` `/todo` `/traffic` `/trends` `/undo` `/unlist` `/upload` `/verifytag` `/versions` `/view` `/voice` `/week` `/weekpack` `/yearplanners` `/youtube`

## What it remembers

| Table | Made in |
|---|---|
| `button_log` | `telegram_inbox.py` |
| `campaigns` | `report.py` |
| `card_overflow` | `message_diet.py` |
| `card_quiet` | `card_quiet.py` |
| `chat_memory` | `chat_brain.py` |
| `listed_packs` | `tg_listed.py` |
| `media_items` | `media_brain.py` |
| `message_events` | `message_diet.py` |
| `message_incidents` | `message_diet.py` |
| `message_sends` | `message_diet.py` |
| `office_receipt_outbox` | `control_inbox.py` |
| `office_requests` | `telegram_inbox.py` |
| `owner_assets` | `owner_assets.py` |
| `shorts_sent` | `tg_shorts.py` |
| `telegram_state` | `tg_settings.py` |
| `todo_done` | `owner_todo.py` |

## Files that no test opens by name

They may still be played on the way to something else.

- `tg_books.py`, 165 lines
- `tg_buyercheck.py`, 22 lines
- `tg_buyerready.py`, 24 lines
- `tg_community.py`, 55 lines
- `tg_gumroad.py`, 25 lines
- `tg_instagram.py`, 19 lines
- `tg_memes.py`, 126 lines
- `tg_more.py`, 34 lines
- `tg_paper.py`, 34 lines
- `tg_rd.py`, 53 lines
- `tg_restore.py`, 40 lines
- `tg_selfcheck.py`, 16 lines
- `tg_shelves.py`, 167 lines
- `tg_traffic.py`, 18 lines
- `tg_verification.py`, 43 lines
- `tg_voice.py`, 34 lines
- `today_help.py`, 28 lines
- `today_pictures.py`, 50 lines
- `today_words_more.py`, 34 lines
- `tools/owner_reading_list.py`, 128 lines
- `tools/phone_pictures.py`, 175 lines
- `tools/sixty_days.py`, 222 lines

## Big files, over 1,000 lines

`telegram_inbox.py` 3,214.
