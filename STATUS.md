# STATUS (read this first)

Last updated: 2026-12-16 (CC-BIG-12, branch robot-cc28).

COWORK-V1 (year planners and offline apps; summary: docs/COWORK-V1-SUMMARY.md, branch robot-v1): planner_2027.py builds dated planners
(27 editions in planner_2027_editions + _more/_life/_skills/_groups, drawings in planner_drawn.py, page writer pdf_book.py; school year and
undated versions). planner_2027_shop.py = draft, listing, pictures and one Draft a day (`/yearplanners on`, default OFF, tg_planners.py).
Offline apps: app_kit/app_specs/app_shop (13, `/apps on`, default OFF, tg_apps.py). Daily part: app_desk.run. Free site pages: app_pages.py
(/apps/) and planner_free.py (/free-planners/), online after docs/V1-HANDOFF-apps.patch. pdf_fonts.slim keeps only printable letters.

CC-BIG-12 (truth gate fixed, faster tests, /todo top 5; summary: docs/CC-BIG-12-SUMMARY.md): tools/truth_gate_audit.py
(real-like AI packs 12/12, formats 27/27 through truth + kit). Test speed: per-process content-hash caches (truth_check
PDF pages / image texts, mockups text widths) + commit before notify; full suite 1270 s, 4 jobs (docs/TEST-SPEED.md).
Save incident = 2 owner lines (cycle_safety). owner_todo: buckets owner/auto/stale/done, one line per kind, /todo all.
selltest_auto: truth-gated retitle, cover -> design_review.queue (/pics), /pics uploads in the shared 3/day ledger.
utm.tag on every outbound product link. site_health.link_check after publish (<= 60 pages + 60 product links), broken
links dropped by listed_site. message_diet: (late) mark, missed evening told on the next morning card, /status last
card. listing_repairs.save_truth_progress -> "Listings truth fix: N/M" + /fixes list. ready_queue.empty_line.
pins_today.py (/pins today via tg_files). llm_router: one retry on empty answers, job_budget fixed, down_today_lines
for /health; owner_talk 20 s budget + template_answer. Gumroad custom_summary via the guarded repair path, else a
/todo 'store' item with clicks. Parity (--github-like, -cc workspace): CI PARITY PASS, 10901 tests, 0 failures.

CC-BIG-11 (short, true, unstuck Telegram; summary: docs/CC-BIG-11-SUMMARY.md): repair_holds.py names held
packs in /fixes ("Malli try N", one guarded round a day, daily auto re-check); card_quiet.py moves a line that
did not change for 3 days to /more. listing_repairs.reconcile: shop_check written every day, real skip reason on
the card, updates unconfirmed 2+ days go to /fixes with the Gumroad click path + "Fix chusanu N". Sell test card =
today's results only. site_seo: green run with skipped deploy = setup_missing (Pages step once, then Sundays).
listing_truth.title_shape/shared_opening block the 4 live bad title shapes. Cards: 5 lines + one Next,
Sunday extras in /more sunday, card_reminders.py = reminders once a week. owner_todo.py + /todo: max 5 Yes/No
items, most valuable first. /pics N = one BEFORE | AFTER album + Approve / Reject / Approve all (Gumroad only via
design_review.apply_approved). /traffic (traffic_switches.status): 4 switches ✅/❌ + one step; card shows only
"Traffic N/4 ON — /traffic". owner_lines_check.py + test: no English-only / bookish / repeated owner lines.

CC-BIG-10 (Cowork work goes live, safely; summary: docs/CC-BIG-10-SUMMARY.md): every Cowork text (.jobs/cowork,
untrusted) passes cowork_gate.py (garble, condition words, promises, money, off-limits, private data) and,
where it describes a product, a claim check against that pack's real files. site_health.py: daily plain
check of the public site, evening line + /site status name the missing step. Search: sitemap only real pages,
canonical check, /site verify google|bing, /site help. site_articles.py: 16 gated articles, owner approval in
/list (max 3/day, kind site_article), pages with FAQ + product card for verified public products only.
buyer_faq.py: one extra FAQ per listing only when the files back it. sample_tab.py: real sample tab for 5
free kits (guarded autolist, evening line). gumroad_bundles: 5 Cowork pairs of visible products.
hidden_actions.py: /hidden buttons "Store lo chupinchu N" / "Hidden unlist N" + near-copy advice (design +
truth score). pin_texts.json (pin_designs.cowork_texts) and short_scripts.json (tools/short_video.py) carry
gated Cowork words; Pins skip hidden products; /videos sends the last 3 drafts; upload OFF. season.PEAKS:
Jan-Mar peaks first on the site home ("Season picks"), Pin queue, Captain order and channel tips (order only).
channel_tips.py: one tip a day from approved articles, product link every 3rd post, existing channel limits.
Tests: full suite GitHub-like env 10595 tests, 1834 s with 4 jobs (agent.yml test step limit 45 min), 4 clocks x 2726 OK; ci_parity clone not run (disk below 15 GB).

