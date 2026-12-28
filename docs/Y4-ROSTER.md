# The 84 workers of the AI firm

Measured on one simulated robot day (24 runs, fake AI, fake shop, made on 28 December 2026), not on the real robot. The robot measures the
same thing itself once a day; the owner sees it with /cubes. A file is no worker: only a saved result of the last 14 days counts, or one
reason that is checked again every day (for example "no sale yet" ends with the first sale).

- Before this work: 35 work, 29 sleep for a true reason, 20 have neither.
- Now: 43 work, 29 sleep for a true reason, 12 have neither.
- Doubles that are one job in the code: layout designer and PDF builder; search words and store search words; pin writer and pins.

## Works: a result in the last 14 days (43)

| Team | Worker | Code | Checked by | Last | Reason |
|---|---|---|---|---|---|
| control | Gate & retry | `stage_gate.record` | doctor | 2026-11-16 | - |
| control | Scheduler | `brain_duty.clock` | doctor | 2026-11-16 | - |
| control | AI router | `llm_router.chat` | limits | 2026-11-16 | - |
| control | Limit watcher | `guardrails.calls_today` | router | 2026-11-16 | - |
| control | Telegram desk | `telegram_inbox.run` | approvals | 2026-11-16 | - |
| control | Daily reporter | `daily_report.maybe_send` | desk | 2026-11-16 | - |
| control | Approval queue | `guardrails.request_approval` | desk | 2026-11-16 | - |
| control | Secret guard | `secret_guard.scrub_text` | scanner | 2026-11-16 | - |
| control | Rest window | `rest_window.in_rest_window` | clock | 2026-11-16 | - |
| control | Status card | `status_card.snapshot` | desk | 2026-11-16 | - |
| improve | Idea ranker | `scout.score_candidate` | critic | 2026-11-15 | - |
| improve | Proposal writer | `improver_loop.generate_proposals` | approvals | 2026-11-15 | - |
| improve | Approval desk | `guardrails.decide` | desk | 2026-11-15 | - |
| improve | Doctor | `doctor.detect_all_stuck_items` | approvals | 2026-11-16 | - |
| product | Season watcher | `season.active` | ranker | 2026-11-16 | - |
| product | Niche strategist | `niche_topics.fresh_tasks` | ranker | 2026-11-15 | - |
| product | Competitor researcher | `workforce.step_research` | ranker | 2026-11-15 | - |
| product | "Why us" questioner | `product_council.run_buyer` | last_gate | 2026-11-15 | - |
| product | Spec writer | `product_builder.parse_spec` | gates | 2026-11-16 | - |
| product | Debate critic | `product_council.run_critic` | last_gate | 2026-11-15 | - |
| product | Content writer | `workforce.step_draft` | critic | 2026-11-15 | - |
| product | Example writer | `sheet_samples.example_tab` | truth | 2026-11-15 | - |
| product | Layout designer | `pdf_design.render_page` | layout_check | 2026-11-15 | - |
| product | Style painter | `premium_covers.style_for` | pictures_check | 2026-11-15 | - |
| product | Date engine | `product_year.edition_year` | layout_check | 2026-11-16 | - |
| product | PDF builder | `pdf_design.build_planner_pdf` | layout_check | 2026-11-15 | - |
| product | Sheet builder | `sheet_check.check_workbook` | truth | 2026-11-15 | - |
| product | Spelling | `brain_duty.spelling` | description | 2026-11-16 | - |
| product | Layout check | `design_check.check_folder` | gates | 2026-11-16 | - |
| product | Truth checker | `truth_check.check` | last_gate | 2026-11-16 | - |
| product | Description | `listing_description.make` | compliance | 2026-11-15 | - |
| product | Search words | `keyword_bank.build_keyword_bank` | compliance | 2026-11-15 | - |
| product | FAQ | `faq_builder.build_faq` | compliance | 2026-11-15 | - |
| product | Page pictures | `example_pages.example_pages` | pictures_check | 2026-11-15 | - |
| product | Cover | `gumroad_images.cover_image` | pictures_check | 2026-11-15 | - |
| product | Previews | `sell_previews.make` | pictures_check | 2026-11-15 | - |
| product | Pins | `pin_variants.extract_pack_info` | pictures_check | 2026-11-15 | - |
| product | Picture check | `brain_duty.pictures` | gates | 2026-11-16 | - |
| product | Last gate | `brain_gate.decide` | approvals | 2026-11-15 | - |
| product | Publish packer | `upload_pack.make` | last_gate | 2026-11-15 | - |
| marketing | Store search words | `seo_helper.build_keyword_set` | compliance | 2026-11-15 | - |
| marketing | Pin writer | `pin_words.entries` | compliance | 2026-11-15 | - |
| marketing | Captions writer | `marketing_auto.pack_marketing_dir` | compliance | 2026-11-15 | - |

