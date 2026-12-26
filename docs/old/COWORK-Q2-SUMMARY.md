# COWORK-Q2 summary (chat 2, branch robot-q2, NOT pushed)

1. 0B: the free-sample tests failed because my old P2 change put a long tracking link in sample.pdf; the PDF
   wrapped it and the check refused every sample. Fixed (short link + wrap-aware check). 10 of the 16 listed
   modules now pass here (with poppler). The other 6 are other chats' files (NOTE lines in PROGRESS).
2. A: store health from every public product page: 9/25 on first view, 7 pages without cover, 3 same-title
   groups, no old year. New store_health.py: one /todo row per problem type (max 5).
3. B: the 6 bad listings: junk titles (words not in the files) get the true title; 5-10 honest tags; the
   summary click holds the real sentence. #110 needs the word "Income" -> owner rename (safety rule kept).
4. C: title round 2 by REAL views: a challenger runs 7 days; fewer views -> old title back. No views -> no trial.
5. D: one "Goes well with" line per listing, only to products buyers can see today; never hidden or unlisted.
6. E: wrong categories and unbacked tags are fixed even when the full build is not possible; no fitting
   category -> one owner /todo item.
7. F: 7 faked days: /todo never over 5 rows, no duplicates, done rows never return. Fixed: "done" on a store row
   used to hide every later problem of that pack.
8. G: Sunday line "Store: 9 visible / 25, 12 need fix — /todo" + docs/old/Q2-HANDOFF-card.patch (message_diet, Q4).
9. H: the 16 "hidden" products are really on the store page after "Load more" (page data: total 25). One /todo
   row with clicks from Gumroad's help (Settings → Profile → section editor). Live tags include "adhd ..." words:
   flagged for the lead/owner.
10. Old tests changed (reason in each commit): test_p2_f1 link, test_ctg_public_store fetch list, test_cte_live_repair
    p62 tags, test_p2_c1_store_page wording. Protected state untouched. Nothing pushed.
