# COWORK-V4: products for India, 25 December 2026

1. 34 Excel workbooks for Indian shops, homes and groups: kirana, tuition, society, hostel, tailor, tiffin, staff, milk, family, medical shop, gym, bakery, driving school and more. Files in the repo 2746 -> 2953; 1 old file changed (deep_sheets.py, 4 lines).
2. One switch changes headings, menus and help to English, Hindi or Telugu. Tamil, Kannada, Marathi and Bengali lists are ready but switched off ([picture](../v4-pictures/four-languages.jpg)): no native reader has checked them. Each pack has a picture guide (A4 in three languages, US Letter in English).
3. Ten strict test users (played by the computer, before the last 18 workbooks) typed a year of rows: 815 results counted a second time, 815 equal. Four kinds of wrong typing now show up in colour.
4. 4 printable exam planners, 19 free files and 18 pages for India on the website.
5. 32 pictures ([picture](../v4-pictures/forward-2.jpg)), 51 texts and 20 silent films ([picture](../v4-pictures/films-2.jpg)) to forward. The films lie in `.jobs/v4-films` on this Mac. `/india` gives one a day; the robot sends nothing to anyone by itself.
6. `/india answers`: 10 answers in Telugu to likely questions. `/india price`: three ways to a price in rupees ([V4-RUPEE-PRICE.md](../V4-RUPEE-PRICE.md)). Nothing was changed at Gumroad.
7. The shop pictures show each trade's own invented rows ([picture](../v4-pictures/shop-look.jpg)). This needs patch 1 below.
8. **Owner, 1:** let someone who reads Hindi and Telugu look at the 60 words in [V4-WORDS-CHECK.md](../V4-WORDS-CHECK.md).
9. **Owner, 2:** open one workbook on your phone and in real Excel, and choose Hindi once on the Settings tab.
10. **Owner, 3:** tell the lead yes or no for the three patches below.

## Patches for the lead (each still applies; none is applied)
1. `V4-HANDOFF-shop-pictures.patch`: without it the pictures of Indian packs show empty "(formula)" boxes. Apply it before one goes into the shop.
2. `V4-HANDOFF-deep-planner.patch`: the exam planners with all their pages.
3. `V4-HANDOFF-secret-guard.patch`: lets the films into git. It makes the guard skip .mp4 files, so it is the lead's decision.

## Not checked
- Real Excel, a real phone, Google Sheets. Formulas were worked out by our own checker.
- A native reader of any of the six Indian languages. In the four new ones some long headings need three lines.
- Whether anybody buys or forwards. No sale is promised.
- The first 8 films show the sheets as they were before the ten-user repair.
- The full test suite was not run (job rule). Red now and also red in a copy without this work: test_t2_january_packs (5), test_b11_i_owner_words (1), test_mockups (1), test_ccb2_truth_promises (1), test_x25_live_rebuild, test_p1_pack_stops.
- test_v4b_wallart is green alone; it can turn red when two test runs share the Mac's temporary folder.
- The V4 workbook tests need about 75 seconds together; the job asked for 60.
