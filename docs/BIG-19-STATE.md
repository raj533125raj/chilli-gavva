# Products storage evidence

Read-only inspection on 3 December found the `robot-state` Release with no assets
and a committed parts pointer with zero successful uploads. Run 47152297065
completed the save, but its wrapper suppressed the child's successful output.
The historical HTTP failure was not retained, so its exact cause cannot be
proved from that log.

The upload used the download-only octet-stream Accept header. Uploads now ask
for JSON metadata while sending encrypted binary bytes, following the
[official Release asset API](https://docs.github.com/en/rest/releases/assets#upload-a-release-asset).
Uploads have a separate bounded timeout. A GitHub `starter` asset left after a
failed upload is deleted before retrying its exact content-addressed name.

The pointer records whether Release upload actually succeeded and a fixed safe
reason on failure. `python3 state_store.py health` displays that result. The
workflow prints it outside the wrapper that suppresses successful child output.
Neither response bodies nor credential values enter the pointer or health text.

The existing `/health` renderer is in `runtime_health.py`, outside the BIG-19
ownership list. This change supplies `state_store.health_line()` for the owned
status-card/Worker integration; it does not silently modify the other renderer.
No production asset was uploaded and no production state was changed locally.

Migration now requires six consecutive dual uploads. A failure resets that
streak. The seventh successful save can omit parts only when the preceding
committed pointer and encrypted database exist. It retains that exact revision
in `last_parts`; Release-only saves leave the committed parts in place. All
splitting happens inside `prepare-save`, so an early pack step cannot overwrite
the retained rollback snapshot at the transition. An unavailable Release can
restore the retained parts together with their matching database and pointer.

Earlier migration tests specify three uploads and deleting tracked parts. Those
expectations conflict with BIG-19. They are outside this job's allowed test-file
list and have been left unchanged; final verification must report that conflict
explicitly until the lead updates or authorizes updating them.

The opt-in `tests.test_cx19_workflow` rehearsal passed three actual save blocks
from `agent.yml` against a local bare origin. Five prior dual uploads were
actually prepared and committed to the fixture. The next three workflow saves
recorded counts six (dual), seven (Release), and eight (Release). It then
restored the Release asset, restored the exact sixth-save parts/database pair,
and completed three after-save robot cycles. Twelve real buyer packs were
present. The test took 275.434 seconds; only its Release HTTP transport was
replaced with an official-API-shaped encrypted local fixture. Other Python
network connections were refused. No GitHub push was performed.

Production switch notices use durable card-queue acceptance. The ordinary
notification sender returns false when a message is queued rather than sent;
using that return value would retry the migration note on later days. The
storage CLI now records acceptance after a real outbox insert, with no direct
Telegram delivery and no duplicate note on subsequent Release-only saves.
