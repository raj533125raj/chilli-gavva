# Q1-F-1 Pack build speed

Measured with `pack_timing.measure_pack` on 3 real proven packs (2027 Self-Care Habit Tracker,
Wedding Budget Planner, Shared Savings Goals Tracker), this Mac, rules spec, no AI.

| Step | Before | With the fix |
|---|---|---|
| Build (launch pack, truth check) | 6.75 s | 6.76 s |
| Upload kit (prepare_upload) | 6.18 s | 4.07 s (34% less) |
| Listing pictures drawn | 9 times | 6 times (33% less) |

Slowest step: drawing listing pictures (about 0.7 s each time). Each pack drew them 3 times; the 3rd time
(inside the upload kit's truth check) only because the robot's own reports TRUTH_CHECK.md and LAUNCH_PACK.json
changed the Truth Checker cache key. Those files are never drawn.

Fix: `docs/Q1-HANDOFF-truth-image-cache.patch` (truth_check.py is not a Q1 file). Every check still runs.
`tests/test_q1_pack_speed.py` proves: same picture words with or without the reports, same truth verdict,
one draw for two checks, and a real file change still draws again. All 3 packs stay `ready`.
