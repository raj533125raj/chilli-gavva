# COWORK-P3 summary (16 Dec, branch robot-p3, 8 commits, nothing pushed)

1. A Pinterest without a token (14fea829): site/pins/<board>.xml RSS 2.0 per board, 1000x1500 images, links to our own product page with utm_source=pins, visible products only; ADHD board never used.
2. B SEO (195cbe18): product pages get BreadcrumbList + FAQPage JSON-LD (Product stays price-free); site check fails on a missing one or an unpublished og:image.
3. C Launch check (a6ff77ee): the day the site turns live: every sitemap page + store link 200, required pages, 375 px phone layout; one /site status line. Cowork path-q text: all 5 sections held by the truth gate, so the site keeps its own text.
4. D Articles (83dbbebf): +16 path-b articles, 5 comparison pages, 5 mini-guides as drafts (owner approval, 3 a day); [CHECK] sentences never public, tables -> bullets, glossary links only to our published pages.
5. E Trend scout (d3de6ada): weekly public RSS (6 YouTube channels + Google Trends; Reddit refused), injection/secret/brand/income guards, top 10 rising buildable topics, >= 25/35 -> /list niche proposal (max 3).
6. F Free-earning digest (5b48bdc8): monthly, 10 creator feeds -> 5 free methods with fit /10 and what we already have; paid methods never counted; one /more line.
7. G Pin queue (33eeb842): +163 gated path-e pin texts (0 old lost); one checked text per product per day (max 5) goes into the RSS feed; the token path is unchanged.
8. H Verify (e75fbd55): /site verify google|bing CODE -> tag in the build -> live tag check -> "/site verify" says when to press Verify; docs/GOOGLE-SEARCH-TENGLISH.md rewritten.
9. Lead to apply docs/P3-HANDOFF-card.patch (owner_todo, tg_todo, tg_pinterest, tg_more, status_card): /todo Pinterest row, /pinterest rss, weekly trend scout + monthly digest calls, /more line. Checked in scratch: applies clean, their tests pass.
10. Tests: every module importing a changed file + guards, Python 3.11 + Pillow + Poppler (PATH /opt/homebrew/bin; without Poppler 11 old fixture tests fail). Owner by hand: connect Pinterest RSS after the site is live, Search Console Verify, approve articles/niches in /list.
