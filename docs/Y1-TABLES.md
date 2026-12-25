# All tables of the database

Made 2026-12-25 by tools/memory_tables.py. Rows and KB: after two simulated robot days, not the real database (it cannot be opened without the key).

201 tables in the code. "Names only": a helper that builds its question from the name.

| Table | Rows | KB | Made in | Written by | Read by | Rows are removed by |
|---|---|---|---|---|---|---|
| tasks | 75 | 160 | workforce.py | app_shop.py, db_maintenance.py, doctor.py +8 | agent_board.py, chat_brain.py, daily_report.py +23 | db_maintenance.py, maintenance.py |
| approvals | 31 | 76 | guardrails.py | app_shop.py, auto_approve.py, guardrails.py +27 | aftersale_drafts.py, auto_approve.py, channel_queue.py +58 | — |
| marketing_kits | 8 | 72 | marketing_agency.py | marketing_agency.py | marketing_agency.py, public_export.py | — |
| message_events | 55 | 32 | message_diet.py | message_diet.py | message_diet.py, tools/autofix_drill.py, tools/robot_day_sim.py | message_diet.py |
| niche_topics | 39 | 24 | niche_topics.py | india_packs.py, niche_scores.py, niche_scores_feb.py +6 | india_packs.py, niche_topics.py, ready_buffer.py | — |
| council_debates | 75 | 12 | product_council.py | product_council.py | agent_board.py, council_learning.py, niche_scout.py +4 | — |
| doctor_cases | 16 | 12 | doctor.py | doctor.py | doctor.py, office_projection.py, public_export.py | — |
| message_sends | 5 | 12 | message_diet.py | message_diet.py | gumroad_sales.py, message_diet.py, runtime_health.py | — |
| telegram_state | 17 | 12 | approvals_ledger.py, auto_approve.py, health_check.py +5 | approvals_ledger.py, auto_approve.py, health_check.py +5 | ab_results.py, approvals_ledger.py, auto_approve.py +8 | auto_approve.py, health_check.py, telegram_diagnostics.py |
| trend_items | 18 | 12 | trend.py | trend.py | tg_reports.py, trend.py | — |
| workforce_agents | 0 | 12 | office_agents.py | office_agents.py | office_agents.py | — |
| agent_board_events | 0 | 8 | agent_board.py | agent_board.py | agent_board.py | — |
| agent_board_posts | 0 | 8 | agent_board.py | agent_board.py | agent_board.py, status_card.py | — |
| agent_board_threads | 0 | 8 | agent_board.py | agent_board.py | agent_board.py, owner_todo.py, status_card.py | — |
| agent_memory | 2 | 8 | agent_memory.py | agent_memory.py | agent_memory.py, topic_pool.py | — |
| bundle_builds | 1 | 8 | product_builder.py | product_builder.py | product_builder.py | — |
| card_overflow | 8 | 8 | message_diet.py | message_diet.py | message_diet.py | — |
| card_quiet | 0 | 8 | card_quiet.py | card_quiet.py | card_quiet.py | card_quiet.py |
| channel_queue | 0 | 8 | channel_queue.py | channel_queue.py | channel_queue.py | — |
| channel_tips | 0 | 8 | channel_tips.py | channel_tips.py | channel_tips.py | — |
| control | 1 | 8 | guardrails.py | backup_check.py, backup_restore_check.py, guardrails.py +7 | backup_check.py, backup_restore_check.py, daily_report.py +7 | — |
| council_niche_rules | 0 | 8 | council_learning.py | council_learning.py | council_learning.py | council_learning.py |
| cube_state | 0 | 8 | cubes.py | cubes.py, robot_cubes.py | cubes.py, robot_cubes.py | — |
| dated_rebuild_queue | 0 | 8 | product_year.py, year_fresh.py | live_rebuild.py, product_year.py, year_fresh.py | live_rebuild.py | — |
| design_reviews | 0 | 8 | design_review.py | design_review.py | design_review.py, listing_repairs.py | — |
| design_scores | 13 | 8 | design_check.py | design_check.py | design_check.py, hidden_actions.py, memory_small.py | — |
| doctor_failures | 0 | 8 | doctor_proposals.py | doctor_proposals.py | doctor_proposals.py | — |
| doctor_proposals | 0 | 8 | doctor_proposals.py | doctor_proposals.py | doctor_proposals.py | — |
| file_upgrades | 0 | 8 | file_upgrade.py | file_upgrade.py | file_upgrade.py | — |
| gumroad_daily | 0 | 8 | gumroad_autolist.py | gumroad_autolist.py | gumroad_autolist.py | — |
| gumroad_notices | 0 | 8 | gumroad_autolist.py | gumroad_autolist.py, hidden_repair.py | gumroad_autolist.py | — |
| gumroad_settings | 10 | 8 | gumroad_autolist.py | gumroad_autolist.py | gumroad_autolist.py, ready_queue.py, status_card.py +1 | gumroad_autolist.py |
| gumroad_success | 0 | 8 | gumroad_autolist.py | gumroad_autolist.py, tools/month_rehearsal.py | gumroad_autolist.py, weekly_score.py | — |
| heartbeat | 0 | 8 | workforce.py | workforce.py | health_check.py, ops_report.py, run_facts.py +2 | — |
| kdp_notes | 0 | 8 | kdp_desk.py | kdp_desk.py | kdp_desk.py | — |
| kdp_shelf | 0 | 8 | kdp_desk.py | kdp_desk.py | kdp_desk.py | kdp_desk.py |
| keep_counts | 0 | 8 | keep_or_stop.py | keep_or_stop.py | keep_or_stop.py, money_card.py | — |
| keep_weeks | 0 | 8 | keep_or_stop.py | keep_or_stop.py | keep_or_stop.py | — |
| learned_rules | 3 | 8 | improver_loop.py, tools/approval_probe.py | auto_approve.py, improver_loop.py, tools/approval_probe.py | auto_approve.py, daily_report.py, improver_loop.py +3 | — |
| listing_repairs | 0 | 8 | listing_repairs.py | file_upgrade.py, gumroad_bundles.py, listing_crosssell.py +6 | gumroad_bundles.py, listing_repairs.py, price_writer.py +1 | — |
| listing_retitles | 0 | 8 | gumroad_retitle.py | gumroad_retitle.py, listing_repairs.py, selltest_auto.py | gumroad_bundles.py, gumroad_retitle.py, listing_repairs.py +1 | — |
| live_rebuilds | 0 | 8 | live_rebuild.py | file_upgrade.py, live_rebuild.py, replacement_delivery.py | live_rebuild.py, replacement_delivery.py | — |
| llm_cooldown | 0 | 8 | llm_router.py | llm_router.py | llm_router.py | — |
| llm_model_health | 3 | 8 | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py, public_export.py | — |
| llm_reply_cache | 8 | 8 | llm_provider_state.py | llm_provider_state.py, tools/memory_year.py | llm_provider_state.py, tools/memory_year.py | llm_provider_state.py, tools/memory_year.py |
| llm_request_spacing | 2 | 8 | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py | — |
| marketing_ready | 8 | 8 | marketing_auto.py | marketing_auto.py | marketing_auto.py, teams_report.py | — |
| meme_queue | 0 | 8 | meme_channel.py | meme_channel.py | meme_channel.py | — |
| meme_settings | 1 | 8 | meme_channel.py | meme_channel.py | meme_channel.py | — |
| niche_weight_weeks | 0 | 8 | niche_weights.py | niche_weights.py | niche_weights.py | — |
| niche_weights | 0 | 8 | niche_weights.py | niche_weights.py | niche_weights.py | — |
| office_missions | 0 | 8 | office_tasks.py | doctor.py, office_tasks.py | doctor.py, office_tasks.py, public_export.py | — |
| office_projection_meta | 2 | 8 | office_projection.py | office_projection.py | office_projection.py | — |
| office_receipt_outbox | 0 | 8 | control_inbox.py | control_inbox.py | control_inbox.py | control_inbox.py |
| office_requests | 0 | 8 | control_inbox.py, office_requests.py, telegram_inbox.py | control_inbox.py, doctor.py, health_check.py +2 | control_inbox.py, doctor.py, health_check.py +2 | health_check.py, office_requests.py |
| office_triggers | 0 | 8 | office_triggers.py | office_triggers.py | office_triggers.py, public_export.py | — |
| owner_assets | 0 | 8 | owner_assets.py | owner_assets.py | owner_assets.py | owner_assets.py |
| paper_equity | 0 | 8 | paper_desk.py | paper_desk.py | paper_desk.py | — |
| paper_prices | 0 | 8 | paper_desk.py | paper_desk.py | paper_desk.py | — |
| paper_settings | 0 | 8 | paper_desk.py | paper_desk.py | paper_desk.py | — |
| partner_log | 0 | 8 | partners.py | partners.py | partners.py | — |
| product_delivery_attempts | 8 | 8 | product_pipeline.py | product_pipeline.py | product_pipeline.py, tools/approval_probe.py | product_pipeline.py |
| product_repair_daily | 3 | 8 | product_repair.py | product_repair.py | product_repair.py | — |
| product_repair_log | 0 | 8 | product_repair.py | product_repair.py | product_repair.py, repair_holds.py | — |
| product_update_tasks | 0 | 8 | review_miner.py | review_miner.py | review_miner.py | — |
| promise_alerts | 4 | 8 | promise_check.py | promise_check.py | **nobody** | — |
| promise_cycles | 48 | 8 | promise_check.py | promise_check.py | promise_check.py, run_facts.py | promise_check.py |
| provider_log | 4 | 8 | llm_router.py | llm_router.py | daily_report.py, llm_provider_state.py, ops_report.py +3 | — |
| rd_proposals | 0 | 8 | rd_scout.py | rd_scout.py | rd_scout.py | — |
| rd_settings | 2 | 8 | rd_scout.py | rd_scout.py | rd_scout.py | — |
| review_items | 0 | 8 | review_miner.py | review_miner.py | review_miner.py | — |
| review_settings | 1 | 8 | review_miner.py | review_miner.py | review_miner.py | — |
| sale_sources | 0 | 8 | sale_sources.py | sale_sources.py | gumroad_sales.py, make_next.py, money_card.py +4 | — |
| scout_state | 1 | 8 | scout.py | scout.py | scout.py | — |
| sell_test_auto_stats | 13 | 8 | selltest.py | selltest.py | selltest.py | — |
| sell_test_packs | 8 | 8 | selltest.py | selltest.py | selltest.py | — |
| selltest_decisions | 0 | 8 | selltest_auto.py | selltest_auto.py | selltest.py, selltest_auto.py | — |
| sheet_audits | 3 | 8 | sheet_check.py | sheet_check.py | sheet_check.py | — |
| shelf_notes | 1 | 8 | second_shelves.py | second_shelves.py | second_shelves.py | — |
| shelf_tasks | 0 | 8 | second_shelves.py | second_shelves.py | second_shelves.py | second_shelves.py |
| shop_front | 0 | 8 | shop_front.py | shop_front.py | shop_front.py | — |
| shop_picture_files | 0 | 8 | shop_pictures.py | shop_pictures.py | shop_pictures.py | shop_pictures.py |
| shop_picture_sets | 0 | 8 | shop_pictures.py | shop_pictures.py | shop_pictures.py | — |
| site_article_queue | 0 | 8 | site_articles.py | site_articles.py | site_articles.py | — |
| social_week | 0 | 8 | social_week.py | social_week.py | social_week.py, today_answers.py | — |
| spec_revisions | 1 | 8 | product_builder.py | product_builder.py | product_builder.py | — |
| stage_gate_state | 48 | 8 | stage_gate.py | stage_gate.py | stage_gate.py | — |
| todo_done | 0 | 8 | owner_todo.py | owner_todo.py | owner_todo.py | — |
| trend_state | 1 | 8 | trend.py | trend.py | trend.py | — |
| usage_log | 3 | 8 | guardrails.py | guardrails.py, maintenance.py | guardrails.py, health_check.py, maintenance.py +4 | maintenance.py |
| worker_backup | 0 | 8 | deploy_worker.py | deploy_worker.py | **nobody** | — |
| worker_deploy_state | 0 | 8 | deploy_worker.py | deploy_worker.py | deploy_worker.py | — |
| workforce_agent_engines | 0 | 8 | office_agents.py | office_agents.py | office_agents.py | — |
| button_log | 8 | 4 | telegram_inbox.py | telegram_inbox.py | daily_report.py | telegram_inbox.py |
| button_receipts | 5 | 4 | promise_check.py | promise_check.py | promise_check.py | — |
| council_prechecks | 15 | 4 | product_council.py | product_council.py | product_council.py | — |
| draft_meta | 15 | 4 | workforce.py | workforce.py | workforce.py | — |
| gumroad_attempts | 0 | 4 | gumroad_autolist.py | gumroad_autolist.py, gumroad_retitle.py, listing_repairs.py +8 | design_review.py, gumroad_autolist.py, gumroad_bundles.py +4 | — |
| keep_lines | 0 | 4 | keep_or_stop.py | keep_or_stop.py | keep_or_stop.py | — |
| launch_packs | 8 | 4 | launch_pack.py | doctor.py, launch_pack.py | doctor.py | — |
| listed_packs | 0 | 4 | tg_listed.py | tg_listed.py, tools/message_day_count.py | gumroad_retitle.py, robot_health.py, status_card.py +1 | tg_listed.py |
| listing_rename_receipts | 0 | 4 | gumroad_retitle.py | gumroad_retitle.py | gumroad_retitle.py | — |
| maintenance_log | 2 | 4 | maintenance.py | maintenance.py | maintenance.py | — |
| media_items | 0 | 4 | media_brain.py | media_brain.py | media_brain.py | — |
| pack_upgrades | 0 | 4 | pack_upgrade.py | pack_upgrade.py | owner_todo.py, pack_upgrade.py, replacement_delivery.py | — |
| paper_trades | 0 | 4 | paper_desk.py | paper_desk.py | paper_desk.py | — |
| price_changes | 0 | 4 | price_writer.py | price_writer.py | price_writer.py | price_writer.py |
| product_builds | 8 | 4 | product_builder.py, product_repair.py | doctor.py, product_builder.py, product_repair.py | agent_board.py, chat_brain.py, daily_report.py +21 | — |
| product_deliveries | 8 | 4 | product_pipeline.py | agent_board.py, doctor.py, product_pipeline.py +2 | agent_board.py, daily_report.py, doctor.py +15 | — |
| prompt_history | 0 | 4 | improver.py | improver.py | improver.py | — |
| prompt_versions | 2 | 4 | improver.py | improver.py | export_status.py, improver.py | — |
| receipt_words | 0 | 4 | receipts.py | receipts.py | receipts.py | receipts.py |
| review_rechecks | 0 | 4 | workforce.py | workforce.py | workforce.py | — |
| sales | 0 | 4 | sales_ledger.py | gumroad_sales.py, sales_ledger.py | gumroad_sales.py, learning_loop.py, money_card.py +8 | sales_ledger.py |
| scout_ideas | 2 | 4 | scout.py | auto_approve.py, scout.py, tg_restore.py | learning_loop.py, make_next.py, scout.py +2 | — |
| sell_test | 1 | 4 | selltest.py | selltest.py | selltest.py | — |
| sell_test_pack_starts | 8 | 4 | selltest.py | selltest.py | selltest.py | — |
| service_requests | 0 | 4 | service_intake.py | service_intake.py | service_intake.py | — |
| shorts_sent | 0 | 4 | tg_shorts.py | tg_shorts.py | tg_shorts.py, today_answers.py | — |
| stage_gate_events | 48 | 4 | stage_gate.py | stage_gate.py | stage_gate.py | stage_gate.py |
| tool_pages | 0 | 4 | tool_builder.py | tool_builder.py | export_status.py, tool_builder.py | — |
| truth_checks | 0 | 4 | product_builder.py, product_repair.py | product_builder.py, product_repair.py | chat_brain.py, improver_loop.py, learning_loop.py +4 | — |
| IF |  |  | db_maintenance.py, telegram_inbox.py |  | names only: answer_dates.py, answer_lists.py, answer_lookup.py +28 | — |
| aftersale_events |  |  | aftersale_drafts.py | aftersale_drafts.py | aftersale_drafts.py | — |
| aftersale_reviews |  |  | aftersale_drafts.py | aftersale_drafts.py | aftersale_drafts.py | — |
| agent_logs |  |  | engine.py | engine.py, maintenance.py | export_status.py, maintenance.py | maintenance.py |
| ai_alerts |  |  | workforce.py | workforce.py | workforce.py | — |
| backup_restore_check |  |  | backup_restore_check.py | backup_restore_check.py | backup_restore_check.py | — |
| bundle_text_queue |  |  | gumroad_bundles.py | gumroad_bundles.py | gumroad_bundles.py | — |
| button_timings |  |  | button_timing.py | button_timing.py | button_timing.py | button_timing.py |
| campaigns |  |  | engine.py, record_earning.py, report.py | engine.py, export_status.py, record_earning.py | daily_report.py, engine.py, export_status.py +2 | export_status.py |
| channel_log |  |  | channel_plan.py | channel_plan.py | channel_plan.py | — |
| channel_plan |  |  | channel_plan.py | channel_plan.py | channel_plan.py | — |
| channel_posts |  |  | public_channel.py | public_channel.py | public_channel.py | — |
| chat_memory |  |  | chat_brain.py | chat_brain.py | chat_brain.py | chat_brain.py |
| chores_checks |  |  | chores.py | chores.py | chores.py | chores.py |
| chores_configuration |  |  | chores.py | chores.py | chores.py | — |
| chores_notices |  |  | chores.py | chores.py | chores.py | — |
| claim_removals |  |  | claim_check.py | claim_check.py | names only: memory_small.py | — |
| code_verification |  |  | coder.py | coder.py | coder.py | — |
| council_approved_reviews |  |  | product_council.py | product_council.py | council_learning.py, daily_report.py, message_diet.py +1 | — |
| council_rebuild_tries |  |  | product_council.py | product_council.py | product_council.py | — |
| cowork_channel_queue |  |  | cowork_channel.py | cowork_channel.py | cowork_channel.py | — |
| custom_order_counts |  |  | order_desk.py | order_desk.py | order_desk.py | — |
| custom_orders |  |  | order_desk.py | order_desk.py | order_desk.py | order_desk.py |
| drill |  |  | backup_check.py | backup_check.py | backup_check.py | — |
| earnings_proof |  |  | record_earning.py | record_earning.py | record_earning.py | — |
| first_sale_moment |  |  | gumroad_sales.py | gumroad_sales.py | gumroad_sales.py | — |
| gumroad_bundles |  |  | gumroad_bundles.py | gumroad_bundles.py, tools/live_rebuild_proof.py | gumroad_bundles.py | — |
| gumroad_launch_offers |  |  | gumroad_offers.py | gumroad_offers.py | gumroad_offers.py | — |
| gumroad_requests |  |  | gumroad_autolist.py | gumroad_autolist.py | gumroad_autolist.py | — |
| gumroad_sales |  |  | gumroad_sales.py | gumroad_sales.py | aftersale_drafts.py, gumroad_sales.py, gumroad_samples.py +6 | — |
| gumroad_samples |  |  | gumroad_samples.py | gumroad_samples.py, tools/marketing_rehearsal.py | gumroad_sales.py, gumroad_samples.py, robot_health.py | — |
| health_reports |  |  | engine.py |  | engine.py | — |
| instagram_daily |  |  | instagram_api.py | instagram_api.py | instagram_api.py | — |
| instagram_posts |  |  | instagram_api.py | instagram_api.py | instagram_api.py | — |
| listing_truth_fixes |  |  | listing_repairs.py | listing_repairs.py | listing_repairs.py | — |
| llm_recovery_probes |  |  | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py |
| llm_weekly_probes |  |  | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py | — |
| memory_chat_sends |  |  | memory_chat.py | memory_chat.py | memory_chat.py | memory_chat.py |
| memory_facts |  |  | memory_watch.py | memory_watch.py | memory_watch.py | — |
| memory_seen |  |  | memory_watch.py | memory_watch.py | memory_watch.py | memory_watch.py |
| memory_sizes |  |  | memory_watch.py | memory_watch.py | memory_watch.py | memory_watch.py |
| memory_undo |  |  | memory_small.py | memory_small.py | memory_small.py, tools/memory_year.py | memory_small.py |
| message_incidents |  |  | message_diet.py | message_diet.py | message_diet.py | — |
| niche_scout_proposals |  |  | niche_scout.py | niche_scout.py, trend_scout.py | niche_scout.py, trend_scout.py | — |
| niche_scout_weeks |  |  | niche_scout.py | niche_scout.py | **nobody** | — |
| offline_app_drafts |  |  | app_shop.py | app_shop.py | app_shop.py | — |
| owner_prices |  |  | price_advice.py | price_advice.py | price_advice.py | — |
| pinterest_board_setup |  |  | pinterest_api.py | pinterest_api.py | pinterest_api.py | — |
| pinterest_daily |  |  | pin_designs.py, pinterest_api.py | pin_designs.py, pinterest_api.py | pin_designs.py, pinterest_api.py | — |
| pinterest_posts |  |  | pin_designs.py, pinterest_api.py | pin_designs.py, pinterest_api.py | pin_designs.py, pinterest_api.py | — |
| price_advice |  |  | price_advice.py | price_advice.py, selltest_auto.py | price_advice.py | — |
| prompt_guard_log |  |  | prompt_guard.py | prompt_guard.py | names only: memory_small.py | — |
| publish_jobs |  |  | publisher.py | publisher.py | publisher.py | — |
| publish_report_lines |  |  | publisher.py | publisher.py | publisher.py | — |
| publish_state |  |  | publisher.py | publisher.py | publisher.py | — |
| q1_cover_style |  |  | cover_styles.py | cover_styles.py | cover_styles.py | — |
| rehearsal |  |  | tools/after_save_rehearsal.py | tools/after_save_rehearsal.py | names only: sheet_presets.py, system_gates.py, tools/bad_days.py +8 | — |
| repair_hold_actions |  |  | repair_holds.py | repair_holds.py | **nobody** | — |
| research_discoveries |  |  | engine.py | engine.py, export_status.py | engine.py | export_status.py |
| review_copies |  |  | review_start.py | review_start.py | review_start.py | — |
| robot_cube_audit |  |  | robot_cubes.py | robot_cubes.py | robot_cubes.py | — |
| robot_visits |  |  | robot_visits.py | robot_visits.py | robot_visits.py | — |
| sale_buyer_salt |  |  | sale_sources.py | sale_sources.py | sale_sources.py | — |
| sale_buyers |  |  | sale_sources.py | sale_sources.py | money_card.py | — |
| seasonal_drafts |  |  | newyear_planner.py, seasonal_queue.py | newyear_planner.py, seasonal_queue.py | newyear_planner.py, seasonal_queue.py | — |
| security_watch |  |  | security_watch.py | security_watch.py | security_watch.py | — |
| sell_test_learning |  |  | selltest_learning.py | selltest_learning.py | **nobody** | — |
| sell_test_listing_starts |  |  | selltest.py | selltest.py | selltest.py | — |
| sell_test_sample_links |  |  | free_sample.py, gumroad_samples.py | free_sample.py, gumroad_samples.py | free_sample.py, listing_repairs.py | gumroad_samples.py |
| sell_test_site_config |  |  | selltest_site.py | selltest_site.py | selltest_site.py | — |
| sell_test_stats |  |  | selltest.py | selltest.py | selltest.py | — |
| sell_test_titles |  |  | selltest.py | selltest.py | selltest.py | — |
| site_blog |  |  | site_seo.py | site_seo.py | site_seo.py | — |
| site_pages |  |  | site_builder.py | site_builder.py | site_builder.py | — |
| title_round2 |  |  | title_round2.py | title_round2.py | title_round2.py | — |
| title_tournament |  |  | title_tournament.py | title_tournament.py | title_tournament.py | — |
| validation_log |  |  | log_validation.py | log_validation.py | export_status.py, log_validation.py | — |
| year_planner_drafts |  |  | planner_2027_shop.py | planner_2027_shop.py | planner_2027_shop.py | — |
| youtube_uploads |  |  | youtube_upload.py | youtube_upload.py | youtube_upload.py | — |

