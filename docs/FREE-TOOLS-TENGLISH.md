# Free tools (simple English)

## What this adds
- Four free calculator pages in `site/tools/`:
  - `freelance-hourly-rate/` - hourly rate from income goal, expenses, billable hours, weeks off, buffer.
  - `budget-50-30-20/` - splits monthly take-home income into needs/wants/savings.
  - `invoice-late-fee/` - estimates late fee from amount, annual rate, days overdue.
  - `study-hours-planner/` - plans study hours per day/week before a deadline.
- Plain HTML + inline JS, no tracking, mobile friendly.
- Each page has title, meta description, short how-to, and a link to a matching pack page.
- `free_tools.py` copies `site/tools/` into the site output and adds tool URLs to sitemap.
- `site_builder.py` has one hook that runs free tools build after sitemap generation.

## Owner steps
- When site builds/deploys, these pages go with the site.
- Check links point to the right listed pack pages when those pages are live.
- No prices are shown on tool pages; user enters their own numbers.

## Tests
- `tests/test_kl3_free_tools.py`
