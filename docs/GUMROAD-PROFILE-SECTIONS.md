# Gumroad profile sections: what the official API can and cannot do (W6-A-1)

Checked 16 Dec 2026 against the public Gumroad source (antiwork/gumroad, raw files on main):

- `app/javascript/components/ApiDocumentation/Endpoints/Products.tsx` lists the product fields `published` and
  `deleted`, the create param `published` (false = unpublished draft), `enable` / `disable` / `delete` endpoints,
  and the update params `display_product_reviews` and `should_show_sales_count`.
- It does NOT name any field, parameter or endpoint that decides whether a product appears in a profile section.
  There is no "show on profile" or "section id" setting in the API.
- The products controller source was not readable in that check (HTTP 404 on the raw path), so this is not proof
  that no such parameter exists, only that the documented API does not show one.

Result for the robot:

| Hidden reason (public_store check) | What the API can fix | What the robot does |
|---|---|---|
| `unpublished ...` / `deleted ...` | yes: enable / publish (guarded) | /hidden button "Store lo chupinchu N" |
| `profile ...` (section missing, load-more, not visible) | no | one /todo row "Gumroad profile: N product Sections lo add cheyyali" with the clicks in /hidden |

The owner does the profile-section clicks once in Gumroad (Profile -> Sections -> add the listed products), then
types `Todo done profile sections`. The next daily public check shows whether the count went up.
