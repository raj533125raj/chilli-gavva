# Listing truth map (CC-BIG-9, 9 Dec)

A research session read the PUBLIC store page (no login) and found six problems. For each one: which code
handles it today, what it misses, and the test that proves it. Tests live in `tests/test_cta1_truth_map.py`;
a test marked "expected failure" is a gap that a later CC-BIG-9 path closes (the path removes the marker).

## 1. Garbled text ("document editor", "Docs,,,", "on and download", "does not interviews")

**Real cause (reproduced, not guessed):**
- `product_builder._buyer_listing` → inner `plain()` runs `pin_ready.BRAND_CHECK.sub("", text)`. It DELETES
  Google, Gumroad, LinkedIn, Instagram, Facebook, Canva, Microsoft … and leaves the empty slot:
  "Purchase the product on Gumroad and download" → "Purchase the product on and download";
  "for LinkedIn, Twitter, Instagram, Facebook, and" → "for , Twitter, , , and";
  "Open in Google Sheets" → "Open in Sheets"; "PDF, Google Docs, Canva, and Excel" → "PDF, Docs, , and spreadsheet".
- `title_safety.sanitize_claim_text` (called again by `listing_builder.build`) swaps every "Word" for
  "document editor" unless the line says "for/works in Word", and `HYPE_RX` deletes "guarantee" even inside
  an honest negation: "does not guarantee interviews" → "does not interviews".
- `listing_lint` checks money, brands and caps, but has no check for double commas, dangling words or
  repeated words, so the broken text passed every gate.

Tests: `Problem1Garbled.*` (4 reproduce the cause, 1 needs a new lint check). Fixed in PATH-TB.

## 2. Titles that lie ("Families Budget" on a pet tracker, "Freelancers" on an event budget, 3 x "Applicants Resume Bundle Pack")

- Handles now: `title_truth.truth_reasons` (CSB-1) + `gumroad_retitle.needs_retitle/title_mismatch` +
  `gumroad_retitle.require_unique` (CC-BIG-6). These run only for robot autolist and the guarded retitle.
- Misses: the owner's manual sell-test kit (`selltest_listings.PROFILES`) gives every "sheets" pack the same
  keyword "Budget Spreadsheet" and every resume pack "Resume Bundle"; the buyer word comes from a fixed list.
  That is where "Families Budget Spreadsheet Template" and "Applicants Resume Bundle Pack" came from.
  No title is built from the real file facts (sheet names, file names).
- Tests: `Problem2TitlesThatLie.test_title_truth_flags_families_budget_on_event_planner` (passes: the
  existing check would catch it), `...test_selltest_profile_keyword_is_not_family_budget_for_every_sheet`
  (gap). Fixed in PATH-TD.

## 3. Claims not in the files ("seven templates", PDF / Slides / PNG, flashcards, refund, forum, email support)

- Handles now: `truth_check.promises` checks page / sheet / tab counts, A4 / Letter, Excel, dashboards,
  formulas, charts and named parts — but only in the SOURCE folder's listing.md / README.md.
  `title_safety.UNPROVEN_RX` removes a few words (charts, stickers) when evidence is passed.
- Misses: "templates" counts, formats the files do not have (PDF, Slides, PNG, .gsheet), bonus words
  (flashcards, guide), and service promises (refund, community, support). The final live text (after
  `selltest_listings` / `listing_builder`) is never re-checked against the files.
- Test: `Problem3ClaimsNotInFiles.test_seven_templates_with_two_files` (gap). Fixed in PATH-TC.

## 4. Pack-57: page about social media, files are a resume kit

- Handles now: `title_truth` catches a wrong TITLE (CSB-1 used pack-57 as its example).
- Misses: the DESCRIPTION topic is never compared with the files.
- Test: `Problem4PageVsFiles.test_social_media_page_for_resume_files` (gap). Fixed in PATH-TF.

## 5. Five finance pages open with the same sentence

- Cause: `selltest_listings.PROFILES['sheets']` has ONE fixed opening line ("Scattered records make …")
  for every spreadsheet pack.
- Handles now: `gumroad_retitle.require_unique` compares titles only.
- Test: `Problem5SameOpening.test_same_first_sentence_on_two_listings` (gap). Fixed in PATH-TD.

## 6. Public store shows 9, robot counts 12

- Handles now: `listing_repairs.run` saves `shop_check.total` from the official API (published, not deleted).
- Misses: nothing compares that list with what a visitor sees on the public profile page.
- Test: `Problem6PublicCount.test_public_page_count_compared_with_api` (gap). Fixed in PATH-TG.

## Delivery wording (extra)

`listing_description.make` writes "Download product.zip from your receipt and unzip it". The robot uploads
product.zip (`gumroad_autolist` → `client.upload_file(pack.zip_path)`); the hand-upload folder
(`gumroad_handoff.FILES`) also holds product.zip. Checked in PATH-TI.
