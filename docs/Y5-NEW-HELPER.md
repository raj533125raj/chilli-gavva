# New here? Ten minutes

**What it is.** A robot that makes printable planners and sheets, puts at most two a day into a Gumroad shop, makes pins and a small website, and tells its owner on Telegram what it did. It runs about 50 times a day on GitHub. There is no server.

**One run, in order** (`.github/workflows/agent.yml`)
1. The alarm clock (Cloudflare, `deploy/cloudflare_alarm_worker.js`) starts it.
2. The code is taken; when its tests are red, the last good code runs instead (`last_green`).
3. The locked database is opened (`scripts/db_crypt.py`).
4. The owner's button presses are read first (`telegram_inbox.py`).
5. Work: drafts, checks, shop (`gumroad_autolist.py`), pins, website.
6. Cards to the owner go through one filter (`message_diet.py`): at most six messages a day.
7. The database is locked and saved to GitHub (`scripts/push_state.sh`). A run that can not save has not happened for the robot, but it has for the world.

**Six rules that are never broken**
- The repository is public. No key, no chat number, no money amount, no name in any file.
- Nothing false to buyers: every listing goes through `listing_truth.py` and `buyer_check.py`.
- The owner says yes before anything new goes out. New switches start OFF.
- The robot never moves money.
- "No answer" is not "no": it may have worked. Look first, never just send again.
- Saved files (`agent_data.db.enc`, `products.*`) are never edited by hand.

**Traps that caught us**
- A test that brings its own `send` proves nothing about the phone: the filter may make a counter of the message. Test through `message_diet.scheduled`.
- A line of the card is cut at every `;`. What does not fit waits behind "+N /more".
- A run that could not save forgets what it did in the shop.
- `ubuntu-latest` and `@v5` change without us. Everything is pinned.

**Where to look**
| Question | Place |
|---|---|
| Is the robot well? | `/health`, `/system` in Telegram; `docs/ROBOT-MAP.md` |
| Why was a run red? | `/doctor`; `docs/Y5-FAILURES.md` |
| What happens when step X breaks? | `docs/Y5-BROKEN-STEPS.md` |
| Which key is for what? | `/keys` |
| GitHub is gone | `docs/ALWAYS_ON.md` |

**Try it without harm:** `python3 -m unittest tests.test_y5_overload`, or a whole month with a fake shop: `python3 tools/month_rehearsal.py`. Nothing leaves the computer.
