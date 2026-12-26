1. BIG-16 work is saved locally on robot-cx16; nothing was pushed.
2. Fallback code must have completed a saved cycle; code over a day behind, or failing two saves, gives way to current code.
3. After two failed saves, normal messages pause; one warning and one recovery update prevent repeated notices.
4. Status files, scheduler locks and product pointers are replaced atomically to prevent partial files.
5. Duplicate owner commands in one batch run once, before plugins can resend pages or files.
6. Routine tests ran 144 checks in 10.875 seconds locally on four workers; changed code gets full tests, with nightly checks at 02:00 IST.
7. New paid listings and free samples can post checked covers and public links to the buyer channel, at most three posts per day.
8. The site and new Pins link the channel; the five-line owner guide is docs/CHANNEL-TENGLISH.md.
9. Full tests passed: 9,661 tests, no failures, 18 skips; four clocks, twelve packs, saved cycles and both selling-day modes passed too.
10. Owner: create a public Telegram channel, make the bot an admin, then send /channel @name; keep approved autolist enabled, and use /channel off to stop posts.
