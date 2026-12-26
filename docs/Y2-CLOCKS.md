# Tests that fail by chance: the big round

The round before, with 8 moments and its repairs: [V6-CLOCKS.md](V6-CLOCKS.md).

26 December 2026, `tools/test_clocks.py`: **577 test files with 6,986 tests, each played 32 times: 0 differences.**

- The 32 times: the real clock twice, 24 moments (midnight in UTC and India, ends of month and year, leap day, Sundays and so on), 5 random orders, once at half speed.
- Red every time, so not by chance: one test of `test_ccf1_drill_kit`; it needs `Y2-HANDOFF-drill.patch`.
- Found on the way: a real key of this Mac was visible to the tests. The internet lock kept it in; now no test run gets one at all.

## Not played 32 times

362 of today's 939 files. They need more than about 1.5 to 3 seconds each, so 32 rounds would take many hours. The nightly run plays all tests at four
clock times, the test machines play them on every push, and the nightly diary (`tools/test_diary.py`) remembers which test was red by chance.
