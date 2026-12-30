# Every step of a robot run, broken on purpose

The real workflow steps with the real scripts in a made-up world (`tools/safety_break_steps.py`). Each step stops at once, waits until its limit, or is killed in the middle. Four normal runs follow. Good = those runs are good, no button press is lost, no message comes twice, the saved database is whole.

| | Before | After |
|---|---|---|
| Cases | 141 | 147 (two new steps) |
| Played | 126 | 132 |
| Not needed in a quiet run, so not played | 15 | 15 |
| **Not good** | **20** | **0** |
| Longest stand of one broken run | 155 min | 110 min (the tests of new code) |
| Runs until it is good again | - | 1 |

**"After" needs two patches of files that belong to other chats:** `docs/Y5-HANDOFF-y2.patch` (time limits) and `docs/Y5-HANDOFF-y3.patch` (kept button presses). Without them those cases stay as in "before", and the gate S1 says no.

Not played: AI health check (only by hand), test map of the last night, the two steps after a full test pass, free image tools.

## What was not good before

| Step | Broken | Problem |
|---|---|---|
| Check the database key | waits until its limit | no limit of its own: the robot stood 152 minutes and nobody counted it |
| Preserve independent rollback control | waits until its limit | no limit of its own: the robot stood 153 minutes and nobody counted it |
| Restore independent rollback record | waits until its limit | no limit of its own: the robot stood 153 minutes and nobody counted it |
| Restore last full test pass | waits until its limit | no limit of its own: the robot stood 155 minutes and nobody counted it |
| Telegram inbox (buttons, commands, new draft alerts, daily report) | killed in the middle | 1 of 7 button presses lost (press 3) |
| Export approved content | stops at once | 1 of 7 button presses lost (press 3) |
| Export approved content | waits until its limit | 1 of 7 button presses lost (press 3) |
| Export approved content | killed in the middle | 1 of 7 button presses lost (press 3) |
| Pack private products | stops at once | 1 of 7 button presses lost (press 3) |
| Pack private products | waits until its limit | 1 of 7 button presses lost (press 3) |
| Pack private products | killed in the middle | 1 of 7 button presses lost (press 3) |
| Gumroad autolist and free traffic | stops at once | 1 of 7 button presses lost (press 3) |
| Gumroad autolist and free traffic | waits until its limit | 1 of 7 button presses lost (press 3) |
| Gumroad autolist and free traffic | killed in the middle | 1 of 7 button presses lost (press 3) |
| Restore current code before saving today's state | stops at once | 1 of 7 button presses lost (press 3) |
| Restore current code before saving today's state | waits until its limit | 1 of 7 button presses lost (press 3) |
| Restore current code before saving today's state | killed in the middle | 1 of 7 button presses lost (press 3) |
| Save state | waits until its limit | 1 of 7 button presses lost (press 3) |
| Save state | stops at once | 1 of 7 button presses lost (press 3) |
| Save state | killed in the middle | 1 of 7 button presses lost (press 3) |

## After: every case

