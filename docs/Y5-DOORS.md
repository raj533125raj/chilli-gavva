# Forty doors, tried by a stranger

30 December 2026, without a login, reading only. Repository: public pages and the public GitHub API. Website: the public address. "Code" = read in the code of this repository, not tried from outside.

| # | Door | What a stranger gets | Verdict |
|---|---|---|---|
| 1 | Secrets of the repository | refused | closed |
| 2 | Variables | refused | closed |
| 3 | Rights of the actions | refused | closed |
| 4 | Own machines (runners) | refused | closed |
| 5 | Web hooks | refused | closed |
| 6 | Deploy keys | refused | closed |
| 7 | List of helpers | refused | closed |
| 8 | Warnings about secrets | refused | closed |
| 9 | Warnings about old parts | refused | closed |
| 10 | Number of visitors | refused | closed |
| 11 | Run logs without login | refused | closed; a person with any GitHub login can read them, so logs may hold no private fact |
| 12 | Names and times of runs and steps | visible | fine |
| 13 | Files kept from runs | names visible | fine |
| 14 | Names of 3,580 caches | visible | fine, names only |
| 15 | Environments | one, bound to a branch | fine |
| 16 | Protection of `main` | **none, no rules** | **open: lead** |
| 17 | Old branches | 30 or more visible, unprotected | tidy up: lead |
| 18 | Release "robot-state" | encrypted pack files, three | closed by DB_KEY |
| 19 | Saved database | encrypted file | closed by DB_KEY |
| 20 | Old states in the history | encrypted; **the repository is about 71 GB** | **danger: see below** |
| 21 | Tags "robot-message/day/…" | days, and a fingerprint of each message | small: a guessed text can be compared |
| 22 | E-mail addresses in commits | only made-up and "noreply" ones | closed |
| 23 | Public status file | counts of tasks and AI calls | fine |
| 24 | List of the guard's exceptions | visible, only made-up test values | fine |
| 25 | Job files `.jobs/` | not there | closed |
| 26 | `config.json`, `.env` | not there | closed |
| 27 | Issues | a stranger can write one | starts nothing (code, test) |
| 28 | Pull request | a stranger can open one | starts nothing (test) |
| 29 | Pull request that imitates the auto-repair | refused: maker, repository and branch are checked | closed (code, test) |
| 30 | Copy (fork) of the repository | has no keys | closed |
| 31 | Comment or review | starts nothing | closed (test) |
| 32 | Website: `.git`, `.env`, database, code | not found (6 addresses) | closed |
| 33 | Website: admin page | not found | closed |
| 34 | Website: scripts from elsewhere | none on the first page | closed |
| 35 | Website: e-mail address of the owner | none on the first page | closed |
| 36 | Alarm clock `/` | "Chilli Gavva clock is running." | fine (code) |
| 37 | Alarm clock, its version page | fingerprint of its code | fine (code) |
| 38 | Alarm clock, all other addresses | refused without the password | closed (code, tests) |
| 39 | Alarm clock, false message to the bot | refused without Telegram's own password; other chats ignored | closed (code, tests) |
| 40 | Writing to the bot | the robot answers only the owner's chat | closed (code, tests) |

37 were closed or harmless. This job closed what was in reach: 48 actions without a fingerprint (0 with the patch for Y2), and rights that two small jobs did not use.

## The two things for the lead

1. **The repository has about 71 GB** (GitHub's own number, 30 December 2026). Each run saves the encrypted database (7.7 MB) twice, 51 times a day: about 785 MB more every day. The second save is already repaired in the code (25 December) but not on GitHub yet. One save a run still adds about 390 MB a day. GitHub can ask an owner to shrink a repository this big. That would stop the robot. Chat Y1 has the save step.
2. **`main` has no protection.** A rule "no force push, no deletion" costs nothing and does not disturb the robot: it never force-pushes (`scripts/push_state.sh`). GitHub > Settings > Rules > Rulesets. Only the owner can do it.

## What could a stolen key do, and how is that made smaller?

| Key | With it a thief could | Smaller by |
|---|---|---|
| GITHUB_TOKEN of a run | write code and state until the run ends | ends with the run; three jobs have only reading rights now |
| Alarm clock GitHub key | start runs | only this repository, only "Actions"; end date watched |
| DB_KEY | open the saved database and packs, old ones too | only in the steps that need it; a new key does not close old copies |
| GUMROAD_ACCESS_TOKEN | change or delete products, read buyers | only in one step; delete it at Gumroad > Settings > Advanced |
| TELEGRAM_BOT_TOKEN | read messages to the bot, write as the bot | BotFather > "revoke" stops it at once |
| CF_API_TOKEN | change the alarm clock, and with it reach the clock's GitHub key | token only for Workers and KV of this account |
| ALWAYS_ON_SECRET | hold runs back ("the Mac works"), read the queue | change in two places, docs/ALWAYS_ON.md |
| Pinterest, Instagram, YouTube | post in the owner's name | end after 30 or 60 days; YouTube: remove in the Google account |
| AI keys (Groq, Gemini, OpenRouter, NVIDIA) | use up the free limit | no money behind them as long as no card is there (not checked) |

**The largest rest:** in the auto-repair the AI works in a job that may write to the repository, and its program comes from a web address without a fingerprint. The AI can not merge by itself, but it holds a key that could write to `main`. Better: the AI works in a job with reading rights, a second job checks its patch and opens the pull request. That changes a chain that only GitHub itself can prove, so it is written here and not built.
