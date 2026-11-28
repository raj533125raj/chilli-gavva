# Encrypted product state

The robot stores encrypted products as assets on the repository's `robot-state`
GitHub Release. It uploads with the run's `GITHUB_TOKEN` (`contents: write`);
no extra owner token is needed. Read-only restores never create a missing release. `products.version` records the exact asset name,
SHA256 and byte count, committed together with `agent_data.db.enc`.

Only a real state save advances the migration counter. The first three successful
release saves also stage the archive parts. The fourth stops tracking parts and
sends `Products storage marindi ✅` once when Telegram is available. A Release
outage at any point switches that save back to parts without advancing the counter.
The single archive is never staged. Old Git history is retained; this change
prevents future large encrypted snapshots from accumulating in Git.

Downloads check bytes and checksum before replacement. A damaged current asset
tries earlier committed pointer/database pairs; both products and encrypted DB
roll back together before opening the DB. A failed file installation restores the original three files and refuses to continue. If earlier assets are unavailable, the
current parts must match the current pointer. Two distinct older archive/commit references survive quiet counter-only saves, and recovery loads only those exact commits when shallow history is insufficient. An unavailable snapshot fails closed.
The local unpack step verifies the downloaded archive instead of overwriting it
with possibly older parts. The current storage reader survives runtime fallback.

Cleanup runs only after the matching pointer/database commit has been saved to
main. It retains three product assets, always including the referenced current
asset, and ignores unrelated release attachments. Upload, save and cleanup failure
messages contain no tokens or API response bodies. Downloads strip Authorization
on redirects to asset storage. The size warning is sent once above the configured
1,500,000,000-byte archive threshold and retained in the pointer. Tests use fake APIs and temporary
files only; no live release changes are made during development.

After parts leave Git, save_check compares local encrypted archive bytes with the
committed pointer. File-only changes are saved even when git status is clean.
