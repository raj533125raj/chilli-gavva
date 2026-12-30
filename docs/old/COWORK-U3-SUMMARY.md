# COWORK-U3: strangers find us (24 December 2026)

1. New free pages: 2027 calendars (13 pages, 132 PDFs), January kit (one ZIP), 8 more tools, 20 more guides. Guides 65 → 85, tools 12 → 20.
2. The 2028 calendar opens by itself on 1 July 2027. It has no holidays yet: the official 2028 lists were not read.
3. Pins: 0 → 437 pictures for free pages, with own words. Six feeds, at most 10 new pins a day. The robot posts nothing itself.
4. Every page has at least 3 links in and 3 links out (147 pages checked, 0 problems).
5. The home page and the pins follow the months until December 2027 by themselves.
6. Owner step 1: send `/pinterest start` and follow four short messages. Pinterest shows our pins only after that.
7. Owner step 2: answer the articles question in `/todo` once ("Todo yes articles"). Without it the guides stay offline.
8. For the lead: read and apply `docs/old/U3-HANDOFF-setup.patch` (one line in /setup). U6 can use `site_assets/january-kit`.
9. Not checked: a real Pinterest account, the live site and feeds, the owner's Search Console, real paper. Nothing was pushed.
10. No visitors or sales are promised. Search engines and Pinterest need weeks. Look at `docs/U3-WEEKLY-LOOK.md` every Sunday.

## Size and speed (U3-L-1)

Measured on this Mac on 24 December 2026, with a test site: all 85 guides, all 437 pins released, the 2028 page open.
The test site has 6 packs with empty covers. The pictures of the real packs are not in these numbers.

| What | Limit | Measured |
|---|---|---|
| Whole site | 200 MB | 48.6 MB (pins 37.6, calendars 4.2) |
| Building the extra pages | 4 minutes | 3.9 s (again: 2.3 s) |
| Home page, first view | 900 KB | 20 KB |
| Home page with every picture | 900 KB | 698 KB, without pack covers |
| Free tools page with every picture | - | 1176 KB, pictures load while scrolling; first view 22 KB |
| January kit, first view | - | 106 KB |
| Calendar page 2027, first view | - | 122 KB |

## Tests (U3-Z-1)

59 test modules that touch the changed files, and the three guards. Four tests fail, and all four failed before U3 too (checked on commit a4e7c152):
three because of one sentence in `tg_golive.py` line 36 (the lead's file), one in `test_s1_fgh_site` (articles question).
Not run because they were red before: `test_workflow_scripts_run`, `test_cxlg_rehearsal`. The full suite was not run.
