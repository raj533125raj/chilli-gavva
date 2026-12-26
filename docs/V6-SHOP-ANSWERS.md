# Random shop answers

1800 calls to a stand-in shop with random answers. Not a clean stop: 126.

| Call | Problem | Times | An answer that does it |
|---|---|---|---|
| add_cover | not a clean stop: RecursionError | 1 | deep |
| add_cover | not a clean stop: IncompleteRead | 1 | cut off |
| add_cover | sent again although the first one may have worked | 1 | http 504 |
| check_token | not a clean stop: RecursionError | 2 | deep |
| check_token | not a clean stop: BadStatusLine | 1 | bad line |
| check_token | not a clean stop: IncompleteRead | 1 | cut off |
| create_offer_code | not a clean stop: BadStatusLine | 3 | bad line |
| create_offer_code | not a clean stop: IncompleteRead | 3 | cut off |
| create_offer_code | not a clean stop: RecursionError | 1 | deep |
| create_product | not a clean stop: IncompleteRead | 3 | cut off |
| create_product | not a clean stop: RecursionError | 2 | deep |
| create_product | sent again although the first one may have worked | 1 | http 504 |
| delete | not a clean stop: BadStatusLine | 3 | bad line |
| delete | not a clean stop: RecursionError | 1 | deep |
| delete_offer_code | not a clean stop: RecursionError | 2 | deep |
| delete_offer_code | not a clean stop: IncompleteRead | 1 | cut off |
| delete_offer_code | not a clean stop: BadStatusLine | 1 | bad line |
| disable | not a clean stop: RecursionError | 2 | deep |
| disable | not a clean stop: BadStatusLine | 1 | bad line |
| enable | not a clean stop: IncompleteRead | 2 | cut off |
| enable | not a clean stop: BadStatusLine | 1 | bad line |
| enable | not a clean stop: RecursionError | 1 | deep |
| get_product | not a clean stop: RecursionError | 4 | deep |
| get_product | not a clean stop: BadStatusLine | 1 | bad line |
| list_categories | not a clean stop: IncompleteRead | 3 | cut off |
| list_categories | not a clean stop: BadStatusLine | 3 | bad line |
| list_categories | not a clean stop: RecursionError | 2 | deep |
| list_offer_codes | not a clean stop: BadStatusLine | 4 | bad line |
| list_offer_codes | not a clean stop: RecursionError | 1 | deep |
| list_products | not a clean stop: IncompleteRead | 1 | cut off |
| list_products | not a clean stop: RecursionError | 1 | deep |
| list_sales | not a clean stop: IncompleteRead | 5 | cut off |
| list_sales | not a clean stop: RecursionError | 4 | deep |
| replace_files | not a clean stop: RecursionError | 12 | deep |
| replace_files | not a clean stop: IncompleteRead | 7 | cut off |
| replace_files | not a clean stop: BadStatusLine | 6 | bad line |
| update_listing | not a clean stop: IncompleteRead | 2 | cut off |
| update_product | not a clean stop: RecursionError | 2 | deep |
| update_product | not a clean stop: IncompleteRead | 2 | cut off |
| upload_file | not a clean stop: RecursionError | 8 | deep |
| upload_file | not a clean stop: IncompleteRead | 7 | cut off |
| upload_file | not a clean stop: BadStatusLine | 4 | refused |
| upload_image | not a clean stop: IncompleteRead | 4 | cut off |
| upload_image | not a clean stop: BadStatusLine | 4 | bad line |
| upload_image | not a clean stop: RecursionError | 3 | deep |
| upload_image | not a clean stop: AttributeError | 1 | two fields |

## What this means

- An answer that is cut off in the middle was no "known" error: it went past the safety net of the auto-lister and ended its whole run.
- When the shop stumbled (500, 502, 503, 504) while a product was being made, the robot asked again at once. The first product may have been
  there already.

With `docs/old/V6-HANDOFF-shop-answers.patch` (90,000 random answers, 0 not clean):

- After a stumble the robot looks in the shop first. The draft is there: it goes on with it. Surely not there: it asks again. It cannot tell: it stops.
- A cover picture and a start offer are never sent a second time after a stumble.
- The owner reads "Gumroad sari aina answer ivvaledu" instead of "Upload ETag ledu". The exact words stay in the private record.

Tested with the patch in: 190 test files that use the shop; red only `b11_i_owner_words`, which was red before. Not checked: the real shop.
Assumed, not seen: the real shop's product list names the address of a draft (`custom_permalink` or `short_url`). If it does not,
the robot would think the draft is not there and ask again, as it does today.
