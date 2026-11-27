# Pinterest one-time setup

1. Mee Pinterest account ni Business account ga marchandi. Robot login cheyadu.
2. [Pinterest Developers](https://developers.pinterest.com/) lo mee Business account tho app create cheyandi.
3. Mee app access level chudandi. Trial access mee own account/allowed collaborators ki maatrame panicheyochu; broader access kosam Pinterest approval kavali.
4. Official developer flow lo `pins:write`, `boards:read` scopes tho access token generate cheyandi. Token ni chat/repo/log lo pettakandi.
5. GitHub repository → Settings → Secrets and variables → Actions → Secrets lo `PINTEREST_ACCESS_TOKEN` pettandi.
6. Mee own board ID ni Actions → Variables lo `PINTEREST_BOARD_ID` ga pettandi. Board name badulu ID kavali.
7. Rendu values + successful Gumroad probe + `/autolist on` unte maatrame Robot checked Pin files ni post chestundi. Local run ki ade environment variable names vadandi. Oka value teesina leda `/autolist off` pampina posting OFF.
8. Rojuki IST max 5 attempts. Prathi Pin current listed Gumroad Pack link ki velthundi. Same Pin malli create cheyadu; timeout result unsure aithe automatic retry cheyadu.
9. `401`: token renew cheyandi. `403`: app access/scopes/board ownership check cheyandi. `429`: repati varaku aagandi. Robot exact reason Telegram lo pampisthundi.

Pin success tarvata `/today` posting history lo done ga kanipisthundi. Ads/buying/account settings ni Robot marchadu.

Official reference: [Create boards and Pins](https://developers.pinterest.com/docs/work-with-organic-content-and-users/create-boards-and-pins/).
