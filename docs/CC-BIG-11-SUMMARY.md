# CC-BIG-11 summary (short, true, unstuck Telegram)

1. Stuck lines are gone: "Repair hold 3" now names the packs and their reason in /fixes, with a "Malli try N" button (one guarded repair round a day); the robot also re-checks held packs once a day and clears the ones that pass. A line that has not changed for 3 days leaves the card and waits in /more.
2. "Shop check (paata check)" is fixed: the shop check is written every day even when an update is not confirmed yet. The card says the real reason when it could not run (Autolist OFF, pause, no Gumroad token, Gumroad read failed). An update not confirmed for 2+ days goes to /fixes with the exact Gumroad click path and a "Fix chusanu N" button.
3. Sell test: the evening card shows only today's results ("#12 day 14 result — Change (title, cover)"), max 3; older ones stay in /selltest auto status.
4. Website truth: a green publish run where the deploy step was skipped is now "setup ledu", not "live". The card shows the one exact step (GitHub → Settings → Pages → Source = GitHub Actions) once, then only on Sundays.
5. Truth gate: the 4 live bad title shapes (buyer word twice, buyer word first, no product word) and the shared opening sentence are blocked for new listings; the live ones are queued for the guarded repair path.
6. Cards: max 5 lines and one Next every day. Sunday extras moved to /more sunday. Reminders (traffic, Pins, Gumroad profile, optional setups) come at most once a week.
7. New /todo: one list of everything that waits for you (max 5, most valuable first), each with a Yes and a No button and what happens after. The 24-hour rule only auto-approves today's drafts.
8. /pics N now sends one album per product: every picture BEFORE | AFTER side by side, with Approve / Reject / Approve all. Gumroad pictures change only after Approve (max 3 a day, link same).
9. New /traffic: the 4 free traffic switches (website live, channel, Pinterest, Search Console) with ✅/❌ and one exact step each. The evening card shows only "Traffic N/4 ON — /traffic".
10. Owner words: a new check (owner_lines_check.py + test) fails if a new owner reply line is English-only, uses bookish Telugu, or repeats a line; /why and /fixes reasons are now said in Tenglish. Owner to do: tap /todo once a day, set up the website Pages source if /traffic shows ❌, and approve the /pics albums you like.
