# Final parity corrections

The first final run used runtime `2bfd385c`. It exposed these cross-suite issues:

- The old week replay expected one long cube message. The updated assertion
  requires every actual member and state, five-line pages and no delete controls.
- The planner fixture labelled March quiet, but the new four-week wedding window
  starts in March. It now proves August 18 has no active season, then retains the
  original linked-planner selection, format and deduplication checks.
- Two owner-alert tests expected daily reminders and suppression of a new incident
  after recovery. These conflict with X26-O's one alert per incident plus recovery.
  They now require silence across days and one fresh alert after recovery.
- The exact plugin count increases from 47 to 50. The test keeps the exact count,
  adds explicit names for the three new handlers and retains dispatch/style checks.
- The Sunday memo was long enough to displace a pending retitle report. Memo
  names are now bounded in the final action line. The original real retitle
  delivery test is retained and additionally requires the Sunday `/next` link.
- Cube command metadata now uses the documented literal interface, so the public
  command check sees it. References explaining absent instruction/idea files use
  plain prose; no missing file or fictitious rule was introduced.

Correction validation: week replay/repo-clean/cube/guards Ran 96 tests in 11.835s
OK; affected card/alerts/calendar/dispatch/docs/memo/replay/cubes/guards Ran 447
tests in 29.032s OK. No score, approval, truth, publishing or test gate was disabled.
The complete exact final parity was rerun after the corrections; final proof follows below.

The second diagnostic full suite ran 11630 tests in 1413.35 seconds with three
failures and no errors. Its first clock check was stopped after preserving logs.
Two marketing-report tests showed that merely shortening the memo still displaced
existing card facts. The memo now joins the existing final action line, preserving
the established title and all report rows; the marketing tests additionally
require the memo link beside their original reports.

The remaining save-safety test depended on the real wall clock and crossed into
quiet hours during this long job. It now uses explicit daytime and quiet clocks,
retains the original save-pause/manual-reply assertions, and additionally proves
that quiet-hour sales defer while a real save alarm is delivered.

The first failed run's 11677 total was inflated by 47: its repo-clean failure
printed an embedded week-suite summary (62) before its own summary (15), and the
existing runner reads the first summary. That chunk correctly counts 15 after
the fix. No 47-test suite was removed; the same 715 modules and 721 chunks run.

Second-correction validation: marketing/traffic rehearsals, save safety, real
retitle delivery, memo, thirty-day replay, body limits, watchdog, durable receipts,
live-shaped message day, weekly scores, seven-day cards and mandatory guards:
Ran 93 tests in 53.993s OK. Existing marketing/retitle assertions remain and now
also require the memo reference; no report expectation was removed.


## Final proof

Runtime `fda31bf4` passed the exact command:

```sh
bash scripts/ci_parity.sh --github-like --workspace /private/tmp/chilli-ci-parity-cx
```

- Full suite: 11630 tests, 0 failures, 0 errors, 20 skipped, 1470.94 seconds
  (24.52 minutes); all 721 chunks passed across 715 modules.
- UTC 19:45, 01:15, 07:00 and Sunday 06:30: 2817 tests each, 0 failures,
  0 errors, 7 skipped; all four sweeps passed.
- Planted runner state and repository database unchanged; twelve valid real
  buyer ZIPs and listings retained.
- Three saved-state cycles, selling rehearsal, BIG-16 normal/fallback, and
  workflow normal/timeout/Sunday (three cycles each) all passed.
- Final output: `CI PARITY: PASS`, exit status 0. Passing workspace removed;
  evidence retained in /private/tmp/chilli-ci-parity-cx-evidence and parent
  /private/tmp/x26-z-third-parity.log.
- No X26 task commit edits reserved state, workflow or office files; none of
  those paths differ from merged lead baseline `d7977c42`. Job files untracked.
- Remaining blocker: U-2's actual size rule is missing. Measured sizes and split
  plans are documented, without inventing a threshold or changing runtime.
- Remaining handoff: lead reviews/applies the Instagram workflow Secrets mapping;
  owner follows setup for any remaining steps. No real Instagram posts or push.

The final summary/proof commit changes documentation only; runtime stays at the
fully verified implementation above.
