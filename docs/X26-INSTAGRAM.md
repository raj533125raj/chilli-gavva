# Instagram drafts and guarded API

Each live pack gets five JPEG slides, one fact-based caption and hashtags in `instagram-drafts/<id>/`. Artwork comes from the existing live images or an unchanged approved design review. When only four source images exist, the cover is repeated as the closing slide. No new design is drawn. The ordinary marketing hook refreshes these files, the listed site hosts verified JPEGs, and the team report counts real draft files.

The owner-only `/instagram on|off|status` switch defaults OFF. Posting requires that switch, the robot guard, a live pack, matching current caption and public JPEG bytes, a ready container and an atomic one-per-day reservation. Unknown writes are held rather than repeated. Confirmed posts enter the existing owner card queue. No account was connected and nothing was posted during this work; API tests use a fake client.

The single conditional `/setup` row gives the professional-account, profile-link and Meta dashboard steps, then names the two GitHub Secrets. Tokens are never entered through chat. `docs/old/X26-HANDOFF-workflow.patch` adds their environment mappings; it is checked but unapplied because workflow files belong to the lead.

The client follows Meta's [publishing guide](https://developers.facebook.com/documentation/instagram-platform/content-publishing) and [Instagram Login setup guide](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/get-started): JPEG assets on a public host, child containers, carousel parent, status check, then media publish. The documented Instagram Login host and v27.0 path are used. The setup guide documents dashboard-generated long-lived tokens; renewal remains an owner Secrets operation.

Validation: twelve actual upload packs plus setup/team/burden/guards Ran 49 tests in 43.095s OK; marketing integration, fake API, team counts and guards Ran 129 tests in 13.875s OK. Final wording/cap checks recorded in PROGRESS.
