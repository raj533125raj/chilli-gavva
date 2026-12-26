# Hand tools

Programs a person starts: checks, rehearsals and one-time imports.

Drawn from the code by `tools/code_map.py`. The whole robot: [ROBOT-MAP.md](../ROBOT-MAP.md).

## In numbers

| Files | Lines | Test files that open them | Files that no test opens by name | Tables it keeps |
|---|---|---|---|---|
| 25 | 3,880 | 23 | 11 | 0 |

## When it works in a run

No step starts it directly; other parts call it.

## The files to read first

| File | Lines | Used by | Test files | What it says about itself |
|---|---|---|---|---|
| `tools/short_video.py` | 200 | 6 | 2 | T5-C-1 (was CXLD-1) |
| `tools/depth_report.py` | 276 | 2 | 5 | how much is really inside a product.zip |
| `scripts/check_upload_packs.py` | 180 | 0 | 0 |  |
| `scripts/make_office_fixture.py` | 468 | 0 | 1 | Synthetic office snapshot generator for Binny Mills |
| `scripts/pages_preflight.py` | 50 | 0 | 1 | Read-only Pages setup check |
| `scripts/telegram_probe.py` | 64 | 0 | 1 | Private terminal check |
| `tools/approval_probe.py` | 276 | 0 | 2 | why do approved drafts not become products? (CCG-1) |
| `tools/before_after.py` | 30 | 0 | 0 | Put two pictures side by side with the words Before and After |
| `tools/flaky_slow_probe.py` | 120 | 0 | 1 | Run the thirty slowest measured modules three times, sequentially, with durable evidence |
| `tools/import_cowork_articles.py` | 95 | 0 | 1 | one-time importer of Cowork how-to articles into the robot's article drafts (site_articles/) |
| `tools/import_cowork_content.py` | 359 | 0 | 0 | one importer for the Cowork content the robot now uses itself (no owner copy-paste) |
| `tools/import_cowork_pins.py` | 69 | 0 | 1 | one-time importer of Cowork Pinterest texts (pins/pack-NN.md) into pin_texts.json |

## Files that no test opens by name

They may still be played on the way to something else.

- `scripts/check_upload_packs.py`, 180 lines
- `tools/before_after.py`, 30 lines
- `tools/import_cowork_content.py`, 359 lines
- `tools/office_check.py`, 179 lines
- `tools/p1_council_reasons.py`, 95 lines
- `tools/p1_pack_stops.py`, 146 lines
- `tools/q1_buyer_ready.py`, 23 lines
- `tools/q1_cloud_tests.py`, 58 lines
- `tools/q1_cover_mockups.py`, 135 lines
- `tools/selltest_capacity.py`, 94 lines
- `tools/truth_gate_audit.py`, 247 lines
