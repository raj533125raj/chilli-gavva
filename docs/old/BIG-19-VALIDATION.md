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

The complete `--github-like` parity invocation then finished every remaining
phase:

| Phase | Actual result |
| --- | --- |
| UTC 19:45, 01:15, 07:00 and Sunday 06:30 | Each: 2,607 tests, zero failures, zero errors, seven skipped; OK. |
| Planted runner state and fixture database | Unchanged after all unit/clock tests. |
| Buyer packs | Twelve valid ZIPs and listings retained. |
| After-save | Three robot cycles OK. |
| Selling | PASS, including encrypted restore and a five-line evening card. |
| Live selling day | Normal and test-timeout fallback scenarios PASS; no stale replay messages. |
| Workflow | Normal, timeout and Sunday variants PASS; three cycles each. |

The invocation ended `CI PARITY: FAIL` because of the six unit assertions
below. Its workspace was retained for review. The later rehearsal passes do
not turn that full-suite result into a pass. Rehearsals use offline fixture
transports and a local bare Git origin, with no production publishing.

After parity finished, the opt-in migration workflow test was rerun with all
three guards in the same checkout: `Ran 15 tests in 266.101s`, `OK`. Five
dual saves were genuinely prepared and committed before the three workflow
saves. Those saves recorded six (dual), seven and eight (Release). The test
then restored Release data, restored the exact sixth-save parts/database pair,
and completed three more after-save robot cycles. Only the Release HTTP
transport was replaced with the encrypted local API fixture.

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

The legacy proposal was rechecked against that runtime after the rehearsals:
`Ran 39 tests in 12.877s`, `OK`. Its proposed test source was executed in
memory; no original test file was edited. Both review patches pass
`git apply --check`. This validates review material, while the unmodified full
suite still has the six failures stated above.

The [evening-card proposal](BIG-19-EVENING-CARD.patch) also remains unapplied.
Its tests run the proposed renderer in memory against a temporary database.
The weekday/Sunday delivery, receipt/budget, and already-applied-source checks
plus all three guards passed: `Ran 18 tests in 1.817s`, `OK`.

The strict two-second reply and evening-only escalation requirements still
need changes in unowned `telegram_inbox.py` and `message_diet.py`. See
[the review notes](BIG-19-REVIEW.md) and [the timing guide](../INSTANT-TENGLISH.md).
No webhook, deployment, real store action, or GitHub push was performed.

The protected-state comparison includes additions and removals as well as
hash changes, relative to the baseline after the required main merge. It
reported no changes. `git ls-files .jobs` produced no output. During the unit
phase the whole parity workspace measured 655 MiB, its Git directory 166 MiB,
and the disk had about 90 GiB free.
