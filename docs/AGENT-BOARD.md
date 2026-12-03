# Work-item questions and objections

The owned `agent_board.py` module installs one council database hook and builder
insert/update hooks. Real final council rejection and build failure records feed
the board immediately. The first installation also reads current failures.
This avoids editing council or builder Python files owned by other workers.

Each draft/pack thread has an owner role, deduplicated event sources, at most
three questions and owner answers. Draft owners route an actual existing
`rewrite` task with the objection attached. Approved pack owners request the
existing guarded deterministic-spec fallback. They do not claim that a queued
repair has succeeded. A later recorded council PASS or prepared/ready delivery
resolves the thread. Existing owner decisions always win.

If another real failure arrives after three repair rounds, the Orchestrator
rejects an undecided bad draft. An approved pack instead gets an owner-choice
event with specific pack IDs and a working `/view ID` action. The existing
message budget combines these into one short card line; details remain in
`/more`. Replaying a failure does not add rounds or owner notices. A later
verified repair or owner rejection clears the escalation. Public status cards
expose only open/question/owner-choice counts.
No board action publishes, changes autolist, or weakens a quality check.

The existing `message_diet.py` renderer can show this event category in either
scheduled card. Strict evening-only delivery requires a renderer change outside
BIG-19's file ownership. That remaining requirement is recorded as incomplete;
this module does not claim to enforce it or send an extra direct notification.
