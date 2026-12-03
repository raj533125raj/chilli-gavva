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
