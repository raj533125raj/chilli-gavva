# Quiet chores checks

The save-stage status-card runner collects one health record per owner day.
The workflow supplies non-secret configured/not-configured flags; the collector
never inventories or reads credential values. The existing credential-bearing
autolist step performs the Gumroad read-only user probe and records only its
boolean configuration/probe facts. Later save-stage collection reads those
facts rather than receiving publishing credentials. The Worker provides its
Telegram token check. No
draft is created, listing changed, bot message sent, or Worker deployed by a probe.

Cloudflare edit status comes from the existing deployment result. Pinterest and
YouTube are marked configured rather than claiming their permissions work.
The optional GitHub response expiry header is retained only as a parsed UTC
date. If it is missing, expiry stays unknown. A known expiry gets one card note
within fourteen days, with no repeated daily warning for that same date.
[GitHub documents token expiry and revocation](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/token-expiration-and-revocation);
an absent header is never treated as evidence of a non-expiring token.

Sunday gets one short `Chores:` summary in the existing card budget, including
optional Cloudflare permission wording. No optional setup reminder is sent
directly. If Kilo later supplies `backup_restore_check.last_result(db_path=...)`
with an `ok` boolean, that result is included. An absent module/interface remains
unknown; this job does not create or change Kilo's file.
