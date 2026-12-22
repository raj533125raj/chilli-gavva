# X26 module size review

Measured tracked robot Python modules at `9668d256` (UTF-8 bytes and physical lines).
Excluded tests and office modules. Sizes are facts, not token estimates.

## Threshold assessment: BLOCKED

The job refers to an “agent size rule (70% of their limit)” but supplies neither
a numeric limit nor its unit or agent mapping. No such rule was found in
`.jobs/RULES.md`, `CLAUDE.md`, tracked robot instructions/docs, or the empty
global `~/.codex/AGENTS.md`; no applicable workspace/ancestor `AGENTS.md` exists.
`cubes.MAX_PACK_FILE_SIZE` is a 100 KiB manifest/recipe input guard, not a Python
module limit. Applying it to code would invent a requirement. Thus no module can
honestly be labelled over 70% yet. Required input: the actual rule, unit and limit.
Zero runtime modules split; “at most three” allows zero, and an arbitrary
refactor would not resolve the missing threshold. Existing behaviour is retained.

## Largest measured modules

| Module | Physical lines | Bytes |
| --- | ---: | ---: |
| `product_builder.py` | 3204 | 168107 |
| `telegram_inbox.py` | 3160 | 142243 |
| `pdf_design.py` | 1468 | 72517 |
| `builder_eventplanner.py` | 1559 | 71977 |
| `llm_router.py` | 1462 | 70232 |
| `tools/autofix_drill.py` | 1182 | 63347 |
| `builder_flashcards.py` | 1410 | 63225 |
| `store_kits.py` | 1343 | 61603 |
| `doctor.py` | 1423 | 59999 |
| `scout.py` | 1308 | 59279 |
| `pin_variants.py` | 1472 | 53834 |
| `tools/robot_sim_world.py` | 1036 | 49650 |
| `builder_signature.py` | 1026 | 47550 |
| `workforce.py` | 1089 | 47255 |
| `builder_wallart.py` | 1109 | 47136 |
| `carousel_maker.py` | 1177 | 46475 |
| `marketing_auto.py` | 988 | 46072 |
| `builder_digital_planner.py` | 998 | 45637 |
| `product_pipeline.py` | 819 | 45612 |
| `listing_repairs.py` | 860 | 44888 |

## Split plan for the three largest, once the rule is known

1. `product_builder.py`: extract pure spec/file-fact helpers first, keeping the
   facade signatures and existing monkeypatch points. Then move rendering dispatch
   behind explicit dependencies. Prove all twelve `ci_real_packs` build/upload paths,
   buyer-ready ON/OFF rehearsals, truth gates and sample/bundle behaviour unchanged.
2. `telegram_inbox.py`: extract pure command parsing and update-key calculation;
   retain public wrappers and explicit state/send dependencies. Prove owner filters,
   stale/replayed callbacks, plugin priority, acknowledgement and normal update
   routing with inbox/plugin suites and the thirty-day replay.
3. `pdf_design.py`: extract palette/font/layout constants and pure geometry helpers;
   keep rendering facade and font fallbacks. Compare text/page counts and raster
   output on the same installed fonts/Pillow, plus existing visual/print suites.

Each proposed split needs a fresh measured threshold assessment before selection.
No source was changed for U-2; mandatory public-text/secret/control-copy guards run
before the documentation commit. Final parity covers the retained implementation.
