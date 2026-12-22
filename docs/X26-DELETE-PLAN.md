# End-of-project inventory

Run `python3.11 tools/mac_delete_plan.py` from any directory. It prints logical
bytes for registered project worktrees, sibling `wt-`/`chilli-gavva` checkouts
with the same Git origin, and narrowly named X26/current-Codex parity logs,
bundles and evidence directories in the project parent and temporary directory.
Use repeatable `--scan-dir` options for another known bundle/evidence location.

KEEP protects the current checkout and paths containing it. REVIEW means an
end-of-project candidate the owner must review, never a deletion instruction.
Evidence may still belong to an active check and must be retained until it ends.
Office paths, symlinks and unrelated checkouts/logs are excluded. Protected live
state stays inside the current KEEP checkout; the tool never removes anything.
Sizes exclude linked targets, do not estimate APFS reclaimed space, and explicitly
flag unreadable/missing entries as incomplete. Origins are compared without
printing credentials. No delete flag, shell command or write operation exists.

The referenced `claude/mac-delete-plan.md` idea was not present in this checkout
or the matching Documents/Claude location. This conservative inventory implements
the job's stated categories without guessing additional folders to remove.
