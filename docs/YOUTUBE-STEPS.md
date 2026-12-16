# YouTube Shorts upload — owner steps (P4-E-1)

Robot short videos (15-25 s, music ledu, real pages) chestundi. YouTube ki upload **official YouTube Data API v3** tho matrame.
Default **OFF**. `/youtube on` chesaka kuda rojuki max 1 upload. Instagram videos ready files ga untayi; meere post cheyandi.

## Owner okkasari cheyalsindi
1. https://console.cloud.google.com lo kotha project (free). "YouTube Data API v3" Enable cheyandi.
2. APIs & Services → OAuth consent screen → External → app name → mee Gmail ni Test user ga add cheyandi.
3. Credentials → Create credentials → OAuth client ID → "Desktop app". Client ID + Client secret vastayi.
4. OAuth Playground (https://developers.google.com/oauthplayground) → gear → "Use your own OAuth credentials" →
   scope `https://www.googleapis.com/auth/youtube.upload` → Authorize → mee channel → Refresh token copy.
5. GitHub → repo → Settings → Secrets and variables → Actions: `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`,
   `YOUTUBE_REFRESH_TOKEN`. Ivi chat lo, file lo ekkada pampakandi.
6. Telegram lo `/youtube on`. Aapadaniki `/youtube off`. Status: `/youtube`.

## Robot prathi upload mundu check chestundi
- Truth check: title + description lo promise, medical, money, private data unte upload cheyadu (skip + reason).
- Link: listed product (leda free sample) link matrame, utm tag tho (utm_source=video).
- AI disclosure: description lo "Made with AI help" line + YouTube lo "altered or synthetic content" flag ON.
- Upload confirm kakapothe repeat cheyadu; Telegram lo reason cheptundi.

Note: Google "Testing" mode lo refresh token 7 rojullo expire avvochu; "In production" ki publish cheste expire avvadu.
Paata details: docs/YOUTUBE-TENGLISH.md.
