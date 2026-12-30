# Two runs that wait: is anything lost, does anything wait for the tests?

Read on 25 December 2026. **No** to both.

| Question | GitHub's words (short) | What it means here |
|---|---|---|
| How many robot runs work at once? | One running run per group ([concurrency](https://docs.github.com/en/actions/concepts/workflows-and-actions/concurrency)) | `agent-cycle`: two robots never write at the same time |
| A run works, the alarm waits, the door bell rings | "any existing `pending` job or workflow run in the same group is canceled and replaced" ([control page](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)) | The alarm's run goes, the door bell's run stays. One waiting run is enough: it starts from the newest main and does all that is due |
| Is a message of the owner lost with the replaced run? | - | No. A message stays at Telegram, or in the worker's queue without an end date, until a run confirms it |
| Do robot runs wait for the test machines? | Only runs with the same group name wait for each other (same pages) | `robot-tests` is a group of its own, so no |
| Do twelve test machines take the robot's place? | Free plan: 20 jobs at once ([limits](https://docs.github.com/en/actions/reference/limits)) | 12 + robot + nightly (2) + website = 16. There is room |
| Does the robot's own save start the machines? | `[skip ci]` stops push runs ([skip page](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs)) | No |
| Does a repair merged by the robot start them? | Events made with `GITHUB_TOKEN` start no new run, except `workflow_dispatch` ([token page](https://docs.github.com/en/actions/concepts/security/github_token)) | No. So the next robot run starts them itself (`tools/ci_test_plan.py`, at most twice per code) |
| Can the robot read the answer of another workflow? | A cache can be restored by another workflow run of the same branch ([cache page](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching)) | Yes, both work on main. An answer nobody reads for 7 days goes away; then the machines play again |

One thing can be lost: a run started **by hand** with a special wish (health = yes, full_tests = yes) that is still waiting when the
alarm or the door bell comes. The newer run has no such wish. Start it again when that happens. It was like this before, too.

Not checked on GitHub itself: all of this is read, and rehearsed on a Mac. The first real push shows it.
