# Red-run doctor

Every failed `run_failure.py run` step now classifies its own captured output and stores only a fixed cause, action and known workflow step under the existing operational-health state. A SHA-256 summary digest binds it to that failure summary. The doctor never stores the raw log or copies arbitrary log text to the owner.

| Cause | Existing recovery path |
|---|---|
| Explicit test failure | Existing guarded test repair and workflow last-green selection |
| Time limit | Existing last-green handling and the next scheduled run |
| Temporary API/network outage | Retry on the next scheduled run; no code patch for an outage |
| Save error | Existing independent save recovery and next-run retry |
| Unknown | One owner line naming the exact known Actions step |

Permission errors remain unknown. A test failure containing incidental API error text remains a test failure. Malformed, stale or mismatched diagnoses cannot select a recovery. Existing tests, checks and workflow files are unchanged.

Tests use saved fake log files and execute the normal failed-step recorder, summary reader, recovery selector and owner wording. The existing incident ledger handles duplicate red-run notifications.

Validation: Ran 110 tests in 50.989s OK: saved-log step recording and recovery selection, stale/malformed states, original run-failure and alert suites, and mandatory guards.
