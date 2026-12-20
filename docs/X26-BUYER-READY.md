# Buyer-ready format diagnosis

The exact twelve `tools/ci_real_packs.py` recipes were built with the real builder and upload truth gate in isolated temporary folders.
Before: 98001/98007 resume and 98002/98008 sheets scored 5/6; all lacked only pages count. The other eight scored 6/6.
Resume failed because DOCX files always counted as zero, despite containing the actual editable resume and cover letter.
Basic workbook failed because Instructions plus the working sheet has two tabs, while the counter required three printable pages for every format.
Correction: count each nonempty, parseable DOCX as one content unit, without inventing a rendered page count.
Correction: workbook-only packs require two tabs; a usable Instructions plus working-sheet workbook is not a three-page printable.
The PDF minimum remains three, every PDF must have pages, and the six-part 6/6 bar remains unchanged.
File opening, how-to, year, size and visual checks remain in force. Empty or malformed DOCX content counts zero.
