# Cowork Q4 summary (17 Dec, branch robot-q4, base 5fbaaddf, nothing pushed)

1. 0B: none of the 23 cloud failures comes from Q4 files. Most come from one free-sample check in gumroad_samples.py (chat Q2): the long paid link is split over two lines in sample.pdf, so no sample is built. The others go to P1 product files (Q1), docs/PINTEREST-RSS-TENGLISH.md (Q3) and draft_labels.py. Each one has a NOTE line in PROGRESS.
2. A calm alerts: one save problem = ONE calm Tenglish message + ONE "Save malli OK" message. The Doctor card, the old-code notice and "Robot 3 gantalu aagindi" for the same problem wait in /more. The door bell stays quiet while runs still happen (message_diet.py, always_on.py, door-bell worker).
3. B AI fallback: the router already tries the next free AI. /health now says in one line which AI works ("AI: Gemini, Groq down; Cloudflare pani chestondi — Drafts aagavu"). Tests use fake AIs.
4. C channel: 14 first posts (a tip + one real store product each, verified link, no money) are queued first. Nothing posts until /channel @name is set and Autolist is ON.
5. D welcome: a pinned welcome post draft in simple words. The owner says yes with "Todo yes welcome" or "/channel welcome yes"; it is posted and pinned once. The /todo row needs docs/Q4-HANDOFF-channel-welcome-todo.patch (owner_todo.py is Q2's).
6. E support N (buyer question reply): the buyer reply comes as its own message, ready to copy (3 lines, the public product title, no money). The robot never sends it to a buyer (Gumroad has no buyer-message API).
7. F cards: 7 simulated days, 14 real cards including Sunday: each is at most 3800 characters, with no repeated line, and every number matches its source. Fixed: the Sunday card showed "Proposals" twice with two different numbers.
8. G voice: "robot ela undi", "naa pani enti", "photos chupinchu", "sales enni" and "help kavali" (plus a few other ways to say them) run /status, /todo, /pics, /sales and /help. Unknown voice gets one clear line.
9. H score card: real numbers (Live 25 (store 9) · Kotha N · Visitors · Sales); anything with no data is listed plainly as "Data ledu: ...". The score goes before the Sunday extras pointer, so it shows.
10. Still for the lead: apply the Q2 sample fix and the welcome /todo patch; run the full GitHub-like suite in the cloud. Never pushed by Q4.
