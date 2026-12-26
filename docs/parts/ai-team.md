# AI team

Asks the free AI helpers, writes drafts, lets the council judge them, checks every claim.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 75 | 24,134 | 292 | 1 | 69 |

## When it works in a run

- Step 12, AI health check (manual only): `llm_router.py`

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `workforce.py` | 1,135 | 40 | 65 | Task queue and worker agents, organised like the office pyramid |
| `truth_check.py` | 631 | 33 | 59 | the Truth Checker |
| `marketing/__init__.py` | 1 | 31 | 28 | Chilli Gavva marketing team |
| `llm_router.py` | 1,462 | 24 | 25 | LLM fallback router using stdlib HTTP transports and public-safe health records |
| `cubes.py` | 721 | 22 | 19 | Registry and state management for Chilli Gavva department 'cubes' |
| `title_safety.py` | 375 | 18 | 11 | Title and listing-claim safety before listing |
| `auto_approve.py` | 807 | 13 | 26 | Safe Auto-Decision Engine for chilli-gavva robot (BINNY-V3C) |
| `niche_topics.py` | 223 | 13 | 15 | a growing topic pool per niche agent, with a "done topics" list (no repeats) |
| `season.py` | 210 | 12 | 4 | COC-1 Season watcher |
| `claim_check.py` | 270 | 11 | 12 | every claim in a buyer description must match a file fact (file_facts) or the store policy file |
| `marketing/team.py` | 157 | 11 | 12 | the marketing team as cubes — registry, owner on/off switches, daily limits and the job book |
| `draft_titles.py` | 139 | 10 | 7 | Specific buyer titles and non-medical planning copy for newly written drafts |

## What the owner can type

`/cube` `/cubes`

## What it remembers

| Table | Made in |
|---|---|
| `agent_board_events` | `agent_board.py` |
| `agent_board_posts` | `agent_board.py` |
| `agent_board_threads` | `agent_board.py` |
| `agent_logs` | `engine.py` |
| `agent_memory` | `agent_memory.py` |
| `ai_alerts` | `workforce.py` |
| `campaigns` | `engine.py` |
| `channel_visits` | `marketing/analytics.py` |
| `claim_removals` | `claim_check.py` |
| `community_drafts` | `marketing/community.py` |
| `council_approved_reviews` | `product_council.py` |
| `council_debates` | `product_council.py` |
| `council_niche_rules` | `council_learning.py` |
| `council_prechecks` | `product_council.py` |
| `council_rebuild_tries` | `product_council.py` |
| `cube_state` | `cubes.py` |
| `draft_meta` | `workforce.py` |
| `email_drafts` | `marketing/community.py` |
| `first_week_plans` | `marketing/first_week.py` |
| `health_reports` | `engine.py` |
| `heartbeat` | `workforce.py` |
| `learned_rules` | `improver_loop.py` |
| `llm_cooldown` | `llm_router.py` |
| `llm_model_health` | `llm_provider_state.py` |
| `llm_recovery_probes` | `llm_provider_state.py` |
| `llm_reply_cache` | `llm_provider_state.py` |
| `llm_request_spacing` | `llm_provider_state.py` |
| `llm_weekly_probes` | `llm_provider_state.py` |
| `marketing_decisions` | `marketing/decisions.py` |
| `marketing_hands` | `marketing/hands.py` |
| `marketing_jobs` | `marketing/team.py` |
| `marketing_kits` | `marketing_agency.py` |
| `marketing_ready` | `marketing_auto.py` |
| `marketing_switches` | `marketing/team.py` |
| `marketing_weekly` | `marketing/team.py` |
| `niche_scout_proposals` | `niche_scout.py` |
| `niche_scout_weeks` | `niche_scout.py` |
| `niche_topics` | `niche_topics.py` |
| `niche_weight_weeks` | `niche_weights.py` |
| `niche_weights` | `niche_weights.py` |
| `office_missions` | `office_tasks.py` |
| `office_projection_meta` | `office_projection.py` |
| `office_requests` | `office_requests.py` |
| `office_triggers` | `office_triggers.py` |
| `pack_numbers` | `marketing/pack_numbers.py` |
| `pinterest_daily` | `marketing/channels.py` |
| `pinterest_posts` | `marketing/channels.py` |
| `prompt_guard_log` | `prompt_guard.py` |
| `prompt_history` | `improver.py` |
| `prompt_versions` | `improver.py` |
| `provider_log` | `llm_router.py` |
| `rd_proposals` | `rd_scout.py` |
| `rd_settings` | `rd_scout.py` |
| `research_discoveries` | `engine.py` |
| `review_rechecks` | `workforce.py` |
| `robot_cube_audit` | `robot_cubes.py` |
| `sale_channels` | `marketing/analytics.py` |
| `scout_ideas` | `scout.py` |
| `scout_state` | `scout.py` |
| `stage_gate_events` | `stage_gate.py` |
| `stage_gate_state` | `stage_gate.py` |
| `tasks` | `workforce.py` |
| `telegram_state` | `auto_approve.py` |
| `title_round2` | `title_round2.py` |
| `title_tournament` | `title_tournament.py` |
| `trend_items` | `trend.py` |
| `trend_state` | `trend.py` |
| `workforce_agent_engines` | `office_agents.py` |
| `workforce_agents` | `office_agents.py` |

## Files that no test opens by name

They may still be played on the way to something else.

- `web_fetcher.py`, 121 lines

## Big files, over 1,000 lines

`llm_router.py` 1,462, `scout.py` 1,308, `workforce.py` 1,135.
