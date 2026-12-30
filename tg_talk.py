"""Telegram plugin: tg_talk.py — CC1-3: talk to the robot in plain Tenglish.

  "ee roju em jarigindi"   -> the daily report          (daily_report.report_text)
  "pending drafts entha"   -> /list                     (telegram_inbox.handle_command)
  "pack 3 files pampu"     -> /files 3                  (tg_files.handle)
  "moodo pack sell chey"   -> /sell 3                   (tg_sell.handle)
  "em cheyali ippudu?"     -> the next thing that needs the owner, with that command's real output

talk_intents.detect() understands the text; this plugin then runs the SAME code the real command
runs and returns its REAL output. There are no canned answers here.

  - Not sure (low confidence)  -> a short question with a 2-button keyboard; each button is a real
    command, so tapping it runs the normal command path.
  - Risky commands (approve / reject / pause / resume) are never run from plain talk: the exact
    command is offered as a button instead.
  - Text starting with "/" is never answered here (built-in and plugin slash commands own it).
  - Hi / menu / help stay with tg_menu.
  - telegram_inbox is imported only inside functions, never at module import time.
  - This plugin has no slash command of its own, so COMMANDS only carries words for the menu.
"""
from __future__ import annotations

from tg_menu import owner_reply

from owner_titles import owner_title

import datetime
import glob
import importlib
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import talk_intents

REPO_ROOT = Path(__file__).resolve().parent

COMMANDS = [
    {
        "cmd": "/talk",
        "words": ["talk", "maatladu", "matladu"],
        "help_en": "Just type in plain Tenglish or English (no slash needed): 'pack 3 files pampu', "
                   "'pending drafts entha', 'em cheyali ippudu?'",
        "help_te": "Slash lekunda mamulu ga type cheyandi: 'pack 3 files pampu', 'pending drafts entha', "
                   "'em cheyali ippudu?'",
    },
]

COMMANDS.append({'cmd':'/forget','words':['forget'], 'help_en':'Clear the short talk memory',
                 'help_te':'Maatala memory clear cheyandi: /forget'})

# Built-in commands answered by telegram_inbox.handle_command(cmd, ids, db_path).
BUILTIN = {"status", "list", "view", "packs", "pack", "marketing", "pipeline", "doctor", "today", "posted",
           "week", "rules", "cubes"}
_SELF = {"tg_talk"}
_plugin_cache: Dict[str, str] = {}


def plugin_for(command_word: str) -> Optional[Any]:
    """The plugin module that owns a slash command (found from each tg_*.py COMMANDS list)."""
    if not _plugin_cache:
        for path in sorted(glob.glob(str(REPO_ROOT / "tg_*.py"))):
            name = os.path.splitext(os.path.basename(path))[0]
            if name in _SELF:
                continue
            try:
                module = importlib.import_module(name)
            except Exception:
                continue
            for entry in getattr(module, "COMMANDS", []) or []:
                command = str(entry.get("cmd", "")).lower()
                if command and hasattr(module, "handle"):
                    _plugin_cache.setdefault(command, name)
    name = _plugin_cache.get(command_word.lower())
    if not name:
        return None
    try:
        return importlib.import_module(name)
    except Exception:
        return None


def _builtin(command: str, ids: List[int], ctx: Dict[str, Any]) -> str:
    import telegram_inbox   # lazy: never at module import time
    return telegram_inbox.handle_command(command, ids, ctx.get("db_path"))


