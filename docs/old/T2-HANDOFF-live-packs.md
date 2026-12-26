# For chats T1, S1 and T3: the seven live document packs (from T2-I and T2-H)

**T1 (file_upgrade.run):** `live_doc_packs.py` builds packs 22, 30, 56, 57, 58, 89 and 90 into `<products>/next/<number>/`.
It never touches the live folder, the old ZIP or the database, and it uploads nothing.

1. `live_doc_packs.build(number, products_dir, old_zip)` builds and proves once; the receipt says `ready` or `needs fix`.
2. `ready_zip(number, products_dir)` returns `(path, sha256)` or `None`. A changed ZIP is never handed out.
3. Upload under your shared ledger (at most 3 products a day), read back name and size.
4. `confirmed(number, products_dir, sha256)` after the shop shows the new file. Unclear answer: only read again.

**T1 also:** `T2-HANDOFF-workbook-names.patch`. When a sitemap is written before a workbook in the same run, the workbook
says `<ns0:sheet>` instead of `<sheet>` and our own check finds no tabs. Measured with the packs debt_payoff and sheets.

**S1:** the true title, text and tags for each pack are in `specs/live_docs/<number>.json` under `listing`. Use them only
after the new file is confirmed. Pack 57 changes its topic (see `T2-HANDOFF-listing-57.md`).

**T3:** `example_pages.example_pages(folder)` returns up to 3 pages, best first: `file`, `page` (from 1), `title`,
`example`, `filled`. The filled example comes first when the pack has one.

**S1 also (January drafts, from T2-J):** `T2-HANDOFF-january-drafts.patch` adds the four January planners of `proven_specs_t2.py`
to the no-AI writer. Tested while applied, then undone. One sentence of the writer is not true for a printable PDF:
"Every part is editable, so you can rename anything". Please say "Print any page as often as you need" for planners.
