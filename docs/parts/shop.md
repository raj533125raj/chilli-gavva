# Shop

Lists, repairs and updates products in the shop; pictures, pins, videos and visits; all behind switches.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 187 | 59,170 | 492 | 9 | 91 |

## When it works in a run

- Step 37, Gumroad autolist and free traffic: `gumroad_autolist.py`

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `gumroad_autolist.py` | 942 | 154 | 189 | Guarded owner-authorized Gumroad automation |
| `selltest.py` | 516 | 47 | 30 | Private, owner-controlled fourteen-day sales experiment |
| `sell_ready.py` | 1,081 | 45 | 48 | "Sellable Now" gate evaluation engine |
| `selltest_site.py` | 370 | 42 | 16 | Private, immutable landing drafts |
| `file_facts.py` | 777 | 33 | 26 | one "file facts" reader — what the buyer really downloads — and listing sections built only from it |
| `gumroad_api.py` | 356 | 28 | 39 | Official Gumroad API transport |
| `pin_ready.py` | 758 | 28 | 20 | Pinterest Pins that are ready to post, for every SELLABLE pack |
| `product_pipeline.py` | 827 | 24 | 54 | Durable approved-product delivery |
| `listing_truth.py` | 638 | 23 | 28 | CTD-1 / CTD-2 / CTF-1: true, unique titles and page text that matches the real files |
| `post_planner.py` | 960 | 22 | 29 | 30-day post planner + 'What to post today' for the owner |
| `gumroad_sales.py` | 247 | 19 | 24 | Incremental, paginated Gumroad sales with private ledger and durable owner notices |
| `gumroad_samples.py` | 282 | 19 | 18 | One real, gated free lead sample per paid niche, using normal autolist slots |

## What the owner can type

`/golive`

## What it remembers

| Table | Made in |
|---|---|
| `aftersale_events` | `aftersale_drafts.py` |
| `aftersale_reviews` | `aftersale_drafts.py` |
| `bundle_text_queue` | `gumroad_bundles.py` |
| `button_receipts` | `promise_check.py` |
| `channel_log` | `channel_plan.py` |
| `channel_plan` | `channel_plan.py` |
| `channel_posts` | `public_channel.py` |
| `channel_queue` | `channel_queue.py` |
| `channel_tips` | `channel_tips.py` |
| `cowork_channel_queue` | `cowork_channel.py` |
| `custom_order_counts` | `order_desk.py` |
| `custom_orders` | `order_desk.py` |
| `file_upgrades` | `file_upgrade.py` |
| `first_sale_moment` | `gumroad_sales.py` |
| `gumroad_attempts` | `gumroad_autolist.py` |
| `gumroad_bundles` | `gumroad_bundles.py` |
| `gumroad_daily` | `gumroad_autolist.py` |
| `gumroad_launch_offers` | `gumroad_offers.py` |
| `gumroad_notices` | `gumroad_autolist.py` |
| `gumroad_requests` | `gumroad_autolist.py` |
| `gumroad_sales` | `gumroad_sales.py` |
| `gumroad_samples` | `gumroad_samples.py` |
| `gumroad_settings` | `gumroad_autolist.py` |
| `gumroad_success` | `gumroad_autolist.py` |
| `instagram_daily` | `instagram_api.py` |
| `instagram_posts` | `instagram_api.py` |
| `kdp_notes` | `kdp_desk.py` |
| `kdp_shelf` | `kdp_desk.py` |
| `keep_counts` | `keep_or_stop.py` |
| `keep_lines` | `keep_or_stop.py` |
| `keep_weeks` | `keep_or_stop.py` |
| `launch_packs` | `launch_pack.py` |
| `listing_rename_receipts` | `gumroad_retitle.py` |
| `listing_repairs` | `listing_repairs.py` |
| `listing_retitles` | `gumroad_retitle.py` |
| `listing_truth_fixes` | `listing_repairs.py` |
| `live_rebuilds` | `live_rebuild.py` |
| `meme_queue` | `meme_channel.py` |
| `meme_settings` | `meme_channel.py` |
| `owner_prices` | `price_advice.py` |
| `paper_equity` | `paper_desk.py` |
| `paper_prices` | `paper_desk.py` |
| `paper_settings` | `paper_desk.py` |
| `paper_trades` | `paper_desk.py` |
| `partner_log` | `partners.py` |
| `pinterest_board_setup` | `pinterest_api.py` |
| `pinterest_daily` | `pinterest_api.py` |
| `pinterest_posts` | `pinterest_api.py` |
| `price_advice` | `price_advice.py` |
| `price_changes` | `price_writer.py` |
| `product_builds` | `product_repair.py` |
| `product_deliveries` | `product_pipeline.py` |
| `product_delivery_attempts` | `product_pipeline.py` |
| `product_repair_daily` | `product_repair.py` |
| `product_repair_log` | `product_repair.py` |
| `product_update_tasks` | `review_miner.py` |
| `promise_alerts` | `promise_check.py` |
| `promise_cycles` | `promise_check.py` |
| `publish_jobs` | `publisher.py` |
| `publish_report_lines` | `publisher.py` |
| `publish_state` | `publisher.py` |
| `receipt_words` | `receipts.py` |
| `repair_hold_actions` | `repair_holds.py` |
| `review_copies` | `review_start.py` |
| `review_items` | `review_miner.py` |
| `review_settings` | `review_miner.py` |
| `robot_visits` | `robot_visits.py` |
| `sale_buyer_salt` | `sale_sources.py` |
| `sale_buyers` | `sale_sources.py` |
| `sale_sources` | `sale_sources.py` |
| `sales` | `sales_ledger.py` |
| `sell_test` | `selltest.py` |
| `sell_test_auto_stats` | `selltest.py` |
| `sell_test_learning` | `selltest_learning.py` |
| `sell_test_listing_starts` | `selltest.py` |
| `sell_test_pack_starts` | `selltest.py` |
| `sell_test_packs` | `selltest.py` |
| `sell_test_sample_links` | `gumroad_samples.py` |
| `sell_test_site_config` | `selltest_site.py` |
| `sell_test_stats` | `selltest.py` |
| `sell_test_titles` | `selltest.py` |
| `selltest_decisions` | `selltest_auto.py` |
| `service_requests` | `service_intake.py` |
| `shelf_notes` | `second_shelves.py` |
| `shelf_tasks` | `second_shelves.py` |
| `shop_front` | `shop_front.py` |
| `shop_picture_files` | `shop_pictures.py` |
| `shop_picture_sets` | `shop_pictures.py` |
| `social_week` | `social_week.py` |
| `truth_checks` | `product_repair.py` |
| `youtube_uploads` | `youtube_upload.py` |

## Files that no test opens by name

They may still be played on the way to something else.

- `channel_art.py`, 208 lines
- `channel_connect.py`, 33 lines
- `kdp_covers2.py`, 189 lines
- `kdp_library.py`, 645 lines
- `kdp_library2.py`, 359 lines
- `pin_words_templates.py`, 133 lines
- `pins_today.py`, 93 lines
- `short_motion.py`, 146 lines
- `tools/supply_sim.py`, 733 lines

## Big files, over 1,000 lines

`pin_variants.py` 1,472, `store_kits.py` 1,356, `carousel_maker.py` 1,177, `product_qa_deep.py` 1,125, `sell_ready.py` 1,081, `listing_repairs.py` 1,062.
