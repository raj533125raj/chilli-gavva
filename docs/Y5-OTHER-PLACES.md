# If GitHub closes the account: three free places

What the robot needs today (last 300 good runs, public run list, 30 December 2026): 11.8 minutes for a run on average, 51 runs a day, about **18,000 minutes a month**. No free place gives that. A move means fewer runs.

| Place | Free every month | Card | Own timer | Runs a day it can carry | Source, read on 30 December 2026 |
|---|---|---|---|---|---|
| **CircleCI** (best) | 30,000 credits, "up to 6,000 build minutes" | "No credit card required" | not checked | about 16 | https://circleci.com/pricing/ |
| GitLab.com | 400 compute minutes | only for accounts it finds risky; sometimes a phone number | yes, cron | about 1 | https://docs.gitlab.com/ci/pipelines/compute_minutes/ · https://docs.gitlab.com/security/identity_verification/ |
| Oracle Always Free (an own small computer) | no minute limit found | yes, for the account check | its own cron | all, but it may take back computers that look idle | https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm (from a search result, page not opened) |

Codeberg is no fourth: a person there must approve each project, and "resource usage must be reasonable" (https://docs.codeberg.org/ci/).

**Advice.** First this Mac with plan B: no new account, no limit. CircleCI only when the Mac can not stay on, with a run every 90 minutes.

## The move, rehearsed

`tests/test_y5_plan_b.py`: GitHub is gone; the robot's last state goes from the Mac into an empty new repository; an empty machine there makes the next run and goes on with the second sale, not again with the first.

1. The owner opens the new account and an empty **private** repository. Accounts and keys are the owner's own step.
2. On the Mac: `python3 tools/plan_b.py --repository ADDRESS move` (with `--from FOLDER` when chat Y1's copy is newer).
3. The keys go into the settings of the new place, same names as on GitHub.
4. Its job has one line: `python3 tools/plan_b.py --home work --repository ADDRESS --github-is-off run`

The old history stays behind on purpose: the Mac has only a part of it, and a part can not be moved. The files of the robot and its saved state are complete.

Not checked: a real run at any of these places, and the releases and website of GitHub, which do not move.
