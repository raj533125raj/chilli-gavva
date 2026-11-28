# Gumroad robot listing: one-time owner setup

1. Telegram lo `/gumroad guide` pampandi. Gumroad → Settings → Advanced → Applications → Create application: App name, icon, Redirect URI `http://127.0.0.1` ivvandi → Create application → Generate access token. Product edit/upload kosam `edit_products`, sales kosam `view_sales` access kavali. Robot login cheyadu; mee password/token ni chat lo pampakandi.
2. GitHub repo → Settings → Secrets and variables → Actions → New repository secret: name `GUMROAD_ACCESS_TOKEN`, value mee private token. Mac lo ignored `config.json` lo `gumroad_access_token` key vadachu; token public files/logs lo undakudadu.
3. Packs encrypted private products lo untayi. Prathi upload Pack lo `listing-profile.private.json` kavali: integer `price_cents`, three-letter lowercase `currency`, optional `tags`, `taxonomy_id`, public HTTPS `cover_url`. Price owner private profile nunchi maatrame vastundi. Profile lekapothe Pack list kaadu; Robot price guess cheyadu. Public repo lo actual amounts rayakandi. Ee profile buyer ZIP lo undakudadu.
4. Token unna first normal run lo robot probe automatic ga chestundi. Smallest checked Pack ni unpublished draft create/read/delete chestundi. Failed probe 24 hours tarvata malli try chestundi; manual Run workflow avasaram ledu.
5. Probe OK aithe robot Autolist ON chesi okka Telegram line pampistundi. `/autolist off` owner choice ni automatic ga ON cheyadu. Paatha successfully-probed account already OFF lo unte aa OFF ni preserve chestundi; mee choice tho `/autolist on` cheyochu.
6. `/autolist status`: switch, probe, ee roju Robot count, next Pack chudandi. `/autolist off` future listings aaputhundi. `/unlist N` remote listing disable chestundi. `/relist N` same checked remote product ni restore chestundi; sell-test day reset kaadu.
7. GitHub inbox step token choodadu: listing/unlist/relist request private DB lo save avutundi. Ade run lo taruvata secret unna step execute chesi Telegram result pampisthundi. Token unna Mac command immediate ga execute avvachu.
8. Max 2 listing reservations per IST day; failed Pack repu maatrame retry, total max 2 tries. Timeout tarvata product ID confirm kaakapothe auto stop; Store drafts owner check cheyali. Known product ki `/unlist N`, malli probe; unknown ID unte Store lo draft check cheyandi.
9. Listed Pack cover mariyu previews Pages site lo publish avutayi. Images live ayyaka normal run lo robot public HTTPS URLs ni Gumroad covers API ki pampistundi. Pages live kaakapothe clean ga skip chesi next run lo check chestundi. Sales auto ga private ledger/test counts lo vastayi. Public status lo amounts/buyer details undavu.
10. Listed product Pages kosam existing Pages setup kavali: [Pages steps](PAGES-TENGLISH.md). State save ayyaka bot existing publish workflow request chestundi; bot publication listed products maatrame. Owner-started article publishing existing approval flow lo untundi.

Robot purchases, payouts, buyer emails, account settings marchadu. Pinterest separate optional setup: [Pinterest steps](PINTEREST-SETUP-TENGLISH.md).

GitHub reference: [GITHUB_TOKEN workflow dispatch](https://docs.github.com/en/actions/concepts/security/github_token).

Official Gumroad reference: [Create an application for the API](https://gumroad.com/help/article/280-create-application-api).
