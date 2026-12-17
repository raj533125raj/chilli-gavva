# Q2-H hidden products: the truth and the clicks (17 Dec 2026)

Source: the public store page's own data (plain GET, no login) and Gumroad's help article "Build a website on
Gumroad" (gumroad.com/help/article/124, read from its page data).

- The store page has ONE products section. Its data says **total 25**; **9** load first; the rest come with the
  **Load more** button (pagination "button"). Sort = "page_layout" (the seller's own order).
- So the 16 are NOT missing from the store. Buyers who do not press "Load more" only see the first 9.
- Gumroad help: the profile is laid out "from the section editor in profile settings" (or a custom page built by
  an agent). A product counts on the profile only while it is published, not a draft, not archived.
- Help does NOT say how many products show before "Load more", so the robot never promises a number.

Owner clicks (one /todo row, all names inside):
Gumroad → Settings → Profile → section editor → Products section → put the products buyers should see first at
the top (order = your page layout) → Save. The others still show with "Load more".
Unpublished products keep their own row with the robot's guarded "Store lo chupinchu N" button (official API).

Also seen on the public page data: store tags "adhd planner", "adhd printable", "adhd student" (rules say no ADHD
claims). The Q2-E tag audit replaces any tag whose words are not in the pack's files; if a pack's files really use
the word, the lead/owner should decide (CLAUDE.md: no ADHD claims).
