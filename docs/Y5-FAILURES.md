# Every red run since October

Source: the public run list and job pages of the workflow agent-cycle (GitHub API, read on 29 and 30 December 2026). 2,600 runs: 2,308 good, 241 red, 50 cancelled, 1 still running. Times are UTC. One row = red runs in a row.
Public pages show the step and its seconds, not the log. Where the cause is not in the history of the code either, this list says "not public". Who found a failure is not recorded anywhere, so there is no such column.
"Hours" = from the start of the first red run to the end of the next good one.

## Together

| Step | Times | Red runs | Hours |
|---|---|---|---|
| Run tests first | 30 | 130 | 364 |
| Save state | 9 | 51 | 38 |
| Run one agent cycle | 3 | 14 | 15 |
| Load the code | 5 | 14 | 8 |
| not looked up | 14 | 18 | 8 |
| Telegram inbox | 2 | 5 | 6 |
| Install test dependencies | 7 | 7 | 6 |
| Change to old code and back | 2 | 2 | 3 |
| **All** | 72 | 241 | 447 |

Tests made most of the lost hours. Since the last good code runs when a test is red (built 27 November; the 28-minute limit was corrected on the 29th), no row has the test step as its only red step.

## Every failure

| First run | Start | Red runs | Hours | Red step | Cause | Would it repair itself today? |
|---|---|---|---|---|---|---|
| 23 | 10-14 23:30 | 1 | 0.1 | ? | step not looked up | not checked |
| 26 | 10-14 23:39 | 1 | 0.1 | ? | step not looked up | not checked |
| 106 | 10-16 07:45 | 1 | 0.3 | ? | step not looked up | not checked |
| 145 | 10-16 21:54 | 12 | 5.3 | agent cycle (5 s) | not public; the only red step ended after 5 s | partly: after two such runs the last good code runs |
| 412 | 10-21 18:09 | 3 | 1.0 | ? | step not looked up | not checked |
| 441 | 10-22 06:41 | 3 | 1.5 | tests (83 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 457 | 10-22 14:11 | 1 | 0.7 | ? | step not looked up | not checked |
| 469 | 10-22 19:41 | 1 | 0.6 | tests (23 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 472 | 10-22 21:12 | 1 | 0.5 | ? | step not looked up | not checked |
| 493 | 10-23 06:20 | 1 | 0.5 | ? | step not looked up | not checked |
| 511 | 10-23 13:59 | 1 | 0.5 | ? | step not looked up | not checked |
| 515 | 10-23 15:29 | 1 | 0.5 | tests (23 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 517 | 10-23 16:29 | 1 | 0.5 | ? | step not looked up | not checked |
| 519 | 10-23 16:59 | 1 | 0.2 | ? | step not looked up | not checked |
| 523 | 10-23 18:32 | 2 | 1.0 | tests (24 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 527 | 10-23 20:32 | 2 | 0.9 | ? | step not looked up | not checked |
| 530 | 10-23 21:32 | 1 | 0.5 | ? | step not looked up | not checked |
| 675 | 10-26 11:24 | 1 | 0.5 | tests (23 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 678 | 10-26 12:54 | 2 | 0.5 | ? | step not looked up | not checked |
| 682 | 10-26 14:24 | 1 | 1.4 | ? | step not looked up | not checked |
| 685 | 10-26 17:58 | 1 | 1.0 | tests (86 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 694 | 10-27 07:06 | 1 | 1.0 | tests (67 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 696 | 10-27 08:51 | 1 | 0.2 | tests (72 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 749 | 10-30 03:59 | 11 | 14.2 | save (3 s) | the save was refused; repaired on 30 Oct (a4c17c97, f44008d7) | yes for a push or time problem: presses are kept and done again, the next run saves |
| 768 | 10-31 11:45 | 3 | 1.5 | tests (49 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 772 | 10-31 15:22 | 2 | 4.0 | tests (165 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 819 | 11-03 05:48 | 1 | 0.6 | checkout (120 s) | GitHub did not hand out the code within 120 s | yes, by waiting: the next run loads it again; nothing is lost |
| 826 | 11-03 14:41 | 2 | 1.9 | tests (107 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 829 | 11-03 17:05 | 4 | 2.2 | checkout (120 s) | GitHub did not hand out the code within 120 s | yes, by waiting: the next run loads it again; nothing is lost |
| 834 | 11-03 19:46 | 6 | 3.1 | checkout (120 s) | GitHub did not hand out the code within 120 s | yes, by waiting: the next run loads it again; nothing is lost |
| 850 | 11-04 09:45 | 1 | 1.8 | save (10 s) | the save ended red after 10 s; reason not public | yes for a push or time problem: presses are kept and done again, the next run saves |
| 867 | 11-05 17:26 | 1 | 0.3 | install (252 s) | the tools did not load within 250 s | yes, by waiting: the next run |
| 871 | 11-06 01:08 | 1 | 2.2 | install (252 s) | the tools did not load within 250 s | yes, by waiting: the next run |
| 876 | 11-06 11:44 | 2 | 5.2 | tests (312 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 880 | 11-06 17:01 | 1 | 0.9 | checkout (120 s) | GitHub did not hand out the code within 120 s | yes, by waiting: the next run loads it again; nothing is lost |
| 886 | 11-07 06:03 | 3 | 11.0 | tests (290 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 890 | 11-07 19:26 | 14 | 41.3 | tests (243 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 905 | 11-09 12:44 | 2 | 7.2 | tests (552 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 910 | 11-10 06:22 | 1 | 0.5 | install (252 s) | the tools did not load within 250 s | yes, by waiting: the next run |
| 915 | 11-10 20:46 | 4 | 9.8 | tests (552 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 920 | 11-11 10:19 | 3 | 6.9 | tests (553 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 924 | 11-11 18:40 | 2 | 6.1 | tests (553 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 927 | 11-12 01:40 | 11 | 48.0 | tests (553 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 942 | 11-14 16:17 | 1 | 1.9 | tests (756 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 944 | 11-14 22:28 | 1 | 8.3 | agent cycle (553 s) | not public | partly: after two such runs the last good code runs |
| 947 | 11-15 16:23 | 1 | 6.2 | tests (574 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 951 | 11-16 06:35 | 36 | 131.6 | tests (379 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 995 | 11-22 18:39 | 4 | 18.6 | tests (667 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 1002 | 11-24 08:22 | 1 | 5.5 | tests (931 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 1011 | 11-26 19:38 | 4 | 36.8 | tests (1358 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 1016 | 11-28 09:45 | 8 | 4.5 | tests (1488 s) | a test of new code was red, or the tests did not end in time | yes: a red or late test means the last good code runs, the run itself goes on |
| 1027 | 11-28 15:15 | 2 | 1.4 | checkout (120 s) | GitHub did not hand out the code within 120 s | yes, by waiting: the next run loads it again; nothing is lost |
| 1033 | 11-28 17:46 | 3 | 2.0 | tests (1692 s) | the tests reached the 28-minute limit | yes: a red or late test means the last good code runs, the run itself goes on |
| 1039 | 11-28 20:46 | 1 | 1.0 | tests (1693 s) | the tests reached the 28-minute limit | yes: a red or late test means the last good code runs, the run itself goes on |
| 1041 | 11-28 21:46 | 3 | 2.0 | tests (1693 s) | the tests reached the 28-minute limit | yes: a red or late test means the last good code runs, the run itself goes on |
| 1046 | 11-28 23:46 | 9 | 5.1 | tests (1674 s) | the tests reached the 28-minute limit | yes: a red or late test means the last good code runs, the run itself goes on |
| 1056 | 11-29 04:46 | 33 | 16.1 | save (5 s) | from #1079 a program file was missing in the save step (ModuleNotFound); before that not public | yes for a push or time problem: presses are kept and done again, the next run saves |
| 1090 | 11-29 20:56 | 1 | 1.1 | agent cycle (553 s) | not public | partly: after two such runs the last good code runs |
| 1499 | 12-07 18:10 | 1 | 0.7 | install (252 s) | the tools did not load within 250 s | yes, by waiting: the next run |
| 1543 | 12-08 15:40 | 1 | 0.6 | install (252 s) | the tools did not load within 250 s | yes, by waiting: the next run |
| 1545 | 12-08 16:40 | 1 | 0.6 | install (253 s) | the tools did not load within 250 s | yes, by waiting: the next run |
| 1746 | 12-12 17:26 | 1 | 1.8 | old code (9 s) | the change between new and old code failed | yes: the next run starts fresh |
| 1872 | 12-15 07:27 | 3 | 3.5 | inbox (21 s) | the inbox step ended red | yes: messages wait at Telegram, the save still runs |
| 1885 | 12-15 13:34 | 1 | 1.9 | save (105 s) | the save ended red; reason not public | yes for a push or time problem: presses are kept and done again, the next run saves |
| 1889 | 12-15 15:47 | 1 | 1.6 | save (109 s) | the save ended red; reason not public | yes for a push or time problem: presses are kept and done again, the next run saves |
| 2167 | 12-21 00:24 | 1 | 1.2 | old code (7 s) | the job limit of 45 minutes; now 60 and later 150 | yes: the next run starts fresh |
| 2186 | 12-21 09:52 | 2 | 2.2 | inbox (26 s) | the inbox step; repaired in push 137 | yes: messages wait at Telegram, the save still runs |
| 2261 | 12-22 19:11 | 1 | 0.3 | save (184 s) | the save hit its 3-minute limit; now 8 | yes for a push or time problem: presses are kept and done again, the next run saves |
| 2285 | 12-23 06:11 | 1 | 0.7 | save (193 s) | the save hit its 3-minute limit; now 8 | yes for a push or time problem: presses are kept and done again, the next run saves |
| 2302 | 12-23 14:11 | 1 | 0.6 | install (253 s) | the tools did not load within 250 s | yes, by waiting: the next run |
| 2308 | 12-23 17:11 | 1 | 0.6 | save (192 s) | the save hit its 3-minute limit; now 8 | yes for a push or time problem: presses are kept and done again, the next run saves |
| 2560 | 12-28 15:24 | 1 | 0.7 | save (105 s) | ended red after 105 s; the reason is not public | yes for a push or time problem: presses are kept and done again, the next run saves |

## How the last column is proved

- `tests/test_y5_failure_book.py`: the real error words of these failures (from the code history and the scripts that print them) lead to the right code, cause and medicine.
- `docs/Y5-BROKEN-STEPS.md`: every step is broken in three ways in a rehearsal of the real workflow; then four normal runs follow.
- Not proved: rows with "not public". After the next push the last step of each run shows a public reason code, so a new failure does not stay unknown.

## Causes seen twice, and the rule that stops them

| Cause | Seen | Rule |
|---|---|---|
| Test time limit too small | 4 | limits are measured: at least 3 times the usual time (`tools/safety_break_steps.py`) |
| Save step limit too small | 3 | same rule; 3 to 8 minutes |
| Tools loaded too slowly | 7 | limit 8 minutes, the last good code runs |
| GitHub did not hand out the code | 5 | nothing to stop before a push; the next run repairs it |
| A program file forgotten or mixed with old code | 1, in 10 runs | `tests/test_workflow_scripts_run.py` starts every script of the workflow |
