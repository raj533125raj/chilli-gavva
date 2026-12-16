# Google + Bing Search setup — owner okkasari cheyali (P3-H-1)

Mundu: `/site status` lo "Website check: LIVE ✅" vachaka matrame cheyandi.

**Google**
1. [Google Search Console](https://search.google.com/search-console) → Add property → **URL prefix** → `/site help` lo unna mee Site URL paste → Continue.
2. Other verification methods → **HTML tag** → `content="..."` lo code copy (motham `<meta ...>` tag paste chesina parledu).
3. Telegram lo: `/site verify google CODE` (paatha `/google CODE` kuda pani chestundi). Robot reply: "site build home page head lo tag undi ✅".

**Bing**
4. [Bing Webmaster Tools](https://www.bing.com/webmasters) → **Import from Google Search Console** (sulabham), leda HTML Meta Tag → `/site verify bing CODE` (32 letters/numbers).

**Verify eppudu nokkali**
5. Robot next publish chestundi (site auto ON). Tarvata `/site verify` pampandi:
   - "tag site build lo undi" = inka publish avvaledu, wait.
   - "tag LIVE ✅ → Search Console lo Verify nokkandi" = ippude Verify nokkandi.
6. Verify ayyaka: Search Console → Sitemaps → `sitemap.xml` → Submit. Bing lo kuda Sitemaps → same URL. IndexNow ping robot publish tarvata automatic ga chestundi.
7. Tag remove cheyakandi (Google tarvata malli check chestundi). 2 vaaralu wait; paid links / fake traffic vaddu.

Code public (secret kaadu). Google / Bing password, login, account access robot ki ivvakandi — robot adagadu.
Telegram lo: `/site help` (okka card), `/site status`, `/site verify`.

Google official instructions: [Verify your site ownership — HTML tag](https://support.google.com/webmasters/answer/9008080?hl=en).
