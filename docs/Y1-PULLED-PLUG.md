# Pulled plug and 30 other troubles

Made by tools/memory_plug.py with a stand-in GitHub and made-up files. "git", "both", "release": DATABASE_MODE of state_store.py.

| Trouble | What should happen | Result |
|---|---|---|
| the program is killed, 40 moments of one run (git) | the save before or the new one opens, the next save works | good |
| the program is killed, 40 moments of one run (both) | the save before or the new one opens, the next save works | good |
| the program is killed, 40 moments of one run (release) | the save before or the new one opens, the next save works | good |
| the disk is full from there on, 5 moments of one run (git) | the save before or the new one opens, the next save works | good |
| the disk is full from there on, 5 moments of one run (both) | the save before or the new one opens, the next save works | good |
| the disk is full from there on, 5 moments of one run (release) | the save before or the new one opens, the next save works | good |
| GitHub and the Mac save at once (both) | the first wins, the second stops and overwrites nothing | good |
| GitHub and the Mac save at once (git) | the first wins, the second stops and overwrites nothing | good |
| GitHub and the Mac save at once (release) | the first wins, the second stops and overwrites nothing | good |
| both in the very same second (both) | exactly one is saved | good |
| both in the very same second (git) | exactly one is saved | good |
| both in the very same second (release) | exactly one is saved | good |
| one byte of the database in the release changed (release) | the same | good |
| one byte of the products in the release changed (both) | the same | good |
| one byte of the products in the release changed (release) | it is noticed; an older whole pair or a stop, never the damaged one | good |
| the clock is three years fast (both) | the save works, no needed file is removed | good |
| the clock is three years fast (git) | the save works, no needed file is removed | good |
| the clock is three years fast (release) | the save works, no needed file is removed | good |
| the clock is three years slow (both) | the save works, no needed file is removed | good |
| the clock is three years slow (git) | the save works, no needed file is removed | good |
| the clock is three years slow (release) | the save works, no needed file is removed | good |
| the line breaks in the middle of every upload (both) | git keeps the whole pair | good |
| the line breaks in the middle of every upload (git) | git keeps the whole pair | good |
| the line breaks in the middle of every upload (release) | git keeps the whole pair | good |
| the line breaks while a run starts (both) | it stops or opens the newest, never an older one | good |
| the line breaks while a run starts (git) | it stops or opens the newest, never an older one | good |
| the line breaks while a run starts (release) | it stops or opens the newest, never an older one | good |
| the release does not answer (both) | git keeps the whole pair | good |
| the release does not answer (git) | git keeps the whole pair | good |
| the release does not answer (release) | git keeps the whole pair | good |
