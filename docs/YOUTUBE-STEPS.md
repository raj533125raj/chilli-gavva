# YouTube Shorts — okkasari setup, takkuva clicks (T5-E-1)

Default **OFF**: YouTube ki robot emi upload cheyadu. Idi lekunda kuda pani jarugutundi: `/shorts daily on` → roju video ee chat ki vastundi → Share → YouTube.
Robot Google lo login avvadu; kinda steps meere cheyali. Emi migilindo eppudaina chudandi: `/youtube status` (okka vishayam cheptundi).

| # | Link open cheyandi | Nokkandi | Emi vastundi |
|---|---|---|---|
| 1 | https://console.cloud.google.com/apis/library/youtube.googleapis.com | Project create → **Enable** | API ready |
| 2 | https://console.cloud.google.com/auth/overview | Get started → app name, mee email → External → Create; Audience → **Publish app** | Token 7 rojullo aagadu |
| 3 | https://console.cloud.google.com/auth/clients | Create client → **Web application** → Redirect URI: `https://developers.google.com/oauthplayground` → Create | Client ID, Client secret |
| 4 | https://developers.google.com/oauthplayground | Gear → Use your own OAuth credentials → ID + secret; scope `https://www.googleapis.com/auth/youtube.upload` → Authorize → Exchange | Refresh token |
| 5 | GitHub → repo → Settings → Secrets and variables → Actions | New repository secret, 3 sarlu: `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` | Robot ki access |
| 6 | Telegram | `/youtube on` | Rojuki max 1 upload |

Ee moodu values chat lo leda file lo ekkada pettakandi. Aapadaniki: `/youtube off`.

## Modata okka test video (U4-E)
- `/youtube on` ante modata **okka** video matrame veltundi. 24 gantala tarvata adi andariki kanipistondo ledo robot login lekunda chustundi.
- Public ayithe: robot adugutundi, malli `/youtube on` ante roju 1 video. Lock ayithe: robot upload OFF, meere upload cheyali (`/week on`).
- Malli try cheyali ante: `/youtube test`. Nijamaina account tho ikkada inka check cheyaledu.

## Telusukovalsinavi
- Google rule: check cheyani kotha API project nundi upload ayina videos **Private** ga undipovachu. Public cheyadaniki Google audit kavali
  (https://support.google.com/youtube/contact/yt_api_form). Anduke `/shorts` tho meere share cheyadam ippudu easy.
- Google pages lo button perlu maaravachu; ee steps ni nijamaina Google account tho ikkada check cheyaledu.

## Robot prathi upload mundu check chestundi
- Truth check: title + description lo promise, medical, money, private data unte upload cheyadu (skip + reason).
- Link: listed product (leda free sample) link matrame, utm tag tho (utm_source=video).
- AI disclosure: description lo "Made with AI help" line + YouTube lo "altered or synthetic content" flag ON.
- Upload confirm kakapothe repeat cheyadu; Telegram lo reason cheptundi.

Paata details: docs/YOUTUBE-TENGLISH.md.
