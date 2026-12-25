# Plan B: the Mac works when GitHub stops

Use it only when GitHub does not start the robot for some hours (limit reached, outage).

**Once, before you need it (about 10 minutes).** Open the app "Keychain Access" on the Mac. For each name below make a new password item:
item name `chilli-gavva`, account = the name, password = the same value as in the GitHub secrets. Never paste a value into a chat.

`DB_KEY` · `TELEGRAM_BOT_TOKEN` · `TELEGRAM_CHAT_ID` · `GITHUB_TOKEN` · `ALWAYS_ON_URL` · `ALWAYS_ON_SECRET` · `GUMROAD_ACCESS_TOKEN` · `GROQ_API_KEY` · `GEMINI_API_KEY`

**The one box.** It makes a run every 30 minutes. Leave the window open and the Mac awake.

```bash
python3 ~/Documents/wt-cx/tools/plan_b.py --home ~/ChilliPlanB run --every 30 && echo "Done"
```

**Back to GitHub.** Press Ctrl+C in that window. It saves, tells the alarm clock, and GitHub takes over.

| Safety | How |
|---|---|
| Never two robots | The alarm clock tells GitHub runs to wait. No answer from the clock: plan B does not start |
| Never from an old state | It fetches the newest saved state first. Cannot fetch: it does not start, unless this Mac made the newest state |
| Never over somebody's work | When GitHub saved a newer state meanwhile, everything stops and nothing is overwritten |
| Same guards | It reads the steps from the robot's own workflow file; the three safety tests run before each start |

Rehearsed on a copy with a small stand-in robot and a made-up key: eight cases, among them GitHub away in the middle and two savers at once.
Not checked: a run with the real keys, the real shop and the real alarm clock.
