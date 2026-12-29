# Plan B: the Mac works when GitHub stops

Use it only when GitHub does not start the robot for some hours (limit reached, outage).

**Once, before you need it (about 10 minutes).** Open the app "Keychain Access" on the Mac. For each name below make a new password item:
item name `chilli-gavva`, account = the name, password = the same value as in the GitHub secrets. Never paste a value into a chat.

`DB_KEY` · `TELEGRAM_BOT_TOKEN` · `TELEGRAM_CHAT_ID` · `GITHUB_TOKEN` · `ALWAYS_ON_URL` · `ALWAYS_ON_SECRET` · `GUMROAD_ACCESS_TOKEN` · `GROQ_API_KEY` · `GEMINI_API_KEY`

**The one box.** It makes a run every 30 minutes. Leave the window open. (Lead: put the folder with the newest code into the box.)

```bash
caffeinate -is python3 ~/Documents/wt-cx/tools/plan_b.py --home ~/ChilliPlanB run --every 30
```

**Back to GitHub.** Press Ctrl+C in that window. It saves, tells the alarm clock, and GitHub takes over.

| Safety | How |
|---|---|
| Never two robots | The alarm clock tells GitHub runs to wait. No answer from the clock: plan B does not start |
| Never from an old state | It fetches the newest saved state first. Cannot fetch: it does not start, unless this Mac made the newest state |
| Never over somebody's work | When GitHub saved a newer state meanwhile, everything stops and nothing is overwritten |
| Same guards | It reads the steps from the robot's own workflow file; the three safety tests run before each start |

## Mee kosam: padi lines

1. GitHub konni gantalu aagithe matrame idi vaadandi.
2. Mac ni charger ki pettandi, lid terichi unchandi.
3. Paina unna box ni Terminal lo paste chesi Enter kottandi.
4. "success" ani lines vasthe robot pani chestondi.
5. Window ni close cheyakandi. Migatha pani cheskovachu.
6. Mac nidrapothe parledu. Lechaka robot tane chuskuntundi.
7. Internet pothe parledu. Vachaka tane malli modalu pedutundi.
8. Current pothe Mac on chesi ade box malli pettandi. Aagina chota nunchi modalu avutundi.
9. GitHub malli vachaka aa window lo Ctrl+C kottandi.
10. "GitHub works again" ani vasthe ayipoyindi. "Claude must look" ani vasthe aa line ni lead ki pampandi.

## What happens when something goes wrong (rehearsed 30 December 2026)

| Trouble | What the robot does |
|---|---|
| Short sleep, under 10 minutes | Goes on |
| Lid closed for hours, GitHub took over | This run ends, nothing is saved over the newer state, the next run starts from it |
| Lid closed for hours, GitHub is dead | Goes on where it was |
| No internet | Waits and tries again at the next turn; the program does not end any more |
| Power cut in the middle | The next start goes on after the last finished step, so nothing is sold twice |
| Power cut, GitHub went on meanwhile | Starts from the newer state |
| Database damaged by the cut | Not used; starts from the saved state |
| Two days, a run every hour, with all of this | 48 turns, 38 runs, 10 waits, nothing twice, nothing lost |

## "Mac on": the Mac works every 10 minutes while it is awake

It is the same box with `--every 10`. It is OFF as long as nobody starts it. When the Mac sleeps, the alarm clock gives the work back to GitHub after 12 minutes.

| | Measured on this Mac (M1 Pro, 30 December 2026) |
|---|---|
| Computing time of one quiet run | 28 s (with building the rehearsal around it) |
| 144 runs a day | about 67 minutes of one core, 5 % of one core on average |
| Memory of the biggest part | 113 MB |
| Disk | about 640 MB once for the code history |
| Battery and heat | not measured; the program that shows them needs the password of the Mac |

**Advice: leave it off.** GitHub's runs cost nothing and a button press already wakes the robot. The Mac would bring 10 instead of 30 minutes for quiet work, and adds a second place where a state can wait unsaved. Use it only when GitHub is down.

Rehearsed on a copy with a small stand-in robot and a made-up key: the eight older cases and nine new ones (`tests/test_y5_plan_b.py`).
Not checked: a run with the real keys, the real shop and the real alarm clock.
