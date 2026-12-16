# Instant replies — owner steps (P4-B-1)

Instant replies ante: Telegram message pampagane door bell (Cloudflare Worker) venatane vintundi.
Default **OFF**. OFF lo unte emi maradu: robot normal ga polling chestundi.

## Owner cheyalsindi (oka sari)
1. Cloudflare > My Profile > API Tokens lo existing token ni Edit cheyandi.
   **Workers Scripts:Edit** permission add cheyandi. Token ni chat lo, file lo paste cheyakandi.
2. Next robot run door bell code ni deploy chestundi (existing official path, deploy_worker.py).
3. Telegram lo `/instant` pampandi: em missing o cheptundi.
4. Anni ready ayyaka Telegram lo `/instant on` pampandi.
   - Anni checks pass aithe matrame mode ON avutundi.
   - Ready kakapothe: switch save chestundi, mode marchadu, em missing o oka line lo cheptundi.
     Ready ayyaka `/instant on` malli pampandi.

## Aapadaniki
- `/instant off` pampandi. Telegram pending messages podavu; robot normal polling ki vastundi.

## Safety
- `/instant on` deploy cheyadu, kotha token adagadu, secrets chupinchadu.
- Cached replies (/status, /today, /listed, /autolist status, /help, /health) saved card nunchi matrame.
  Approve, autolist laanti actions cached text nunchi eppudu run avvavu.
- Operator check (GET-only): `python3.11 tools/instant_setup_check.py`.
- Full details: docs/INSTANT-TENGLISH.md.
