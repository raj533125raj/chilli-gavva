# All tables of the database

Made 2026-12-25 by tools/memory_tables.py. Rows and KB: after one simulated robot day, not the real database (it cannot be opened without the key).

201 tables in the code. "Names only": a helper that builds its question from the name.

| Table | Rows | KB | Made in | Written by | Read by | Rows are removed by | Limit in memory_small.py |
|---|---|---|---|---|---|---|---|
| tasks | 42 | 96 | workforce.py | app_shop.py, db_maintenance.py, doctor.py +8 | agent_board.py, chat_brain.py, daily_report.py +24 | db_maintenance.py, maintenance.py | 30 days: text shorter; 60 days: row goes; 60 days: row goes |
| approvals | 20 | 56 | guardrails.py | app_shop.py, auto_approve.py, guardrails.py +27 | aftersale_drafts.py, auto_approve.py, channel_queue.py +59 | — | stays for ever |
| marketing_kits | 3 | 32 | marketing_agency.py | marketing_agency.py | marketing_agency.py, public_export.py | — | 30 days: text shorter |
| message_events | 31 | 20 | message_diet.py | message_diet.py | message_diet.py, tools/autofix_drill.py, tools/robot_day_sim.py | message_diet.py | none |
| niche_topics | 27 | 16 | niche_topics.py | india_packs.py, niche_scores.py, niche_scores_feb.py +6 | india_packs.py, niche_topics.py, ready_buffer.py +1 | — | stays for ever |
| council_debates | 60 | 12 | product_council.py | product_council.py | agent_board.py, council_learning.py, niche_scout.py +4 | — | 45 days: text shorter; 120 days: row goes |
| message_sends | 3 | 12 | message_diet.py | message_diet.py | gumroad_sales.py, message_diet.py, runtime_health.py | — | none |
| telegram_state | 17 | 12 | approvals_ledger.py, auto_approve.py, health_check.py +5 | approvals_ledger.py, auto_approve.py, health_check.py +5 | ab_results.py, approvals_ledger.py, auto_approve.py +8 | auto_approve.py, health_check.py, telegram_diagnostics.py | none |
| workforce_agents | 0 | 12 | office_agents.py | office_agents.py | office_agents.py | — | none |
| agent_board_events | 0 | 8 | agent_board.py | agent_board.py | agent_board.py | — | none |
| agent_board_posts | 0 | 8 | agent_board.py | agent_board.py | agent_board.py, status_card.py | — | none |
| agent_board_threads | 0 | 8 | agent_board.py | agent_board.py | agent_board.py, owner_todo.py, status_card.py | — | none |
| agent_memory | 1 | 8 | agent_memory.py | agent_memory.py | agent_memory.py, topic_pool.py | — | none |
| bundle_builds | 1 | 8 | product_builder.py | product_builder.py | product_builder.py | — | none |
| card_overflow | 7 | 8 | message_diet.py | message_diet.py | message_diet.py | — | none |
| card_quiet | 0 | 8 | card_quiet.py | card_quiet.py | card_quiet.py | card_quiet.py | none |
| channel_queue | 0 | 8 | channel_queue.py | channel_queue.py | channel_queue.py | — | none |
| channel_tips | 0 | 8 | channel_tips.py | channel_tips.py | channel_tips.py | — | none |
| control | 1 | 8 | guardrails.py | backup_check.py, backup_restore_check.py, guardrails.py +7 | backup_check.py, backup_restore_check.py, daily_report.py +7 | — | stays for ever |
| council_niche_rules | 0 | 8 | council_learning.py | council_learning.py | council_learning.py | council_learning.py | none |
| cube_state | 0 | 8 | cubes.py | cubes.py, robot_cubes.py | cubes.py, robot_cubes.py | — | none |
| dated_rebuild_queue | 0 | 8 | product_year.py, year_fresh.py | live_rebuild.py, product_year.py, year_fresh.py | live_rebuild.py | — | none |
| design_reviews | 0 | 8 | design_review.py | design_review.py | design_review.py, listing_repairs.py | — | none |
| design_scores | 6 | 8 | design_check.py | design_check.py | design_check.py, hidden_actions.py, memory_small.py | — | 60 days: row goes |
| doctor_failures | 0 | 8 | doctor_proposals.py | doctor_proposals.py | doctor_proposals.py | — | none |
| doctor_proposals | 0 | 8 | doctor_proposals.py | doctor_proposals.py | doctor_proposals.py | — | none |
| file_upgrades | 0 | 8 | file_upgrade.py | file_upgrade.py | file_upgrade.py | — | none |
| gumroad_daily | 0 | 8 | gumroad_autolist.py | gumroad_autolist.py | gumroad_autolist.py | — | none |
| gumroad_notices | 0 | 8 | gumroad_autolist.py | gumroad_autolist.py, hidden_repair.py | gumroad_autolist.py | — | none |
| gumroad_settings | 10 | 8 | gumroad_autolist.py | gumroad_autolist.py | gumroad_autolist.py, ready_queue.py, status_card.py +1 | gumroad_autolist.py | stays for ever |
| gumroad_success | 0 | 8 | gumroad_autolist.py | gumroad_autolist.py, tools/month_rehearsal.py | gumroad_autolist.py, weekly_score.py | — | none |
| heartbeat | 0 | 8 | workforce.py | workforce.py | health_check.py, ops_report.py, run_facts.py +2 | — | none |
| kdp_notes | 0 | 8 | kdp_desk.py | kdp_desk.py | kdp_desk.py | — | none |
| kdp_shelf | 0 | 8 | kdp_desk.py | kdp_desk.py | kdp_desk.py | kdp_desk.py | none |
| keep_counts | 0 | 8 | keep_or_stop.py | keep_or_stop.py | keep_or_stop.py, money_card.py | — | none |
| keep_weeks | 0 | 8 | keep_or_stop.py | keep_or_stop.py | keep_or_stop.py | — | none |
| learned_rules | 3 | 8 | improver_loop.py, tools/approval_probe.py | auto_approve.py, improver_loop.py, tools/approval_probe.py | auto_approve.py, daily_report.py, improver_loop.py +3 | — | none |
| listing_repairs | 0 | 8 | listing_repairs.py | file_upgrade.py, gumroad_bundles.py, listing_crosssell.py +6 | gumroad_bundles.py, listing_repairs.py, price_writer.py +1 | — | none |
| listing_retitles | 0 | 8 | gumroad_retitle.py | gumroad_retitle.py, listing_repairs.py, selltest_auto.py | gumroad_bundles.py, gumroad_retitle.py, listing_repairs.py +1 | — | none |
| live_rebuilds | 0 | 8 | live_rebuild.py | file_upgrade.py, live_rebuild.py, replacement_delivery.py | live_rebuild.py, replacement_delivery.py | — | none |
| llm_cooldown | 0 | 8 | llm_router.py | llm_router.py | llm_router.py | — | none |
| llm_model_health | 3 | 8 | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py, public_export.py | — | none |
| llm_reply_cache | 1 | 8 | llm_provider_state.py | llm_provider_state.py, tools/memory_year.py | llm_provider_state.py, tools/memory_year.py | llm_provider_state.py, tools/memory_year.py | none |
| llm_request_spacing | 2 | 8 | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py | — | none |
| marketing_ready | 3 | 8 | marketing_auto.py | marketing_auto.py | marketing_auto.py, teams_report.py | — | none |
| meme_queue | 0 | 8 | meme_channel.py | meme_channel.py | meme_channel.py | — | none |
| meme_settings | 1 | 8 | meme_channel.py | meme_channel.py | meme_channel.py | — | none |
| niche_weight_weeks | 0 | 8 | niche_weights.py | niche_weights.py | niche_weights.py | — | none |
| niche_weights | 0 | 8 | niche_weights.py | niche_weights.py | niche_weights.py | — | none |
| office_missions | 0 | 8 | office_tasks.py | doctor.py, office_tasks.py | doctor.py, office_tasks.py, public_export.py | — | none |
| office_projection_meta | 2 | 8 | office_projection.py | office_projection.py | office_projection.py | — | none |
| office_receipt_outbox | 0 | 8 | control_inbox.py | control_inbox.py | control_inbox.py | control_inbox.py | none |
| office_requests | 0 | 8 | control_inbox.py, office_requests.py, telegram_inbox.py | control_inbox.py, doctor.py, health_check.py +2 | control_inbox.py, doctor.py, health_check.py +2 | health_check.py, office_requests.py | none |
| office_triggers | 0 | 8 | office_triggers.py | office_triggers.py | office_triggers.py, public_export.py | — | none |
| owner_assets | 0 | 8 | owner_assets.py | owner_assets.py | owner_assets.py | owner_assets.py | none |
| paper_equity | 0 | 8 | paper_desk.py | paper_desk.py | paper_desk.py | — | none |
| paper_prices | 0 | 8 | paper_desk.py | paper_desk.py | paper_desk.py | — | none |
| paper_settings | 0 | 8 | paper_desk.py | paper_desk.py | paper_desk.py | — | none |
| partner_log | 0 | 8 | partners.py | partners.py | partners.py | — | none |
| product_delivery_attempts | 3 | 8 | product_pipeline.py | product_pipeline.py | product_pipeline.py, tools/approval_probe.py | product_pipeline.py | none |
| product_repair_daily | 2 | 8 | product_repair.py | product_repair.py | product_repair.py | — | none |
| product_repair_log | 0 | 8 | product_repair.py | product_repair.py | product_repair.py, repair_holds.py | — | none |
| product_update_tasks | 0 | 8 | review_miner.py | review_miner.py | review_miner.py | — | none |
| promise_alerts | 3 | 8 | promise_check.py | promise_check.py | **nobody** | — | none |
| promise_cycles | 24 | 8 | promise_check.py | promise_check.py | promise_check.py, run_facts.py | promise_check.py | none |
| provider_log | 3 | 8 | llm_router.py | llm_router.py | daily_report.py, llm_provider_state.py, ops_report.py +3 | — | none |
| rd_proposals | 0 | 8 | rd_scout.py | rd_scout.py | rd_scout.py | — | none |
| rd_settings | 2 | 8 | rd_scout.py | rd_scout.py | rd_scout.py | — | none |
| review_items | 0 | 8 | review_miner.py | review_miner.py | review_miner.py | — | none |
| review_settings | 1 | 8 | review_miner.py | review_miner.py | review_miner.py | — | none |
| sale_sources | 0 | 8 | sale_sources.py | sale_sources.py | gumroad_sales.py, make_next.py, money_card.py +4 | — | none |
| scout_state | 1 | 8 | scout.py | scout.py | scout.py | — | none |
| sell_test_auto_stats | 3 | 8 | selltest.py | selltest.py | selltest.py | — | none |
| sell_test_packs | 3 | 8 | selltest.py | selltest.py | selltest.py | — | none |
| selltest_decisions | 0 | 8 | selltest_auto.py | selltest_auto.py | selltest.py, selltest_auto.py | — | none |
| sheet_audits | 2 | 8 | sheet_check.py | sheet_check.py | sheet_check.py | — | 60 days: row goes |
| shelf_notes | 1 | 8 | second_shelves.py | second_shelves.py | second_shelves.py | — | none |
| shelf_tasks | 0 | 8 | second_shelves.py | second_shelves.py | second_shelves.py | second_shelves.py | none |
| shop_front | 0 | 8 | shop_front.py | shop_front.py | shop_front.py | — | none |
| shop_picture_files | 0 | 8 | shop_pictures.py | shop_pictures.py | shop_pictures.py | shop_pictures.py | none |
| shop_picture_sets | 0 | 8 | shop_pictures.py | shop_pictures.py | shop_pictures.py | — | none |
| site_article_queue | 0 | 8 | site_articles.py | site_articles.py | site_articles.py | — | none |
| social_week | 0 | 8 | social_week.py | social_week.py | social_week.py, today_answers.py | — | none |
| spec_revisions | 1 | 8 | product_builder.py | product_builder.py | product_builder.py | — | none |
| stage_gate_state | 18 | 8 | stage_gate.py | stage_gate.py | stage_gate.py | — | none |
| todo_done | 0 | 8 | owner_todo.py | owner_todo.py | owner_todo.py | — | none |
| trend_state | 1 | 8 | trend.py | trend.py | trend.py | — | none |
| usage_log | 2 | 8 | guardrails.py | guardrails.py, maintenance.py | guardrails.py, health_check.py, maintenance.py +4 | maintenance.py | none |
| worker_backup | 0 | 8 | deploy_worker.py | deploy_worker.py | **nobody** | — | none |
| worker_deploy_state | 0 | 8 | deploy_worker.py | deploy_worker.py | deploy_worker.py | — | none |
| workforce_agent_engines | 0 | 8 | office_agents.py | office_agents.py | office_agents.py | — | none |
| button_log | 4 | 4 | telegram_inbox.py | telegram_inbox.py | daily_report.py | telegram_inbox.py | none |
| button_receipts | 4 | 4 | promise_check.py | promise_check.py | promise_check.py | — | 60 days: row goes |
| council_prechecks | 12 | 4 | product_council.py | product_council.py | product_council.py | — | 60 days: row goes |
| doctor_cases | 4 | 4 | doctor.py | doctor.py | doctor.py, office_projection.py, public_export.py | — | 60 days: text shorter; 180 days: row goes |
| draft_meta | 12 | 4 | workforce.py | workforce.py | workforce.py | — | none |
| gumroad_attempts | 0 | 4 | gumroad_autolist.py | gumroad_autolist.py, gumroad_retitle.py, listing_repairs.py +8 | design_review.py, gumroad_autolist.py, gumroad_bundles.py +4 | — | none |
| keep_lines | 0 | 4 | keep_or_stop.py | keep_or_stop.py | keep_or_stop.py | — | none |
| launch_packs | 3 | 4 | launch_pack.py | doctor.py, launch_pack.py | doctor.py | — | none |
| listed_packs | 0 | 4 | tg_listed.py | tg_listed.py, tools/message_day_count.py | gumroad_retitle.py, robot_health.py, status_card.py +1 | tg_listed.py | none |
| listing_rename_receipts | 0 | 4 | gumroad_retitle.py | gumroad_retitle.py | gumroad_retitle.py | — | none |
| maintenance_log | 1 | 4 | maintenance.py | maintenance.py | maintenance.py | — | none |
| media_items | 0 | 4 | media_brain.py | media_brain.py | media_brain.py | — | 90 days: text shorter |
| pack_upgrades | 0 | 4 | pack_upgrade.py | pack_upgrade.py | owner_todo.py, pack_upgrade.py, replacement_delivery.py | — | none |
| paper_trades | 0 | 4 | paper_desk.py | paper_desk.py | paper_desk.py | — | none |
| price_changes | 0 | 4 | price_writer.py | price_writer.py | price_writer.py | price_writer.py | none |
| product_builds | 3 | 4 | product_builder.py, product_repair.py | doctor.py, product_builder.py, product_repair.py | agent_board.py, chat_brain.py, daily_report.py +22 | — | none |
| product_deliveries | 3 | 4 | product_pipeline.py | agent_board.py, doctor.py, product_pipeline.py +2 | agent_board.py, daily_report.py, doctor.py +16 | — | stays for ever |
| prompt_history | 0 | 4 | improver.py | improver.py | improver.py | — | none |
| prompt_versions | 2 | 4 | improver.py | improver.py | export_status.py, improver.py | — | none |
| receipt_words | 0 | 4 | receipts.py | receipts.py | receipts.py | receipts.py | none |
| review_rechecks | 0 | 4 | workforce.py | workforce.py | workforce.py | — | none |
| sales | 0 | 4 | sales_ledger.py | gumroad_sales.py, sales_ledger.py | gumroad_sales.py, learning_loop.py, money_card.py +8 | sales_ledger.py | stays for ever |
| scout_ideas | 2 | 4 | scout.py | auto_approve.py, scout.py, tg_restore.py | learning_loop.py, make_next.py, scout.py +2 | — | 90 days: text shorter |
| sell_test | 1 | 4 | selltest.py | selltest.py | selltest.py | — | none |
| sell_test_pack_starts | 3 | 4 | selltest.py | selltest.py | selltest.py | — | none |
| service_requests | 0 | 4 | service_intake.py | service_intake.py | service_intake.py | — | none |
| shorts_sent | 0 | 4 | tg_shorts.py | tg_shorts.py | tg_shorts.py, today_answers.py | — | none |
| stage_gate_events | 18 | 4 | stage_gate.py | stage_gate.py | stage_gate.py | stage_gate.py | none |
| tool_pages | 0 | 4 | tool_builder.py | tool_builder.py | export_status.py, tool_builder.py | — | none |
| trend_items | 12 | 4 | trend.py | trend.py | tg_reports.py, trend.py | — | 60 days: row goes |
| truth_checks | 0 | 4 | product_builder.py, product_repair.py | product_builder.py, product_repair.py | chat_brain.py, improver_loop.py, learning_loop.py +4 | — | none |
| IF |  |  | db_maintenance.py, telegram_inbox.py |  | names only: answer_dates.py, answer_lists.py, answer_lookup.py +28 | — | none |
| aftersale_events |  |  | aftersale_drafts.py | aftersale_drafts.py | aftersale_drafts.py | — | none |
| aftersale_reviews |  |  | aftersale_drafts.py | aftersale_drafts.py | aftersale_drafts.py | — | none |
| agent_logs |  |  | engine.py | engine.py, maintenance.py | export_status.py, maintenance.py | maintenance.py | none |
| ai_alerts |  |  | workforce.py | workforce.py | workforce.py | — | none |
| backup_restore_check |  |  | backup_restore_check.py | backup_restore_check.py | backup_restore_check.py | — | none |
| bundle_text_queue |  |  | gumroad_bundles.py | gumroad_bundles.py | gumroad_bundles.py | — | none |
| button_timings |  |  | button_timing.py | button_timing.py | button_timing.py | button_timing.py | none |
| campaigns |  |  | engine.py, record_earning.py, report.py | engine.py, export_status.py, record_earning.py | daily_report.py, engine.py, export_status.py +2 | export_status.py | none |
| channel_log |  |  | channel_plan.py | channel_plan.py | channel_plan.py | — | none |
| channel_plan |  |  | channel_plan.py | channel_plan.py | channel_plan.py | — | none |
| channel_posts |  |  | public_channel.py | public_channel.py | public_channel.py | — | none |
| chat_memory |  |  | chat_brain.py | chat_brain.py | chat_brain.py | chat_brain.py | none |
| chores_checks |  |  | chores.py | chores.py | chores.py | chores.py | none |
| chores_configuration |  |  | chores.py | chores.py | chores.py | — | none |
| chores_notices |  |  | chores.py | chores.py | chores.py | — | none |
| claim_removals |  |  | claim_check.py | claim_check.py | names only: memory_small.py | — | 90 days: row goes |
| code_verification |  |  | coder.py | coder.py | coder.py | — | none |
| council_approved_reviews |  |  | product_council.py | product_council.py | council_learning.py, daily_report.py, message_diet.py +1 | — | none |
| council_rebuild_tries |  |  | product_council.py | product_council.py | product_council.py | — | none |
| cowork_channel_queue |  |  | cowork_channel.py | cowork_channel.py | cowork_channel.py | — | none |
| custom_order_counts |  |  | order_desk.py | order_desk.py | order_desk.py | — | none |
| custom_orders |  |  | order_desk.py | order_desk.py | order_desk.py | order_desk.py | none |
| drill |  |  | backup_check.py | backup_check.py | backup_check.py | — | none |
| earnings_proof |  |  | record_earning.py | record_earning.py | record_earning.py | — | none |
| first_sale_moment |  |  | gumroad_sales.py | gumroad_sales.py | gumroad_sales.py | — | none |
| gumroad_bundles |  |  | gumroad_bundles.py | gumroad_bundles.py, tools/live_rebuild_proof.py | gumroad_bundles.py | — | none |
| gumroad_launch_offers |  |  | gumroad_offers.py | gumroad_offers.py | gumroad_offers.py | — | none |
| gumroad_requests |  |  | gumroad_autolist.py | gumroad_autolist.py | gumroad_autolist.py | — | none |
| gumroad_sales |  |  | gumroad_sales.py | gumroad_sales.py | aftersale_drafts.py, gumroad_sales.py, gumroad_samples.py +6 | — | none |
| gumroad_samples |  |  | gumroad_samples.py | gumroad_samples.py, tools/marketing_rehearsal.py | gumroad_sales.py, gumroad_samples.py, robot_health.py | — | none |
| health_reports |  |  | engine.py |  | engine.py | — | none |
| instagram_daily |  |  | instagram_api.py | instagram_api.py | instagram_api.py | — | none |
| instagram_posts |  |  | instagram_api.py | instagram_api.py | instagram_api.py | — | none |
| listing_truth_fixes |  |  | listing_repairs.py | listing_repairs.py | listing_repairs.py | — | none |
| llm_recovery_probes |  |  | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py | none |
| llm_weekly_probes |  |  | llm_provider_state.py | llm_provider_state.py | llm_provider_state.py | — | none |
| memory_chat_sends |  |  | memory_chat.py | memory_chat.py | memory_chat.py | memory_chat.py | none |
| memory_facts |  |  | memory_watch.py | memory_watch.py | memory_watch.py | — | none |
| memory_seen |  |  | memory_watch.py | memory_watch.py | memory_watch.py | memory_watch.py | none |
| memory_sizes |  |  | memory_watch.py | memory_watch.py | memory_watch.py | memory_watch.py | none |
| memory_undo |  |  | memory_small.py | memory_small.py | memory_small.py, tools/memory_year.py | memory_small.py | none |
| message_incidents |  |  | message_diet.py | message_diet.py | message_diet.py | — | none |
| niche_scout_proposals |  |  | niche_scout.py | niche_scout.py, trend_scout.py | niche_scout.py, trend_scout.py | — | none |
| niche_scout_weeks |  |  | niche_scout.py | niche_scout.py | **nobody** | — | none |
| offline_app_drafts |  |  | app_shop.py | app_shop.py | app_shop.py | — | none |
| owner_prices |  |  | price_advice.py | price_advice.py | price_advice.py | — | none |
| pinterest_board_setup |  |  | pinterest_api.py | pinterest_api.py | pinterest_api.py | — | none |
| pinterest_daily |  |  | pin_designs.py, pinterest_api.py | pin_designs.py, pinterest_api.py | pin_designs.py, pinterest_api.py | — | none |
| pinterest_posts |  |  | pin_designs.py, pinterest_api.py | pin_designs.py, pinterest_api.py | pin_designs.py, pinterest_api.py | — | none |
| price_advice |  |  | price_advice.py | price_advice.py, selltest_auto.py | price_advice.py | — | none |
| prompt_guard_log |  |  | prompt_guard.py | prompt_guard.py | names only: memory_small.py | — | 90 days: row goes |
| publish_jobs |  |  | publisher.py | publisher.py | publisher.py | — | none |
| publish_report_lines |  |  | publisher.py | publisher.py | publisher.py | — | none |
| publish_state |  |  | publisher.py | publisher.py | publisher.py | — | none |
| q1_cover_style |  |  | cover_styles.py | cover_styles.py | cover_styles.py | — | none |
| rehearsal |  |  | tools/after_save_rehearsal.py | tools/after_save_rehearsal.py | names only: sheet_presets.py, system_gates.py, tools/bad_days.py +8 | — | none |
| repair_hold_actions |  |  | repair_holds.py | repair_holds.py | **nobody** | — | none |
| research_discoveries |  |  | engine.py | engine.py, export_status.py | engine.py | export_status.py | none |
| review_copies |  |  | review_start.py | review_start.py | review_start.py | — | none |
| robot_cube_audit |  |  | robot_cubes.py | robot_cubes.py | robot_cubes.py | — | none |
| robot_visits |  |  | robot_visits.py | robot_visits.py | robot_visits.py | — | none |
| sale_buyer_salt |  |  | sale_sources.py | sale_sources.py | sale_sources.py | — | none |
| sale_buyers |  |  | sale_sources.py | sale_sources.py | money_card.py | — | none |
| seasonal_drafts |  |  | newyear_planner.py, seasonal_queue.py | newyear_planner.py, seasonal_queue.py | newyear_planner.py, seasonal_queue.py | — | none |
| security_watch |  |  | security_watch.py | security_watch.py | security_watch.py | — | none |
| sell_test_learning |  |  | selltest_learning.py | selltest_learning.py | **nobody** | — | none |
| sell_test_listing_starts |  |  | selltest.py | selltest.py | selltest.py | — | none |
| sell_test_sample_links |  |  | free_sample.py, gumroad_samples.py | free_sample.py, gumroad_samples.py | free_sample.py, listing_repairs.py | gumroad_samples.py | none |
| sell_test_site_config |  |  | selltest_site.py | selltest_site.py | selltest_site.py | — | none |
| sell_test_stats |  |  | selltest.py | selltest.py | selltest.py | — | none |
| sell_test_titles |  |  | selltest.py | selltest.py | selltest.py | — | none |
| site_blog |  |  | site_seo.py | site_seo.py | site_seo.py | — | none |
| site_pages |  |  | site_builder.py | site_builder.py | site_builder.py | — | none |
| title_round2 |  |  | title_round2.py | title_round2.py | title_round2.py | — | none |
| title_tournament |  |  | title_tournament.py | title_tournament.py | title_tournament.py | — | none |
| validation_log |  |  | log_validation.py | log_validation.py | export_status.py, log_validation.py | — | none |
| year_planner_drafts |  |  | planner_2027_shop.py | planner_2027_shop.py | planner_2027_shop.py | — | none |
| youtube_uploads |  |  | youtube_upload.py | youtube_upload.py | youtube_upload.py | — | none |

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
