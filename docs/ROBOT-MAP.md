# Robot map

Drawn from the code by `tools/code_map.py`; do not edit by hand, run the tool again.

**In one sentence:** every three hours GitHub starts one run; the run opens the locked memory, checks the code, lets the AI team work,
answers the owner on Telegram, builds approved products, looks after the shop and the website, and locks the memory again.

- The owner decides on Telegram: a draft is built only after a yes, every selling switch starts OFF, and `/pause` stops everything.
- Private: the locked database and packs (`*.enc`), keys, buyers. Public: this code and the website. `secret_guard.py` looks before anything leaves.
- Words: [ROBOT-GLOSSARY.md](ROBOT-GLOSSARY.md). All documents: [README.md](README.md).


## One run: 50 steps

| # | Step | Program | Runs | Limit, minutes |
|---|---|---|---|---|
| 1 | Check the database key |  | every run |  |
| 2 | Get the code |  | unless stopped | 2 |
| 3 | Preserve independent rollback control | `tools/auto_rollback.py` | always |  |
| 4 | Restore independent rollback record | GitHub cache | always |  |
| 5 | Restore last green revision | GitHub cache | always | 1 |
| 6 | Restore failure counter | GitHub cache | always | 1 |
| 7 | Restore independent cycle safety record | GitHub cache | always |  |
| 8 | Write image requirements |  | every run | 1 |
| 9 | Get Python |  | every run | 2 |
| 10 | Restore verified products snapshot | `state_store.py` | every run | 3 |
| 11 | Open the database | `scripts/db_crypt.py` | every run | 1 |
| 12 | AI health check (manual only) | `llm_router.py` | by hand only | 5 |
| 13 | Secret guard (report) | `secret_guard.py` | every run | 2 |
| 14 | Skip if the Mac worker is running | `always_on.py` | every run | 1 |
| 15 | Restore last full test pass | GitHub cache | every run |  |
| 16 | Restore the answer of the test machines | GitHub cache | every run | 1 |
| 17 | Check whether the full suite is needed | `tools/ci_test_plan.py` | every run | 1 |
| 18 | Restore the test map of the last night | GitHub cache | when needed |  |
| 19 | Restore the finished image tools | GitHub cache | every run | 1 |
| 20 | Install test dependencies | `tools/ci_install.py` | every run | 8 |
| 21 | Keep the finished image tools | GitHub cache | when needed | 2 |
| 22 | Preserve today state and trusted fallback control | `tools/last_green.py` | every run | 2 |
| 23 | Run tests first | `tools/test_lanes.py`, `tools/run_tests_chunked.py` | every run | 100 |
| 24 | Remember complete full test pass |  | when needed |  |
| 25 | Save full test baseline | GitHub cache | when needed |  |
| 26 | Select current or last green code | `tools/last_green.py` | every run | 2 |
| 27 | Unpack private products | `state_store.py`, `scripts/db_crypt.py` | every run | 2 |
| 28 | Run scheduled recipe (if slot matches now) | `scheduler.py` | every run | 3 |
| 29 | Run one agent cycle | `cloud_runner.py` | every run | 9 |
| 30 | Get the free video tool when a short video is due | `tg_shorts.py` | every run | 3 |
| 31 | Telegram inbox (buttons, commands, new draft alerts, daily report) | `telegram_inbox.py` | every run | 6 |
| 32 | Export approved content | `content_export.py` | every run | 2 |
| 33 | Check for approved product builds |  | every run | 1 |
| 34 | Install free image tools |  | when needed | 6 |
| 35 | Build product files from approved drafts | `product_builder.py` | every run | 12 |
| 36 | Pack private products | `scripts/db_crypt.py` | every run | 2 |
| 37 | Gumroad autolist and free traffic | `gumroad_autolist.py`, `export_status.py`, `scripts/db_crypt.py`, `secret_guard.py` | every run | 8 |
| 38 | Restore current code before saving today's state | `tools/last_green.py` | every run | 2 |
| 39 | Save state | `status_card.py`, `backup_check.py`, `sanitize_state.py`, `secret_guard.py`, `save_check.py`, `state_store.py`, `scripts/db_crypt.py` | every run | 8 |
| 40 | Record independent save result | `cycle_safety.py` | always |  |
| 41 | Save independent cycle safety record | GitHub cache | always |  |
| 42 | Update the alarm Worker after saved state | `deploy_worker.py` | when needed | 5 |
| 43 | Publish listed product pages after saved state | `listed_site.py` | when needed | 2 |
| 44 | Report minutes to the alarm clock | `always_on.py` | always | 1 |
| 45 | Roll back repeatedly failing new code | `tools/auto_rollback.py` | always | 3 |
| 46 | Save independent rollback record | GitHub cache | always |  |
| 47 | Update failure counter and alert on a repeated failure |  | always | 1 |
| 48 | Save failure counter even when this run failed | GitHub cache | always | 1 |
| 49 | Remember green code revision |  | when needed | 1 |
| 50 | Save green code revision | GitHub cache | when needed | 1 |

## The parts

