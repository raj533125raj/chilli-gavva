1. BIG-17 work is saved locally on robot-cx17; nothing was pushed to GitHub.
2. The real workflow now rehearses three normal, three timeout and three Sunday cycles with encrypted packs and local saves.
3. Tools copied to temporary folders are checked there, so missing imports are caught.
4. After two failed cycles in the same step, bad new code can roll back when an older saved revision is available; state is preserved.
5. Each bad commit gets at most one rollback; rollback commits are never rolled back automatically.
6. Auto-fix PRs still work, and failed repairs send a short update instead of asking the owner to paste code.
7. Future pushes to candidate get full runner tests and an isolated state rehearsal before merging into main; failed checks leave main alone.
8. Automatic owner messages have at most five lines, one Next action and plain wording.
9. Full verification passed: 9,695 tests, no failures or errors, 18 skips, four clocks, twelve packs and every required rehearsal.
10. Owner: keep using the usual commands and /health; the lead should push future code to candidate. No new owner setup is needed.
