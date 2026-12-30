# COWORK-R1 summary (22 Dec 2026)

1. Why 0 were listed: when the first 2 packs were held, the robot tried the same 2 again and again and never reached the good packs behind them. This was reproduced in a test. Which stop really hit on 18-22 Dec is not proven: the private data is not readable here.
2. Fixed listing: held packs go to the back, an unclear result blocks only its own pack, and every 0 day has one plain reason. The limit of 2 a day and all safety checks are unchanged. Only 1 new pack was ready on the card, so more new packs are also needed.
3. Fixed Google tag: a pasted tag asks for a publish at once, and the robot sends one message when the tag is LIVE. The real live site was not checked.
4. Fixed replies: /site, /selltest, /sell and "epati varaku enni sell chesavu" give the real answer in 5 lines or less.
5. Fixed work count: "Mee pani" counts only setup steps the owner can do now plus at most 5 /todo rows.
6. Fixed titles: doubled words and health words (ADHD) are caught in packs, Drafts and live names. Live names change through the guarded retitle: at most 3 a day, and only once per product.
7. Fixed unknown messages: a command from a newer update says so; other text gets the 2 closest commands. The GitHub look was tested only with a fake GitHub.
8. Proof: the owner's messages are kept as a test (tests/test_r1_h_replay.py). The old code fails it, the new code passes. Final test runs: 4638 OK and 2032 OK. The lead still runs the full check.
9. Blocked / not changed: a product already retitled once is not retitled again; a refused Gumroad sales login (401/403/404) still turns listing OFF, for safety.
10. Handoff for Codex: docs/old/R1-HANDOFF-card-listed-reason.patch (morning card shows why 0 were listed). It still applies cleanly.