| Step | Broken | The run itself | Good again after | Minutes stood | Result |
|---|---|---|---|---|---|
| Run actions/checkout | stops at once | failure | 1 run | 3 | good |
| Run actions/checkout | killed in the middle | failure | 1 run | 3 | good |
| Run actions/checkout | waits until its limit | failure | 1 run | 5 | good |
| Check the database key | killed in the middle | failure | 1 run | 3 | good |
| Check the database key | stops at once | failure | 1 run | 3 | good |
| Check the database key | waits until its limit | failure | 1 run | 4 | good |
| Preserve independent rollback control | stops at once | failure | 1 run | 3 | good |
| Preserve independent rollback control | waits until its limit | failure | 1 run | 4 | good |
| Preserve independent rollback control | killed in the middle | failure | 1 run | 3 | good |
| Restore independent rollback record | killed in the middle | success | 1 run | 11 | good |
| Restore independent rollback record | stops at once | success | 1 run | 11 | good |
| Restore independent rollback record | waits until its limit | success | 1 run | 12 | good |
| Restore last green revision | stops at once | success | 1 run | 11 | good |
| Restore last green revision | killed in the middle | success | 1 run | 11 | good |
| Restore last green revision | waits until its limit | success | 1 run | 12 | good |
| Restore failure counter | stops at once | success | 1 run | 11 | good |
| Restore failure counter | waits until its limit | success | 1 run | 12 | good |
| Restore failure counter | killed in the middle | success | 1 run | 11 | good |
| Restore independent cycle safety record | stops at once | success | 1 run | 11 | good |
| Write image requirements | stops at once | failure | 1 run | 4 | good |
| Restore independent cycle safety record | waits until its limit | success | 1 run | 12 | good |
| Restore independent cycle safety record | killed in the middle | success | 1 run | 11 | good |
| Write image requirements | waits until its limit | failure | 1 run | 4 | good |
| Write image requirements | killed in the middle | failure | 1 run | 4 | good |
| Run actions/setup-python | stops at once | failure | 1 run | 4 | good |
| Run actions/setup-python | waits until its limit | failure | 1 run | 6 | good |
| Run actions/setup-python | killed in the middle | failure | 1 run | 4 | good |
| Restore verified products snapshot | waits until its limit | failure | 1 run | 7 | good |
| Restore verified products snapshot | stops at once | failure | 1 run | 4 | good |
| Restore verified products snapshot | killed in the middle | failure | 1 run | 4 | good |
| Open the database | stops at once | failure | 1 run | 4 | good |
| Open the database | waits until its limit | failure | 1 run | 5 | good |
| Open the database | killed in the middle | failure | 1 run | 4 | good |
| AI health check (manual only) | waits until its limit | not used |  |  | not played |
| AI health check (manual only) | killed in the middle | not used |  |  | not played |
| AI health check (manual only) | stops at once | not used |  |  | not played |
| Secret guard (report) | stops at once | success | 1 run | 11 | good |
| Secret guard (report) | killed in the middle | success | 1 run | 11 | good |
| Secret guard (report) | waits until its limit | success | 1 run | 13 | good |
| Skip if the Mac worker is running | stops at once | failure | 1 run | 5 | good |
| Skip if the Mac worker is running | waits until its limit | failure | 1 run | 6 | good |
| Skip if the Mac worker is running | killed in the middle | failure | 1 run | 5 | good |
| Restore last full test pass | stops at once | success | 1 run | 12 | good |
| Restore last full test pass | waits until its limit | success | 1 run | 12 | good |
| Restore last full test pass | killed in the middle | success | 1 run | 12 | good |
| Check whether the full suite is needed | stops at once | success | 1 run | 10 | good |
| Check whether the full suite is needed | waits until its limit | success | 1 run | 11 | good |
| Check whether the full suite is needed | killed in the middle | success | 1 run | 10 | good |
| Restore the test map of the last night | stops at once | not used |  |  | not played |
| Install test dependencies | stops at once | failure | 1 run | 6 | good |
| Install test dependencies | waits until its limit | failure | 1 run | 14 | good |
| Install test dependencies | killed in the middle | failure | 1 run | 6 | good |
| Restore the test map of the last night | waits until its limit | not used |  |  | not played |
| Restore the test map of the last night | killed in the middle | not used |  |  | not played |
| Preserve today state and trusted fallback control | killed in the middle | failure | 1 run | 7 | good |
| Preserve today state and trusted fallback control | waits until its limit | failure | 1 run | 8 | good |
| Preserve today state and trusted fallback control | stops at once | failure | 1 run | 7 | good |
| Run tests first | stops at once | success | 1 run | 10 | good |
| Run tests first | waits until its limit | success | 1 run | 110 | good |
| Run tests first | killed in the middle | success | 1 run | 10 | good |
| Remember complete full test pass | stops at once | not used |  |  | not played |
| Remember complete full test pass | waits until its limit | not used |  |  | not played |
| Remember complete full test pass | killed in the middle | not used |  |  | not played |
| Save full test baseline | stops at once | not used |  |  | not played |
| Save full test baseline | waits until its limit | not used |  |  | not played |
| Save full test baseline | killed in the middle | not used |  |  | not played |
| Select current or last green code | stops at once | failure | 1 run | 7 | good |
| Select current or last green code | waits until its limit | failure | 1 run | 9 | good |
| Select current or last green code | killed in the middle | failure | 1 run | 7 | good |
| Unpack private products | stops at once | failure | 1 run | 7 | good |
| Unpack private products | killed in the middle | failure | 1 run | 7 | good |
| Unpack private products | waits until its limit | failure | 1 run | 9 | good |
| Run scheduled recipe (if slot matches now) | waits until its limit | failure | 1 run | 10 | good |
| Run scheduled recipe (if slot matches now) | stops at once | failure | 1 run | 8 | good |
| Run scheduled recipe (if slot matches now) | killed in the middle | failure | 1 run | 8 | good |
| Run one agent cycle | stops at once | failure | 1 run | 8 | good |
| Run one agent cycle | waits until its limit | failure | 1 run | 16 | good |
| Run one agent cycle | killed in the middle | failure | 1 run | 8 | good |
| Get the free video tool when a short video is due | stops at once | success | 1 run | 11 | good |
| Get the free video tool when a short video is due | waits until its limit | success | 1 run | 14 | good |
| Telegram inbox (buttons, commands, new draft alerts, daily report) | stops at once | failure | 1 run | 8 | good |
| Get the free video tool when a short video is due | killed in the middle | success | 1 run | 11 | good |
| Telegram inbox (buttons, commands, new draft alerts, daily report) | waits until its limit | failure | 1 run | 14 | good |
| Telegram inbox (buttons, commands, new draft alerts, daily report) | killed in the middle | failure | 1 run | 8 | good |
| Export approved content | waits until its limit | failure | 1 run | 10 | good |
| Export approved content | stops at once | failure | 1 run | 8 | good |
| Export approved content | killed in the middle | failure | 1 run | 8 | good |
| Check the keys and their end dates | stops at once | success | 1 run | 11 | good |
| Check the keys and their end dates | killed in the middle | success | 1 run | 11 | good |
| Check the keys and their end dates | waits until its limit | success | 1 run | 13 | good |
| Check for approved product builds | stops at once | success | 1 run | 11 | good |
| Check for approved product builds | waits until its limit | success | 1 run | 12 | good |
| Check for approved product builds | killed in the middle | success | 1 run | 11 | good |
| Install free image tools | stops at once | not used |  |  | not played |
| Install free image tools | waits until its limit | not used |  |  | not played |
| Install free image tools | killed in the middle | not used |  |  | not played |
| Build product files from approved drafts | stops at once | success | 1 run | 10 | good |
| Build product files from approved drafts | waits until its limit | success | 1 run | 22 | good |
| Build product files from approved drafts | killed in the middle | success | 1 run | 10 | good |
| Pack private products | stops at once | failure | 1 run | 10 | good |
| Pack private products | waits until its limit | failure | 1 run | 11 | good |
| Pack private products | killed in the middle | failure | 1 run | 10 | good |
| Gumroad autolist and free traffic | stops at once | failure | 1 run | 10 | good |
| Gumroad autolist and free traffic | waits until its limit | failure | 1 run | 18 | good |
| Gumroad autolist and free traffic | killed in the middle | failure | 1 run | 10 | good |
| Restore current code before saving today's state | stops at once | failure | 1 run | 10 | good |
| Restore current code before saving today's state | waits until its limit | failure | 1 run | 12 | good |
| Restore current code before saving today's state | killed in the middle | failure | 1 run | 10 | good |
| Save state | stops at once | failure | 1 run | 10 | good |
| Save state | waits until its limit | failure | 1 run | 18 | good |
| Save state | killed in the middle | failure | 1 run | 10 | good |
| Record independent save result | stops at once | failure | 1 run | 10 | good |
| Record independent save result | waits until its limit | failure | 1 run | 12 | good |
| Record independent save result | killed in the middle | failure | 1 run | 10 | good |
| Save independent cycle safety record | stops at once | success | 1 run | 11 | good |
| Save independent cycle safety record | waits until its limit | success | 1 run | 12 | good |
| Save independent cycle safety record | killed in the middle | success | 1 run | 11 | good |
| Update the alarm Worker after saved state | stops at once | success | 1 run | 11 | good |
| Update the alarm Worker after saved state | waits until its limit | success | 1 run | 16 | good |
| Update the alarm Worker after saved state | killed in the middle | success | 1 run | 11 | good |
| Publish listed product pages after saved state | stops at once | success | 1 run | 11 | good |
| Publish listed product pages after saved state | waits until its limit | success | 1 run | 13 | good |
| Publish listed product pages after saved state | killed in the middle | success | 1 run | 11 | good |
| Report minutes to the alarm clock | stops at once | failure | 1 run | 10 | good |
| Report minutes to the alarm clock | waits until its limit | failure | 1 run | 11 | good |
| Report minutes to the alarm clock | killed in the middle | failure | 1 run | 10 | good |
| Roll back repeatedly failing new code | stops at once | success | 1 run | 11 | good |
| Roll back repeatedly failing new code | waits until its limit | success | 1 run | 14 | good |
| Roll back repeatedly failing new code | killed in the middle | success | 1 run | 11 | good |
| Save independent rollback record | stops at once | success | 1 run | 11 | good |
| Save independent rollback record | waits until its limit | success | 1 run | 12 | good |
| Save independent rollback record | killed in the middle | success | 1 run | 11 | good |
| Update failure counter and alert on a repeated failure | stops at once | failure | 1 run | 10 | good |
| Update failure counter and alert on a repeated failure | waits until its limit | failure | 1 run | 11 | good |
| Update failure counter and alert on a repeated failure | killed in the middle | failure | 1 run | 10 | good |
| Save failure counter even when this run failed | waits until its limit | success | 1 run | 12 | good |
| Save failure counter even when this run failed | stops at once | success | 1 run | 11 | good |
| Save failure counter even when this run failed | killed in the middle | success | 1 run | 11 | good |
| Remember green code revision | stops at once | success | 1 run | 11 | good |
| Remember green code revision | waits until its limit | success | 1 run | 12 | good |
| Remember green code revision | killed in the middle | success | 1 run | 11 | good |
| Save green code revision | stops at once | success | 1 run | 11 | good |
| Save green code revision | waits until its limit | success | 1 run | 12 | good |
| Save green code revision | killed in the middle | success | 1 run | 11 | good |
| Show the reason codes of this run | stops at once | success | 1 run | 11 | good |
| Show the reason codes of this run | waits until its limit | success | 1 run | 12 | good |
| Show the reason codes of this run | killed in the middle | success | 1 run | 11 | good |
