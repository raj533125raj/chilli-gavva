# COWORK-Y2 in twelve lines

1. **New code, from push to answer:** before about 98 minutes of tests in a row; now twelve test machines work side by side, about 4 minutes each plus their setup. Both are estimates from times on this Mac.
2. **The robot no longer waits for its tests:** it goes on with the last good code until the new code is proven. All seven cases were right in the rehearsal. After three hours without an answer it tests by itself.
3. **One robot run:** on GitHub the middle run took 486 seconds and the longest 4,226; none of the 44 runs read was under 4 minutes. In the rehearsal on this Mac one run without tests takes 39 seconds.
4. **All tests together:** 134.8 → 105.7 minutes of work (measured), then about 4 minutes less (calculated); files over a minute 27 → 11. The goal of 75 is not reached.
5. **Failures by chance:** 577 test files (6,986 tests) played 32 times at other moments and in other orders: 0 differences. About 360 slower files were not played this way. Fourteen nights in a row can only be counted on GitHub.
6. **Do the tests notice a mistake?** Of 429 small wrong changes 155 went unnoticed, now 11. In 40 more files it was 171 of 392, now 26; in a third 40 files 157 of 400, now 55 (only quick tests played there). (Always the same changes, tried again after the new tests.)
7. **Tests that reached the internet:** 12 → 0, also when a test is started by hand. About 15 test files still try; a lock stops them. A test run no longer gets a real key of the computer either.
8. **Thrown away:** 2,999 lines, and 418 more wait in a patch. The goal of 6,000 is not reached. With the new tools and tests the whole code is about 1,800 lines longer than at the start. Entries in docs: 355 → 197.
9. **Lead, before the first push:** apply `Y2-HANDOFF-drill.patch`, otherwise one test is red and the machines say no. Then guard, menu, apply, waiting, pack, pages, doubles, quiet, depth, widths, words, donot, orders, in this order. They fit one after another on this branch.
10. **Lead, after joining the six branches:** run `python tools/code_rules.py --accept` once, then look at the first run of "robot-tests" and of the robot itself.
11. **Only a real GitHub run can show:** the true minutes from push to answer, the seconds of a robot run, whether enough machines are free at the same time, and the fourteen nights.
12. **Not checked:** the real shop, the real Telegram bot, real keys and a real run on GitHub. Checked at the end: 741 quick test files with 9,217 tests, one red (the one that needs the drill patch), and all four kinds of rehearsal (normal, time limit, Sunday, test machines) passed.

Pages: [tests and times](Y2-TIMES.md), [chance](Y2-CLOCKS.md), [mistakes](Y2-MUTANTS.md), [GitHub only](Y2-GITHUB-ONLY.md), [slow parts of a run](Y2-SLOW-PARTS.md),
[two runs at once](Y2-TWO-RUNS.md), [hidden faults](Y2-QUIET-FAULTS.md), [a run as a story](Y2-STORY.md), [imports](Y2-IMPORTS.md), [cut plan](Y2-CUT-PLAN.md), [map](ROBOT-MAP.md).

Pictures: [new code](y2-pictures/1-new-code.png), [faster](y2-pictures/2-same-work-faster.png), [mistakes noticed](y2-pictures/3-mistakes-noticed.png), [previews](y2-pictures/4-previews.png).
