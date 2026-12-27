# Instant replies — owner steps (Y3-E-2, 27 December 2026)

Instant replies ante: meeru Telegram lo adagagane answer vastundi (konni seconds). Ippudu 1-3 nimishalu padutundi.
Default **OFF**. OFF lo unte emi maradu: robot ippati laage pani chestundi.

## Meeru cheyalsindi: okate step, okkasari (5 nimishalu, computer meeda)

1. Browser lo `dash.cloudflare.com` teravandi, login avvandi. Password akkada matrame.
2. Paina kudi vaipu mee photo / peru icon nokkandi → **Settings**.
3. **User settings** → **API credentials** → **API tokens** nokkandi.
   Ee peru kanipinchakapothe: **My Profile** → **API Tokens**. Rendu okate page.
4. Robot vaade token peru pakkana unna **moodu chukkalu (⋯)** nokki, marche option (**Edit**) enchukondi.
   **Roll nokkakandi**: adi paata thaalam ni paadu chestundi.
5. **Account** permissions lo okati add cheyandi: **Workers Scripts** → **Edit** (konni chotla **Write** ani untundi).
   Migilina permissions teeyakandi.
6. Kinda unna button tho save cheyandi.
7. Kotha token (podugaina aksharalu) chupisthe matrame: adi copy chesi GitHub → Settings → Secrets and variables → Actions → `CF_API_TOKEN` lo pettandi.
   Chat lo, file lo eppudu paste cheyakandi. Emi chupinchakapothe idi avasaram ledu.
8. Telegram lo `/instant` pampandi. Inka emi kavalo okka line lo cheptundi.
9. Anni ready ayyaka `/instant on` pampandi.

## Aapadaniki

`/instant off` pampandi. Aagina messages emi povu; robot paatha paddhati lo chaduvutundi.

## Emi ventane vastundi, emi raadu

- Ventane: chadive questions (sales, status, drafts list, shop, health ...). Pakkana "(10:20 ki chusinadi)" ani time untundi: adi robot chivari sari lekka.
- "Andindi ✅" ventane, asalu answer 1-3 nimishallo: mee sontha maatalu, photos, voice, files.
- Edaina marche pani (approve, aapu, teesey) ventane eppudu jaragadu: robot e chestundi.

## Ekkada chadivamu

| Fact | Page | Page date |
|---|---|---|
| Profile icon → Settings → User settings → API credentials → API tokens | https://developers.cloudflare.com/fundamentals/api/get-started/create-token/ | 18 December 2026 |
| Workers Scripts Edit, under Account permissions | https://developers.cloudflare.com/fundamentals/api/reference/permissions/ | 18 December 2026 |
| My Profile → API Tokens; Roll makes the old key useless | https://developers.cloudflare.com/fundamentals/api/how-to/roll-token/ | 20 April 2026 |

Read on 27 December 2026. **Not stated by Cloudflare:** the name of the edit and save buttons, and whether the key stays the same after a permission is added.
Steps 4, 6 and 7 say what to do in both cases. Nobody has tried these taps on the real account.

Operator check (GET-only): `python3.11 tools/instant_setup_check.py`. Details: docs/INSTANT-TENGLISH.md.
