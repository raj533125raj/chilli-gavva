# Cutting telegram_inbox.py (Y3-L-11)

Chat Y2 was to write this plan; it never reached this folder, so chat Y3, who owns the file, wrote it.
Rule: only whole parts move, the code text stays the same, and every old name still works as `telegram_inbox.<name>`.

| Piece | New file | What moves | Tests that prove it |
|---|---|---|---|
| 1 | phone_base.py | card frame, last cleaning of outgoing text | test_telegram_inbox, test_cxrc_words |
| 2 | phone_office.py | safe and risky wishes, office requests, the yes question | test_telegram_inbox, test_kd_owner_text |
| 3 | phone_crash.py | a broken command: note for the doctor, one line a day | test_ccd1_error_once |
| 4 | phone_drafts.py | card of a Draft, waiting list, approve and reject texts | test_telegram_inbox, test_cxle_drafts |
| 5 | phone_status.py | /status, /pipeline | test_telegram_inbox, test_cxk_owner_week |
| 6 | phone_packs.py | Packs, Posts, week and marketing texts | test_o12_marketing_cmd, test_w4b_assets |

Stays on purpose: everything that talks to Telegram (sending, reading, buttons, the run itself). Many tests put a stand-in
for exactly these names into `telegram_inbox`; moving them would make those stand-ins miss, and a real message could leave.
Names a test may replace (`get_state`, `set_state`) are looked up in `telegram_inbox` when the function runs.

Going back: revert the commits of one piece, newest first.