## Sleeps for a reason that is true today (29)

| Team | Worker | Code | Checked by | Last | Reason |
|---|---|---|---|---|---|
| control | Message board | `agent_board.run` | manager | never | adagalsina prasna ledu |
| improve | Reverse engineer | no code, on purpose | - | never | vere valla files teravadam copy avutundi; manam teravamu |
| improve | Feature builder | `coder.propose` | approvals | never | mee yes unna code pani ledu |
| product | Review miner | `review_miner.mine` | updater | never | inka sale ledu |
| product | Document builder | `deep_docs.word_files` | truth | never | ippudu Word/Notion Draft ledu |
| product | Pricing | `price_advice.compute` | approvals | never | inka shop lo pack ledu |
| product | Title | `title_tournament.run` | words | never | inka shop lo pack ledu |
| marketing | Launch planner | `marketing.first_week.plan` | manager | never | inka shop lo pack ledu |
| marketing | Site search words | `seo_meta.propose_seo_meta_plan` | compliance | never | inka shop lo pack ledu |
| marketing | Pin boards | `pin_boards.build_board_plan` | pin_writer | never | inka shop lo pack ledu |
| marketing | Pin schedule | `pin_queue.release` | pin_writer | never | inka shop lo pack ledu |
| marketing | Channel writer | `channel_plan.run` | compliance | never | inka shop lo pack ledu |
| marketing | Meme keeper | `meme_channel.run` | channel | never | meeru pampina meme ledu |
| marketing | Free samples | `free_sample.build` | truth | never | inka shop lo pack ledu |
| marketing | Newsletter | `marketing.community.make_email` | approvals | never | inka shop lo pack ledu |
| marketing | Community helper | `marketing.community.make_community` | approvals | never | inka shop lo pack ledu |
| marketing | Outreach list | `partners.today` | approvals | never | inka shop lo pack ledu |
| marketing | Affiliate finder | `marketing.community.affiliate_done` | approvals | never | inka shop lo pack ledu |
| marketing | Reels writer | `short_scripts.for_topic` | compliance | never | inka shop lo pack ledu |
| marketing | Facebook writer | `social_texts.filled` | compliance | never | inka shop lo pack ledu |
| marketing | Shorts writer | `short_scripts.for_link` | compliance | never | inka shop lo pack ledu |
| marketing | Analytics | `marketing.analytics.count` | reporter | never | inka shop lo pack ledu |
| after | Support reply | `aftersale_drafts.support_reply` | approvals | never | inka sale ledu |
| after | Review watcher | `aftersale_drafts.watch_ratings` | feedback | never | inka sale ledu |
| after | Refund watcher | `gumroad_sales.watch` | ledger | never | inka sale ledu |
| after | Product updater | `file_upgrade.run` | truth | never | inka shop lo pack ledu |
| after | Variants | `pack_variants.propose` | approvals | never | inka sale ledu |
| after | Bundles | `bundle_builder.suggest_bundles` | truth | never | bundle ki rendu packs kavali |
| after | Ledger | `sales_ledger.record_sale` | refunds | never | inka sale ledu |

## Problem: no result and no reason (12)

| Team | Worker | Code | Checked by | Last | Reason |
|---|---|---|---|---|---|
| control | Pipeline manager | `workforce.ensure_daily_plan` | gates | never | inka result ledu |
| control | Security scanner | `security_watch.run_weekly` | secrets | never | inka result ledu |
| improve | Tool scout | `rd_scout.scout` | proposals | never | inka result ledu |
| improve | Source keeper | `brain_duty.sources` | tool_scout | never | inka result ledu |
| improve | Licence checker | `security_watch.check_asset_licences` | scanner | never | inka result ledu |
| improve | Feedback reader | `brain_memory.harvest` | prompts | never | inka result ledu |
| improve | Prompt improver | `brain_better.review` | critic | never | inka result ledu |
| product | Trend scout | `trend.run_trend` | ranker | never | inka result ledu |
| product | Test buyer: hurry lo unna parent | `brain_buyers.ask` | critic | never | inka result ledu |
| product | Test buyer: jagratha accountant | `brain_buyers.ask` | critic | never | inka result ledu |
| product | Test buyer: phone unna student | `brain_buyers.ask` | critic | never | inka result ledu |
| product | Compliance | `brain_reader.read` | last_gate | never | inka result ledu |