## Rules

`memory_small.py`, once a day, OFF until `/dbcare small on`. Every change is written into `memory_undo` first (14 days, squeezed);
`python3 memory_small.py` shows the plan of today, `python3 memory_small.py undo 2027-01-04` takes one day back.

| Table | After | What happens | Why it is safe |
|---|---|---|---|
| tasks | 30 days | long texts go; the idea, the draft number and "given back" stay | niche_topics.py reads exactly these three |
| tasks | 60 days | finished rows go, except the last step of every idea | the robot must not use an idea twice |
| marketing_kits | 30 days | texts of kits that nobody approved become empty, the row stays | they were sent to the owner on the first day; the row stops a second kit |
| council_debates | 45 days | long reasons become short, never the newest of a draft | only the newest is shown |
| council_debates | 120 days | PASS rows go, except the last of every stage | RETRY and REJECT are counted by niche_scout.py |
| council_prechecks | 60 days | all but the newest of a draft go | only the newest is read |
| trend_items | 60 days | rows without an approval go | the report shows the ten newest |
| scout_ideas | 90 days | long reasons become short | ideas and scores stay |
| doctor_cases | 60 / 180 days | short texts / rows go | doctor_heal and weekly_summary are counted for ever and stay |
| media_items | 90 days | raw text becomes short | the summary stays |
| sheet_audits, design_scores, button_receipts | 60 days | old rows go; the newest score of a product stays | nobody reads older ones |
| prompt_guard_log, claim_removals | 90 days | old rows go | written, never read |

For ever: approvals, sales, listings, owner choices, used ideas, settings, everything that is not in this table.

## What was found

- On GitHub nobody cleaned the database until now: maintenance.py runs only in the old Mac mode.
- The rule there ("delete every finished task after 30 days") would make the robot forget its used ideas. It is not used here.
- Tables that are written and never read: claim_removals, niche_scout_weeks, promise_alerts, prompt_guard_log,
  repair_hold_actions, sell_test_learning. worker_backup looks unread too, but it is the way back for the alarm worker: keep it.

## One year in a minute (tools/memory_year.py)

The rows of one real simulated robot day (24 runs, the second day), 365 times. That day makes three new products, so it is
a very busy year. Saved = squeezed, before encryption.

| | open | saved |
|---|---|---|
| without rules | 57.1 MB | 6.2 MB |
| with rules | 21.4 MB | 3.1 MB |

The goal (under 8 MB open, under 2 MB saved) is **not reached** in such a year. What is left is meant to stay: approvals 6.5 MB,
used ideas and the last 30 days of tasks 5.1 MB, products and their steps. Going lower means shortening the texts of old rejected
drafts, and that is the owner's decision. Also: pages of 1 KB instead of 4 KB make today's small file 62 % smaller (1.19 -> 0.45 MB).
