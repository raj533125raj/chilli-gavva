# Cycle time evidence and budgets

The previous complete local parity run took 1050.21 seconds for 9400 tests,
before three separate clock sweeps. The cycle workflow permits 28 minutes for
that suite and fetched all history. Its encrypted product snapshots dominate
Git storage, so even a fifty-commit shallow checkout could download large old
blobs. The builder additionally had a six-minute step and a legacy batch hint;
provider waits and duplicate AI review can spend that budget before files finish.
These are code/workflow findings, not a new live runner timing measurement.

Runtime checkouts now request fifty commits with `filter: blob:none`. Checkout
materializes current files without downloading historical encrypted blobs.
Release pointers prevent future large archive commits. Pages and validation
checkouts already use the default one-commit depth. Proof tests retain full local
fixture history because their Git behavior is part of the test.

The test planner recognizes product pointers and archive parts as state changes.
Known scheduled, alarm, watchdog and manual runs skip the suite only with proven
ancestry and a diff containing solely allowed state/documentation paths. A
missing baseline fetches only that exact SHA with a short timeout and no historical
blobs. Unknown ancestry, changed code, failed fetches or forced checks run tests.
The fallback reader can load that exact green commit without full history; it
archives code paths only, avoiding private archive downloads. State-save retry
also fetches bounded filtered history and refuses unproven ancestry.

Warm unchanged-code runs target under eight minutes; a build run targets under
fifteen minutes. A cold cache, new code or unverifiable ancestry deliberately runs
the full suite and can exceed those targets. No checks are skipped to meet a time
claim. Live timings must be measured after the owner deploys these local commits.
