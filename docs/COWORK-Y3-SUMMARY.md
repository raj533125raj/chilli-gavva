# COWORK Y3: the owner's phone

1. **Right answers:** 1,983 of 2,325 before, 2,379 of 2,385 now (every command and word, five stand-in robots). The six left are only slow (2.2 to 2.5 seconds). `docs/Y3-ANSWERS.md`
2. **His own sentences:** 32 of 100 understood before, 99.8 of the 417 I practised on, **85 of 100 on sentences the reader had never seen** (two separate exams, 123 and 102 sentences, the same result at first try). Wrong actions: 2 before, 0 now. Whatever changes something is asked back with a yes button.
3. **One short card:** at most four lines and one Next line that works; the rest waits behind "Inka". The 200 longest answers show 69 of 100 fewer letters at first sight and lose no word. Twelve commands to know (`/help`), `/find` for the rest, families of commands with buttons.
4. **Messages:** in 30 played days without him 22 messages, at most 4 a day. In an ordinary week 14. At night (22:00 to 08:00) nothing but a sale.
5. **Away:** `/away 14`, or by itself after five silent days. Only a sale, a full stop or a waiting buyer is told; one card when he is back. The longest wait of a question fell from 659 to 59 hours. `docs/Y3-AWAY.md`
6. **Instant answers:** 50 commands answered in seconds, everything else "Andindi" at once. 1,000 played messages: all answered, none twice, none lost. **Still OFF.**
7. **Nothing lost:** 2,000 random days with dead runs and Telegram away: 0 lost, after the test itself found and closed a hole. Strangers get no word in 25 of 25 cases. `docs/Y3-ONLY-HE.md`
8. **New commands:** /find, /why 57 (the story of a product), /did (true numbers of today or the week), /away. Questions it cannot answer (tax, law, health, passwords, the future) get an honest "not me" and who can. "Is there a problem?" no longer says "all fine" while one is open.
9. **Gates:** O1, O2, O3 and O4 are measured by the robot itself. O1 and O4 can turn green in the first days, O2 needs a whole week, **O3 stays yellow until instant answers are ON.**
10. **What the owner must do:** the one Cloudflare step in `docs/INSTANT-REPLY-STEPS.md`; then `/instant on`; and choose the wording of `/system` (`docs/y3-pictures/system-as-promise.png`).
11. **What the lead must do:** apply `docs/Y3-HANDOFF-pack-folder.patch` (lead) and `docs/Y3-HANDOFF-shelf-rows.patch` (Y6): with both, `/today` and `/shelf` stay under two seconds with 200 products, `docs/Y3-HANDOFF-instant-worker.patch` (Y5's alarm clock, needed for line 6), `docs/Y3-HANDOFF-system-words.patch` (if chosen). All four were tested while applied and then undone.
12. **Not checked:** a real phone, the real Telegram, the real Cloudflare account, a real buyer. The AI was not there in the sentence tests. Only three kinds of numbers (Drafts, products, sales) are compared with the database in every answer. The last run of the 224 affected test modules (5,001 tests, not the full suite) had no new red: two tests in `test_v1b_files` and `test_w2c_kits` are red on every Mac (a path of /tmp), also before Y3.

For Y6: in the 30 days two free samples got the same name ("Free sample: Family Monthly Budget Spreadsheet - Preview PDF").

From the endless list, still open: cutting `telegram_inbox.py` waits for the plan of chat Y2, which is not in this folder.

Pictures: `docs/y3-pictures/` (before and after, one week, a bad day, the first sale, /system, all parts with their commands). Every switch and its way back: `docs/Y3-SWITCHES.md`. New files: phone_*.py, away_mode.py, owner_watch.py, tg_find, tg_why, tg_away; tools/phone_*.
