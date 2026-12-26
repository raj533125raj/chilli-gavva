# COWORK-P1 summary (chat 1, branch robot-p1, not pushed)

1. A: When the AI is down, a clean rules draft now passes the checker by rules, so packs are not stuck at "Checker did not pass". 6 more proven specs were added, and a 7-day faked-clock test makes 4+ packs a day with the buffer never empty.
2. B: The council pass rate on 20 real-like drafts went from 10/20 to 20/20. Styled labels (**LABEL:**, ## Label) are read as the fixed labels, and no rule was made weaker.
3. C: The family budget 2027, debt payoff, freelancer set-aside and job application tracker each go draft → council → owner approval → build → truth → kit → autolist pick list in tests (the planner test needs poppler).
4. D: "New Year reset" bundle BUILD side: product.zip with one folder per pack, a cover and FACTS.json, with no pack that names another year. The listing side is P2's (docs/P1-HANDOFF-newyear-bundle.patch).
5. E: From 1 Dec, any old year on a dated product's page, cover or files is found. Live packs with one are queued once for the robot's rebuild, and an old year on the page only is reported (handoff patch for live_rebuild).
6. F: The digital planner can also be made in portrait. A QA report checks that every link stays inside the file, all tabs are on every page, the 20 MB cap and both orientations. Portrait turns on with docs/P1-HANDOFF-planner-portrait.patch.
7. G: Private KDP paperback interiors (6x9, 8.5x11, habit tracker and weekly planner) use the margins from KDP's public help, embedded fonts and a self-check. Nothing uploads.
8. H: Each week the niche scores get a small weight (±0.02 a week, capped at 0.90–1.10) from real views, sales and tagged sales. No data keeps the weight as it is.
9. I: Two more January types pass the score: 2027 Habit Tracker 28/35 and Sinking Funds Savings Tracker 29/35. They go into the normal approval path. Meal + grocery was skipped because food is off-limits.
10. Other chats' files were never edited. Every change they need is in a docs/P1-HANDOFF-*.patch file, tested while applied. Tests that need poppler are skipped on this Mac and run in the cloud.
