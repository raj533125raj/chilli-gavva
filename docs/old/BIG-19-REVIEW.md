# Outstanding validation constraints

The implementation changes only BIG-19-owned files. No legacy test file was
edited. The attached [review patch](BIG-19-LEGACY-TESTS.patch) updates four files
outside the permitted list. It is a proposed change, not an applied fix.

Those tests currently require three successful uploads, keeping the success
counter across an outage, deleting tracked parts, and splitting before the save
decision. BIG-19 instead requires six consecutive dual saves and retention of
the last paired parts snapshot. Splitting before the migration decision can
overwrite that snapshot at the switch. The proposal keeps all encryption,
database pairing, secret checks and workflow ordering assertions, while testing
the new behavior with real local commits.

The workflow entry-point registry also needs to add the new status-card CLI and
remove its obsolete direct parts CLI entry, because splitting/joining now occurs
through the tested storage implementation. The proposal executes the actual
status-card main block in its existing offline workflow fixture.

The review patch applies cleanly with `git apply --check`. Executing its proposed
test source **in memory**, without changing repository test files, ran 39 tests
in 12.798 seconds: OK. This is evidence for the proposal; it is not a claim that
the unmodified repository full suite passes.

The two-second owner reply requirement is still constrained by the existing
once-per-minute Telegram polling interface. Cached reply processing has a
bounded send timeout and Node coverage. A true webhook/queue integration needs
the Python inbox to accept queued webhook updates; today it explicitly refuses
an active webhook. `telegram_inbox.py` is outside BIG-19's ownership list.
No webhook was enabled, no queued command was consumed, and no deployment was
performed. See [the owner guide](../INSTANT-TENGLISH.md) for the actual timing and
optional Cloudflare permission step.

The board's owner-choice event is durable, contains actionable pack IDs, and is
deduplicated. Its unowned `message_diet.py` renderer currently includes custom
event categories in morning as well as evening cards. An evening-only category
needs that renderer's ownership scope; no timing guarantee is claimed here.

The [evening-card review patch](BIG-19-EVENING-CARD.patch) proposes that renderer
change without applying it. Morning cards neither show nor consume the board
event; evening cards keep the existing delivery budget. Tests execute the
proposed renderer in memory with a temporary database and a recording sender.
Weekday and Sunday morning/evening delivery, duplicate prevention, and loading
the already-applied proposal passed: 18 tests in 1.817 seconds, including the
three required guards. `git apply --check` passes. CXQC-1 remains unfinished
until the renderer change is authorised, applied and verified in full parity.
