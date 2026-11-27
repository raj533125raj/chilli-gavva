# Gumroad robot listing: one-time owner setup

1. Mee Gumroad account lo official application/access token create cheyandi. Product edit/upload kosam `edit_products`, sales kosam `view_sales` access kavali. Robot login cheyadu; mee password/token ni chat lo pampakandi.
2. GitHub repo → Settings → Secrets and variables → Actions → New repository secret: name `GUMROAD_ACCESS_TOKEN`, value mee private token. Mac lo ignored `config.json` lo `gumroad_access_token` key vadachu; token public files/logs lo undakudadu.
3. Packs encrypted private products lo untayi. Prathi upload Pack lo `listing-profile.private.json` kavali: integer `price_cents`, three-letter lowercase `currency`, optional `tags`, `taxonomy_id`, public HTTPS `cover_url`. Price owner private profile nunchi maatrame vastundi. Profile lekapothe Pack list kaadu; Robot price guess cheyadu. Public repo lo actual amounts rayakandi. Ee profile buyer ZIP lo undakudadu.
4. Actions → agent-cycle → Run workflow → `gumroad_probe` = `yes`. Probe smallest checked Pack ni upload chesi unpublished draft create/read/delete chestundi. API endpoint live lo lekapothe `404`, scope lekapothe `403`, token sari lekapothe `401` ani Telegram lo vastundi. Public help pages and API availability differ avvachu; successful live probe maatrame gate ni pass chestundi.
5. Telegram lo `Gumroad probe OK` vachaka `/autolist on` okasari pampandi. Prathi probe tarvata switch OFF untundi; probe itself listing enable cheyadu.
6. `/autolist status`: switch, probe, ee roju Robot count, next Pack chudandi. `/autolist off` future listings aaputhundi. `/unlist N` remote listing disable chestundi. `/relist N` same checked remote product ni restore chestundi; sell-test day reset kaadu.
7. GitHub inbox step token choodadu: listing/unlist/relist request private DB lo save avutundi. Ade run lo taruvata secret unna step execute chesi Telegram result pampisthundi. Token unna Mac command immediate ga execute avvachu.
8. Max 2 listing reservations per IST day; failed Pack repu maatrame retry, total max 2 tries. Timeout tarvata product ID confirm kaakapothe auto stop; Store drafts owner check cheyali. Known product ki `/unlist N`, malli probe; unknown ID unte Store lo draft check cheyandi.
9. Cover public URL lekapothe listing aagadu; owner Store lo cover add cheyochu. Sales auto ga private ledger/test counts lo vastayi. Public status lo amounts/buyer details undavu.
10. Listed product Pages kosam existing Pages setup kavali: [Pages steps](PAGES-TENGLISH.md). State save ayyaka bot existing publish workflow request chestundi; bot publication listed products maatrame. Owner-started article publishing existing approval flow lo untundi.

Robot purchases, payouts, buyer emails, account settings marchadu. Pinterest separate optional setup: [Pinterest steps](PINTEREST-SETUP-TENGLISH.md).

GitHub reference: [GITHUB_TOKEN workflow dispatch](https://docs.github.com/en/actions/concepts/security/github_token).
