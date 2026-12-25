# Every step the owner can do (V5-A-1, 24 December 2026)

Read from the code, not tried on the real accounts. **Minutes are guesses, nobody has timed them.**
"Helps" = how much it helps the first sale: 5 = most, 1 = least. This is a judgement, not a measurement.

## 1. Once, inside Telegram (one tap)

| Command | What for | Must be ready first | Min | Helps | What he sees when it is done |
|---|---|---|---|---|---|
| /golive | one yes for new files, photos, website look, shop page, channel, video, thank-you words, articles | robot sells (/autolist on) | 1 | 5 | ON marks in the card |
| /refund | one refund rule on every product | shop is live | 1 | 4 | "Refund rule store lo undi" in the evening card |
| /prices | price table, one yes | new files live, a price that should change | 2 | 3 | /prices status counts |
| /newyear | one code, 26 December to 10 January | shop is live, right days | 1 | 4 | "New Year offer nadustondi" |
| /samples on | free samples that lead to a pack | shop is live | 1 | 3 | sample list with links |
| /extras | facts table on pages, code without typing | shop is live | 1 | 2 | ON marks |
| /second on, /second yes 10 | next-pack line, code for buyers only | /receipt on for the code | 1 | 2 | ON mark |
| /shelf | which doubles leave the shop | two products say the same | 1 | 2 | names of the packs |
| /week on, /shorts daily on | videos in the chat | nothing | 1 | 2 | the first video |

## 2. Once, outside Telegram (an account or a setting)

| Command | What for | Must be ready first | Min | Helps | What he sees when it is done |
|---|---|---|---|---|---|
| /setup site | website online | GitHub login | 2 | 5 | "Website LIVE" |
| /setup channel | Telegram channel | nothing | 3 | 3 | channel name in /channel |
| /setup bio, hidden | store text, products visible | Gumroad login | 2 + 3 | 4 | robot reads the public page |
| /setup google, bing | search engines find us | website live | 3 + 2 | 3 | "tag LIVE" |
| /pinterest start | pins are shown | website and feeds live | 10 | 4 | "Pinterest 4/4" |
| /books + Amazon account | paper books | identity, bank, tax: only he | 30 | 4 | "Amazon check lo" |
| /order link + Contra | custom orders | profile | 15 | 4 | our "Made for you" page |
| /youtube | shorts online | channel, for automatic upload a long setup | 10 | 2 | test video answer after 24 hours |
| /partners notion | second shop window | import into Notion by hand | 40 | 2 | review by Notion |
| /partners link | partner programme | sign-up form in Gumroad | 3 | 2 | /partners/ page |
| Google Play Books | second book shop | account, bank | 30 | 1 | not in the code before V5 |

## 3. Again and again

| Command | What for | Must be ready first | Min | How often | Helps |
|---|---|---|---|---|---|
| /order, /orders | a client waits | a message from a client | 5 | when it happens | 5 |
| /partners | places that may recommend us | a free page online, or a listed pack | 2 for each message | daily | 4 |
| /reviews start | first honest ratings | listed pack and a free link | 5 | until 20 copies | 5 |
| /books N | one book upload | Amazon account | 10 | 2 a week, Amazon's rule | 4 |
| /partners place | free lists and directories | website live | 3 | one a day | 3 |
| /drafts community | one public answer | nothing | 5 | one a day | 2 |
| /week videos, /week done | plan 7 videos | /week on | 10 | weekly | 2 |
| /insta week | 7 picture sets | nothing | 2 a day | weekly | 1 |
| /keep | one decision for each product | 100 real visits | 2 | Sunday | 2 |
| /todo | shop repairs, designs, files | something waits | 2 each | when it happens | 3 |
| /pics, /pics approve N | one design | design ready | 1 | when it happens | 3 |

## 4. Doubles

| What | Where it is asked | What V5 does |
|---|---|---|
| articles, better files | /golive, /todo and its own command | one task "golive" |
| Pinterest feeds | /setup pins, /pinterest start, "Todo done pins rss" | one task "pinterest"; all three already share one mark |
| products not visible | /setup hidden, /todo hidden, /todo profile, /hidden | one task from /setup |
| channel | /setup channel, /channel @name, /golive 5 | one task "setup channel", then /golive |
| free places | /todo dirs, /partners place | one task "place" |
| New Year code | /newyear, /money next step, /extras auto | one task, /extras comes after it |
| evening card | up to 17 extra lines, many say "do this" | the card in the morning says it once |

## 5. Dead ends found in the code

| Dead end | Proof | Repair |
|---|---|---|
| The pictures of /golive with the one yes never come by themselves | `telegram_inbox.send_morning_sell_card` is the only caller of `golive.morning_album`, and nothing calls it | the morning card offers "golive" first |
| /today is a built-in word: a new file tg_today.py is never asked | `telegram_inbox.process_updates`, list of built-in words | docs/V5-HANDOFF-telegram-inbox.patch; the buttons and the plain words work without it |
| /second yes makes a code that nobody sees when /receipt is off | `second_pack.card_text` | the task waits until the thank-you words are on |
| /extras auto does nothing without a New Year code | `shop_extras.card_text` | the task waits for the code |
| /partners says "no place today" while the free pages are offline | `tg_partners._today` | the task is not offered before a link is really online |
| /week kit is told to go before /week done, although nothing has to be planned | `tg_week.facebook` | the video task appears only when videos wait |
