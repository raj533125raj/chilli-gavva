id: save-failure
class: save
match: save failed, push rejected, non-fast-forward, encrypt failed, backup
auto: log_only

# 07. Save Failure

The end-of-run save (database / encrypted archive) did not finish.

1. Nothing to do inside this run: the next run restores the last good save first.
2. If it repeats, the owner checks the GitHub run log (save step).
3. Never skip the encryption.
