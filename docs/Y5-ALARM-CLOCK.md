# The alarm clock: what if…

Numbers: public run list, 14 October to 30 December 2026, and rehearsals with made-up answers (`deploy/cloudflare_alarm_worker.test.mjs`, `tests/test_y5_clock.py`).

| What happens | What the robot does | Before |
|---|---|---|
| Cloudflare is gone | GitHub's own timer starts runs. The robot notes who started each run; after 6 hours without the clock the owner gets one line, then one a week, and one when it is back | nobody noticed |
| The GitHub key of the clock ends | The clock tells the owner without GitHub: once, then weekly | silence |
| The clock rings twice | GitHub puts the runs in one line; never two at the same time | same |
| The memory of the clock is full or dead | Rings at the full and the half hour: **6 times in 3 hours** | **180 times in 3 hours** |
| GitHub refuses a start | A new try every 10 minutes, at most 40 notes in 3 hours | a try every minute |
| The free minutes are used up | The clock waits (older rule, unchanged) | same |

**The second bell is weak.** GitHub's timer should have come about 610 times and came 224 times (37 %). So without Cloudflare the robot makes about 3 runs a day instead of 51. It does not stop, but it is slow. The Mac (docs/PLAN-B.md) is the better help for a long outage.

**Who watches the watchman?** The clock watches the robot (message after 3 hours without a good run). The robot now watches the clock. If GitHub and Cloudflare are gone together, nobody can send a message; then the missing morning card is the sign.

The new clock code reaches Cloudflare with the robot's own step "Update the alarm Worker" after the lead's push.