CC-BIG-9 (listings that tell the truth): file_facts.py reads each product.zip (files, xlsx tabs, docx/pdf pages,
sizes, README/LICENSE) and listing sections are built from those facts only; claim_check.py removes (whole
sentence) and logs any count, format, tab, bonus or refund/support/community promise the files or
store_policy.json do not back. title_safety/listing_lint: honest "opens in Microsoft Excel" lines stay, no more
garbled empty slots (garble lint blocks them), condition words (ADHD etc.) never used as a promise (neutral
wording, neutral buyer file names). listing_truth.py: true titles from buyer + job + format in the files, no
shared opening sentence, store-wide uniqueness incl. near-copy products, page-vs-files topic mismatch, download
wording matches what the buyer gets. listing_repairs fixes live listings through the same guarded path (owner
switch, 3/day, read-back, never loops); /fixes shows before -> after. gumroad_autolist holds a new listing or
free sample that fails (/why N). public_store.py: once a day, read-only, API list vs the public page ("Public lo
9/12 kanipistunnayi - /hidden"). niche_scores.py: family budget + focus planner scored 28/35 each with the scout
scorer and go to their niche agents as normal drafts (docs/NICHE-SCORES-DEC.md).

CC-BIG-8 (products and shop that look worth buying): design_check.py scores every ready/live pack 0-100
(top 3 problems, evening line). pdf_design now keeps text readable on its fill, labels >= 7pt, auto Notes on
half-blank content pages, footer_from, simple_cover. premium_covers.py (3 styles, true fact chip, cover/thumb/
pin from one drawing) + sell_previews.py (5 previews, example page marked) write into <pack>/premium only.
design_review.py + /pics N: owner sees before|after and approves; only then covers/thumbnail go to Gumroad
(max 3/day, URL kept; old covers must be deleted by hand). pack_upgrade.py appends one How to use / Quick start
page to live packs' A4 + Letter PDFs (same zip, truth-checked; owner swaps the file via /files N).
shop_front.py: site home = free samples > bundles > Budget/Planners/Freelancer/Job search; premium cover on the
site only after approval; GUMROAD_PROFILE_PLAN.md + one Sunday line. pin_designs.py: 3 A/B/C pins per approved
pack, posted only inside pinterest_api.run. truth_check reads compressed streams by /Length. CI parity: PASS.

CC-BIG-6 (better drafts, true titles, traffic switches, useful proposals): every Draft names a buyer, an exact
WHAT'S INSIDE list (3+ parts), the job and a format the builder can make (draft_writer.py; never an app,
physical product or course; never a title already used by a draft, pack or live listing). When the AI is down,
a rules writer composes drafts from proven pack specs, and "CHECKER: unavailable" reviews are re-checked every
3h (rejected only after 72h as "checker problem"). `python3 tools/csa2_rehearsal.py`: 7 days, approve rate 1.0,
0 "format cannot make", 0 generic titles. Titles (title_truth.py): every tournament/retitle candidate must name
the pack's core noun from its real files and never another product type (#57, #32); the retitle job also fixes
live titles that do not match the contents (max 3/day, URL kept). Morning card: one "Traffic OFF: ..." line at
most every 3 days, listing only the free switches still off (/site auto on, /channel @name, Pinterest token);
/site auto status shows the last publish result (LIVE / FAIL / running). Self-improvement proposals reach the
owner only when they name ONE concrete change (file/rule, before -> after, expected effect); others stay
internal and duplicates are grouped. Full GitHub-like CI parity: PASS (10104 tests).

