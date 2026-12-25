# Every kind of product, before and after (V1-G, V1-H, V1-I)

Different pages in the A4 file, counted from the finished PDF: two pages with the same words (numbers left out) count once.

| Kind | Pages before | Pages now | Different before | Different now | Filled example | Guide page | Ink-saving copy |
|---|---|---|---|---|---|---|---|
| Teacher planner | 49 | 81 | 10 | 41 | yes | yes | yes |
| Baby tracker | 41 | 64 | 7 | 30 | yes | yes | yes |
| Fitness planner | 24 | 43 | 13 | 32 | yes | yes | yes |
| Kids chores and rewards | 24 | 43 | 14 | 33 | yes | yes | yes |
| Small business log | 35 | 67 | 8 | 40 | yes | yes | yes |
| ADHD planner | 25 | 47 | 9 | 31 | yes | yes | yes |
| Wedding planner | 13 | 50 | 12 | 47 | yes | yes | yes |
| Party planner | 13 | 48 | 12 | 47 | yes | yes | yes |
| Flashcards | 9 | 26 | 9 | 26 | yes | yes | no: the paper is white, the cards need colour |
| Habit tracker | 26 | 29 | 26 | 29 | yes | yes | new |
| Study planner | 32 | 36 | 32 | 36 | yes | yes | new |
| Recipe book | 25 | 26 | 25 | 26 | yes | yes | new |
| Wall art | 3 designs | 6 designs | 3 | 6 | not needed | PRINTING.txt | not needed |
| Signatures | 6 designs | 6 designs, 9 colours, signature maker | 6 | 6 | yes | yes | not needed |
| Digital planner, spreadsheets | not changed | not changed | 89 pages, 6 to 12 tabs | same | yes | yes | not needed |

## What a strict buyer would say after ten minutes, and what was done

**Teacher, baby, fitness:** 1 the coloured paper eats ink → white paper · 2 the same page forty times → new pages · 3 no example → EXAMPLE pages · 4 lines too pale on a home printer → darker lines · 5 the README named a wrong number of pages → counted from the file.

**Kids:** 1 writing lines ran through the certificate frame → own lines · 2 pale lines → darker · 3 no ideas for rewards that cost nothing → page "Choose a reward" · 4 no page for the parents → family talk page · 5 no print copy without colour → ink-saving file.

**Small business:** 1 only logs, no plan → products, orders, markets · 2 no page for one custom order → added · 3 monthly review in stiff words → plain words · 4 no example → added · 5 two colours that did not fit → one accent.

**ADHD:** 1 too many same pages → different pages 9 to 31 · 2 no place for sudden thoughts → "Empty my head" · 3 nothing for a low day → "One thing today" and "How to begin" · 4 no example → added · 5 much ink → ink-saving file.

**Wedding and party:** 1 robot words such as "(Blank)" and "[HOST / COUPLE]" → plain words · 2 only two guest pages → more, with addresses, tables and rides · 3 nothing after the day → thank-you and tidy-up pages · 4 no kitchen or drinks plan → added · 5 the README named other companies → removed.

**Flashcards:** 1 cards only, no way to learn with them → learning plan · 2 no games → added · 3 no empty cards → make-your-own page · 4 cream paper → white · 5 no record → practice pages.

**Habit, study, recipe:** 1 pale lines → darker · 2 no ink-saving file → added · 3 no page for jobs every few weeks → "Jobs that come back" · 4 no backward plan for a hand-in date → added · 5 menu and shopping on two sheets → one sheet with a cutting line.

**Wall art:** 1 "for personal use" and a page line across the print → the picture files carry nothing, the PDF only a tiny page number that the print check asks for · 2 the shop's name on the picture → gone · 3 print marks in the corners → gone · 4 only three designs → six · 5 the same quote could come twice → never.

**Signatures:** 1 the install text was not in English → English · 2 a buyer had to edit HTML by hand → signature maker, works without internet · 3 one colour per design → nine to choose from · 4 "LOGO / PHOTO" would stay in the real signature → leaves when empty · 5 no way to use an own picture → field for its web address.

## Ten pages that solve one problem (planner_ideas.py)

A year of bills · Papers that run out · Jobs that come back · Appointment sheet · Backwards from the date · A project and its twelve weeks · Books with a progress bar · A hard decision · Meals and shopping · Pocket week to fold.

Tests: `tests/test_v1_kinds.py`. Not checked: a real printer, a real tablet, a folded paper booklet, the signature inside a real e-mail program.

## Offline apps (path J)

One HTML file for each app: `app_kit.make(key)`. It works without internet and without an account; a rule in the page forbids every connection.

| App | Shop name | Free edition holds | Page on the site |
| --- | --- | --- | --- |
| invoice-desk | Freelancer Invoice and Quote Tracker | 5 quotes and invoices | /apps/invoice-and-quote-maker/ |
| year-budget | Family Budget Planner | 60 lines | /apps/budget-with-bank-file/ |
| study-plan | Student Exam Study Planner | 1 exam, 12 topics | /apps/exam-study-planner/ |
| week-board | Busy Family Week and Habit Planner | 25 tasks, 3 habits | /apps/week-and-habit-board/ |
| job-board | Job Seeker Application Tracker | 5 jobs | /apps/job-search-board/ |
| order-desk | Craft Seller Order Tracker | 5 orders | /apps/order-tracker/ |

The pack has the app, and a guide with two paper sheets in A4 and US Letter. One waiting Draft a day: `/apps on` (default OFF).

Measured in Chrome on this Mac on 24 December 2026: with 2,000 bank lines the page draws in 4 ms, the search in 30 ms, and all lines are there after a reload.
An app opened straight from the disk keeps its entries after closing (Chrome). Not checked: Safari, Firefox, a real phone, a real printer.
The shop pictures in `site_assets/apps` are real screenshots with the built-in example.
