# Every "try again" and every wait

Read in the code on 30 December 2026.

| Where | Tries | Wait between | When it tries again | Longest | Makes sense? |
|---|---|---|---|---|---|
| Gumroad, reading and changing (`gumroad_api.py`) | 4 | 1, 2, 4 s | too many requests, server error | 4 × 30 s + 7 s | yes. It does not read how long Gumroad asks to wait; the next run asks again |
| Gumroad, new product, cover, discount | 4, each | 1, 2, 4 s | only "too many requests"; a server error may mean it was made | as above | yes |
| Gumroad, no answer at all | 1 | - | never | 30 s | yes: the write may have worked |
| Telegram, sending | 2 | as Telegram says, at most 30 s | only "too many requests"; after a server error never, it may have arrived | 30 s | yes |
| Pinterest | 1 | - | next run | 30 s | yes: a second try could post twice |
| Groq in the router | 2 | at most 1 s, else the next AI | empty answer, too many requests | 2 calls | yes |
| Every AI in the router | then the next AI | rests 2 min after silence; after "too many" as long as the AI says; when used up until its midnight | | one call each | yes |
| `engine.py`, old Groq path | 2 | as Groq says, at most 20 s | too many requests | 60 s | yes |
| Database busy (`db_maintenance.py`) | 5 | 0.05 s, doubled each time | only "locked" | under a second, plus 5 s of SQLite's own patience a try | yes |
| Saving to GitHub (`scripts/push_state.sh`) | 2 | none | only when `main` moved and nobody saved a newer state | seconds | yes; after that the presses are kept (patch for Y3) |
| Tools of the run (`tools/ci_install.py`) | 3 | 1, 2 s | any error | its step ends at 8 min | yes |
| Auto-repair, AI | 2 a model | 20 s and longer | busy | 180 s a try | yes |
| Auto-repair, whole | 3 | 30 min | busy | about 1 h | yes |
| Alarm clock after a refused start | without end | 10 min when the key is refused, else 3 h | GitHub says no | - | yes, measured in Y5-F-4 |
| **`publisher.py`** | 2 | none | server error **and no answer** | 2 calls | **no** |

**One does not fit:** `publisher.py` sends a post or a product again when no answer came. The first one may have worked, so it could be there twice. This part is asleep: it needs `GUMROAD_TOKEN` or `PINTEREST_TOKEN`, and no workflow gives them. Before anybody wakes it, "no answer" must mean "look first". The file belongs to chat Y6.

Together: the waits of one run can not add up beyond a step, because every step has its own time limit (Y5-A-2).
