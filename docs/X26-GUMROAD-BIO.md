# Profile bio setup

Checked the repository's official API adapter and profile notes on 20 December 2026.
`gumroad_api.Client.check_token()` reads the Gumroad API "user" endpoint (read only); the adapter has no profile/bio write method.
`docs/GUMROAD-PROFILE-SECTIONS.md` documents product enable/disable and profile limitations.
These sources establish no supported bio write endpoint in this robot; they do not establish that Gumroad can never add one.
The safe fallback is one /setup step at https://gumroad.com/settings/profile.
Copy: Printable planners, trackers and worksheets. Check the preview pages and included file details before choosing.
The text describes the built product types and asks buyers to inspect actual previews; it makes no outcome or payment promise.
The Done button records the owner's acknowledgment because the adapter cannot verify the saved bio.
No website scraping, account login or API write is used for this step.
