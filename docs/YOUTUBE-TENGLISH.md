# YouTube Shorts automatic upload — owner okkasari chese setup

Robot short videos (15-25 s, music ledu, real pages) chestundi. YouTube ki upload official API tho matrame, mee permission tho.
Default OFF. ON chesaka kuda rojuki max 1 upload. Instagram ki videos ready files — meeru phone nunchi post cheyandi.

1. https://console.cloud.google.com lo kotha project create cheyandi (free). "YouTube Data API v3" Enable cheyandi.
2. APIs & Services → OAuth consent screen → External → app name pettandi → mee Gmail ni Test user ga add cheyandi.
3. Credentials → Create credentials → OAuth client ID → "Desktop app". Client ID + Client secret vastayi.
4. OAuth Playground (https://developers.google.com/oauthplayground) → settings (gear) → "Use your own OAuth credentials" →
   Client ID/secret pettandi → scope `https://www.googleapis.com/auth/youtube.upload` → Authorize → mee YouTube channel select →
   "Exchange authorization code for tokens" → Refresh token copy cheyandi.
5. GitHub → repo → Settings → Secrets and variables → Actions → New repository secret: `YOUTUBE_CLIENT_ID`,
   `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` (3 secrets). Ivi chat lo, file lo, ekkada pampakandi.
6. Telegram lo `/youtube on`. Aapadaniki `/youtube off`. Status: `/youtube`.

Note: Google "Testing" mode lo refresh token 7 rojullo expire avvochu; "In production" ki publish cheste expire avvadu
(personal use ki Google review avasaram undakapovachu). Upload fail aithe robot repeat cheyadu; Telegram lo reason chepthundi.