CC-BIG-4 (better products + more ways to sell them): the digital planner is now a real hyperlinked tablet
PDF (builder_digital_planner.py): 4 editions (dated 2027 / undated x light / dark), every page has 16 tab
links + prev/next/week/month/year buttons, embedded OFL Inter font. Truth Check proves "hyperlinks" /
"tablet version" only from real in-file links (>= 13 per page, no web links); listing says "tap a tab to
jump" and "works in PDF apps that support links, e.g. GoodNotes". The Thursday 2027 Planners niche gets
it as a priority seed. Bundles (gumroad_bundles.py): 3+ READY listed packs for one buyer -> one zip with
cover collage + CONTENTS.txt, listed by the same guarded /autolist (inside 2/day), private price advice
below the parts, pages link both ways. Seasons (season.py, fixed calendar, no web): new-year Dec-Jan,
tax Jan-Feb, school Jul-Aug, holiday Oct-Nov get priority 6 weeks before until 2 weeks before the end
(niche ideas first, Captain order, Sunday line "Season: ... (next N weeks)"). Titles
(title_tournament.py): 5 scored candidates per pack; best = listed Title A, second = Day-7 Title B;
scores only in the private DB table title_tournament.

CC-BIG-3 (the factory never stalls + more READY packs listed + first buyers): with Groq + Gemini down
the build step used to stop every approved Draft at "AI kosam waiting" (live: 29 approved, 0 built).
Now an AI-down run uses the no-AI rules council and the deterministic fallback spec from the approved
Draft (truth checks still decide READY); `python3 tools/factory_rehearsal.py` builds 8 of 8 with AI down.
A Draft that fails 2 builds goes to the back of the queue; > 3 days + >= 7 fails = parked (weekly Sunday
try, no daily lines). Doctor: 3 different auto-fixes (retry, fallback spec, fresh build), then ONE owner
line once ("Next: /view N lo Reject button"). Titles: template titles ("... Organizing Daily Records")
are rewritten to buyer + job + format before the council, or dropped; owner screens show the Draft's own
title. Drafts reach the AI council only after a no-AI pre-check (evening card: "Council pass N% (a/b);
Pre-check stop k"). Every NEEDS FIX pack is re-checked daily and a READY one is prepared the same run;
evening card "Ready to list: N · listed today T · total L". Each new listing gets its site page, 3 pin
files, a channel post and a short video the same owner day (`python3 tools/listing_kit_rehearsal.py`).
First week per listed pack: marketing/first_week.py (switched-ON free channels only); morning card has at
most ONE manual action ("Ee roju: Reddit lo ee answer post cheyandi (/drafts community)"); the robot never
posts to communities or DMs. Sunday card: per-pack "Price: #N keep/change (...)" (words only) next to the
channel decision. Telegram: `python3 tools/message_day_count.py` = 6 automatic messages on a busy day;
Doctor cards now inside that budget.

CC-BIG-2 (digital marketing team, so buyers FIND listed products): `marketing/` is one team of cubes —
a Captain plus site_seo, pinterest, telegram_channel, short_video, free_sample_funnel, community_drafts,
email_followers, affiliate, analytics (each: brief.md + card.json with input/output card, checklist,
daily limit, max limit, wrapped modules). The Captain runs inside `gumroad_autolist.py run`: every LISTED
product (new first, then best-selling) gets jobs inside free limits; results go to the private job book
(`marketing_jobs`); the evening card says "Marketing: 3 pins, 1 channel post, 2 site pages"; Sunday has
the week plan + "Best channel: ...". Owner switches: `/team on|off <cube>` (`/team off captain` = all),
`/site auto on` (website publishes itself; default OFF), `/channel @name`, Pinterest token,
`/youtube on` (after docs/YOUTUBE-TENGLISH.md; default OFF, 1/day), `/autolist` for every outside post.
Website: product pages with category/related links, free-sample pages, how-to guides (2/niche/week),
sitemap, robots, Product JSON-LD without price, IndexNow ping, Google HTML-file verify
(docs/SEO-TENGLISH.md); publish.yml checks pages before deploying. Pins: 3 variants per product over
3 days (normal 3/day, best channel up to 5). Videos: tools/short_video.py (needs ffmpeg; frames otherwise).
Drafts the owner posts: `/drafts community` (3 a week), `/drafts email`; affiliates: docs/AFFILIATE-TENGLISH.md.
Analytics: every link has utm_source; sales credited by Gumroad referrer; Pinterest clicks from its API;
unknown visits stay unknown. Rehearsal: `python3 tools/marketing_rehearsal.py`;
parity: `bash scripts/ci_parity.sh --github-like`.

CC-BIG-1 (top niches that sell): approved drafts no longer die at "Failed to parse spec": the spec
reader repairs wrapped/broken JSON, fills listing gaps from the approved draft, retries once with a
"rewrite spec" prompt and otherwise names the real reason; no AI reply now waits (slot given back).
The daily report splits blockers into "robot fix chestondi", "owner decision kavali" and AI/limit wait
(`python3 fix_reasons.py --db agent_data.db` prints the table). New money-sheet builders (debt payoff,
couples budget, freelancer budget, sinking funds) and an ADHD planner builder (energy, time-blindness,
focus/brain-dump editions, 25-26 undated pages) pass the whole sell line (truth check 100, /sell
SELLABLE, visual QA 0 flags). Niche-agent drafts about these products are built with the new builders
and every new draft names a buildable FORMAT. `python3 tools/showroom.py` writes a contact sheet of
every format to /private/tmp/showroom.

Telegram outage repair (robot-tg): safe per-method HTTP outcomes, update/button/command
and delivery counts now remain visible in successful inbox workflow logs. Token/chat
preflight and webhook detection happen before update acknowledgement; failed sends
no longer leave the inbox green or mark failed draft announcements delivered. Daily
report gates and durable receipts share one IST date. A private terminal probe checks
the expected bot identity without exposing credentials or consuming pending updates.
The exact live cause is still unverified because production credentials/state are
unavailable here. The runbook records evidence, reviewed changes and exact Telegram/KV
owner checks. KV list parameters are valid; standard query encoding, whitespace
normalization and fixed route/ID-shape diagnostics improve HTTP 400 diagnosis.
Validation: full CI/local parity suites each passed 1,204 tests (2 skipped),
including 15 new transport/diagnostic/date/KV regressions. Secret guard is clean;
encrypted state/products, scheduler locks and dashboard status are unchanged.

Office export repairs (robot-r69): the final public scrub rebuilds the connection
protocol from fixed addresses, required environment names and supported engine modes.
Connection objects cannot supply credential values or extra private fields.
Agent budgets read the real guardrails usage/cap and owner policy with an explicit
shared scope; recorded agent-specific usage and context override that fallback.
Agent readings select the latest observation across name/id aliases without a
global history cap that could hide a quieter agent's recorded budget.
Provider health exports the latest observed model id and fixed outcome reason from
the router health ledger, falling back to legacy provider tallies when unavailable.
Daily office reports use IST dates, bounded fixed completion labels and aggregate
counts only. Sunday letters summarize the last seven IST calendar days; private
Telegram report prose, financial records and product ideas are never copied.
Workspace exports retain configured floor_id values (including zero), with legacy
floor values supported and absent mappings left unknown.
Stuck tasks use the Doctor detector's two-attempt threshold. New signed office
receipts retain their known action type; legacy receipts keep unknown types.
Integration coverage exercises a real inbox receipt, scheduler mission and Doctor
case through the final public JSON without exposing instructions or signatures.
Workflow cache restore/save references use actions/cache v5; all other workflow
content is unchanged.

Approved-product delivery (robot-r65): the scheduled builder now runs council/checker
gates, real product files, launch documentation and truth checks as one resumable
pipeline. At most two attempts start per UTC day across runs. Owner approvals are
committed independently and approved text is never rewritten by the council.
Only confirmed private encryption marks a product built. The existing pack-products
step persists readiness receipts; the owner inbox retries unsent ready messages.
`/pack ID` lists saved file names only. Missing AI, unsafe reviews, incomplete images,
truth-check failures and encryption failures remain pending with doctor cases.
No fallback products or placeholder listing images are used in launch packs.

Router test isolation: plain unittest runs use memory for implicit breaker, cap,
cooldown and budget state, without requiring CHILLI_TEST. Legacy implicit
guardrails and agent-memory callers use a disposable database instead of live state.
Explicit temporary databases still exercise persistent caps and cross-process
reservations. The live checkout database is protected from test reads/writes, including direct transport
and provider-log calls. Router and health cases each get fresh state; a regression
runs the health suite twice against an existing database with open breakers and
verifies that its bytes are unchanged.

Office agent controls (robot-r63): consume the wizard's signed `send_message` JSON
for `add_agent` and `engine_change`. Strictly validated hires persist in the workforce
registry paused; owner `set_switch` enables them subject to existing cube/global gates.
Per-agent provider/model selections apply to advisory chat and workforce calls through
the existing router transports. Public status includes connection protocol addresses,
required key names and supported engine modes; private briefings and credentials stay out.

Signed office runtime controls: recurring missions and edit/archive; time and state triggers;
agent questions with scrubbed KV reply receipts; capped autonomy/call-budget policies; registered
cube On/Off. Cloudflare errors are safe and nonfatal. Definitions and authenticated replay receipts
live in SQLite, and signed runtime receipts survive a failed state save in KV. Missed schedule slots
coalesce and dispatch is bounded. Manual mode stops automatic work; provider retries/fallbacks reserve
each call atomically before network IO. Human approval remains required. Protocol and limits are
documented in [docs/office-controls.md](docs/office-controls.md).

Workflow reliability repair (robot-r58): failed steps expose scrubbed command diagnostics while alerts
retain fixed safe summaries. The shared secret scrubber protects task errors/results, doctor cases,
provider logs, media raw text, product notes and status exports. Save state repairs historical stored
text before scanning/encryption. Its bounded push retry refreshes origin/main explicitly and only
rebases over code changes; newer state from another writer is never overwritten.
Telegram confirms each incoming update with getUpdates(offset=update_id+1) before side effects.
Recovery polls only when the main inbox never started, and sends no scheduled alerts or reports.
Daily reports reserve the UTC date before sending using a date-only GitHub receipt tag in CI
(`robot-daily-report/YYYY-MM-DD`), independent of the database commit; local runs keep an exclusive
receipt beside their database. Failed/ambiguous sends consume that day's reservation to avoid repeats.

## Goal
A zero-cost team of AI agents that researches and drafts low-cost digital products (Google Sheets
trackers, printable planners, Notion templates, resume bundles) for buyers worldwide paying in USD.
A human approves every draft; approved drafts become ready-to-sell files that the human uploads to a
free store (Gumroad). Nothing is published, posted or sold automatically.

## Honest state
- First product LIVE (2026-10-17, done by the owner): the ADHD Printable Planner Kit is on Gumroad;
  payout connected, downloads tested (roadmap #59 DONE). No sale recorded yet.
- Drafts 1-3 (ADHD planners) were written while the AI was down and approved; products #1 and #3 are built,
  #2 is retried by the Product Builder now that the AI works.
- `engine.py` is an old simulation; its numbers are labelled `simulated` in the database and are not income.

## How it works today
1. **Five niche agents** (`recipes/niche_*.yaml`): budget sheets, freelancer trackers, ADHD planners,
   Notion templates, resume bundle. One niche runs per night (slot hour 21 UTC with a +/-1 hour window,
   so the first run after 20:00 UTC starts it, about 20:16), taking turns by weekday
   (`schedule.yaml`, `scheduler.py`). Each run queues up to 3 product ideas; it skips the night when
   10 drafts already wait for approval.
2. **Research → draft** (`workforce.py`): the research step works from the topic and the agents'
   memory only (no web scraping, no news or weather feeds). Topics about food or fisheries are skipped.
   Every draft uses one fixed format: PRODUCT NAME, BUYER, PRICE (USD), PLATFORM, WHAT'S INSIDE,
   HOW TO USE, LISTING TITLE, LISTING DESCRIPTION, SEARCH TAGS (5).
3. **QA Checker** (`workforce.py`): plain rules (format complete, USD price, 5 tags, banned risky
   claims) plus a large-model check. Verdict pass / revise (one rewrite) / reject. It never approves.
4. **Human approval**: by Telegram (`telegram_inbox.py`: /list, /view, /approve, /reject), only from the
   owner's chat, or `python3 guardrails.py approve <id>`.
5. **Product Builder** (`product_builder.py`): turns approved niche drafts into files under
   `exported_content/products/` (xlsx, printable PDFs, Notion import zip, docx + listing text).
6. **Self-improvement** (`improver.py`): A/B tests prompt wording only; the draft format is fixed in code.
7. **AI providers** (`llm_router.py`): Groq first, then Gemini, GitHub Models (off until the repo variable
   `GITHUB_MODELS` is `on`), Cloudflare Workers AI, OpenRouter. Prompts are scrubbed of keys, tokens and the
   Telegram chat id. If no AI answers, no placeholder draft is made: the task retries on a later run (max 3).
   Manual health check: run the workflow with `health=yes`.
8. **Telegram** (`telegram_inbox.py`): new drafts come with Approve / Reject / View buttons; Reject asks for a
   reason (saved with the decision). `/pause` and `/resume` are the emergency brake. Answered on the next run
   (about every 30 minutes).
9. **Listing images** (`mockups.py`): every built product gets cover.png, preview-1..3.png, pinterest.png and
   LICENSE.txt (personal use only).
10. **Daily report** (`daily_report.py`): one short Telegram message on the first run after 03:30 UTC, plus a
    weekly letter on Sundays (real money only).
11. **Topic pool** (`niche_topics.py`): each niche's 3 starter topics seed a pool; when it runs low the AI
    suggests new specific topics. A done-topics list (plus every past task) blocks repeats and near-repeats.
    If no fresh topic is left and the AI is down, nothing is queued that night.
12. **Save state** saves only when something real changed (`save_check.py`), not just timestamps.
13. **Truth Checker** (`truth_check.py`): after every build, every promise in listing.md, README and the product
    pages is checked against the REAL files. Default answer "needs fix"; 95+ needs extra proof (rules from the
    MIT "Reality Checker" agent in msitarzewski/agency-agents). Also checks the files: empty pages, broken
    characters, cut-off text (pages and images), raw ** in images, lost apostrophes. Telegram gets
    "READY" or "NEEDS FIX" with the top 3 problems. Each folder gets TRUTH_CHECK.md.
14. **Rotation (2026-10-16):** Notion templates PAUSED (recipe kept). Thursday = 2027 dated planners
    (`recipes/niche_planners_2027.yaml`): all dates and month grids are made by code; one clear buyer each.
    Products #4 and #6 are NOT FOR SALE (files do not match listing); their files are kept.
15. **Approved design (2026-10-16)** (`pdf_design.py`): Style A "Clean Accent" (teal) for every niche, Style B
    "Soft Pastel" for ADHD planners. Every planner: cover + How to use page, footer "name · size · for personal
    use · Page X of N", last box in each column grows to the footer, nothing cut. ADHD/time-blindness planners
    can get the code-made "Today" page. 2027 month pages: Sunday-first 6-row grid, faded other days, shaded
    weekends, boxes This month's focus / Key dates / Notes.
16. **Listing images** (`mockups.py`): Inter font (`fonts/`, SIL OFL), Pillow + poppler. Cover, 3 previews and a
    pin show REAL pages of the product; every fact on them comes from `truth_check.image_facts`.
17. **New versions** (`specs/rebuild/`): #1, #2, #3 rebuilt as v2 in Style B (old folders kept, listed as
    "older versions"). Nothing is for sale until the owner decides; #4 and #6 stay NOT FOR SALE.
18. **Fixes after the v2 review:** a growing box gets a small "Notes" label and writing lines, never extra
    checkboxes (v2 rebuilt as revision 2 in the same folders). Compact cover title box. Short preview bullets.
    Dated planners can be a school year: "us-academic" (Aug-Jul, Sunday start) or "uk-academic" (Sep-Aug,
    Monday start); samples in `specs/samples/`.
19. **Bundle** (`specs/bundles/`): "ADHD Printable Planner Kit" = the real pages of #1 v2 + #2 v2 + #3 v2 in one
    Style B PDF, built into `bundle-adhd-printable-planner-kit/`. LIVE on Gumroad since 2026-10-17
    (listed by the owner; payout connected, downloads tested). Roadmap #59 done.

## Where it runs
- **GitHub Actions** (`.github/workflows/agent.yml`): tests first, then one agent cycle, Telegram inbox,
  export, product builder, and "Save state" (commits the database and new product files).
  GitHub's own timer is a backup every 3 hours; it fires rarely on its own.
- **Alarm clock (live)** (`docs/ALWAYS_ON.md`): a free Cloudflare Worker starts a run about every 30 minutes
  within the 2,000 free Actions minutes. Still planned: a Mac mode for nonstop work while the owner's Mac is
  on, and a Telegram "door bell" for fast replies.

## Quality
- About 600 offline unit tests: `python3 -m unittest discover -s tests` (CI runs them with `CHILLI_TEST=1`
  before every cycle). Tests never call real AI models or websites.

## Known gaps / next steps
- Finish the always-on setup (Mac mode, door bell).
- The schedule has only the night niche slot. Old food/fishery recipe files remain in `recipes/` but are
  not scheduled, and their topics are blocked by the research guard.
- `feeds.py` and `web_fetcher.py` are no longer used by the agents and can be removed later.
- First product is live (ADHD Printable Planner Kit). Next: measure real sales; list more products by hand.

## Safety rules
- Nothing auto-publishes; a human approves every draft and uploads every product.
- Free tools and free tiers only. Kill switch: `python3 guardrails.py kill`.
- Secrets live only in GitHub Actions secrets, the Cloudflare dashboard, or the git-ignored `config.json`.
  Never commit tokens, keys or chat ids.
