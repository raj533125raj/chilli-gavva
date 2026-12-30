# One day with far too much

30 December 2026. Played with `python3 tools/safety_overload.py`: real code, fake services, a temporary folder. "Before" is the code without `docs/Y5-HANDOFF-y3.patch` and `docs/Y5-HANDOFF-y6.patch` and with the old alarm clock.

| What | Before | After |
|---|---|---|
| 2,000 button presses, robot | 50 a run: 40 runs (about 19 hours), 2,000 answers | 1 run, 8 answers |
| 2,000 button presses, alarm clock (only when presses go through it) | refused from press 334 on, until the next day | none refused, 26 of 1,000 free writes |
| 200 sales in one day | all counted, **200 messages in one minute** | all counted, 6 messages |
| 300 buyer questions | 300 drafts in 0.6 s, `/list` answers in one message of 425 letters | the same |
| 10,000 log lines, then an error | cause still found, 0.4 to 0.7 s | the same |
| 500 products in the database | public page, cleaning and secret check together 0.2 to 0.4 s | the same |
| Real packs for sale: first shop run of the day (its step is cut at 300 s) | 12 packs 48 s, 48 packs 115 s, 96 packs 219 s; every other run of the day 1 to 4 s | not changed |

**What broke first:** the free memory of the alarm clock, then the phone of the owner. Nothing was lost in the robot itself.

How the limits bend now:

- Same button of the same message for the third time in one run: Telegram gets no further answer. The first two are done as always. Another button or another message is never held back.
- The inbox goes on until the line is empty or two minutes are over; the rest waits for the next run. The step may take six minutes.
- After five sale messages one more message counts the rest. A first real sale always gets its own message.

Not measured: the speed of the real Telegram (the fake one answers at once). With 0.3 s for each of three calls, 50 different buttons would take 45 s.

## Many real packs

The first shop run of a day draws and checks every pack; the later runs are short. The time grows by about 2 s a pack, so on this Mac the 300 s would be reached at roughly 135 packs (reckoned, not played). Today there are 20. How fast GitHub's machine is: not measured.

What happens then was played with 48 packs and a cut at 60 s (they need 115 s): the first two runs of the day were cut, the third was finished in 2.4 s, the same on the second day, and the new listings of both days came. So the work goes on where it stopped and does not start again for ever. What a cut run does lose: the sales check, the website and the pins come after the shop part, so they wait for the next whole run.

The rehearsal also reports "two listings with one name". That comes from its own shelf (copies of the same few packs) and is there without any cut too: 12 names at 48 packs.
