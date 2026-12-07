# Instant replies groundwork

Owner cheyalsina oka step: existing Cloudflare API token ki **Workers Scripts:Edit** permission ivvandi. Token ikkada paste cheyakandi. Existing token ni Cloudflare > My Profile > API Tokens > Edit token lo marchandi; GitHub secret CF_API_TOKEN existing official deployment path lo untundi. Door bell ki kotha token, Telegram token, KV namespace create cheyalsina pani ledu.

Updated code lead deploy chesaka operator check:

```
python3.11 tools/instant_setup_check.py
```

Ee command GET-only: Worker version, Telegram access, private queue route check chestundi. Secrets print cheyadu. Webhook mode default OFF. Ready ayyaka explicit ga enable cheyadaniki:

```
python3.11 tools/instant_setup_check.py --enable
```

This authenticated operator command is an optional mode choice, not another owner credential step. It refuses enable until the exact Worker version, queue and Telegram access pass. The existing official deploy_worker.py preserves the Worker bindings and cron; it does not silently enable webhooks. There was no local live deployment or enable action.

Enable ayyaka Telegram sends updates straight to /telegram-webhook. A separate derived Telegram secret header authenticates it. Owner chat updates first go into individual private KV queue keys, without an expiry. /status, /today, /listed and /autolist status use the last saved status card; replies show its time. /help and /health use the same safe cache. Edits and callbacks stay available to the real Python inbox. No approval, autolist change or other action is executed from cached text. Queue endpoints require the existing Worker bearer secret; public status never contains queued text.

Python recognizes only the configured Worker webhook URL. Unknown webhooks still stop polling. In webhook mode Python reads the private queue rather than Telegram getUpdates, then runs the existing owner-only command/plugin handlers. Explicit processed update IDs are stored in the private database. The next run acknowledges previously stored receipts, so a failed database save leaves the remote update available. A late-visible lower ID is not discarded by the Telegram polling offset. Only a confirmed cached send suppresses the matching read-only Python reply; an unsuccessful cached send reaches Python normally.

Webhook registration uses max_connections=1 and drop_pending_updates=false. Failed queue writes return an error so Telegram retries. Disabling uses deleteWebhook without dropping updates; accepted Worker entries are retained and Python drains them alongside normal polling. To disable:

```
python3.11 tools/instant_setup_check.py --disable
```

The existing Mac-heartbeat, run-in-progress and monthly budget checks still control GitHub wakeups. Cache replies do not require a new GitHub run. Cron avoids Telegram polling while webhook mode is enabled and continues the normal alarm schedule. The new code is groundwork: no guaranteed two-second action completion is claimed. Cloudflare KV has eventual visibility, so queued commands can wait for another run; external message sends and crashes cannot provide a universal exactly-once guarantee. Status replies use saved facts, not live recomputation.

References: [Telegram setWebhook](https://core.telegram.org/bots/api#setwebhook), [Cloudflare KV list and visibility](https://developers.cloudflare.com/kv/api/list-keys/). No owner secrets were needed for Node and Python tests.
