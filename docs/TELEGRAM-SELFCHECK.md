# Daily Telegram self-check

The inbox checks its complete command registry and advertised phrases once per
India day. `/selfcheck` requests the same check immediately. Counts are measured
from the registry; the report never hard-codes a successful total.

Each case uses a disposable copy of the private database. Sends are captured,
network access and child processes are blocked, and a child-only audit boundary
refuses file changes outside the sandbox. No approval, setting, listing, upload
or private reply from a case escapes. Every case gets a short time budget; the
whole child is bounded to three minutes. A child failure itself becomes a repair
problem rather than a successful check.

A crash, missing reply, message longer than fifteen lines, absent `Next:`, or
internal code name is recorded as a problem. Core commands, callbacks and talk
have a final exception boundary; plugin crashes retain their existing per-plugin
boundary. Exceptions get a friendly owner reply and a scrubbed private record.

The owner database retains measured totals and failed case identifiers. A cached
failure keeps feeding the existing bounded repair flow on subsequent cycles;
provider prompts map those identifiers through `telegram_selfcheck.cases()`.
Private replies and exception details are excluded from the prompt. The daily
report shows actual passing/total counts and whether fixes are being checked.
The checks can report existing command problems; that is evidence of a problem,
not a claim that the robot has already repaired it.
