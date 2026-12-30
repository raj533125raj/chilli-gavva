# COWORK T5 — 10 simple lines

1. **Channel**: the robot sees the channel when you forward a post, send its name or make the bot admin; a 30-day plan with pictures is ready. You: `/channel on`.
2. **Channel page**: picture, description and welcome post are ready. You: `/channel page`, then yes.
3. **Videos**: one 12–20 second video a day comes to your chat, with 30 January scripts. You: `/shorts daily on`, then Share.
4. **Instagram**: 5 pictures and a caption for one product. You: `/insta 12`, then post by hand.
5. **YouTube**: upload stays OFF; `/youtube status` names the one missing thing.
6. **After buying**: thank-you words and START-HERE text. You: `/receipt on` (3 products a day, your own words stay, undo works).
7. **Refund rule and New Year code**: you choose with `/refund` and `/newyear`. No choice means nothing changes.
8. **A sale**: practised with a pretend store. Two mistakes are fixed: the thank-you draft used an inside title, and a refunded buyer got a review reminder.
9. **Samples, visitors, answers**: next 5 samples by season (`/samples`), a visitor number that names the robot's own reads, 18 full answers to post by hand (`/drafts community`).
10. **Not checked**: real Telegram, real Gumroad, real Google and a real video file (the video tool is missing on this Mac).

Pictures: `docs/t5-pictures/` (03 is the video frame set).

## For the lead
- Apply after review; each was tested while applied, then undone: `docs/old/T5-HANDOFF-telegram-inbox.patch` (S1), `T5-HANDOFF-samples.patch` (S1),
  `T5-HANDOFF-start-here.patch` (T1/T2), `T5-HANDOFF-refund-page.patch` and `T5-HANDOFF-visits.patch` (T4 and the owner of the store checks).
  `tests/test_t5_handoffs.py` wakes up for each patch.
- Evening lines to connect (`evening_line(db_path, now)` and `mark_reported(db_path)`): receipts, refund_choice, newyear_offer, discover_goal, sample_plan.
- Everything new is OFF until the owner turns it on. T4's list of things to share was not there yet; the channel uses the live free tools until then.
- Whether Gumroad counts a plain read of a product page as a view is not proven for our shop. Compare the numbers after one week.
