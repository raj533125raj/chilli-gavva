# Pinterest one-time setup

Telegram lo `/pinterest guide` pampithe ade setup phone lo kanipistundi.

1. Mee Pinterest account ni Business account ga marchandi. Robot login cheyadu.
2. [Pinterest Developers](https://developers.pinterest.com/) lo mee Business account tho app create cheyandi.
3. Mee app access level chudandi. Trial lo created Pins creator ki maatrame kanipinche Sandbox entities avvachu. Public posting kosam production access approval kavali. Read-only production-limited test token saripodu.
4. Official developer flow lo `pins:read`, `pins:write`, `boards:read`, `boards:write` scopes tho access token generate cheyandi. Token ni chat/repo/log lo pettakandi.
5. GitHub repository → Settings → Secrets and variables → Actions → Secrets lo `PINTEREST_ACCESS_TOKEN` pettandi.
6. Mee own board ID ni Actions → Variables lo `PINTEREST_BOARD_ID` ga pettandi. Board name badulu ID kavali.
7. Rendu values + successful Gumroad probe + `/autolist on` unte maatrame Robot checked Pin files ni post chestundi. Local run ki ade environment variable names vadandi. Oka value teesina leda `/autolist off` pampina posting OFF.
8. Rojuki IST max 5 attempts. Robot missing niche Board ni official POST /v5/boards tho create chestundi. Prathi Pack ki 11 checked campaign Pins untayi; verified Pages cover unte Site Pack page ki, lekapothe current listed Gumroad link ki velthundi. Same Pin malli create cheyadu; timeout result unsure aithe automatic retry cheyadu.
9. `401`: token renew cheyandi. `403`: app access/scopes/board ownership check cheyandi. `429`: repati varaku aagandi. Robot exact reason Telegram lo pampisthundi.

Pin success tarvata `/today` posting history lo done ga kanipisthundi. Ads/buying/account settings ni Robot marchadu.

Official reference: [Create boards and Pins](https://developers.pinterest.com/docs/work-with-organic-content-and-users/create-boards-and-pins/).

Official scopes and access: [Authentication](https://developers.pinterest.com/docs/getting-started/set-up-authentication-and-authorization/), [access tiers](https://developers.pinterest.com/docs/key-concepts/access-tiers/), [create board](https://developers.pinterest.com/docs/api/v5/boards-create/).
