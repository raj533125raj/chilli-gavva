"""Telegram plugin: tg_instant.py — /instant status: exactly what is missing for instant answers (CUG-1).

Instant answers need: (1) the Cloudflare token's Workers Scripts:Edit permission (deploy_worker saves
'permission_needed' after a 401/403), (2) the Worker running the latest code, (3) Telegram access and
the private queue on the Worker, (4) webhook mode ON. Read-only: this command never deploys, never
enables the webhook by itself.

P4-B-1: /instant on | off is the owner's switch (OFF by default; OFF = nothing changes). /instant on
turns webhook mode on ONLY when every check passes (same checks as tools/instant_setup_check.py --enable);
otherwise it saves the wish and names what is missing. /instant off turns webhook mode off (Telegram
keeps pending updates). Steps for the owner: docs/INSTANT-REPLY-STEPS.md.
"""
from __future__ import annotations

import os
import re

from tg_menu import owner_reply

COMMANDS = [
    {"cmd": "/instant", "words": ["instant status", "instant answers"],
     "help_en": "What is still missing for instant answers (Cloudflare permission, webhook)",
     "help_te": "Instant answers ki inka em missing o cheptundi (Cloudflare permission, webhook)"},
    {"cmd": "/instant on", "words": ["instant on", "instant off"],
     "help_en": "Instant answers switch: /instant on | off (OFF by default)",
     "help_te": "Instant answers switch: /instant on | off (default OFF)"},
]
_RE = re.compile(r"^\s*(?:/instant(?:@\w+)?(?:\s+(?:status|answers))?|instant\s+(?:status|answers))\s*$", re.IGNORECASE)
_SWITCH_RE = re.compile(r"^\s*/?instant(?:@\w+)?\s+(on|off)\s*$", re.IGNORECASE)
WISH_KEY = "instant_replies_wanted"


def permission(db_path=None, env=None):
    """'yes' | 'no' | 'unknown' | 'no_token' from the saved deploy result (no network)."""
    env = os.environ if env is None else env
    if not env.get("CF_API_TOKEN") or not env.get("CF_ACCOUNT_ID"):
        return "no_token"
    import deploy_worker
    with deploy_worker.connect(db_path) as conn:
        status = deploy_worker.get(conn, "status", None)
    if status == "permission_needed":
        return "no"
    if status in ("latest", "rolled_back"):
        return "yes"            # an upload was accepted (a rollback also needs the permission)
    return "unknown"


def facts(db_path=None, call=None, env=None):
    import always_on
    env = os.environ if env is None else env
    out = {"permission": permission(db_path, env), "worker": bool(env.get("ALWAYS_ON_URL"))}
    checked = None
    if out["worker"]:
        try:
            import importlib.util
            from pathlib import Path
            path = Path(__file__).resolve().parent / "tools" / "instant_setup_check.py"
            spec = importlib.util.spec_from_file_location("instant_setup_check", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            real = call or always_on.call
            replies = []
            checked = module.check(lambda path, *a, **k: replies.append(real(path, *a, **k)) or replies[-1])
            if not any(isinstance(r, dict) for r in replies):
                checked = None          # Worker not reachable: unknown, never "off"
        except Exception:
            checked = None
    out.update(checked or {"latest": None, "queue": None, "enabled": None, "telegram": None})
    return out


def text(f):
    word = {"yes": "yes", "no": "ledu", "unknown": "teliyadu (deploy inka try avvaledu)", "no_token": "CF_API_TOKEN ledu"}
    yn = lambda v: "teliyadu" if v is None else ("yes" if v else "ledu")
    missing = []
    if f["permission"] in ("no", "no_token"):
        missing.append("Cloudflare token ki Workers Scripts:Edit permission ivvandi (docs/INSTANT-TENGLISH.md)")
    if not f["worker"]:
        missing.append("ALWAYS_ON_URL secret ledu (docs/ALWAYS_ON.md)")
    elif f.get("latest") is None:
        missing.append("Worker ippudu reach avvaledu; konchem tarvata /instant malli")
    elif f.get("latest") is False:
        missing.append("Worker lo paata code: permission tarvata next run deploy chestundi")
    elif f.get("telegram") is False or f.get("queue") is False:
        missing.append("Worker lo Telegram/queue check fail: setup check run cheyali")
    elif f.get("enabled") is False:
        missing.append("Webhook OFF: python3.11 tools/instant_setup_check.py --enable (operator)")
    ready = not missing and f.get("enabled") is True
    lines = [f"Instant answers: {'READY ✅' if ready else 'inka ready kaadu'}",
             f"Cloudflare permission: {word[f['permission']]}; Worker latest: {yn(f.get('latest'))}",
             f"Webhook: {'ON' if f.get('enabled') else 'OFF' if f.get('enabled') is False else 'teliyadu'}; "
             f"Telegram/queue: {yn(f.get('telegram') and f.get('queue') if f.get('telegram') is not None else None)}"]
    lines.append("Next: " + (missing[0] if missing else ("emi avasaram ledu." if ready else "/instant malli konchem sepu tarvata.")))
    return "\n".join(lines)


def _state(ctx):
    get, put = ctx.get("state_get"), ctx.get("state_set")
    if get and put:
        return get, put
    import telegram_inbox
    db = ctx.get("db_path")
    return (lambda k, d=None: telegram_inbox.get_state(k, d, db_path=db),
            lambda k, v: telegram_inbox.set_state(k, v, db_path=db))


def wanted(ctx):
    """The owner's switch: True only after /instant on (default OFF)."""
    get, _ = _state(ctx)
    return str(get(WISH_KEY, "0")) == "1"


def switch(on, ctx):
    """Owner /instant on|off. Changes webhook mode only when every check passes; never deploys."""
    import always_on
    _, put = _state(ctx)
    put(WISH_KEY, "1" if on else "0")
    call = ctx.get("instant_call") or always_on.call
    f = facts(ctx.get("db_path"), call)
    if not on:
        if f.get("enabled") is True:
            result = _mode(call, False)
            if not result:
                return ("Instant switch OFF save chesanu, kani Worker confirm cheyaledu.\n"
                        "Next: /instant off konchem sepu tarvata malli.")
        return "Instant answers: OFF ✅ (normal polling).\nNext: emi avasaram ledu."
    if f.get("enabled") is True:
        return "Instant answers: ippatike ON ✅.\nNext: /status pampi chudandi."
    ready = f["permission"] not in ("no", "no_token") and f.get("latest") and f.get("queue") and f.get("telegram")
    if not ready:
        missing = text(f).splitlines()[-1]
        return ("Instant switch ON save chesanu; kani setup inka ready kaadu, mode marchaledu.\n"
                + missing + "\nReady ayyaka /instant on malli pampandi.")
    if not _mode(call, True):
        return "Instant mode confirm kaaledu; mode marchaledu.\nNext: /instant konchem sepu tarvata."
    return "Instant answers: ON ✅ (Telegram -> door bell).\nNext: /status pampi speed chudandi."


def _mode(call, enabled):
    try:
        result = call("/telegram-mode", dict(enabled=enabled))
    except (OSError, ValueError, TypeError):
        return False
    return isinstance(result, dict) and result.get("ok") is True and result.get("enabled") is enabled


@owner_reply
def handle(raw, ctx):
    m = _SWITCH_RE.match(str(raw or ""))
    if not m and not _RE.match(str(raw or "")):
        return None
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if owner and str(ctx.get("chat_id", "")) != owner:
        return None
    if m:
        return {"text": switch(m.group(1).lower() == "on", ctx)}
    return {"text": text(facts(ctx.get("db_path"), ctx.get("instant_call")))}
