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
  names are now bounded and follow the retitle report. The original real retitle
  delivery test is retained and additionally requires the Sunday `/next` link.
- Cube command metadata now uses the documented literal interface, so the public
  command check sees it. References explaining absent instruction/idea files use
  plain prose; no missing file or fictitious rule was introduced.

Correction validation: week replay/repo-clean/cube/guards Ran 96 tests in 11.835s
OK; affected card/alerts/calendar/dispatch/docs/memo/replay/cubes/guards Ran 447
tests in 29.032s OK. No score, approval, truth, publishing or test gate was disabled.
The complete exact final parity must be rerun after this correction commit.
