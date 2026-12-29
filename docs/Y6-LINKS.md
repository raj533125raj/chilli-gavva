# Y6: names, numbers and old links

## Is a product found by its name anywhere?

All robot files were searched on 30 December 2026 for comparisons with a product name or title.

| Place | What it uses | Result |
|---|---|---|
| Sales, refunds, sell test, keep or stop, sources | product number of the shop, then our own number | good |
| Bundle text and "Goes well with" | the address; the name is only copied from the live page | good |
| Pins, website, channel | our own number and the address | good |
| A new listing whose answer got lost | address and number; the name must fit too | good: the name is a second check, never the only one |
| Same name twice in the shop | the name, on purpose | good: that is what it looks for |
| `/salesfile`, file every-sale.csv | **only the name** | repaired: the last column is now "Product number" |

## What happens to a link when a product rests?

| Link | Before | Now |
|---|---|---|
| "Goes well with" on another product | moves to a product that is for sale | the same |
| List in a bundle | the pack does not rest while its bundle is live | the same |
| "Full version" in a free sample (it stands inside the PDF and cannot be changed later) | the full version could rest: a dead link for everyone who has the sample | the full version never rests while its sample is live (`shelf_rest.py`) |
| Pins and posts to our own page `/listed-<number>/` | the page was taken away: "Page unavailable" | with the patch a small true page: not for sale right now, and the three nearest packs |
| Links that go straight to the shop page | the shop's own "not found" | cannot be changed by the robot |

The small page is `shelf_links.py`. The site builder belongs to another chat, so its one line waits in `docs/Y6-HANDOFF-listed_site.patch`
(also two checks that must leave this page out). Tested while applied: old address shows the page, it stands in no sitemap, and it goes when the product comes back.

## Codes that never end

The daily look already found them (once a week on every product) and told the owner once. New: `/shopday code <number>` shows them, `/shopday code <number> end` ends them
with the next run. Only a code that was shown, only while it has no last day, and inside the three changes a day. The robot itself never makes a code without a last day.
Not checked: the real shop.
