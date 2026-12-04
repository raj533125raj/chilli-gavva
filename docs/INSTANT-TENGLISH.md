# Fast cached owner replies

Worker ki latest small card pampisthundi. `/status`, `/today`, `/listed`,
`/autolist status`, `/help`, `/health` ki card nunchi reply vasthundi.
Prathi reply lo `(last run HH:MM)` IST time untundi; old card ani kuda chepthundi.

Owner step: optional redeploy ki Cloudflare token lo **Workers Scripts:Edit**
permission kavali. Permission lekapothe ippati setup alage nadusthundi.
Extra secret, webhook, public chat, leda owner switch change avasaram ledu.

The current door bell polls Telegram once per minute. The cached response has
a 1.8-second send timeout after the Worker receives the command, but **pickup
can still take up to a minute**. This does not prove a two-second end-to-end
reply. Adding a webhook would block the existing Python polling inbox and
requires changes outside BIG-19's file ownership. No webhook is installed here.

The existing Mac heartbeat and monthly hard-cap checks also gate the door-bell
peek. While either prevents a peek, the Worker does not send a cached reply;
the normal Mac or next eligible robot run remains the command handler. The
one-minute estimate applies only while the door bell is eligible to poll.

The Worker only answers the configured owner chat. It does not consume updates:
all messages and buttons still follow the existing run path, and a later run
may also send its detailed reply. Repeated peeks reserve one cached response
per update. A missing or invalid card leaves the normal inbox path untouched.
Cards contain allowlisted counts, fixed health/waiting phrases and a run time;
they contain no draft text, product titles, store links or credential values.
