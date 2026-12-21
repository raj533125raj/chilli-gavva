# Buyer-ready format diagnosis

The exact twelve `tools/ci_real_packs.py` recipes were built with the real builder and upload truth gate in isolated temporary folders.
Before: 98001/98007 resume and 98002/98008 sheets scored 5/6; all lacked only pages count. The other eight scored 6/6.
Resume failed because DOCX files always counted as zero, despite containing the actual editable resume and cover letter.
Basic workbook failed because Instructions plus the working sheet has two tabs, while the counter required three printable pages for every format.
Correction: count each nonempty, parseable DOCX as one content unit, without inventing a rendered page count.
Correction: workbook-only packs require two tabs; a usable Instructions plus working-sheet workbook is not a three-page printable.
The PDF minimum remains three, every PDF must have pages, and the six-part 6/6 bar remains unchanged.
File opening, how-to, year, size and visual checks remain in force. Empty or malformed DOCX content counts zero.

Opt-in integration findings:
- Free-sample README lacked the three-step How to use + Start here section. The generator now supplies real download/open/full-version steps, with its cache revision advanced.
- The final check used the host clock rather than the fake/production run clock. It now uses the same run timestamp as candidate selection.
- A validated preview retains source page numbering and one paper size; generic full-pack QA scored these packaging differences as a hard failure. Only those three known packaging messages may use the preview exception, and only after the existing full sample validator passes. Layout, blank-page, unreadable-file, saved visual flags and unknown QA failures still block previews; full packs retain the original hard-fail rule.
- The original Q1 integration test now explicitly enables the gate because BIG-25 requires its new default to be OFF. Its below-bar and error-path assertions remain unchanged.
