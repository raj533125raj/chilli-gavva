# P2-A-1 — truth gate on the 25 live listings (16 Dec public text)

Tenglish: 25 live listings lo 4 matrame pass; 21 fail (store page lo kanipinche 9 lo anni fail).
Robot rojuki 3 guarded repair chestundi (P2-A-2), visible products first.

- Fixture: tests/p2_live25.py — 21 listings from cowork-out5 path-a/path-c notes (live title + quoted wrong
  phrases) + 4 clearly-marked clean stand-ins for the 4 products the notes do not show.
- Result: `Truth gate: 4/25 pass; 21 fail (9 on store page)` (listing_live_check.summary).
- Old gate let 2 pass that were wrong: pack-13 ("with a easy access") and pack-36 ("Saas" in the title).
- New checks (listing_truth.live_text_problems): 'a' before a vowel ("a account"), promises ("debt-free",
  "in minutes", "Lifetime access", "pre-tested", "any language setting", "avoid surprise"), wrong acronym case in
  a title (Saas -> SaaS), file names the ZIP does not hold ("adhd-student-planner-A4.pdf", "Template.docx").
- Still only [CHECK] (cannot be judged from file names): "focus timers", "compare prices across retailers",
  "turns red within a week", "Overdue flag", "WCAG AA". The repair rewrites the whole text from the real files,
  so these phrases go away with the fix anyway.
- Biggest groups: same title as another listing (9 products in 3 groups), buyer word not in the pack, shared
  template first sentence.
