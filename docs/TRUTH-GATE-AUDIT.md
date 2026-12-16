# Truth gate audit (B12-U1, 16 Dec)

Live /health: "truth 10% · kit 14%" (7 days). The live database is encrypted, so the audit re-runs the SAME
build path the cloud uses (`launch_pack.build_launch_pack` → truth check → deep QA, then
`product_pipeline.prepare_upload` for the kit) on:

* 12 real-like packs: two AI-shaped spec replies per niche, written like the free models answer (they copy
  the prompt example: one page, one database row, "How to use this template...", 5 tags; half of them in the
  marketing style with "**", bullet lists and "Works in Excel, Google Sheets, GoodNotes and Notion");
* every registered format (27, `tools/sell_proof.py` specs).

Run: `python3 tools/truth_gate_audit.py` (temp folder only, no network).

## Before (B12-U1-1)

| Pack | Reason held | Real lie or false block |
|------|-------------|-------------------------|
| format: digital_planner | Deep QA: "Planner/printable PDF must have both A4 and US Letter" | FALSE BLOCK: the tablet planner is a landscape screen PDF, not paper (its tabs are still checked) |
| format: wall_art | Print check: "Contents list has no clickable page links" | FALSE BLOCK: one full-bleed design per page, there is no contents list to link |
| real: planners, notion (marketing copy) | "Promises 'format: Excel (.xlsx)': no .xlsx workbook" | REAL LIE ("Works in Excel" on a PDF pack) — fixed at the source: the listing line is dropped when no workbook is built |
| real: 2 Notion packs | "short text page(s) under 700 characters", "table(s) with only 3 or fewer sample rows" | REAL (thin AI content) — fixed at the source: thin pages get the real import / weekly-routine guide, tables get marked "Example N" rows |
| real: Notion | "Text cut off in the listing images" | REAL — the AI copied the prompt placeholder "How to use this template..."; the builder drops it |
| real: Notion | NEEDS FIX with NO reason (same as live /status rows) | REPORTING BUG — the gate's image check failed but the reasons said "Complete upload-ready..." |
| real: Notion, long title | Deep QA: "text outside 5 mm safe margin" in the import guide | REAL layout defect — long names now shrink and wrap |
| real: planner, notion (kit) | Listing gate: "Main keyword in first 5 title words; first Tag = topic" | FALSE BLOCK — the first tag was a generic word ("digital download"); the title's own topic words become the first tag |
| real: budget sheet (kit) | Listing gate: "clean text" | REAL text defect — "Budget Spreadsheet spreadsheet with 2 tabs" (repeated word) in the opening line |

Before: real-like 6/12 truth OK + kit OK (50%: 4 held at truth, 2 more failed the kit); formats 25/27.

## After (B12-U1-2)

Real-like 12/12 truth OK + kit OK (100%); formats 27/27 (100%). No check was removed: every claim still
needs file proof; the two narrowed rules (tablet paper size, contents links) apply only where the thing
they check does not exist.
