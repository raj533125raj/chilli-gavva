# BIG-19 validation evidence

This job is unfinished. No `BIG-19 DONE` line has been written.

The complete parity run uses the runtime committed through `651575f` (the
`92542eb` snapshot adds documentation). The later `a26d9d4` commit adds only
the evening-card review proposal and its tests. It does not change production
behavior. All runs reuse `/private/tmp/chilli-ci-parity`.

The latest Python 3.11/Pillow-only full unit phase reported:

```text
Total tests run: 9980 | Failures: 6 | Errors: 0 | Skipped: 20 | Time: 1749.39s
```

The six failing assertions are in these unmodified files:

| File | Conflict with BIG-19 |
| --- | --- |
| `tests/test_agent_workflow_db.py` | Requires splitting before the storage save decision. |
| `tests/test_cxfa0_merge.py` | Requires splitting every packed archive. |
| `tests/test_cxfa_migration.py` | Requires three saves, preserving the streak across an outage, and removing tracked parts. |
| `tests/test_workflow_scripts_run.py` | Its CLI registry omits the new status card and still includes the removed direct parts command. |

BIG-19 requires six consecutive dual saves, followed by Release-only saves
that retain the last exact parts/database pair. Early splitting can replace
that rollback snapshot before the save decision. These old assertions have
not been bypassed. The [legacy-test proposal](BIG-19-LEGACY-TESTS.patch) is
review material and has not been applied. The earlier three credential-boundary
failures were fixed in the owned workflow code and are absent from this run.

The [evening-card proposal](BIG-19-EVENING-CARD.patch) also remains unapplied.
Its tests run the proposed renderer in memory against a temporary database.
The weekday/Sunday delivery, receipt/budget, and already-applied-source checks
plus all three guards passed: `Ran 18 tests in 1.817s`, `OK`.

The strict two-second reply and evening-only escalation requirements still
need changes in unowned `telegram_inbox.py` and `message_diet.py`. See
[the review notes](BIG-19-REVIEW.md) and [the timing guide](INSTANT-TENGLISH.md).
No webhook, deployment, real store action, or GitHub push was performed.

The protected-state comparison includes additions and removals as well as
hash changes, relative to the baseline after the required main merge. It
reported no changes. `git ls-files .jobs` produced no output. During the unit
phase the whole parity workspace measured 655 MiB, its Git directory 166 MiB,
and the disk had about 90 GiB free.