| Part | What it does | Files | Lines | Most used files |
|---|---|---|---|---|
| [Tests and code check](parts/tests-and-code-check.md) | Tries every change before it may run; keeps the last good code. | 34 | 7,040 | `tools/last_green.py` (4), `tools/run_tests_chunked.py` (4), `tools/test_github.py` (4), `test_cache.py` (3) |
| [Memory](parts/memory.md) | Keeps what the robot knows: the locked database, the private packs, one safe save per run. | 16 | 3,190 | `atomic_state.py` (9), `state_paths.py` (8), `scripts/db_crypt.py` (7), `state_store.py` (7) |
| [Never stops](parts/never-stops.md) | Starts every run, watches time and failures, repairs or goes back to older code. | 31 | 11,624 | `guardrails.py` (179), `secret_guard.py` (56), `rest_window.py` (14), `cycle_safety.py` (10) |
| [AI team](parts/ai-team.md) | Asks the free AI helpers, writes drafts, lets the council judge them, checks every claim. | 75 | 24,134 | `workforce.py` (40), `truth_check.py` (33), `marketing/__init__.py` (31), `llm_router.py` (24) |
| [Shop](parts/shop.md) | Lists, repairs and updates products in the shop; pictures, pins, videos and visits; all behind switches. | 187 | 59,170 | `gumroad_autolist.py` (154), `selltest.py` (47), `sell_ready.py` (45), `selltest_site.py` (42) |
| [Owner's phone](parts/owners-phone.md) | Reads the buttons and words of the owner, writes the morning and evening card. | 130 | 28,894 | `notify.py` (67), `tg_listed.py` (60), `tg_menu.py` (52), `message_diet.py` (37) |
| [Website](parts/website.md) | Builds the free public website, its pages, tools and samples. | 76 | 20,412 | `site_extras.py` (25), `site_seo.py` (15), `site_health.py` (14), `free_sample.py` (13) |
| [Products](parts/products.md) | Turns an approved draft into real files: planners, workbooks, books, pictures. | 146 | 49,235 | `product_builder.py` (70), `mockups.py` (48), `pdf_design.py` (40), `design_review.py` (27) |
| [Hand tools](parts/hand-tools.md) | Programs a person starts: checks, rehearsals and one-time imports. | 25 | 3,880 | `tools/short_video.py` (6), `tools/depth_report.py` (2), `scripts/check_upload_packs.py` (0), `scripts/make_office_fixture.py` (0) |
| [Small helpers](parts/small-helpers.md) | Everything else. | 15 | 2,722 | `recipe_runner.py` (3), `button_timing.py` (2), `coder.py` (2), `earning_digest.py` (2) |

Plus 955 test files with 153,596 lines. The number behind a file: how many files use it.

## Who uses whom

The 16 strongest links between parts; the number counts the files that are used.

```mermaid
flowchart LR
  P0["Tests and code check"]
  P2["Never stops"]
  P3["AI team"]
  P4["Shop"]
  P5["Owner's phone"]
  P6["Website"]
  P7["Products"]
  P8["Hand tools"]
  P5 -->|259| P4
  P4 -->|121| P3
  P4 -->|116| P7
  P5 -->|90| P3
  P4 -->|89| P5
  P3 -->|86| P4
  P7 -->|85| P4
  P6 -->|79| P4
  P4 -->|75| P2
  P5 -->|69| P2
  P3 -->|67| P2
  P4 -->|65| P6
  P5 -->|37| P6
  P0 -->|32| P4
  P8 -->|31| P4
  P2 -->|31| P3
```

## Every file

<details><summary>Tests and code check: 34 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `code_watch.py` | 127 | does new code come in quickly, quietly and without chance? (gates C1-C4 of system_gates.py) |
| `test_cache.py` | 300 | Finished test packs, built once and used often |
| `tools/after_save_rehearsal.py` | 142 | Exercise real encrypted saves and subsequent tests in the sole disposable clone |
| `tools/big16_rehearsal.py` | 18 | Normal and test-timeout selling days against the real 58-approval schema |
| `tools/ci_clock.py` | 61 | Test-only process clock injection |
| `tools/ci_fast_suite.py` | 9 | Bounded routine-cycle unit/guard suite |
| `tools/ci_install.py` | 391 | Robust CI dependency installer for Chilli Gavva robot |
| `tools/ci_parity.py` | 294 | Run the GitHub suite in one isolated checkout without owner state or packages |
| `tools/ci_real_packs.py` | 62 | Expose twelve actual built upload packs to the sole disposable CI checkout |
| `tools/ci_shares.py` | 241 | New code in minutes |
| `tools/ci_test_plan.py` | 146 | What does this run do about its code? Decided from Git ancestry, the pass record and the answer of the test machines |
| `tools/code_doubles.py` | 97 | Which code stands in the repository more than once? (Y2-F-2) |
| `tools/code_map.py` | 237 | Draws docs/ROBOT-MAP.md from the code itself |
| `tools/code_rules.py` | 188 | Seven simple rules that keep the code small and findable (Y2-G-1) |
| `tools/code_run_profile.py` | 131 | Where the seconds of a robot run go |
| `tools/csa2_rehearsal.py` | 210 | CC-BIG-6 CSA-2: a 7-day rehearsal of the real draft path on a live-shaped robot DB (offline) |
| `tools/factory_rehearsal.py` | 158 | the live 1-2 Dec build stall, rebuilt and run through the REAL build step |
| `tools/fallback_mix_check.py` | 184 | old code + today's INFRA files |
| `tools/lane_proof.py` | 115 | Would the short lane have been enough? The last real changes, looked at again |
| `tools/last_green.py` | 208 | Run known-good code without rolling back today's private state or Git HEAD |
| `tools/listing_kit_rehearsal.py` | 150 | a live-shaped 3-day rehearsal |
| `tools/marketing_rehearsal.py` | 210 | one offline marketing week with the real robot code and fake outside services |
| `tools/month_rehearsal.py` | 295 | thirty robot days with every part switched on and a fake outside world |
| `tools/run_tests_chunked.py` | 736 | Run all tests in chunks with per-chunk timeout and summary |
| `tools/sell_rehearsal.py` | 367 | Real buyer packs, official API clients and encrypted Git save/restore, offline |
| `tools/test_clocks.py` | 239 | V6-D-1/D-2: do the quick tests give the same answer at every hour, in every order and on a slow machine? |
| `tools/test_diary.py` | 135 | The diary of the nightly tests (Y2-E-1) |
| `tools/test_github.py` | 86 | What is different on GitHub's machine, copied for a test run on any other machine (Y2-E-3) |
| `tools/test_lanes.py` | 254 | The right tests for each change |
| `tools/test_mutants.py` | 360 | Do our tests notice a mistake? One small change at a time in a COPY of the code (Y2-D-1) |
| `tools/test_net.py` | 110 | No test talks to the internet |
| `tools/test_story.py` | 105 | The rehearsal of the workflow, told like a story a person can read (Y2 endless list) |
| `tools/test_times.py` | 302 | Where the test time goes |
| `tools/workflow_rehearsal.py` | 372 | Execute agent.yml shell steps offline in the single disposable parity checkout |

</details>

<details><summary>Memory: 16 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `atomic_state.py` | 40 | Durable same-directory replacement for saved JSON, pointers and lock contents |
| `backup_check.py` | 111 | Reopen encrypted backups with the existing run key |
| `backup_restore_check.py` | 191 | Weekly backup restore check |
| `daily_receipts.py` | 138 | Reserve a daily send before contacting Telegram, independently of the state-save commit |
| `db_maintenance.py` | 912 | Database health, safe cleanup, backups and schema migrations for the robot DB |
| `maintenance.py` | 141 | Housekeeping so the database stays healthy and small |
| `sanitize_state.py` | 93 | Repair stored text with the shared scrubber before the secret guard/encryption |
| `save_check.py` | 131 | does this run have anything real to save? |
| `scripts/db_crypt.py` | 258 | Encrypt or decrypt the agent database with the key in the DB_KEY environment variable |
| `scripts/product_parts.py` | 124 | keep the encrypted products archive under GitHub's 100 MB file limit |
| `state_guard.py` | 156 | start-of-run checks for two quiet bad-day failures (CCE-3) |
| `state_paths.py` | 15 | One lexical boundary for private runtime state, including atomic-write siblings |
| `state_store.py` | 506 | Stream encrypted product snapshots to official GitHub Release assets |
| `tg_dbcare.py` | 107 | Telegram plugin for database care |
| `tools/room.py` | 131 | how big is everything today, how big in six months, and which rule keeps it small? Nothing is deleted |
| `tools/saved_state_check.py` | 136 | Could an old saved state be brought back? Looks at the last save of every month, without any key |

</details>

<details><summary>Never stops: 31 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `always_on.py` | 152 | talk to the Chilli Gavva "alarm clock" (a free Cloudflare Worker) |
| `autofix.py` | 769 | Auto-fix requests contain only the robot's safe failure vocabulary |
| `autofix_retry.py` | 239 | Patient auto-fix retries |
| `chores.py` | 194 | Daily secret-free health facts and one Sunday/known-expiry reminder |
| `cloud_runner.py` | 76 | One cycle for scheduled cloud runs (GitHub Actions) or a cron job |
| `cycle_safety.py` | 102 | Small independent cycle record |
| `deploy_worker.py` | 246 | Update the existing alarm Worker through the official API, preserving bindings and cron |
| `doctor.py` | 1423 | DOCTOR agent for automated failure diagnosis, safe remedies, and auto-fix |
| `doctor_proposals.py` | 132 | when the same step fails twice the same way within 24 hours, the Doctor writes ONE /todo proposal with 1-2 fix notes |
| `doctor_recipes/__init__.py` | 224 | doctor_recipes — the Doctor's recipe book (CUJ-1, worklist M6) |
| `export_status.py` | 481 | Builds the public status snapshot used by the dashboard (web/index.html) |
| `guardrails.py` | 408 | Safety layer |
| `health_check.py` | 957 | Quick self-check diagnostics and last run safe logs |
| `red_run_doctor.py` | 54 | Classify a failed step from its own output |
| `rest_window.py` | 89 | two short daily rest windows (12 minutes a day) |
| `robot_health.py` | 97 | A measured weekly owner scorecard |
| `run_facts.py` | 38 | Read measured robot run timestamps without creating or changing the ledger |
| `run_failure.py` | 845 | Safe workflow summaries and a failure streak saved independently of the database |
| `runtime_health.py` | 121 | Public-safe operational facts from the independently saved run ledger |
| `scheduler.py` | 264 | Time-based recipe runner for GitHub Actions |
| `secret_guard.py` | 280 | stop secrets and private data from being saved to the repository |
| `security_watch.py` | 245 | Weekly security watch for the Chilli Gavva robot |
| `system_gates.py` | 76 | the finish line of the robot (owner, 25 December 2026: "finish the whole system first") |
| `tg_system.py` | 15 | /system - how far the robot is from its finish line (system_gates.py) |
| `tools/auto_rollback.py` | 206 | Independent, standalone safety net for two failed cycles on new main code |
| `tools/autofix_drill.py` | 1188 | the auto-fix drill kit (CCF-1) |
| `tools/bad_days.py` | 330 | sixty bad days |
| `tools/plan_b.py` | 391 | V6-K-1, plan B: when GitHub does not start the robot any more, this Mac makes the same runs |
| `tools/robot_day_sim.py` | 764 | a simulated robot day with no network (CCE-1) |
| `tools/robot_sim_world.py` | 1036 | the fake outside world for tools/robot_day_sim.py (CCE-1) |
| `worker_daemon.py` | 182 | Always-on worker |

</details>

<details><summary>AI team: 75 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `agent_board.py` | 148 | Private bounded work-item discussions, fed by real council/build DB events |
| `agent_engines.py` | 109 | Allowlisted per-agent routing through the existing router |
| `agent_memory.py` | 131 | Agent memory |
| `auto_approve.py` | 807 | Safe Auto-Decision Engine for chilli-gavva robot (BINNY-V3C) |
| `checker.py` | 658 | Checker agent |
| `claim_check.py` | 270 | every claim in a buyer description must match a file fact (file_facts) or the store policy file |
| `council_learning.py` | 88 | Bounded niche-specific council feedback and measured daily pass rates |
| `cubes.py` | 721 | Registry and state management for Chilli Gavva department 'cubes' |
| `draft_labels.py` | 68 | put the Draft's field labels back in the robot's fixed format before any check reads them |
| `draft_quality.py` | 79 | Honest product-copy rules shared by writers, rewrites and the council |
| `draft_titles.py` | 139 | Specific buyer titles and non-medical planning copy for newly written drafts |
| `draft_uniqueness.py` | 64 | Compare draft titles and actual ideas with the entire private product history |
| `draft_writer.py` | 507 | every new Draft names a buyer, an exact contents list, the job it does and a format the builder can make |
| `engine.py` | 339 |  |
| `idea_scoring.py` | 667 | Smart offline idea scoring for new product concepts |
| `improver.py` | 337 | Safe self-improvement for the agent team |
| `improver_loop.py` | 510 | Autonomous self-improvement loop with owner approval |
| `injection_guard.py` | 232 | Prompt-injection guard |
| `learning_loop.py` | 692 | BINNY-W3B: Learn from owner decisions, truth-checks, and sales |
| `llm_provider_state.py` | 302 | Private router counters |
| `llm_router.py` | 1462 | LLM fallback router using stdlib HTTP transports and public-safe health records |
| `marketing/__init__.py` | 1 | Chilli Gavva marketing team |
| `marketing/analytics.py` | 163 | which channel brings buyers — a private table per channel per day (never money) |
| `marketing/captain.py` | 295 | the Marketing Captain — picks today's jobs for every LISTED product across the channel cubes |
| `marketing/channels.py` | 233 | CXLC-1/2: the outward channel actions of the Captain's plan — Pinterest Pins and Telegram channel posts |
| `marketing/community.py` | 241 | CXLE-1/2: drafts the OWNER posts or sends by hand — the robot never posts in communities, never sends email, never ... |
| `marketing/decisions.py` | 78 | the Captain's weekly channel decision (made on Sunday, used all next week) |
| `marketing/directories.py` | 121 | free places to submit the store / website — ONE owner /todo row, worked through one place at a time |
| `marketing/first_week.py` | 152 | the first-week traffic plan for every LISTED pack, and ONE daily owner line |
| `marketing/hands.py` | 169 | the Marketing Captain's right hand and left hand |
| `marketing/pack_numbers.py` | 122 | numbers per LISTED pack, and the Sunday keep/change price advice |
| `marketing/runners.py` | 295 | what each channel cube really does for one job, by wrapping the existing marketing modules |
| `marketing/team.py` | 157 | the marketing team as cubes — registry, owner on/off switches, daily limits and the job book |
| `marketing/traffic_report.py` | 124 | weekly traffic report by source — site, pins, channel, sample (counts only, never money) |
| `marketing_agency.py` | 595 | Marketing Agency |
| `marketing_auto.py` | 988 | marketing files made automatically for every READY pack |
| `marketing_index.py` | 996 | One page to browse all marketing files |
| `niche_scores.py` | 142 | score the two products the 9 Dec research asked for, with the EXISTING scout scorer |
| `niche_scores_feb.py` | 139 | February season (Valentine's Day, wedding season planning, new-month self-care) product types, scored with the same ... |
| `niche_scores_jan.py` | 108 | two more January product types, scored with the same scorer as niche_scores ()= 25/35 only) |
| `niche_scout.py` | 220 | Sunday niche proposals from local evidence |
| `niche_topics.py` | 223 | a growing topic pool per niche agent, with a "done topics" list (no repeats) |
| `niche_weights.py` | 131 | a small weekly weight on niche scores from real views, sales and source-tagged (utm) sales |
| `office_agents.py` | 184 | Persist reviewed office hires as paused workforce members, never executable tools |
| `office_cubes.py` | 26 | Strict On/Off controls for registered runtime cubes |
| `office_policy.py` | 42 | Owner policy edits may lower runtime permissions/budgets, never raise hard guardrails |
| `office_projection.py` | 705 | Safe read-only office projection for Binny Mills |
| `office_protocol.py` | 394 | Versioned schema and validation for SAFE office snapshot |
| `office_requests.py` | 560 | Safe Office Requests Queue & Natural Language Parser for Binny Mills |
| `office_tasks.py` | 189 | Bounded recurring office work |
| `office_triggers.py` | 189 | Allowlisted trigger conditions |
| `product_council.py` | 740 | Product Council |
| `prompt_guard.py` | 165 | Prompt guard for outside web/file text before it enters an AI prompt |
| `qa_checklist.py` | 193 | the QA Checker's buyer checklist (version 2) |
| `rd_scout.py` | 234 | weekly R&D scout (CUF-1, roadmap #47) |
| `robot_cubes.py` | 79 | Robot-only roster and reversible switches for executable departments/runners |
| `scout.py` | 1308 | SCOUT agent for discovering new digital product earning categories |
| `season.py` | 210 | COC-1 Season watcher |
| `stage_gate.py` | 158 | maker + checker on every product pipeline stage (CUE-1, roadmap #48) |
| `tg_cubes.py` | 30 | Owner-only robot cube controls |
| `title_options.py` | 123 | short titles that sell (cowork-out5 path-f |
| `title_round2.py` | 252 | title tournament round 2 on the LIVE store, judged by REAL views |
| `title_safety.py` | 375 | Title and listing-claim safety before listing |
| `title_tournament.py` | 274 | COD-1 Best title wins |
| `title_truth.py` | 209 | a listing title must name what is really inside the pack |
| `tools/council_audit.py` | 28 | Read-only counts of blocked approvals |
| `tools/word_check.py` | 177 | Ten thousand random product texts against the listing rules |
| `topic_identity.py` | 38 | Buyer and job from explicit topic evidence, with conservative unknown fallback |
| `topic_pages.py` | 202 | Topic pages of the public site |
| `topic_pool.py` | 151 | Auto-seed research tasks when the queue runs dry |
| `trend.py` | 660 | TREND agent for collecting new and rising tech, AI tools, and frameworks |
| `trend_scout.py` | 329 | weekly trend scout for product ideas — public, no-login sources only |
| `truth_check.py` | 631 | the Truth Checker |
| `web_fetcher.py` | 121 | Simple web research fetcher using stdlib only (urllib, html.parser) |
| `workforce.py` | 1135 | Task queue and worker agents, organised like the office pyramid |

</details>

<details><summary>Shop: 187 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `ab_results.py` | 292 | A/B title tracking for digital product packs |
| `aftersale_drafts.py` | 346 | After-sale owner drafts (never sent to buyers by robot) |
| `bundle_builder.py` | 972 | Bundle Builder |
| `buyer_check.py` | 232 | Buyer checks and private, evidence-backed listing/gallery improvements |
| `buyer_complaints.py` | 142 | the top buyer complaints about printable / spreadsheet downloads, turned into pack checks |
| `buyer_faq.py` | 117 | buyer FAQ answers per niche (question types from the Cowork D-1 note, answers in our own words) |
| `buyer_ready.py` | 187 | one buyer-ready score per pack, shown as ONE line the lead can read, e.g |
| `buyer_use.py` | 66 | Concrete buyer setup instructions shared by draft copy and real file builders |
| `carousel_maker.py` | 1177 | Instagram carousel generator for ready upload packs |
| `catalog_sheet.py` | 483 | Printable catalog image set (A4 portrait 2480x3508 PNG, Pillow only) |
| `channel_art.py` | 208 | the pictures of the buyer channel, drawn by the robot (Pillow, our own fonts and shapes only) |
| `channel_check.py` | 243 | connect the buyer channel by ASKING Telegram, not by waiting for a "you became admin" event |
| `channel_connect.py` | 33 | Accept owner-authorized public-channel membership updates without enabling posts |
| `channel_page.py` | 100 | the channel's own page |
| `channel_plan.py` | 430 | 30 days of channel posts worth following, one planned post a day |
| `channel_queue.py` | 213 | Cowork channel posts -) the buyer channel queue (P4-C-1) |
| `channel_tips.py` | 143 | the buyer channel's tip queue — one useful tip post a day, taken from owner-APPROVED articles (site_articles |
| `channel_welcome.py` | 126 | the buyer channel's pinned welcome post |
| `cowork_channel.py` | 102 | Cowork channel posts (tools/import_cowork_content.py channel -) cowork_content/channel_posts.json) go into the ... |
| `cowork_gate.py` | 107 | the truth gate for UNTRUSTED Cowork draft text (articles, FAQ answers, sample notes, pins, shorts) |
| `cowork_samples.py` | 49 | Cowork free-sample texts (cowork_content/sample_texts.json, made by tools/import_cowork_content.py samples) used by ... |
| `dup_check.py` | 527 | Cross-listing duplicate content checker for ready packs |
| `file_facts.py` | 777 | one "file facts" reader — what the buyer really downloads — and listing sections built only from it |
| `file_upgrade.py` | 376 | a better, checked ZIP reaches a live product by itself |
| `gig_pages.py` | 221 | the three services we offer, as text the owner pastes into a gig page |
| `gig_pictures.py` | 218 | pictures for the gig pages (1280 x 769), made from really finished files of invented clients |
| `golive.py` | 254 | Lead push139: /golive - ONE card and ONE yes for everything that is built but still OFF |
| `gumroad_api.py` | 356 | Official Gumroad API transport |
| `gumroad_autolist.py` | 942 | Guarded owner-authorized Gumroad automation |
| `gumroad_bundles.py` | 573 | bundle packs for one buyer, listed through the SAME guarded autolist (counts in its 2/day) |
| `gumroad_handoff.py` | 107 | A private, validated folder containing exactly the files the owner uploads by hand |
| `gumroad_images.py` | 563 | the image set Gumroad needs for one product pack |
| `gumroad_offers.py` | 98 | Private, one-time launch offers with server-enforced seven-day validity |
| `gumroad_preflight.py` | 136 | Read-only checks for whether a built product pack is ready for Gumroad |
| `gumroad_retitle.py` | 224 | Copy-only repair of live robot listings, under the owner's autolist switch |
| `gumroad_sales.py` | 247 | Incremental, paginated Gumroad sales with private ledger and durable owner notices |
| `gumroad_samples.py` | 282 | One real, gated free lead sample per paid niche, using normal autolist slots |
| `hidden_actions.py` | 158 | /hidden decisions |
| `hidden_repair.py` | 28 | Republish robot-owned unpublished listings through existing guards and daily slots |
| `instagram_api.py` | 116 | Official Instagram Login carousel API, owner switch OFF by default, one publish per day |
| `instagram_drafts.py` | 114 | Five-slide Instagram drafts from existing live/approved artwork |
| `kdp_books.py` | 227 | the shelf of Amazon paperbacks (U1) |
| `kdp_covers.py` | 412 | full paperback covers (U1-D) |
| `kdp_covers2.py` | 189 | eight more front pictures (U1-K), drawn with the same Pen as kdp_covers |
| `kdp_desk.py` | 200 | what happens after a paperback is finished (U1-F, U1-G-2, U1-J) |
| `kdp_interior.py` | 377 | private KDP paperback interior PDFs (6 x 9 in and 8.5 x 11 in) |
| `kdp_library.py` | 645 | the insides of the first twelve paperbacks (U1-C) |
| `kdp_library2.py` | 359 | eight more paperback insides (U1-K), built from the same page parts as kdp_library |
| `kdp_listing.py` | 227 | the words of every paperback for Amazon KDP (U1-E) |
| `kdp_packs.py` | 95 | six printable packs for our own shop (U1-I-1), from the same ideas as six paperbacks but with other pages |
| `kdp_pages.py` | 499 | page parts for paperback insides (U1-C) |
| `kdp_pdf.py` | 313 | one small drawing model for paperback insides and covers (U1) |
| `kdp_rules.py` | 321 | Amazon KDP's public paperback rules as numbers, and checks that read the finished files back (U1-B) |
| `keep_or_stop.py` | 292 | once a week per product |
| `launch_checklist.py` | 404 | Manual upload checklist generator for ready upload packs |
| `launch_pack.py` | 501 | Upload-ready digital product pack builder |
| `launch_plan.py` | 367 | a 7-day launch plan for one pack, after the owner listed it on Gumroad |
| `listing_audit.py` | 227 | Read-only buyer readiness audit of the official, detailed Gumroad catalog |
| `listing_builder.py` | 184 | Turn a checked buyer pack and its private price profile into a Gumroad draft |
| `listing_crosssell.py` | 182 | one "Goes well with" line on each live listing, pointing to a REAL live product or bundle that buyers can see on the ... |
| `listing_description.py` | 80 | Gumroad buyer copy whose file list and compatibility come from the actual ZIP |
| `listing_discovery.py` | 129 | Use Gumroad's current category catalog and honest pack tags |
| `listing_faq.py` | 53 | the Cowork product-FAQ scope answers (cowork-out4 path-h, H-2) as listing FAQ, in our own words |
| `listing_fields.py` | 315 | copy-paste helper for listing products by hand |
| `listing_information.py` | 45 | Evidence-only buyer details for existing listings, through the shared repair ledger |
| `listing_lint.py` | 497 | Lint a hand-upload pack's listing.txt before the owner publishes it |
| `listing_live_check.py` | 61 | run the truth gate on every live listing's CURRENT public text and say what still fails |
| `listing_profile.py` | 50 | Lead fix push127: give every finished pack its PRIVATE listing profile so the robot can really list it |
| `listing_repairs.py` | 1062 | Durable, at-most-three-product maintenance through the guarded Gumroad client |
| `listing_truth.py` | 638 | CTD-1 / CTD-2 / CTF-1: true, unique titles and page text that matches the real files |
| `live_check.py` | 531 | once a day the robot walks through our shop and website like a buyer |
| `live_doc_packs.py` | 137 | the new files of the seven live document packs (T2-I) |
| `live_rebuild.py` | 414 | Private, bounded live-pack refreshes in the existing product cycle |
| `make_marketing.py` | 811 | BINNY-V5A: One command for all marketing files of ready upload packs |
| `make_next.py` | 91 | Three read-only product suggestions from saved scores, snapshots and the buying calendar |
| `meme_channel.py` | 262 | the owner's own memes, posted to the owner's meme channel on a schedule (CUC-1) |
| `money_card.py` | 161 | the private money card (/money) and what happens by itself at the first sale |
| `money_loop.py` | 110 | Private owner sales card |
| `money_sheets.py` | 674 | Shared engine for the money-sheets family (CCA-1) |
| `newyear_offer.py` | 155 | ONE New Year code for the whole shop, 26 December to 10 January, only after the owner's yes |
| `next_step.py` | 91 | one honest line at the end of a paid pack |
| `order_build.py` | 457 | U2-C/D/E: the requirement list -) finished files |
| `order_change.py` | 324 | a client's change wish ('add a column phone, rename Status to State, blue please') applied to a read order |
| `order_check.py` | 480 | proof before delivery |
| `order_desk.py` | 273 | U2-G/J: the private shelf of custom orders, and what the owner should not forget |
| `order_files.py` | 66 | Small shared tools for the files of a custom order |
| `order_planner.py` | 195 | a printable planner or log book from the client's own title, sections, start day and paper |
| `order_read.py` | 921 | reads a client's message |
| `order_resume.py` | 519 | a client's own facts -) resume in two layouts and a cover letter (Word and PDF) |
| `order_words.py` | 183 | what the client reads |
| `order_words_lists.py` | 193 | word lists for reading a client's message |
| `page_calendar.py` | 49 | What stands first on the home page and in the Pinterest feeds, month by month until December 2027 (job U3-J) |
| `paper_desk.py` | 204 | PAPER trading desk |
| `partner_page.py` | 147 | the public page /partners/ and the partner kit (ZIP) |
| `partner_replies.py` | 84 | a reply draft for each kind of answer a partner place may send |
| `partner_words.py` | 153 | the short message for one partner place, and its single reminder |
| `partners.py` | 336 | places that may recommend us (partners_list.json), five a day, and who answered |
| `pin_boards.py` | 683 | Pinterest Board Planning engine |
| `pin_designs.py` | 334 | three vertical Pin designs per live pack (A / B / C), made from the new covers and previews |
| `pin_factory.py` | 542 | Pins for Pinterest without a token (job U3) |
| `pin_queue.py` | 98 | the Cowork pin texts (pin_texts.json, cowork-out4 path-e) as a slow, checked Pin queue |
| `pin_ready.py` | 758 | Pinterest Pins that are ready to post, for every SELLABLE pack |
| `pin_text.py` | 229 | Pin design 2 per product — TEXT-FIRST (big words on top, small real cover below) |
| `pin_variants.py` | 1472 | Pinterest pin generator for upload packs |
| `pin_words.py` | 352 | The words of the pins (job U3) |
| `pin_words_guides.py` | 78 | Hand-written words for the second and third pin of each guide |
| `pin_words_templates.py` | 133 | Two pins for each free template and each short spreadsheet answer (job V2, path H) |
| `pins_today.py` | 93 | /pins today — Pinterest without a token |
| `pinterest_api.py` | 219 | Official Pinterest v5 image Pins, enabled only by owner-supplied credentials |
| `pinterest_rss.py` | 369 | Pinterest WITHOUT a token — one RSS feed per board, published with the website |
| `post_planner.py` | 960 | 30-day post planner + 'What to post today' for the owner |
| `price_advice.py` | 290 | Private price advice |
| `price_writer.py` | 185 | changes a price on the store, only after the owner's yes on /prices, and takes it back with /prices undo |
| `product_counts.py` | 97 | One database-backed view of built products and upload packs offered to the owner |
| `product_pipeline.py` | 827 | Durable approved-product delivery |
| `product_qa_deep.py` | 1125 | Deep product quality checker before a pack is marked ready |
| `product_qa_fix.py` | 405 | Auto-repair simple product problems found by deep QA |
| `product_repair.py` | 792 | Repair old "NEEDS FIX" products safely and cheaply |
| `promise_check.py` | 142 | Daily checks against saved operational rows and actual upload files |
| `public_catalog.py` | 134 | Small public catalog made exclusively from checked, listed product models |
| `public_channel.py` | 175 | Public buyer announcements from verified listing receipts only, never owner messages |
| `public_export.py` | 970 | Safe public status exports for Chilli Gavva dashboard |
| `public_store.py` | 255 | CTG-1 / CTG-2: what the PUBLIC store page really shows vs what the official API says is live |
| `publisher.py` | 265 | Safe, owner-approved publishing queue |
| `ready_buffer.py` | 75 | Refill a four-pack reserve from owner-approved niche topics, without approvals |
| `ready_queue.py` | 170 | one evening-card line for the READY -) listed flow |
| `receipts.py` | 197 | the words a buyer reads right after paying |
| `reel_frames.py` | 877 | Instagram/Pinterest vertical Reel frame generator for ready upload packs |
| `refund_choice.py` | 103 | the owner picks ONE refund rule (none / 14 / 30 days) |
| `repair_holds.py` | 157 | CC-BIG-11 A-1: which packs the daily repair is holding, why, and the one owner button |
| `replacement_delivery.py` | 94 | Deliver an existing gated replacement ZIP and record honest owner confirmation |
| `review_miner.py` | 215 | our own buyer feedback -) themes -) one improvement task per theme (CUK-1, worklist M7) |
| `review_request.py` | 464 | Buyer review request templates generator for ready upload packs |
| `review_start.py` | 97 | the first 20 honest ratings |
| `robot_visits.py` | 69 | how often our own robot opens our product pages, so the owner's visit number is not our own checks |
| `sale_sources.py` | 146 | Private attribution from official sales fields |
| `sales_ledger.py` | 670 | Private sales recording and ledger store |
| `sales_question.py` | 65 | "epati varaku enni sell chesavu" — how many were really sold, how many are live, what stops sales |
| `second_pack.py` | 147 | a thank-you code for a SECOND pack |
| `second_shelves.py` | 278 | what stands where |
| `sell_previews.py` | 422 | five previews that sell — every claim true, every page real |
| `sell_ready.py` | 1081 | "Sellable Now" gate evaluation engine |
| `selltest.py` | 516 | Private, owner-controlled fourteen-day sales experiment |
| `selltest_auto.py` | 335 | the day-7 and day-14 sell-test decisions act by themselves (CUD-1) |
| `selltest_doctor.py` | 126 | Read-only sell-test completeness checks with concrete owner repair commands |
| `selltest_emails.py` | 55 | Three follow-up drafts in a sample upload kit |
| `selltest_learning.py` | 149 | Measured day-7/day-14 rules for private drafts and owner-controlled traffic |
| `selltest_listings.py` | 169 | Buyer-focused A/B copy for the owner's private sell-test upload kits |
| `selltest_posts.py` | 115 | The selected packs' private hand-post plan |
| `selltest_site.py` | 370 | Private, immutable landing drafts |
| `selltest_today.py` | 50 | One compact owner checklist from durable test, listing and post records |
| `service_intake.py` | 267 | Income stream D — small service request intake |
| `shelf.py` | 163 | the order on the shelf |
| `shelf_export.py` | 512 | one button |
| `shelf_export_words.py` | 131 | the names and texts of our packs for other shops (V3-B) |
| `shop_extras.py` | 147 | two things the store offers that we did not use |
| `shop_front.py` | 196 | a shop front that looks worth buying from — site home + Gumroad profile plan |
| `shop_page.py` | 473 | T3-J / T3-K: the seller's own shop home page, and one product page as a trial (picture only) |
| `shop_pictures.py` | 848 | every product on the shop page has a clear picture |
| `short_hand.py` | 148 | hand-like writing for the videos, drawn stroke by stroke with our own letters (no font file, no licence question) |
| `short_kinds.py` | 877 | four kinds of short video that people watch to the end, drawn picture by picture from REAL sheets and pages |
| `short_motion.py` | 146 | the look of the short video |
| `short_pages.py` | 164 | what the pen writes on the free one-page printables of our site (free_printables.py, A4), item by item |
| `short_scripts.py` | 125 | Cowork short-video scripts (G-1, untrusted) for the EXISTING short video maker (tools/short_video.py) |
| `shorts_script.py` | 609 | YouTube Shorts Script Generator for Ready Upload Packs |
| `social_art.py` | 141 | pictures for the owner's social accounts, drawn by our own code (the week table |
| `social_kit.py` | 69 | everything a new YouTube channel and Instagram profile needs, once |
| `social_plan.py` | 187 | one short video a day from 26 December 2026 to 24 January 2027: what it shows, its words, caption, hashtags and link |
| `social_qr.py` | 162 | a QR code picture of a link, drawn by our own code (byte mode, error level M, versions 1 to 9; no extra package) |
| `social_sets.py` | 232 | U4-F and U4-G: the same real pages and drawings as in the videos, as picture sets, 6-second loops and pin stills |
| `social_texts.py` | 136 | U4-F-2, H-2 and I: words the owner can paste |
| `social_week.py` | 302 | one sitting a week |
| `store_front_kit.py` | 76 | Generate a private, owner-reviewed store setup kit without a store connection |
| `store_health.py` | 211 | store health of every live product, from its PUBLIC product page (no login, read-only) |
| `store_kits.py` | 1356 | Copy-paste listing kit generator per digital product store |
| `store_write.py` | 77 | one guarded change of one live product that listing_repairs does not make itself (receipt words, refund days) |
| `supply.py` | 106 | spread new Drafts over the days (S1-A-2) |
| `support_kit.py` | 701 | buyer support files inside every product pack |
| `tg_golive.py` | 43 | /golive |
| `tools/sell_proof.py` | 334 | proof that every product type can be sold (CCC-10) |
| `tools/shop_answers.py` | 164 | Random shop answers |
| `tools/supply_sim.py` | 733 | 14 robot days of product supply, counted stage by stage |
| `traffic_switches.py` | 143 | the free traffic switches that are still OFF, as ONE line inside the morning card, at most every 3 days |
| `upload_pack.py` | 380 | Prepare a local, price-free hand-upload pack |
| `verification_paste.py` | 103 | Strict public verification tags |
| `weekly_score.py` | 166 | the Sunday score card line (P4-G-1) |
| `youtube_upload.py` | 291 | upload a ready short video to YouTube through the official Data API v3 — only after the owner's one-time OAuth setup ... |