def _text_only(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """ctx copy whose send_text collects text instead of sending (to quote a command's output)."""
    copy = dict(ctx)
    collected: List[str] = []
    copy["send_text"] = lambda text, keyboard=None: collected.append(str(text)) or True
    copy["_collected"] = collected
    return copy


def next_step(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """'Em cheyali ippudu?' — look at the real state and show the first thing that needs the owner."""
    import guardrails
    import auto_approve
    waiting, proposals = auto_approve.split_waiting(ctx.get("db_path"))
    if waiting:
        return {"text": f"Mundu idi cheyandi: {len(waiting)} drafts mee approval kosam wait chestunnayi.\n\n"
                        + _builtin("list", [], ctx)}
    import tg_listnext
    pack = tg_listnext.next_pack(ctx)
    if pack:
        return {'text':f"Product drafts waiting: 0; Proposals waiting: {len(proposals)}\n"
                       f"Pack #{pack['id']} ready; listing fields copy cheyandi.\nNext: /listnext"}
    sell = plugin_for("/sell")
    if sell is not None:
        quiet = _text_only(ctx)
        reply = sell.handle("/sell", quiet) or {}
        text = "\n".join(quiet["_collected"]) or str(reply.get("text", ""))
        if re.search(r"/sell\s+\d+\b", text):  # an actual pack, never the final help instruction
            return {"text": "Approval kosam drafts levu. Ippudu ee packs ni Gumroad lo pettochu:\n\n" + text}
    return {"text": "Approval kosam drafts levu, sell ki ready packs levu. Ee roju posts:\n\n"
                    + _builtin("today", [], ctx)}


# ---- CCA-4: the daily sell card ("Ee roju ammadaniki em cheyali") -----------------------
SELL_CARD_MAX_LINES = 3
_IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def _optional(name: str) -> Optional[Any]:
    """A sibling plugin when it is installed (tg_sell, tg_listed, tg_launch), else None."""
    try:
        return importlib.import_module(name)
    except Exception:
        return None


def sell_card_data(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Real state for the card, read fresh every time:

      to_list  packs that are SELLABLE / ALMOST and not yet listed on Gumroad -> /sell N
      listed   packs already listed (/listed) with their launch day            -> /launch N
      drafts   number of drafts waiting for approval                           -> /list
    """
    import guardrails
    import sell_ready
    ctx = ctx if isinstance(ctx, dict) else {}
    seller, listed_plugin, launcher = _optional("tg_sell"), _optional("tg_listed"), _optional("tg_launch")
    if seller is not None:
        base = seller.products_dir(ctx)
    else:
        base = Path(ctx.get("products_dir") or os.environ.get("CHILLI_PRODUCTS_DIR")
                    or REPO_ROOT / "exported_content" / "products")
    listed_ids: List[int] = []
    if listed_plugin is not None:
        try:
            listed_ids = list(listed_plugin.listed_ids(ctx.get("db_path")))
        except Exception:
            listed_ids = []
    import phone_ready
    view = phone_ready.view(ctx.get('db_path'),base,ctx.get('marketing_dir'),ctx.get('now'))
    allowed = {row[0]: row[3] for row in view['packs']} if view is not None else None
    to_list, listed = [], []
    for number, title, path in sell_ready.find_all_ready_packs(base):
        if number is None or (allowed is not None and number not in allowed):
            continue
        if number in listed_ids:
            status, day = ("not_started", None)
            if launcher is not None:
                try:
                    status, day = launcher.launch_status(number, ctx)
                except Exception:
                    status, day = ("not_started", None)
            listed.append({"id": number, "title": title, "launch": status, "day": day})
            continue
        try:
            marketing = seller.marketing_base(Path(path), ctx) if seller is not None else None
            evaluation = allowed[number] if allowed is not None else sell_ready.evaluate_pack(path, marketing)
        except Exception:
            continue
        if evaluation.get("status") in (sell_ready.STATUS_SELLABLE, sell_ready.STATUS_ALMOST):
            to_list.append({"id": number, "title": evaluation.get("title") or title, "status": evaluation["status"]})
    try:
        drafts = len(__import__("auto_approve").split_waiting(ctx.get("db_path"))[0])
    except Exception:
        drafts = 0
    return {"to_list": to_list, "listed": listed, "drafts": drafts,
            "has_work": bool(to_list or drafts or any(item["launch"] != "done" for item in listed))}


def _card_date(ctx: Dict[str, Any]) -> str:
    now = ctx.get("now") if isinstance(ctx, dict) else None
    if not isinstance(now, datetime.datetime):
        now = datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)
    return now.astimezone(_IST).strftime("%d %b")


def sell_card_text(data: Dict[str, Any], ctx: Optional[Dict[str, Any]] = None) -> str:
    """The short card. Every line is a real pack or a real count with the command to tap."""
    lines = [f"🛒 Ee roju ammadaniki em cheyali ({_card_date(ctx or {})})"]
    to_list, listed, drafts = data["to_list"], data["listed"], data["drafts"]
    import gumroad_autolist
    if ctx and gumroad_autolist.enabled(ctx.get('db_path')):
        return '\n'.join(lines+[
            f"Robot list chesindi: {gumroad_autolist.listed_today(ctx.get('db_path'),ctx.get('now'))} (ee roju, max 2)",
            f'Unlisted ready Packs: {len(to_list)}; Listed: {len(listed)}; Drafts waiting: {drafts}',
            'Probe + SELLABLE + buyer check guards tho next run lo list chestanu.',
            'Undo: /unlist N; aapadaniki /autolist off.', 'Next: /autolist status'])
    if to_list:
        lines.append("Mundu /listnext pampandi — next Pack fields copy cheyandi.")
        lines.append(f"1. Gumroad lo pettali — {len(to_list)} pack(s) ready, inka list cheyaledu:")
        for item in to_list[:SELL_CARD_MAX_LINES]:
            mark = "🟢" if item["status"] == "SELLABLE" else "🟡"
            lines.append(f"   {mark} /sell {item['id']} — {owner_title(item)}")
        if len(to_list) > SELL_CARD_MAX_LINES:
            lines.append(f"   ... inko {len(to_list) - SELL_CARD_MAX_LINES} (/sell)")
    else:
        lines.append("1. Gumroad lo pettadaniki kotha ready pack ledu.")
    running = [item for item in listed if item["launch"] == "running"]
    waiting = [item for item in listed if item["launch"] == "not_started"]
    done = [item for item in listed if item["launch"] == "done"]
    if running or waiting:
        lines.append(f"2. Listed packs — ee roju post ({len(running) + len(waiting)}):")
        for item in (running + waiting)[:SELL_CARD_MAX_LINES]:
            state = f"Day {item['day']}/7" if item["launch"] == "running" else "launch plan start cheyandi"
            lines.append(f"   📌 /launch {item['id']} — {owner_title(item)} ({state})")
    elif listed:
        lines.append(f"2. Listed packs: {len(done)} (launch week aipoyindi) — roju post kosam /today.")
    else:
        lines.append("2. Listed packs inka levu. Gumroad lo pettaka: /listed N <link>.")
    lines.append(f"3. Drafts waiting: {drafts} — /list" if drafts else "3. Drafts waiting: 0.")
    lines += ["Probe OK + /autolist on: Robot list chestundi; /unlist N.",
              "Next: /listnext pampandi; next Pack fields copy cheyandi." if to_list else
              "Next: /today pampandi; ee roju pani chudandi."]
    return "\n".join(lines)


def sell_card(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """The card as a plugin reply, with one-tap buttons for the first few commands."""
    data = sell_card_data(ctx)
    text = sell_card_text(data, ctx)
    buttons = (["/listnext"] if data["to_list"] else []) + [f"/sell {item['id']}" for item in data["to_list"][:2]]
    buttons += [f"/launch {item['id']}" for item in data["listed"] if item["launch"] != "done"][:3]
    if data["drafts"]:
        buttons.append("/list")
    send_text = ctx.get("send_text") if isinstance(ctx, dict) else None
    if buttons and callable(send_text):
        send_text(text, keyboard=[buttons[row:row + 3] for row in range(0, len(buttons), 3)])
        return {"handled": True}
    return {"text": text}


def run_command(command: str, ctx: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Run one understood command with the real code behind it and return its real reply."""
    if command == "daily":
        import daily_report
        return {"text": daily_report.report_text(db_path=ctx.get("db_path"))}
    if command == "next":
        return next_step(ctx)
    if command == "sellcard":
        return sell_card(ctx)
    word, _, rest = command.partition(" ")
    name = word.lstrip("/").lower()
    ids = [int(number) for number in re.findall(r"\d+", rest)]
    if name in BUILTIN:
        return {"text": _builtin(name, ids, ctx)}
    module = plugin_for(word)
    if module is None:
        return None
    reply = module.handle(command, ctx)
    if isinstance(reply, str):
        reply = {"text": reply}
    return reply if isinstance(reply, dict) else None


def suggestion_reply(found: Dict[str, Any], ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Two real commands as buttons; nothing is run until the owner taps one."""
    options = talk_intents.suggestions(found)
    if found.get("risky"):
        lead = "Idi pedda action, nenu mamulu maatala tho cheyanu. Kavalante ee command tap cheyandi:"
    else:
        lead = "Meeru adigindi idena? Okati tap cheyandi:"
    lines = [lead] + [f"{index}. {option['command']} — {option['help']}" for index, option in enumerate(options, 1)]
    text = "\n".join(lines)
    keyboard = [[option["command"]] for option in options]
    send_text = ctx.get("send_text")
    if callable(send_text):
        send_text(text, keyboard=keyboard)
        return {"handled": True}
    return {"text": text, "keyboard": keyboard}


EXAMPLES = ["ee roju ammadaniki em cheyali", "ee roju em jarigindi", "pending drafts entha", "pack 3 files pampu", "moodo pack sell chey",
            "ee roju sales entha", "robot ela undi", "em cheyali ippudu?"]


def examples_text() -> str:
    """/talk: example sentences with the command each one runs (worked out live by talk_intents)."""
    lines = ["Slash lekunda mamulu ga type cheyandi. ila:"]
    for phrase in EXAMPLES:
        found = talk_intents.detect(phrase)
        target = {"daily": "ee roju report", "next": "ippudu cheyalsina pani", "sellcard": "ee roju sell card"}.get(
            found["command"], found["command"]) if found else "?"
        lines.append(f"• {phrase}  ->  {target}")
    lines.append("Ardam kakapothe rendu buttons chupistanu; okati tap cheyandi.")
    return "\n".join(lines)


@owner_reply
def handle(text: str, ctx: dict) -> Optional[dict]:
    """Standard Telegram plugin entry point."""
    if not isinstance(text, str):
        return None
    if re.fullmatch(r'pack\s+\d+\s+list\s+chey',text.strip(),re.I):
        import tg_autolist
        return tg_autolist.handle(text,ctx)
    if re.fullmatch(r'/?forget(?:@\w+)?', text.strip(), re.I):
        if not os.environ.get('TELEGRAM_CHAT_ID') or str(ctx.get('chat_id')) != os.environ['TELEGRAM_CHAT_ID']:
            return None
        import owner_talk
        owner_talk.memory(ctx, clear=True)
        return {'text':'Maatala memory clear chesanu.\nNext: /talk'}
    if re.fullmatch(r'ee\s+roju\s+em\s+cheyali\??',text.strip(),re.I):
        return next_step(ctx)
    if re.fullmatch(r"/talk(?:@\w+)?|talk|maatladu|matladu", text.strip(), re.IGNORECASE):
        return {"text": examples_text()}
    if text.strip().startswith("/"):
        return None
    import owner_talk
    if talk_intents.refuses(text):
        return {'text': talk_intents.refusal_text(text)}
    detected = talk_intents.detect(text)
    if detected and detected.get('risky'):
        return suggestion_reply(detected, ctx)
    hint = owner_talk.action_hint(text)
    if hint is not None:
        return hint
    found = talk_intents.detect(text)
    if found is None:
        return None
    ctx = ctx if isinstance(ctx, dict) else {}
    if not talk_intents.should_run(found):
        return suggestion_reply(found, ctx)
    try:
        reply = run_command(found["command"], ctx)
    except Exception as error:
        return {"text": f"'{found['command']}' run chesetappudu problem vachindi ({type(error).__name__}). "
                        "/doctor tho chudandi."}
    if not reply or not (reply.get("handled") or str(reply.get("text", "")).strip()):
        return suggestion_reply(found, ctx)
    return reply
