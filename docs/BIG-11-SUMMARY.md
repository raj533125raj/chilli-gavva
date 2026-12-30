# BIG-11 in ten lines

- BIG-11 is complete on local branch robot-cx11.
- If new tests fail, the robot uses its last good code with today’s state and tries up to three repairs; only small fully checked fixes merge automatically.
- Telegram checks its commands daily, catches handler crashes, and sends plain repair notices at most once per problem per day.
- The watchdog wakes the robot after ninety minutes without a good cycle when the Mac worker is absent.
- The door bell updates itself, keeps its settings, reports its version, and rolls back if its health check fails.
- A normal run probes a new Gumroad token and starts listing after success; owner OFF stays OFF, and live Pages images become listing covers.
- The private daily Ammakalu card shows sales counts, the best pack, and suggested changes for packs with no sales after seven days.
- Non-urgent notices wait overnight; reminders join one morning card, and the short trend digest has a detailed /trends command.
- Only if the token permission notice appears: Cloudflare dashboard → profile icon → My Profile → API Tokens → your CF_API_TOKEN token → Edit → Account → Workers Scripts → Edit → Save; if replaced, GitHub repository → Settings → Secrets and variables → Actions → CF_API_TOKEN → Update secret.
- All 9,400 full-suite tests and all three 2,467-test clock sweeps passed with twelve real packs; protected files are unchanged, .jobs is untracked, and nothing was pushed.

See [verification](old/BIG-11-VERIFICATION.md) for the measured results and
[Worker update instructions](WORKER-AUTO-UPDATE.md) for the conditional permission step.

Commit history before this summary commit (`git log --oneline origin/main..HEAD`):

```text
a2b151b CXEG-1 record passing full suite clocks and protected-file proof
3819996 CXEG-1 part 1 close self-check isolation gaps and fix final regressions
b235a01 CXEF-1 defer night notifications and keep reminders in one morning card
5804d3c CXEE-1 send a private daily sales card with per-pack test results and review ideas
abd53c9 CXED-2 publish listed pack images and attach verified live Pages covers to Gumroad
f14837c CXED-1 probe and start listing on normal token-bearing runs while preserving owner OFF
796ef8e CXEC-2 report alarm code versions and update the Worker after saved state
13043a4 CXEC-1 deploy the alarm Worker with binding preservation and health rollback
6de2f1a CXEB-2 dispatch a bounded watchdog after ninety minutes without a good cycle
e1c0a2f CXEB-1 use public runner budgets and recover stale runs after one hour
425480e CXEA-4 check owner commands daily in isolated state and guard handler crashes
88672ce CXEA-3 bound repair attempts and merge only small fixes with full parity proof
8a8193b CXEA-2 send plain daily repair notices and one recovery line
f1c640c CXEA-1 continue failed-test runs with last-green code and today's state
a56fecc CXDF-2 summarize completed BIG-10 and exact owner activation steps
0ed1a86 CXDF-1 record passing full suite clocks and protected file proof
2e5b930 CXDF-1 part 3 honor live Pin switch changes and assert real listed pack journeys
46fe8c7 CXDF-1 part 2 close owner notice privacy switch and registry integration gaps
5d94847 CXDF-1 part 1 retain twelve actual buyer packs during CI parity
03c8e21 CXDE-2 parse workflow and verify execution order and credential boundaries
83327f7 CXDE-1 isolate publishing secrets and run tests before private unpack
61f7af5 CXDD-1 verify complete owner listing day and compact autolist reports
dd15095 CXDC-3 send useful search tags and optional private taxonomy on draft creation
60f5dca CXDC-2 post checked Pinterest pins behind owner credentials and daily limits
ded7dce CXDC-1 build listed product pages and isolate automatic Pages publication
ebab32c CXDB-3 watch paginated sales with private ledger and count-only status
830f326 CXDB-2 add owner autolist controls and guarded phone listing
f671eb1 CXDB-1 publish guarded packs with durable daily limits and full buyer checks
fc1779f CXDA-4 wire manual unpublished Gumroad probe before state save
bead777 CXDA-3 probe unpublished Gumroad drafts with durable cleanup
9074835 CXDA-2 build draft listings from checked buyer packs and private profiles
4c826fd CXDA-1 add token-safe Gumroad multipart API client
```

The complete log including this summary commit is recorded in the owner’s untracked progress file.