</details>

<details><summary>Owner's phone: 130 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `accounts_guide.py` | 233 | accounts, one by one, best first |
| `card_quiet.py` | 66 | CC-BIG-11 A-1: a card part whose text did not change for 3 days moves to /more only |
| `card_reminders.py` | 79 | CC-BIG-11 E-1: repeating owner reminders at most once a week each, never twice on the same day |
| `chat.py` | 39 | Chat with the CEO agent |
| `chat_brain.py` | 571 | Plain language Telegram interface for Chilli Gavva |
| `control_inbox.py` | 470 |  |
| `daily_report.py` | 486 | one short Telegram health report a day, plus a weekly letter on Sundays |
| `media_brain.py` | 591 | Media & Content Intelligence for Chilli Gavva Telegram Inbox |
| `message_diet.py` | 650 | One owner message budget shared by every automatic Telegram transport |
| `newer_code.py` | 105 | does a command this running copy does not know already exist in the newest code on GitHub? |
| `notification_hours.py` | 25 | Owner notification hours |
| `notify.py` | 155 | Notification module — alerts when approvals pile up or errors occur |
| `ops_report.py` | 322 | Weekly ops summary from the robot's own state |
| `owner_assets.py` | 372 | Private Owner Asset Storage and Retrieval (BINNY-W4B) |
| `owner_commands.py` | 579 | Offline natural language command parser for the owner |
| `owner_lines_check.py` | 107 | CC-BIG-11 I-1: owner-facing Telegram lines must be spoken Tenglish (docs/OWNER-WORDS.md) |
| `owner_private.py` | 9 | Explicit private-owner text |
| `owner_setup.py` | 177 | One ordered setup list, derived from observed robot state |
| `owner_talk.py` | 304 | Read-only short answers for the owner's otherwise unhandled text |
| `owner_titles.py` | 63 | One word-safe buyer title for every owner-facing product surface |
| `owner_todo.py` | 566 | CC-BIG-11 F-1 / F-2: /todo — ONE list of everything waiting for the owner, most valuable first, max 5 shown |
| `owner_words.py` | 59 | Spoken owner wording, shared by template renderers and final transports |
| `report.py` | 65 | Daily report |
| `report_charts.py` | 293 | deterministic chart maths and Pillow chart images |
| `report_pdf.py` | 750 | the owner's weekly PDF report with real charts |
| `status_card.py` | 148 | Small allowlisted facts for the alarm Worker's owner-only cached replies |
| `talk_intents.py` | 440 | understand plain Tenglish / English owner text (offline, no AI, no network) |
| `teams_report.py` | 423 | the /teams report — what each team really made in the last 7 days |
| `telegram_diagnostics.py` | 340 | Count Telegram outcomes using a closed vocabulary |
| `telegram_inbox.py` | 3214 | Telegram inbox |
| `telegram_selfcheck.py` | 248 | Daily owner-command checks in a child with disposable state and no external actions |
| `tg_apps.py` | 37 | tg_apps.py (V1-J-4) |
| `tg_assets.py` | 358 | Telegram Plugin for Owner Assets (BINNY-W4B) |
| `tg_autoapprove.py` | 300 | Telegram plugin for Safe Auto-Approve settings (BINNY-V3C) |
| `tg_autofiles.py` | 37 | the owner's switch for file_upgrade - /autofiles on / off / status |
| `tg_autolist.py` | 51 | Owner-only controls for guarded official Gumroad listing |
| `tg_books.py` | 165 | Telegram plugin |
| `tg_bundle.py` | 300 | Telegram plugin |
| `tg_buyer.py` | 49 | T5-F/H: /receipt (words after buying) and /refund (one refund rule, chosen by the owner) |
| `tg_buyercheck.py` | 22 | Owner-only real buyer checks and staged copy/gallery delivery |
| `tg_buyerready.py` | 24 | Owner-only opt-in buyer-ready listing gate |
| `tg_channel.py` | 126 | Owner-only on/off control for the public buyer channel |
| `tg_community.py` | 55 | CXLE-1/2: /drafts community, /drafts email and /affiliate — drafts the owner posts or sends by hand |
| `tg_extras.py` | 22 | /extras - two store features, both off until the owner says on |
| `tg_files.py` | 812 | Telegram plugin |
| `tg_google.py` | 42 | Owner-only Search Console setup without Google account access |
| `tg_growth.py` | 40 | T5-I/J: /newyear (one shop code, only after the owner's yes) and /samples (which products get a free sample next) |
| `tg_gumroad.py` | 25 | One owner setup guide |
| `tg_health.py` | 265 | Telegram plugin for /health, /logs, and /undo (BINNY-W4A) |
| `tg_india.py` | 72 | Telegram plugin /india (V4-H) |
| `tg_insta.py` | 96 | /insta N - a ready Instagram set in the owner's chat |
| `tg_instagram.py` | 19 | Owner-only Instagram publishing switch |
| `tg_instant.py` | 154 | Telegram plugin |
| `tg_keep.py` | 47 | /keep - this week's one decision per product |
| `tg_keyboard.py` | 536 | Reply-keyboard flow for draft decisions in Telegram |
| `tg_kits.py` | 308 | Telegram plugin |
| `tg_launch.py` | 328 | Telegram plugin |
| `tg_listed.py` | 360 | Telegram plugin |
| `tg_listnext.py` | 52 | Small copyable Gumroad fields for the best unlisted, genuinely ready pack |
| `tg_memes.py` | 126 | Telegram plugin |
| `tg_menu.py` | 648 | Telegram Plugin for Greetings, Menu, and Help |
| `tg_money.py` | 19 | /money - one private card |
| `tg_more.py` | 34 | Owner-requested detail for the two scheduled cards |
| `tg_next.py` | 16 | Owner's evidence-based make-next memo |
| `tg_office.py` | 254 | Telegram plugin for controlling Binny Mills Office from phone (BINNY-W1B) |
| `tg_orders.py` | 489 | /order in Telegram |
| `tg_paper.py` | 34 | Telegram plugin |
| `tg_partners.py` | 175 | Telegram plugin /partners (U5) |
| `tg_pictures.py` | 464 | Telegram plugin |
| `tg_pinterest.py` | 121 | Owner-only Pinterest setup |
| `tg_planners.py` | 36 | tg_planners.py (V1-N-2) |
| `tg_posts.py` | 806 | Telegram plugin for posting content from the phone |
| `tg_preflight.py` | 143 | Telegram plugin for checking whether a pack is ready to list on Gumroad |
| `tg_prices.py` | 117 | /prices - one private table |
| `tg_rd.py` | 53 | Telegram plugin |
| `tg_ready.py` | 301 | Telegram plugin for "Sellable Now" gate (/ready) |
| `tg_reportpdf.py` | 73 | Telegram plugin |
| `tg_reports.py` | 813 | Telegram plugin for robot reports and summaries |
| `tg_restore.py` | 40 | Restore an accidentally timed-out Scout product only on the owner's command |
| `tg_reviews.py` | 132 | Telegram plugin |
| `tg_sales.py` | 162 | Telegram plugin for private sales notes (BINNY-W3A) |
| `tg_second.py` | 29 | /second - the 'next pack' line in new files, and the thank-you code for a second pack |
| `tg_selfcheck.py` | 16 | Owner entry point for the same isolated daily Telegram check |
| `tg_sell.py` | 616 | Telegram plugin |
| `tg_selltest.py` | 103 | Owner Telegram entry point for the private sales experiment |
| `tg_selltest_doctor.py` | 25 | Owner-only diagnostic subcommand |
| `tg_seo.py` | 120 | Telegram plugin for /seokit N (owner only) |
| `tg_settings.py` | 696 | Telegram plugin for managing owner settings |
| `tg_setup.py` | 33 | Owner's one-step setup guide, discovered by the normal plugin registry |
| `tg_shelf.py` | 51 | /shelf - the first 8 products for a stranger, and ONE question about products that say the same |
| `tg_shelves.py` | 167 | Telegram plugin |
| `tg_shoppage.py` | 55 | Telegram plugin |
| `tg_shorts.py` | 264 | one short video a day in the owner's chat, shared by hand in 2 taps |
| `tg_site.py` | 147 | Owner entry point for private landing-page drafts |
| `tg_sitelook.py` | 28 | /sitelook on/off |
| `tg_storekit.py` | 27 | Send a store setup draft and locally generated pictures only to the owner |
| `tg_talk.py` | 348 | Telegram plugin |
| `tg_team.py` | 78 | /team — the owner's view and on/off switch of the marketing team cubes |
| `tg_teams.py` | 50 | /teams — each team's real output of the last 7 days (Pinterest, Instagram, Marketing, Product, Research), what waits ... |
| `tg_today.py` | 221 | Telegram plugin /today (V5-B) |
| `tg_todo.py` | 111 | CC-BIG-11 F-1: /todo — everything waiting for the owner in ONE list with Yes / No buttons (owner_todo) |
| `tg_traffic.py` | 18 | CC-BIG-11 H-1: /traffic — the four free traffic switches (website live, channel, Pinterest, Search Console) with ✅/❌ ... |
| `tg_truth.py` | 115 | CC-BIG-9 owner commands for listing truth |
| `tg_upload.py` | 207 | Telegram plugin for preparing and sending a price-free Gumroad upload pack |
| `tg_verification.py` | 43 | Recognize whole verification meta tags pasted into the owner's normal chat |
| `tg_voice.py` | 34 | Telegram plugin |
| `tg_week.py` | 216 | /week on/off, /week videos, /week done, /week skip 3, /week send 3 (the weekly video pack, social_week.py) |
| `tg_youtube.py` | 99 | /youtube — owner switch for automatic YouTube Shorts uploads (default OFF, max 1 a day) |
| `today_answers.py` | 305 | the questions the owner asks most, answered from what is saved right now |
| `today_buyer.py` | 71 | V5 endless list |
| `today_card.py` | 516 | ONE card a day |
| `today_family.py` | 14 | V5 endless list |
| `today_help.py` | 28 | "the page is different": a simple help for the step that is open, then a photo |
| `today_menu.py` | 193 | /help that a person can read |
| `today_other_page.py` | 51 | V5 endless list |
| `today_pictures.py` | 50 | our own drawing of the way through a menu, for clicks that are hard to find |
| `today_quiet.py` | 56 | the evening card while the card of the day is ON: only news |
| `today_short.py` | 29 | V5 endless list |
| `today_tasks.py` | 419 | every owner part offers its work to the ONE card of the day through this list (today_card.py shows it) |
| `today_week.py` | 68 | Sunday, "what did my hour bring". Real counts only |
| `today_words.py` | 142 | the hardest owner sentences, said again as one speaks |
| `today_words_more.py` | 34 | V5 endless list |
| `tools/instant_setup_check.py` | 49 | Check instant-reply readiness |
| `tools/message_day_count.py` | 212 | count the owner's real Telegram messages on a live-shaped day (all BIG-15..Kilo-2 features) |
| `tools/owner_reading_list.py` | 128 | every text the owner can get, in one list to read, the hardest first |
| `tools/phone_pictures.py` | 175 | the whole path as the owner sees it, drawn from the real answers of the card engine (temporary database, sample shop) |
| `tools/sixty_days.py` | 222 | sixty days with five owners, on the real card engine with a temporary database |
| `voice_command.py` | 193 | owner voice note -) Media Inbox -) text -) normal command router (P4-A-1, Jarvis L2) |
| `voice_notes.py` | 253 | the owner's voice notes become typed messages (CUB-1, "Jarvis level 2") |
| `webhook_inbox.py` | 62 | Read the private Worker Telegram queue |

