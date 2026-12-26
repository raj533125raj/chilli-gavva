# Failures that only GitHub's machine showed (Y2-E-3)

Sources: the public run pages (api.github.com/repos/raj533125raj/chilli-gavva/actions, read 26 December 2026) and the repair
commits in the history. **280 failed runs since 13 October**, in all workflows. The failing step was read for 63 of them (one or two per
workflow and day, without "Robot auto-fix"; GitHub allows 60 questions an hour). The logs need a login, so a cause stands here only when a repair commit names it.

"Our check" = `scripts/ci_parity.sh` on this Mac and on the twelve test machines.

| When, runs | What failed | Exact cause | Repair | Would our check find it today? |
|---|---|---|---|---|
| 14 Oct | tests | "This is a test" was set on GitHub only, so counting calls was switched off | 3b4e92fe | yes: same names of the environment |
| 21 Oct | tests | the database file is ignored, only its encrypted copy is in the repository | 2265e1a4 | yes: the check starts from the committed files |
| 31 Oct | tests | /status texts read GitHub's own run facts | 7491b1da | yes since this round: the names of a real step are copied (`tools/test_github.py`) |
| 31 Oct | tests | image tests needed fonts and tools of one machine | 9a7f933a | partly: own fonts only; a missing Poppler is not copied |
| 6 Nov | tests | GitHub's environment names stayed in a test | dd351848 | yes since this round, as above |
| 3, 6 and 10 Nov (#839, #880, #916) | checkout | GitHub could not hand out the code | none possible | no: outside of our code |
| 5 Nov (#867) | install | a package could not be fetched | ci_install, later the store | no: outside; since this round a short run goes on without it |
| 12 to 16 Nov (#927 to #955) | tests | the whole set needed longer than its limit; a slow part stopped the test runner | d628f0f6, 5396acec, f9e2090e | yes: every part has a limit and names itself; twelve machines share the work |
| 16 Nov | tests | /week was red every Sunday, /status when the second ticked | 55d6585c, a6097079 | yes: 24 clock moments with four Sundays (`tools/test_clocks.py`) |
| 18 to 21 Nov (#963 to #986) | tests | a /health reply without a next step | 33c47ddf | yes: not only GitHub, the same test is red everywhere |
| 23 Nov (#997, #998) | tests | texts used the UTC date after midnight in India; a message depended on the path of Python; speed was measured by the clock | ca014a34, e605b287 | yes: clock moments, `hostedtoolcache` path |
| 24 and 27 Nov (#1002, #1011) | tests | real packs were unpacked before the tests | b14ef92c, dbeb7dd3 | yes: twelve real-looking packs lie in the check |
| 27 Nov (#1013) | save | the archive was over 100 MB and GitHub refused it | c5ade63e | no: our archive is smaller; since then parts and releases |
| 28 Nov (#1016 to #1018) | tests | the saved parts were read as code by the secret check | e9be00fb | yes: "after save" state with parts |
| 29 Nov (#1056 to #1060) | save | an empty status file after a program error | 3aee3566 | yes: the workflow is rehearsed step by step |
| 29 Nov (#1065 to #1075) | tests, save | the tests were stopped at 28 minutes, the old code then wrote an empty file | cd25478b | yes: the rehearsal plays a run with stopped tests |
| 29 Nov (#1079 to #1087) | selecting the code | a tool copied to another folder could not find its helper | bfe500cd | yes: rehearsed from the copied place |
| 30 Nov (#1091 to #1102) | tests | two tests read the real run state in RUNNER_TEMP | 2eeeb861 | yes: `--github-like` plants such a state; tests do not see RUNNER_TEMP |
| 2 Dec | tests | a video tool exists on GitHub's machine | 4564d13a | no: the check uses the tools of the Mac |
| 7, 8 and 23 Dec (#1499, #1543, #1545, #2302) | install | a package mirror hung | store and "go on" (this round) | no: outside; it no longer stops a run with short tests |
| 9 Dec, night #3 | tests | the free disk of the small machine was real | 442b2776 | yes since this round: 14 GB of free disk |
| 21 Dec (#2167, #2186) | tests | the set outgrew 45 and then 50 minutes | d7977c42, 2f49209f | yes: no robot run plays the full set any more |
| 21 Dec (#2189) | Telegram inbox | not checked (no repair commit names the run) | - | not checked |
| 22 and 23 Dec (#2261, #2308) | save | a 3-minute limit on a slow network | 3dc4f11f | no: outside; the limit is 8 minutes now |
| 26 Dec, night #20 | nightly tests | not checked: the page names only the step | - | from the next night on the diary names the file |

## What is still different

- Linux itself: the Mac has another kernel, other tools (`sed`, `date`) and Poppler of another version. Only the test machines on GitHub show that.
- Memory: 16 GB there. Not limited in our check.
- git: the Mac has a newer one. Not copied; `git apply` inside a strange repository was one surprise of this round (docs/Y2-HANDOFF-apply.patch).
- The secrets: no check of ours has them, on purpose.
