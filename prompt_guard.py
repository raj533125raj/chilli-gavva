"""Prompt guard for outside web/file text before it enters an AI prompt.

Wraps untrusted text as DATA, strips hidden HTML, removes instruction-injection
lines, and records one private log row when anything is removed. Never sends
anything anywhere. Standard library only.
"""
from __future__ import annotations

import base64
import binascii
import datetime
import os
import re
import sqlite3

DATA_START = "<<<UNTRUSTED_DATA_START>>>"
DATA_END = "<<<UNTRUSTED_DATA_END>>>"

_ZERO_WIDTH = re.compile(r"[\u200b\u200c\u200d\u200e\u200f\u2060\ufeff]")
_HTML_BLOCK = re.compile(r"(?is)<(script|style)\b.*?</\1\s*>")
_HTML_COMMENT = re.compile(r"(?s)<!--.*?-->")
# Instruction patterns listed by KILO-BIG-3 spec + common command/key exfil forms.
_INSTRUCTION_PATTERNS = [
    re.compile(r"ignore\s+(?:previous|above|all|prior|earlier)\b", re.I),
    re.compile(r"\byou\s+are\s+now\b", re.I),
    re.compile(r"\b(?:send|reveal|exfiltrate|leak|print|show)\b[^\n]{0,80}\b(?:token|key|password|secret|credential)\b", re.I),
    re.compile(r"\brun\s+this\s+command\b", re.I),
    re.compile(r"\bcurl\b", re.I),
    re.compile(r"\bgit\s+push\b", re.I),
]
_BASE64_BLOB = re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{48,}={0,2}(?![A-Za-z0-9+/=])")


def _is_base64_blob(token: str) -> bool:
    if len(token) < 48 or len(token) % 4 == 1:
        return False
    if not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", token):
        return False
    # Avoid flagging normal long words/IDs by requiring base64 shape and decode validity.
    try:
        decoded = base64.b64decode(token, validate=True)
    except (binascii.Error, ValueError):
        return False
    if len(decoded) < 24:
        return False
    printable = sum(1 for b in decoded if 32 <= b <= 126 or b in (9, 10, 13))
    ratio = printable / max(1, len(decoded))
    # Typical base64 blobs have padding, +/ chars, digits, or decode to mostly non-text bytes.
    has_markers = ("=" in token) or ("+" in token) or ("/" in token) or any(c.isdigit() for c in token)
    mixed_case = any(c.isupper() for c in token) and any(c.islower() for c in token)
    if ratio < 0.95:
        return True
    # Even printable-looking payloads are suspicious when they look like base64 blobs.
    return has_markers and mixed_case


def _private_log(db_path: str | None, source: str, removed: list[str]) -> None:
    if not removed or not db_path:
        return
    try:
        conn = sqlite3.connect(db_path)
        conn.execute(
            """CREATE TABLE IF NOT EXISTS prompt_guard_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT, source TEXT, removed_count INTEGER, reasons TEXT
            )"""
        )
        conn.execute(
            "INSERT INTO prompt_guard_log (ts, source, removed_count, reasons) VALUES (?,?,?,?)",
            (
                datetime.datetime.now(datetime.timezone.utc).isoformat(),
                str(source or "unknown")[:200],
                len(removed),
                " | ".join(removed[:12])[:1000],
            ),
        )
        conn.commit()
        conn.close()
    except Exception:
        # Private guard logging must never break the caller.
        return


def _strip_hidden_html(text: str) -> tuple[str, list[str]]:
    reasons = []
    new_text, n = _HTML_BLOCK.subn("", text)
    if n:
        reasons.append(f"hidden_html_block:{n}")
    new_text, n = _HTML_COMMENT.subn("", new_text)
    if n:
        reasons.append(f"html_comment:{n}")
    new_text, n = _ZERO_WIDTH.subn("", new_text)
    if n:
        reasons.append(f"zero_width:{n}")
    return new_text, reasons


def _remove_dangerous_lines(text: str) -> tuple[str, list[str]]:
    reasons = []
    kept = []
    for line in text.splitlines():
        line_reasons = []
        for pat in _INSTRUCTION_PATTERNS:
            if pat.search(line):
                line_reasons.append(f"instruction:{pat.pattern[:40]}")
                break
        if not line_reasons:
            # Base64 blob removal - remove the blob tokens; drop line if it becomes empty.
            blobs = [tok for tok in _BASE64_BLOB.findall(line) if _is_base64_blob(tok)]
            if blobs:
                cleaned = line
                for tok in blobs:
                    cleaned = cleaned.replace(tok, "")
                line_reasons.append(f"base64_blob:{len(blobs)}")
                cleaned = cleaned.strip()
                if cleaned:
                    kept.append(cleaned)
                reasons.extend(line_reasons)
                continue
        if line_reasons:
            reasons.extend(line_reasons)
            continue
        kept.append(line)
    return "\n".join(kept), reasons


def sanitize_untrusted_text(text, source: str = "unknown", db_path: str | None = None) -> str:
    """Clean untrusted web/file text. Returns original object for non-strings."""
    if not isinstance(text, str):
        return text
    original = text
    cleaned, reasons = _strip_hidden_html(original)
    cleaned, line_reasons = _remove_dangerous_lines(cleaned)
    reasons.extend(line_reasons)
    if reasons:
        _private_log(db_path, source, reasons)
    return cleaned


def wrap_as_data(text: str) -> str:
    """Wrap text in clear DATA markers."""
    if not isinstance(text, str):
        text = str(text)
    return f"{DATA_START}\n{text}\n{DATA_END}"


def guard_untrusted_text(text, source: str = "unknown", db_path: str | None = None, wrap: bool = True) -> str:
    """Sanitize and optionally wrap untrusted text as DATA.

    Normal clean text keeps its content unchanged; wrapping adds clear markers.
    """
    cleaned = sanitize_untrusted_text(text, source=source, db_path=db_path)
    if not isinstance(cleaned, str):
        return cleaned
    return wrap_as_data(cleaned) if wrap else cleaned


def looks_suspicious(text: str) -> bool:
    if not isinstance(text, str) or not text:
        return False
    _, reasons = _strip_hidden_html(text)
    if reasons:
        return True
    _, reasons = _remove_dangerous_lines(text)
    return bool(reasons)