</details>

<details><summary>Website: 76 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `answer_dates.py` | 97 | Answers about dates and times (job V2, path E) |
| `answer_lists.py` | 66 | Answers about lists and tables (job V2, path E) |
| `answer_lookup.py` | 49 | Answers about looking things up (job V2, path E) |
| `answer_more.py` | 112 | Answers about printing, charts, text and error messages (job V2, path E) |
| `answer_next.py` | 479 | More short answers (job V2, endless list) |
| `answer_pages.py` | 509 | Short answers |
| `answer_sums.py` | 94 | Answers about adding up and counting (job V2, path E) |
| `app_desk.py` | 56 | Chat V1's part of the daily robot run (cowork_channel.PARTS calls run once |
| `app_kit.py` | 42 | one HTML file that works without internet and without an account (V1-J-1) |
| `app_packs.py` | 7 | Chat V1's packs for the no-AI Draft writer |
| `app_pages.py` | 135 | /apps/ of the public site (V1-J-3) |
| `app_shop.py` | 275 | the offline apps in the shop (V1-J-2) |
| `app_shop_more.py` | 194 | shop words, guide steps and free pages of the seven apps in app_specs_more.py (V1-M) |
| `app_specs.py` | 132 | what each offline app holds and shows |
| `app_specs_more.py` | 127 | seven more offline apps (endless list) |
| `blog_post.py` | 451 | SEO blog post generator for ready upload packs |
| `content_export.py` | 142 | Export approved content to content/ folder as Markdown |
| `custom_page.py` | 109 | /made-for-you/ - three things we make to order |
| `es_pages.py` | 203 | Spanish editions of the best free sheets (job V2, endless list) |
| `faq_builder.py` | 154 | Buyer FAQ builder |
| `free_docs.py` | 263 | Free letters and forms |
| `free_docs_lists.py` | 444 | Thirty checklists to print (job V2, endless list) |
| `free_docs_texts.py` | 249 | The 20 letters and forms (job V2-D) |
| `free_printables.py` | 502 | Free one-page printables of the public site |
| `free_sample.py` | 259 | Private free-sample upload kits, generated only from selected real products |
| `free_sheets.py` | 571 | 60 small free spreadsheets for the public site (job V2) |
| `free_sheets_calc.py` | 424 | The second calculator for the free sheets and the spreadsheet answers (job V2) |
| `free_sheets_events.py` | 139 | Free sheets |
| `free_sheets_home.py` | 90 | Free sheets |
| `free_sheets_money.py` | 183 | Free sheets |
| `free_sheets_next.py` | 951 | Free sheets |
| `free_sheets_office.py` | 214 | Free sheets |
| `free_sheets_school.py` | 115 | Free sheets |
| `free_sheets_work.py` | 335 | Free sheets |
| `free_tools.py` | 508 | Free tools of the public site |
| `free_tools_more.py` | 229 | Eight more free tools (job U3-I) |
| `gift_guide.py` | 492 | Seasonal collections / gift guides from tags and keywords |
| `google_verification.py` | 80 | Public Search Console verification tags |
| `keyword_bank.py` | 403 | Offline keyword ideas engine for listings |
| `landing_page.py` | 772 | One self-contained landing page per pack |
| `listed_site.py` | 447 | Owner-authorized public product pages, separate from general approved articles |
| `newsletter.py` | 657 | Weekly email newsletter draft generator (Markdown + plain text) |
| `page_links.py` | 125 | Every page helps the next one (job U3-G) |
| `sample_pdf.py` | 185 | Three real content pages plus a full-version page, using the robot's PDF writers |
| `sample_plan.py` | 89 | which paid products get the next free sample (season first), and one weekly line about samples |
| `sample_tab.py` | 83 | one REAL tab from the paid workbook inside the free sample (Cowork J-1 specs, untrusted) |
| `seo_helper.py` | 826 | SEO and keyword helper built from a pack's real files (OC2-2) |
| `seo_meta.py` | 372 | SEO metadata and image naming planner for upload packs |
| `seo_score.py` | 586 | SEO scorer for pack listings |
| `serve.py` | 126 | Local dashboard server |
| `site_articles.py` | 533 | CUC-1 / CUC-2: imported how-to articles (site_articles/*.md, gated by tools/import_cowork_articles.py) as ... |
| `site_builder.py` | 139 | Turns drafts YOU approved into plain static web pages in site/ |
| `site_extras.py` | 423 | Extra pages of the public site (job T4) |
| `site_finish.py` | 207 | Last step of the public site (job T4, paths H, I and K) |
| `site_health.py` | 318 | CUA-1 / CUA-2: is the public website really alive? |
| `site_launch.py` | 53 | website launch text from cowork_content/site_launch.json (made by tools/import_cowork_content.py site) |
| `site_launch_check.py` | 284 | the website launch check — runs the day GitHub Pages turns on (and after each publish while live) |
| `site_look.py` | 312 | The shop look of the public site (job T4), switched by the owner |
| `site_seo.py` | 742 | CXLB-1/2: the public website publishes itself (only after the owner's /site auto on) and is easy for Google and Bing ... |
| `site_sharing.py` | 84 | Share metadata and sitemap dates for the existing approved product artwork |
| `site_trust.py` | 190 | Public trust pages and footer links for the owner-published site |
| `site_visits.py` | 98 | Which free page of our site brought a sale (job T4, path J) |
| `sitemap_builder.py` | 531 | Generates sitemap.xml, robots.txt, and index.html for landing pages |
| `start.py` | 45 | One command to start everything on this computer |
| `template_links.py` | 72 | Each guide names one free sheet or letter that fits it (job V2-F-3) |
| `template_pages.py` | 246 | The pages of the free templates |
| `template_plan.py` | 104 | Which new free pages are online today (job V2, path F-2) |
| `template_readme.py` | 72 | free-templates/README.md |
| `tool_builder.py` | 442 | Builds interactive mini-tool pages from approved tool specs |
| `tools/make_site_assets.py` | 229 | Make the committed pictures and files of the free pages (site_assets/) |
| `tools/make_u3_assets.py` | 229 | Make the committed files of job U3 (site_assets/) |
| `tools/make_v2_assets.py` | 272 | Make the committed files and pictures of the free templates (site_assets/templates, letters, sheet-help) |
| `utm.py` | 38 | One canonical, idempotent source-tag helper for Gumroad product links |
| `which_ask.py` | 198 | Twelve pages with a short question tool, "Which one do I need?" (job V2, endless list) |
| `which_compare.py` | 202 | Twenty comparisons for the pages "Which one do I need?" (job V2, endless list) |
| `which_pages.py` | 197 | The pages "Which one do I need?" (job V2, endless list) |

</details>

<details><summary>Products: 146 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `book_exercises.py` | 106 | proves the answers of a workbook of spreadsheet exercises (V3-J) |
| `book_formula.py` | 181 | runs the formulas that our books print, so that "What you see" is really what the reader sees (V3-J) |
| `book_pages.py` | 150 | /books/ on the public site |
| `builder_adhd_planner.py` | 569 | ADHD-friendly printable planners rebuilt to sell (CCB-1) |
| `builder_baby.py` | 623 | Newborn Daily Routine Tracker printable pack |
| `builder_biz_sheets.py` | 176 | Small-business order and profit workbook |
| `builder_couples_budget.py` | 116 | Couples shared budget (.xlsx + CSV) |
| `builder_debt_payoff.py` | 202 | Debt snowball / avalanche payoff tracker (.xlsx + CSV) |
| `builder_digital_planner.py` | 999 | Hyperlinked digital planner for tablet PDF note apps |
| `builder_eventplanner.py` | 1565 | Event & Wedding Planner Pack Builder |
| `builder_family_budget.py` | 72 | True family monthly budget |
| `builder_fitness.py` | 665 | Workout & Fitness Planner printable pack |
| `builder_flashcards.py` | 1413 | BINNY-W2A Robot |
| `builder_freelance_budget.py` | 118 | Freelancer irregular-income budget (.xlsx + CSV) |
| `builder_freelance_set_aside.py` | 70 | Freelance income and set-aside records, with a buyer-entered percentage only |
| `builder_habit.py` | 488 | Habit and mood tracker printable pack |
| `builder_job_application.py` | 108 | Stand-alone job application records with follow-up reminders and weekly counts |
| `builder_kids.py` | 333 | Printable kids chore and reward chart pack |
| `builder_offline_app.py` | 112 | an app that works without internet as a product (V1-J-1) |
| `builder_recipe.py` | 575 | Recipe book and meal planner printable pack |
| `builder_signature.py` | 1112 | Email Signature Pack Builder (BINNY-V4C) |
| `builder_sinking_funds.py` | 102 | Sinking funds + savings goals tracker (.xlsx + CSV) |
| `builder_smallbiz.py` | 349 | Printable home-business order and inventory log pack |
| `builder_study.py` | 483 | Exam and study planner printable pack for Indian students |
| `builder_teacher.py` | 657 | Teacher Lesson Plan Organizer printable pack |
| `builder_wallart.py` | 1102 | New product format |
| `calendar_2028.py` | 74 | /calendar-2028/: the next year, online by itself from 1 July 2027 (job U3-J) |
| `calendar_export.py` | 565 | Export post plan to RFC 5545 iCalendar (.ics) and CSV files |
| `calendar_pages.py` | 431 | The free 2027 calendar shelf |
| `cover_sheet.py` | 502 | a real workbook tab drawn like a spreadsheet app shows it (cover_shop uses this for pictures) |
| `cover_shop.py` | 1235 | the shop pictures of one product — square, cover, five previews and pin art, from its REAL files |
| `cover_styles.py` | 80 | the owner picks ONE cover style for the whole store from three mockups (docs/q1-cover-mockups) |
| `cover_variants.py` | 707 | 3 cover designs per ready pack (1280x720 PNG, Pillow only) |
| `deep_docs.py` | 470 | the resume kit a buyer would recommend (T2-C) |
| `deep_notion.py` | 327 | the workspace pack with real depth (T2-F) |
| `deep_planner.py` | 218 | planners with real depth (T2-E) |
| `deep_sheets.py` | 1316 | the deep spreadsheet builder |
| `deep_social.py` | 340 | the social-media toolkit that pack 57 really is (T2-D-2) |
| `depth_gate.py` | 112 | is a spreadsheet pack deep enough to sell? |
| `design_check.py` | 538 | a design score (0-100) for every page of every ready / live pack |
| `design_review.py` | 513 | the owner sees new designs FIRST; nothing changes on Gumroad until Approve |
| `doc_depth.py` | 187 | How deep is a document, PDF or workspace pack? Measured from the real files (T2-A-1) |
| `docx_writer.py` | 321 | real Word files with the standard library only (T2-B-1) |
| `ebook_covers.py` | 325 | covers of the how-to books (V3-C-3) |
| `ebook_covers_two.py` | 229 | picture ideas for the second row of how-to books, drawn with the same pen as ebook_covers.py |
| `ebook_kit.py` | 788 | whole books from one plain text file |
| `ebook_reader.py` | 187 | the strict reader |
| `ebook_shelf.py` | 324 | finished folders of our how-to books for the book shops (V3-D) |
| `ebook_words.py` | 255 | hand-written shop texts of the how-to books (V3-D) |
| `es_sheets.py` | 183 | Spanish editions of twenty free sheets (job V2, endless list) |
| `example_pages.py` | 67 | the pages of a finished pack that show a buyer the most (T2-H), for the preview pictures of chat T3 |
| `format_registry.py` | 330 | Discovers and registers product format builders |
| `holidays_2027.py` | 144 | Public holidays for the free 2027 calendars |
| `image_optimize.py` | 455 | Marketing image optimizer for ready marketing assets |
| `india_answers.py` | 30 | ten usual questions about the India files, with an answer in Telugu that the owner copies |
| `india_art.py` | 182 | V4-E, V4-F: pictures for India |
| `india_books.py` | 608 | what is inside the Indian workbooks |
| `india_books_two.py` | 542 | the second eight Indian workbooks (see india_books.py for how a line is written) |
| `india_desk.py` | 115 | one thing a day for the owner to forward in India |
| `india_draw.py` | 357 | real pictures of the Indian workbooks with correct Telugu and Hindi letters |
| `india_film.py` | 144 | silent films for India, 1080x1920, words in Telugu or Hindi (python india_film.py [names]; needs a browser and ffmpeg) |
| `india_film_list.py` | 28 | the films for India that india_film.py makes |
| `india_forward.py` | 101 | sixteen kinds of people the owner knows, two pictures and one short WhatsApp text for each, in Telugu, Hindi and English |
| `india_free.py` | 167 | the free files for India, made once on a Mac with a browser (python india_free.py) and kept in site_assets/india/ |
| `india_guide.py` | 160 | the picture guide of an Indian workbook |
| `india_kit.py` | 1223 | the engine of the Indian workbooks |
| `india_more.py` | 6 | V4 endless list |
| `india_more_bakery.py` | 112 | A bakery |
| `india_more_bookshop.py` | 85 | A book shop |
| `india_more_cable.py` | 84 | Cable and internet collection |
| `india_more_dance.py` | 103 | A dance or music class |
| `india_more_daycare.py` | 82 | A day care |
| `india_more_driving.py` | 107 | A driving school |
| `india_more_flower.py` | 113 | A flower shop |
| `india_more_gym.py` | 98 | A gym |
| `india_more_library.py` | 91 | A small library or reading room |
| `india_more_medical.py` | 101 | A medical shop |
| `india_more_mobile.py` | 105 | A mobile repair shop |
| `india_more_ngo.py` | 93 | A small NGO or service club |
| `india_more_photocopy.py` | 113 | A printing and photocopy shop |
| `india_more_pickle.py` | 87 | Pickles and home food |
| `india_more_sports.py` | 101 | A sports club |
| `india_more_travel.py` | 105 | A small travel office |
| `india_more_vegetable.py` | 76 | A vegetable vendor |
| `india_more_village.py` | 87 | Village meeting notes |
| `india_packs.py` | 173 | the Indian workbooks as packs for the shop (plug point of proven_specs_p1), and the builder that makes their files |
| `india_pages.py` | 187 | /india/ on the public site |
| `india_shots.py` | 81 | shop pictures of the Indian workbooks show their own invented rows (a kirana shop sells rice, not candles) |
| `india_study.py` | 279 | four printable study planners for entrance and government exams in India (undated and 2027) |
| `india_words.py` | 52 | docs/V4-WORDS-CHECK.md and its picture |
| `january_kit.py` | 68 | /january-kit/: five free printables in one ZIP, made to be shared (job U3-H) |
| `january_kit_shop.py` | 89 | the "Free January Kit": five ready pages (2027 calendar, goal page, budget, habit grid, week plan) in A4 and US Letter |
| `mockups.py` | 744 | listing images made from the REAL product files (free tools only) |
| `mockups_v2.py` | 932 | procedural listing mockups built from a pack's real pages |
| `new_year_plan.py` | 146 | the New Year days, 26 December to 10 January |
| `newyear_planner.py` | 78 | New Year preset using the existing linked, embedded-font dated planner |
| `notion_shelf.py` | 99 | everything to put our workspace pack on the shelf of the Notion marketplace |
| `notion_systems.py` | 290 | four small systems for the workspace pack (T2-F) |
| `pack_changelog.py` | 600 | Pack versions tracker and changelog generator |
| `pack_report.py` | 138 | Pack readiness table for the robot's hand-upload queue |
| `pack_timing.py` | 94 | measure how long one pack takes to build, step by step, and prove the speed fix keeps the same output |
| `pack_upgrade.py` | 479 | each live pack gets ONE honest upgrade page — inside its own PDFs, in the same zip |
| `pack_variants.py` | 145 | one variant of each of the top 3 packs, through the normal approval path |
| `pdf_book.py` | 513 | the page engine of the deeper PDF packs (T2) |
| `pdf_design.py` | 1503 | printable planner pages in the owner-approved design (mockups of 2026-10-16) |
| `pdf_fonts.py` | 153 | Embed the repository's OFL Inter TrueType faces without optional packages |
| `pdf_print_check.py` | 105 | Strict print contract for PDFs emitted by the product factory (stdlib only) |
| `pdf_print_test.py` | 47 | a one-page print test for printable packs (buyer complaint |
| `pdf_proof.py` | 118 | print proof of a finished PDF (T2-G) |
| `pdf_themes.py` | 1005 | Premium PDF Planner Design System |
| `planner_2027.py` | 741 | the year planner engine (V1-B) |
| `planner_2027_editions.py` | 371 | the pages that belong to one kind of buyer only (V1-D) |
| `planner_2027_groups.py` | 222 | year planner editions |
| `planner_2027_life.py` | 235 | five more year planner editions |
| `planner_2027_more.py` | 295 | further year planner editions (endless list of V1), same shape as planner_2027_editions.py |
| `planner_2027_shop.py` | 397 | the year planner editions in the shop |
| `planner_2027_skills.py` | 189 | year planner editions for things you keep up or learn |
| `planner_2027_undated.py` | 239 | the year planner that never gets old (V1-F) |
| `planner_drawn.py` | 409 | drawn pages for the year planners (second look) |
| `planner_free.py` | 227 | planner_free.py (V1-N-5) |
| `planner_ideas.py` | 272 | ten pages that solve one real problem each (V1-I) |
| `planner_kinds.py` | 300 | more pages and an ink-saving copy for the packs with their own builder (V1-G) |
| `planner_pages.py` | 178 | the page library of the deep planners (T2-E) |
| `premium_covers.py` | 402 | premium cover family — one source, three sizes, three styles, TRUE facts only |
| `product_builder.py` | 3358 | Product Builder agent |
| `product_year.py` | 99 | Factory edition rollover |
| `proven_specs_p1.py` | 157 | P1-A-2 / P1-C / P1-I: more proven specs for the no-AI Draft writer (draft_writer.write_rules_draft) |
| `proven_specs_q1.py` | 53 | February season proven specs for the no-AI Draft writer (draft_writer.write_rules_draft) |
| `proven_specs_t1.py` | 73 | five January workbooks for the no-AI draft writer |
| `proven_specs_t2.py` | 69 | four January packs for the no-AI Draft writer (T2-J-1), built by the deep planner |
| `resume_examples.py` | 342 | 20 complete example resumes of invented people (T2-C-1, T2-D-1) |
| `resume_help.py` | 176 | texts of the help guide in every resume kit (T2-C-4) |
| `resume_letters.py` | 194 | complete cover letters and short emails (T2-C-3, T2-D-1) |
| `resume_profiles.py` | 90 | which buyer a resume kit is for (T2-D-1) |
| `resume_words.py` | 236 | word bank for 10 job families (T2-C-2) |
| `resume_words_special.py` | 368 | own word banks of the special resume kits (T2-D-1) |
| `seasonal_queue.py` | 87 | Requested January drafts, reviewed normally and never auto-approved |
| `sheet_check.py` | 746 | Read-only XLSX truth checks, using a bounded stdlib formula interpreter |
| `sheet_compatibility.py` | 55 | Conservative static import-risk list for Excel files used in Sheets / Numbers |
| `sheet_guide.py` | 171 | the short PDF guide of a deep workbook, in A4 and Letter, with real pictures of its own tabs |
| `sheet_picture.py` | 375 | T1-B-6 / T1-G-1: a picture of a real workbook tab, drawn from the finished .xlsx itself |
| `sheet_polish.py` | 313 | Accessible, editable, password-free workbook presentation for builder helpers |
| `sheet_presets.py` | 270 | what each spreadsheet topic needs - categories, status words, believable example rows, two questions |
| `sheet_samples.py` | 117 | T1-E/G: made-up rows for the money workbooks (money_sheets designs) |
| `start_kits.py` | 97 | three "Start (year)" kits (money, job, study) from listed, checked packs that do DIFFERENT jobs |
| `year_fresh.py` | 119 | from 1 December no 2027 product shows an older year |

</details>

<details><summary>Hand tools: 25 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `scripts/check_upload_packs.py` | 180 |  |
| `scripts/make_office_fixture.py` | 468 | Synthetic office snapshot generator for Binny Mills |
| `scripts/pages_preflight.py` | 50 | Read-only Pages setup check |
| `scripts/telegram_probe.py` | 64 | Private terminal check |
| `tools/approval_probe.py` | 276 | why do approved drafts not become products? (CCG-1) |
| `tools/before_after.py` | 30 | Put two pictures side by side with the words Before and After |
| `tools/depth_report.py` | 276 | how much is really inside a product.zip |
| `tools/flaky_slow_probe.py` | 120 | Run the thirty slowest measured modules three times, sequentially, with durable evidence |
| `tools/import_cowork_articles.py` | 95 | one-time importer of Cowork how-to articles into the robot's article drafts (site_articles/) |
| `tools/import_cowork_content.py` | 359 | one importer for the Cowork content the robot now uses itself (no owner copy-paste) |
| `tools/import_cowork_pins.py` | 69 | one-time importer of Cowork Pinterest texts (pins/pack-NN.md) into pin_texts.json |
| `tools/live_rebuild_proof.py` | 157 | 14 simulated days of rebuilding the 12 live spreadsheet packs and their bundles |
| `tools/mac_delete_plan.py` | 131 | Print a conservative end-of-project inventory with sizes |
| `tools/office_check.py` | 179 | open the files a buyer gets in a real office program and look for what a buyer would see |
| `tools/p1_council_reasons.py` | 95 | the Product Council's top reject reasons on 20 real-like Drafts (no AI; the council's own rules) |
| `tools/p1_pack_stops.py` | 146 | why packs stop |
| `tools/q1_buyer_ready.py` | 23 | print one buyer-ready line per ready pack for the lead (read-only) |
| `tools/q1_cloud_tests.py` | 58 | which tests need poppler (pdftoppm / pdftotext), and how each one depends on it |
| `tools/q1_cover_mockups.py` | 135 | three cover STYLE MOCKUPS (PNG) so the owner can pick one look for the whole store in /pics |
| `tools/selltest_capacity.py` | 94 | Three real offline robot days from the live-shaped approval queue |
| `tools/short_video.py` | 200 | T5-C-1 (was CXLD-1) |
| `tools/showroom.py` | 162 | real pictures of every product the robot can make (CCD-1) |
| `tools/title_scan.py` | 62 | read-only list of unsafe product titles (doubled words, health condition words) in packs, Drafts and live names |
| `tools/truth_gate_audit.py` | 247 | why does the truth gate hold packs? (live /health |
| `tools/visual_qa.py` | 204 | Render every product page and preview, and report measurable layout defects |

</details>

<details><summary>Small helpers: 15 files</summary>

| File | Lines | What it says about itself |
|---|---|---|
| `approvals_ledger.py` | 235 | Approvals Ledger Reader |
| `button_timing.py` | 31 | Measure test-button delivery from the clock's first observation, never message creation time |
| `coder.py` | 186 | Coder agent |
| `discover_goal.py` | 36 | how far the shop is from Gumroad's own recommendations ('Discover') |
| `earning_digest.py` | 154 | monthly "free earning" digest — which zero-cost ways to reach buyers the creators talk about, and how well each fits ... |
| `feeds.py` | 221 | Free public API feeds relevant to Chilli Gavva content (Indian food, spices, cooking) |
| `fix_reasons.py` | 93 | Why approved product drafts are not ready packs yet |
| `log_validation.py` | 75 | Daily tracker for the two-week free validation test (see docs/VALIDATION_PLAN.md) |
| `ops_dashboard.py` | 632 | Self-contained HTML Operations Dashboard for Chilli Gavva robot |
| `optional_steps.py` | 55 | Optional setup facts are shown only inside Sunday's existing card/details |
| `recipe_runner.py` | 225 | YAML recipe runner — Goose-style one-command job launcher |
| `record_earning.py` | 128 | Honest ledger for REAL money |
| `versions.py` | 65 | Version control helper for the agent |
| `weekly_outside.py` | 125 | the robot's own Monday outside check of the public store (cowork-out5 path-j, steps 1-4) |
| `weekly_routine.py` | 461 | Sunday routine for Chilli Gavva robot (BINNY-V5B) |

</details>
