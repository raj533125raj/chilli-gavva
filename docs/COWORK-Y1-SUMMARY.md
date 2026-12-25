# COWORK-Y1: the robot's memory, small, safe, twice there

1. Git grows 631 MB a day -> 1.6 MB a day once the last switch is on (stand-in GitHub, made-up 6.4 MB database, 102 saves a day).
2. Back from nothing: 1.4 minutes on this Mac with 300 MB of products, from the Mac copy, the chat copy and a 30-day-old copy; then 24 robot runs, 0 errors. Internet time and typing the keys come on top.
3. Pulled plug at 120 moments and 24 other troubles: always one whole pair, the next save works by itself.
4. Repaired: when the GitHub release did not answer, the robot could go back to a weeks-old database. Now it stops and tries again.
5. Found: on GitHub nobody ever cleaned the database. A very busy year: 57 -> 21 MB open. The goal of 8 MB is not reached; approvals and used ideas stay.
6. Save step on this Mac: 22.1 -> 7.0 seconds with the same checks (with the secret-guard patch of line 7).
7. The lead first puts in docs/Y1-HANDOFF-preflight.patch and docs/Y1-HANDOFF-secret-guard.patch, then the branch, everything still OFF.
8. The lead then sets DATABASE_MODE in state_store.py to 'both'; after six good saves to 'release'. The way back is the word 'git'.
9. Then `/dbcare small on` and `/dbcare chat on`; later tools/memory_light.py (lighter checkout) and docs/Y1-OLD-HISTORY.md (old 65 GB).
10. Owner, part 1: keep the DB_KEY in a password app and check it (docs/Y1-KEY-TENGLISH.md). Without it no copy can ever be opened.
11. Owner, part 2: once a week on the Mac: `python3 tools/memory_copy.py`. Part 3: say yes to the two switches of line 9.
12. Not checked: the real GitHub release and its speed, real Telegram files, the real database (no key here), seconds on GitHub's machine.

After the 12 lines, the extra list (made-up data, this Mac):
- "What did the robot know on 3 November?": `python3 tools/memory_back.py --date 2026-11-03 --to <folder>`, open it with the key, then `python3 tools/memory_diff.py --then <file>`. Rehearsed for 15 months: each opens with the right day. The real saves of that time were not opened (no key here).
- What changed between two saves: `python3 tools/memory_diff.py old.db new.db` (tables and row numbers, never the content).
- Saves of 18 older versions of the code all open with the newest code.
- With a database nine times as big (57 MB) and 300 MB of products the robot is back in 1.7 minutes from each of the three copies.
- 15 % of the product files are saved twice (5.1 of 34.2 MB on a simulated day). Not changed.
- The slowest question takes 0.02 seconds on a year-old database. Four new indexes: all 333 questions together 231 -> 144 ms, file 0.8 MB bigger; not worth it.
- My own files now close the database (10 places). In files of other chats many places still leave that to Python.

New files: memory_watch, memory_small, memory_chat, memory_code; tools/memory_*.py. No new chat command, only new words after /dbcare.
Pictures: docs/y1-pictures/ (4).
