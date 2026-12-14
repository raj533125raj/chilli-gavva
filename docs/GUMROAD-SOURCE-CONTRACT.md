# Official sales-source contract checked 14 December 2026

The public API page is JavaScript-rendered. The official source confirms the contract: [sales controller](https://github.com/antiwork/gumroad/blob/main/app/controllers/api/v2/sales_controller.rb) serializes version-two sales with URL parameters enabled. The [purchase serializer](https://github.com/antiwork/gumroad/blob/main/app/models/purchase.rb) includes referrer, UTM source/medium/campaign/term/content, and optional url_params. A generic top-level source field is not defined there. Optional fields can be absent; this change does not assume production returned them for a particular sale.

Attribution uses a recognized utm_source first, then URL parameters and referrer query evidence, then a recognized referring host. Missing evidence remains unknown. Explicit direct remains direct. Old Pinterest/Telegram/YouTube tags map to pins/channel/video. No campaign is treated as a source, and no view or click count is invented.

Only attribution fields are retained in the private sale_sources table. Buyer email, card, addresses and arbitrary URL parameters are discarded by this attribution writer. Public exports receive no raw referrer or UTM data. Weekly owner reports contain counts only. Live-sale source updates join the existing evening-only Agent board event with exact detail in /more; no new daily message is added.

Fake official API tests exercise duplicate pages, sparse fields, refunds, source updates, private storage, owner plugin reachability and the actual card path. No live API call or credential is required by these tests.
