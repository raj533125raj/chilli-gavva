"""Telegram plugin: tg_memes.py — the owner's meme channel (CUC-1). Logic lives in meme_channel.py.

  photo + caption /meme      keep this meme (forwarded memes too); any photo when memes mode is ON
  /memes status              channel, today's posts / daily limit, waiting memes, store size
  /memes on | off            posting on/off (intake keeps working)
  /memes mode on | off       every photo the owner sends goes to the memes (no caption needed)
  /meme                      then forward memes: photos in the next 10 min are saved (P4-D-1)
  /meme stats                posted today / 7 days / all, waiting, failed
  /memes limit N             memes per day (1-5, default 3)
  /memes coach               followers, what people liked, the best part of the day
  /memes release             the ones the AI held back may go too
  /memechannel @name | off   the owner's own meme channel (bot must be admin there)
"""
from __future__ import annotations

import os
import re
import shutil
import tempfile

from tg_menu import owner_reply

PRIORITY = 5      # a photo while memes mode is ON must reach this plugin before the photo brain
COMMANDS = [
    {"cmd": "/meme", "words": [], "help_en": "Photo with caption /meme = save for the meme channel",
     "help_te": "Photo ki caption /meme petti pampithe meme channel ki save chestanu"},
    {"cmd": "/memes", "words": ["memes status", "memes off", "memes on", "meme stats"],
     "help_en": "Meme channel: status | on | off | mode on/off | limit N",
     "help_te": "Meme channel: status | on | off | mode on/off | limit N"},
    {"cmd": "/memechannel", "words": ["memechannel"], "help_en": "Set the owner's meme channel: /memechannel @name",
     "help_te": "Meme channel set: /memechannel @name leda off"},
]

_MEME = re.compile(r"^\s*/meme(?:@\w+)?\s*$", re.IGNORECASE)
_STATS = re.compile(r"^\s*/?memes?(?:@\w+)?\s+stats\s*$", re.IGNORECASE)
_MEMES = re.compile(r"^\s*/?memes(?:@\w+)?(?:\s+(status|on|off|release|coach|mode\s+on|mode\s+off|limit\s+\d+))?\s*$", re.IGNORECASE)
_CHANNEL = re.compile(r"^\s*/?memechannel(?:@\w+)?(?:\s+(\S+))?\s*$", re.IGNORECASE)


def _owner(ctx):
    owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    return not owner or str(ctx.get("chat_id", "")) == owner


def _image_item(message):
    """(file_id, size) of the image in the owner's message, or None."""
    photos = message.get("photo") or []
    if photos:
        best = max(photos, key=lambda p: (int(p.get("file_size") or 0), int(p.get("width") or 0)))
        return best.get("file_id"), int(best.get("file_size") or 0)
    doc = message.get("document") or {}
    if str(doc.get("mime_type", "")).startswith("image/"):
        return doc.get("file_id"), int(doc.get("file_size") or 0)
    return None


def _take_image(message, ctx):
    import meme_channel
    item = _image_item(message)
    if not item or not item[0]:
        return "not_image"
    file_id, size = item
    if size > meme_channel.MAX_IMAGE_BYTES:
        return "too_big"
    tmp = tempfile.mkdtemp(prefix="chilli-meme-")
    try:
        path = os.path.join(tmp, "meme")
        if not ctx["download_file"](file_id, path, max_bytes=meme_channel.MAX_IMAGE_BYTES):
            return "download_failed"
        with open(path, "rb") as f:
            data = f.read()
        return meme_channel.add(data, ctx.get("db_path"), ctx.get("products_dir"), ctx.get("now"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@owner_reply
def handle(text, ctx):
    import meme_channel
    raw = str(text or "").strip()
    message = ctx.get("message") or {}
    db = ctx.get("db_path")
    has_image = _image_item(message) is not None
    if has_image and (_MEME.match(raw) or (not raw and (meme_channel.get("mode", False, db)
                                                       or meme_channel.armed(db, ctx.get("now"))))):
        if not _owner(ctx):
            return {"text": "Memes owner chat lo matrame."}
        if message.get("photo"):
            import meme_store
            return meme_store.quiet_reply(meme_store.keep(max(message["photo"], key=lambda p: int(p.get("width") or 0)), db, ctx.get("now")), db)
        result = _take_image(message, ctx)
        return {"text": meme_channel.add_reply(result, db) + "\nNext: /memes status chudandi."}
    if has_image:
        return None
    if _STATS.match(raw):
        if not _owner(ctx) or (not raw.startswith("/") and not raw.lower().startswith(("meme stats", "memes stats"))):
            return None
        return {"text": meme_channel.stats_text(db, ctx.get("now"))}
    if _MEME.match(raw):
        if not _owner(ctx):
            return None
        meme_channel.arm(db, ctx.get("now"))
        return {"text": f"Sare; ippudu {meme_channel.ARM_MINUTES} min lo pampina/forward chesina photos memes ki save chestanu.\n"
                        "Leda photo ki caption /meme petti pampandi.\nNext: /meme stats chudandi."}
    m = _CHANNEL.match(raw)
    if m:
        if not _owner(ctx):
            return None
        value = (m.group(1) or "").strip()
        if value.lower() == "off":
            meme_channel.put("channel", "", db)
            return {"text": "Meme channel teesesanu; posts aagayi.\nNext: /memechannel @name"}
        if not meme_channel.USERNAME.fullmatch(value):
            return {"text": "Mee meme channel @name ivvandi; bot ni aa channel lo admin cheyandi.\nNext: /memechannel @name"}
        meme_channel.put("channel", value.lower(), db)
        return {"text": f"Meme channel {value.lower()} ✅ rojuki max {meme_channel.per_day(db)} memes, quiet hours lo kaadu.\n"
                        "Next: photo ki caption /meme petti pampandi."}
    m = _MEMES.match(raw)
    if not m or (not raw.startswith("/") and not m.group(1)):
        return None
    if not _owner(ctx):
        return None
    action = " ".join((m.group(1) or "status").lower().split())
    if action in ("on", "off"):
        meme_channel.put("on", action == "on", db)
    elif action == "coach":
        import meme_coach
        return {"text": meme_coach.text(db, ctx.get("now"))}
    elif action == "release":
        import meme_store
        meme_store.release(db)
    elif action.startswith("mode"):
        meme_channel.put("mode", action.endswith("on"), db)
    elif action.startswith("limit"):
        n = int(action.split()[1])
        meme_channel.put("per_day", max(1, min(meme_channel.MAX_PER_DAY, n)), db)
    return {"text": meme_channel.status_text(db, ctx.get("now"))}
