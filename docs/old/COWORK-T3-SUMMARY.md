# COWORK T3: shop pictures (summary)

1. In the test shop with 25 products, products with a picture went from 15 to 25; products with a square that shows the whole name went from 0 to 25.
2. The robot needs 9 days for that, because it changes at most 3 products a day.
3. New look: every kind of product has its own colour and shape, one cover, five inside pictures and one square, all made from the real files.
4. The owner answers one question for the whole shop, not 25: look at the sheet from `/pics sheet`, then `/pics sheet approve` or `/pics sheet reject`.
5. New pictures go up first and are confirmed; only then the old ones leave. The change can be undone.
6. An own shop page is ready but OFF: `/shoppage` shows a phone and a computer picture, `/shoppage on` publishes it, `/shoppage off` brings the old page back. If Gumroad refuses, the robot says once which clicks are needed.
7. Once a day the robot looks at the public shop like a visitor and names products with no picture, no square, too few pictures or the same name.
8. Every product gets three pins (1000x1500); `cover_shop.make_free_pin(title, picture, out)` makes one for a free printable or tool.
9. For the lead: apply `docs/old/T3-HANDOFF-listing_repairs.patch`; put `evening_line` and `mark_reported` of `shop_pictures` and `shop_page` into the evening card.
10. Not checked: the real Gumroad shop, the follow box on the shop page, and how many pictures Gumroad allows per product (our own limit is 8). In the square at 140 px only the name is readable; the small badge and fact line need about 300 px.

Pictures: `docs/t3-pictures/` (1 and 2 = the shop before | after).
