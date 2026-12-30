# BIG-20 validation

Final runtime tested: `4aed8b3` on `robot-cx20`. The remaining commits record validation and the owner summary only. Nothing was pushed.

The exact required command, `bash scripts/ci_parity.sh --github-like`, completed with exit code 0 and `CI PARITY: PASS`. It used Python 3.11 with only Pillow installed, in one shallow disposable workspace.

| Check | Actual result |
| --- | --- |
| Full chunked suite | 10,077 tests; 0 failures; 0 errors; 20 skipped; 1718.70 seconds; PASSED |
| UTC 19:45 | 2,644 tests; 0 failures; 0 errors; 7 skipped; OK |
| UTC 01:15 | 2,644 tests; 0 failures; 0 errors; 7 skipped; OK |
| UTC 07:00 | 2,644 tests; 0 failures; 0 errors; 7 skipped; OK |
| Sunday UTC 06:30 | 2,644 tests; 0 failures; 0 errors; 7 skipped; OK |
| Planted GitHub-like state | RUNNER_TEMP state and repository fixture database unchanged |
| Real product fixtures | 12 valid buyer ZIPs and listings retained through tests |
| After encrypted save | Three restored robot cycles OK |
| Selling rehearsal | PASS; two paid listings, two free listings, three pins, one recorded sale; state restored |
| BIG-16 selling day | Normal and timeout/fallback both PASS; two new packs per day; encrypted discard/restore passed; no stale replay messages |
| Workflow rehearsal | Normal, timeout, Sunday: three cycles each; PASS |

The passing workspace `/private/tmp/chilli-ci-parity` was automatically deleted. Logs remain at `/private/tmp/chilli-ci-parity-evidence`; the complete outer log is `/private/tmp/big20-parity.log`. These are local evidence files, not additional test checkouts.

Final source checks found 38 GiB available, an empty `git ls-files .jobs` result, and a clean worktree before this evidence document. All 16 tracked protected files matched the baseline recorded after the required main merge: added [], removed [], changed []. The source plaintext `agent_data.db` remained absent.

Provider, Telegram, and Gumroad service tests used controlled fake transports. No live listing was edited locally and no new credential was requested. After lead deployment, the existing owner switch controls listing and title repair; `/autolist off` stops both. Working tokens do not need to be regenerated. `/health` shows the measured provider and Door bell state. Cloudflare edit permission remains a Sunday optional item when missing.

The full-suite log ends with these exact five lines:

```text
  183.38s - chunk_85_test_cod1_title_tournament
  152.50s - chunk_218_test_cxlc_channels
----------------------------------------------------------------------
RESULT: PASSED
======================================================================
```
