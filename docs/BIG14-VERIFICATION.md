# BIG-14 verification

Runtime and tests are committed at 47dcdc0 on robot-cx14. The final commits
record this evidence and the owner summary. Nothing was pushed, and no live
Gumroad, Pinterest or other account action was performed.

The complete scripts/ci_parity.sh run passed with Python 3.11, Pillow 11.3.0 and
four workers in the same isolated checkout. Tests ran after a real encrypted
save committed archive parts, the version pointer and the paired database;
the old single archive was absent. Twelve actual buyer packs across six formats
were retained and checked again after the saved-state cycles.

Total tests run: 9585 | Failures: 0 | Errors: 0 | Skipped: 18 | Time: 1201.91s

All 427 modules passed, dispatched as 433 chunks. Independent format sweeps and
robot-day scenarios run separately; command and secret sweeps retain shared
fixtures. No existing quality gate or correct assertion was relaxed.

| UTC | Clock-sensitive modules | Tests | Failures | Errors | Skipped | Result |
|---|---:|---:|---:|---:|---:|---|
| 19:45 | 103 | 2500 | 0 | 0 | 7 | OK |
| 01:15 | 103 | 2500 | 0 | 0 | 7 | OK |
| 07:00 | 103 | 2500 | 0 | 0 | 7 | OK |

The saved snapshot is 1ac41bffaebca06ade2d58eafee4682f273c5757, with parent 47dcdc02c385bc753cf2d3642591fec3778b90fc.
Its restored state completed 3 actual robot cycles, 42 steps,
zero failed runs, zero errors and 3 built packs with offline API responses.
The twelve original fixture buyer ZIPs and listings remain valid after those cycles.

All twenty protected tracked state files match main-merge baseline ca745a8.
The three quality-gate modules are unchanged from that baseline. The office app
was untouched. git ls-files .jobs is empty, and no second persistent test checkout
was created. Job progress stays untracked.

The focused sample checks also prove that a continuing paid backlog cannot
starve samples: paid niche variety remains on the first day, then samples receive
priority from the next day within the same two daily slots. Free listings use
actual content pages and the same complete buyer-description template as paid
listings. The owner OFF switch, pause, gates, reservations and undo still apply.

Launch offers require the owner's chosen launch_percent_off in the private
per-pack listing profile. No percentage is invented or written into public copy.
The official percent endpoint receives an exact seven-day native validity window;
readback must confirm it before Site or Pin copy mentions the code. Missing or
uncertain expiry prevents advertisement and triggers cleanup of a known offer.
This uses the current [Gumroad offer API implementation](https://raw.githubusercontent.com/antiwork/gumroad/main/app/controllers/api/v2/offer_codes_controller.rb)
and [discount-code guide](https://gumroad.com/help/article/128-discount-codes).
Free pricing uses Gumroad's [documented pay-what-you-want feature](https://gumroad.com/help/article/133-pay-what-you-want-pricing).

Last five full-suite lines:

```text
  104.61s - chunk_199_test_formats_3
  101.69s - chunk_46_test_ccf_autofix_drill
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```
