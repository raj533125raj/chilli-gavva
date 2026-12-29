"""secret_guard.py — stop secrets and private data from being saved to the repository.

Finds: API keys and tokens (Groq, Google, GitHub, OpenRouter/OpenAI, Telegram bot, Cloudflare-style),
private keys, password-like settings, Telegram chat ids, and personal email addresses. It looks inside
normal files, the rows of SQLite databases (agent_data.db), zip files (also a zip in a zip), packed text, pictures and
PDF pages, file names, and in text that is cut in pieces, coded (base64, hexadecimal, % codes) or written backwards.

When the real secrets are available as environment variables (in the cloud run), it also looks for their
EXACT values, which catches a private chat id or a token in any shape. Values are only compared in memory.

It NEVER prints a secret: only the file (or database table), the line, and the kind of secret.

Usage:
    python3 secret_guard.py                 # scan the whole repository (exit 1 if anything is found)
    python3 secret_guard.py --save          # scan only what "Save state" commits
    python3 secret_guard.py path1 path2     # scan given files or folders
Known test-only fake values are listed by file and kind in .secret_guard_allow.
"""
import base64
import fnmatch
import html
import io
import json
import os
import re
import sqlite3
import sys
import zipfile
import zlib
from state_paths import is_private_state
from urllib.parse import quote, quote_plus, unquote

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ALLOW_FILE = os.path.join(BASE_DIR, ".secret_guard_allow")
SAVE_PATHS = ["agent_data.db", "web/data/status.json", "exported_content", ".scheduler_locks"]
# products.tar.gz.enc.parts = the encrypted products archive cut into parts (random bytes, like .enc; run #1016).
SKIP_DIRS = {".jobs", ".git", "__pycache__", "node_modules", ".venv", "venv", "products.tar.gz.enc.parts"}
# .enc = the encrypted database (random bytes; the plaintext copy is scanned before it is encrypted).
# Read by listing_builder.py.
ZIP_EXT = (".zip", ".xlsx", ".docx", ".pptx")
SECRET_ENV = ("GROQ_API_KEY", "GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_AUTOFIX_KEY", "OPENROUTER_API_KEY", "CF_API_TOKEN", "CF_ACCOUNT_ID",
              "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "GITHUB_TOKEN", "GITHUB_MODELS_TOKEN", "ALWAYS_ON_SECRET",
              "ALWAYS_ON_URL", "FREELLMAPI_KEY", "WORKER_SECRET", "NVIDIA_API_KEY", "DB_KEY",
              "CONTROL_SIGNING_KEY", "CF_KV_NAMESPACE_ID", "GUMROAD_ACCESS_TOKEN",
              "PINTEREST_ACCESS_TOKEN", "PINTEREST_BOARD_ID")

PATTERNS = [
    ("NVIDIA API key", re.compile(r"\bnvapi-[A-Za-z0-9_-]{20,}\b")),
    ("Groq API key", re.compile(r"gsk_[A-Za-z0-9]{20,}")),
    ("Google API key", re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("OpenRouter/OpenAI key", re.compile(r"\bsk-(?:or-v1-)?[A-Za-z0-9\-]{32,}")),
    ("Telegram bot token", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_\-]{30,}\b")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Amazon key", re.compile(r"\bAKIA[A-Z0-9]{16}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[0-9]{8,}-[A-Za-z0-9-]{16,}")),
    ("Google client secret", re.compile(r"\bGOCSPX-[A-Za-z0-9_-]{24,}")),
    ("GitLab token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("Pinterest token", re.compile(r"\bpina_[A-Za-z0-9_-]{40,}")),
    ("password or secret setting", re.compile(
        r"(?i)\b(?:password|passwd|api[_-]?key|secret|token)\b[\"']?\s*[:=]\s*[\"']([^\"'\s]{12,})[\"']")),
    ("Telegram chat id", re.compile(r"(?i)\b(?:chat_id|telegram_chat_id)\b[\"']?\s*[:=]\s*[\"']?-?\d{6,}")),
]
EMAIL = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
SAFE_EMAIL = re.compile(r"(?i)(noreply|no-reply|example\.(com|org)|\.invalid$|@test\.|@localhost|"
                        r"users\.noreply\.github\.com|@anthropic\.com$|@email\.com$|@domain\.com$|@x$|@t$|"
                        r"@chilligavva\.local$)")  # calendar event UIDs (post-...@chilligavva.local), not people


def scrub_text(text, replacement="[hidden]", env=None):
    """Shared scrubber for diagnostics, stored text and provider prompts. Never logs values."""
    env = os.environ if env is None else env
    out = str(text) if text is not None else ""
    values = set()
    for name, value in env.items():
        if value and (name in SECRET_ENV or re.search(
                r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|ACCOUNT|NAMESPACE|CHAT_ID", name, re.I)):
            # Also cover URL-encoded credentials in request errors.
            values.update((value, quote(value, safe=""), quote_plus(value, safe="")))
    out = re.sub(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
                 replacement, out, flags=re.S)
    # Remove arbitrary query keys as well as recognizable provider key formats.
    out = re.sub(r"(?i)((?:[?&]|&amp;)(?:key|api[_-]?key|token|access_token)=)[^\s&#\"'<>\\]+",
                 lambda m: m.group(1) + replacement, out)
    for kind, rx in PATTERNS:
        if kind == "password or secret setting":
            # Preserve quotes and field names when the diagnostic itself contains JSON.
            out = rx.sub(lambda m: m.group(0)[:m.start(1) - m.start()] + replacement
                         + m.group(0)[m.end(1) - m.start():], out)
        elif kind == "Telegram chat id":
            out = rx.sub(lambda m: re.sub(r"-?\d{6,}", replacement, m.group(0)), out)
        else:
            out = rx.sub(replacement, out)
    # Include shortened key-shaped values used by provider errors and existing prompt scrubbing.
    out = re.sub(r"gsk_[A-Za-z0-9]{10,}|AIza[0-9A-Za-z_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}"
                 r"|github_pat_[A-Za-z0-9_]{20,}|sk-or-[A-Za-z0-9-]{10,}"
                 r"|\b\d{6,12}:[A-Za-z0-9_-]{30,}\b", replacement, out)
    out = re.sub(r"(?i)(\bAuthorization\s*[:=]\s*(?:Bearer|Basic)\s+)[^\s\"'<>]+",
                 lambda m: m.group(1) + replacement, out)
    # Recognize full tokens first: replacing a chat ID embedded in a bot token beforehand
    # would leave an unrecognizable credential suffix behind.
    for value in sorted(values, key=len, reverse=True):
        out = out.replace(value, replacement)
    return EMAIL.sub(lambda m: m.group(0) if SAFE_EMAIL.search(m.group(0)) else "name@example.com", out)


def scrub_data(value):
    """Scrub every text field in a status document without damaging JSON or numeric counters."""
    if isinstance(value, str):
        return scrub_text(value)
    if isinstance(value, dict):
        return {scrub_text(k) if isinstance(k, str) else k: scrub_data(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub_data(v) for v in value]
    return value


def scrub_stored_text(value):
    """Preserve structured JSON stored in SQLite TEXT columns."""
    if value.lstrip().startswith(("{", "[")):
        try:
            data = json.loads(value)
            clean = scrub_data(data)
            return json.dumps(clean, ensure_ascii=False) if clean != data else value
        except ValueError:
            pass
    return scrub_text(value)


def clean_ai_text(text):
    """Make AI-written text safe to store: sample emails become name@example.com and anything shaped like
    a key, token or private key is removed. Used on every AI answer before it is saved."""
    if not text:
        return text
    return scrub_text(text, replacement="[removed]")


def _env_secrets():
    out = []
    for name in SECRET_ENV:
        value = os.environ.get(name, "").strip()
        if len(value) >= 6:
            out.append((f"exact value of {name}", value))
    return out


def scan_text(text, env_secrets=None):
    """Return [(kind, line_no)] for one text. No values."""
    found = []
    env_secrets = _env_secrets() if env_secrets is None else env_secrets
    # Whatever is found in one line is also found in the whole text, so most files need no look at each line.
    patterns = [(kind, rx) for kind, rx in PATTERNS if rx.search(text)]
    env_secrets = [(kind, value) for kind, value in env_secrets if value in text]
    email = "@" in text
    if not (patterns or env_secrets or email):
        return found
    for no, line in enumerate(text.splitlines(), 1):
        for kind, rx in patterns:
            matches = list(rx.finditer(line))
            if kind == "password or secret setting":
                matches = [match for match in matches
                           if not re.fullmatch(r"\{env:[A-Z][A-Z0-9_]*\}", match.group(1))]
            if matches:
                found.append((kind, no))
        for m in EMAIL.finditer(line) if email and "@" in line else ():
            if not SAFE_EMAIL.search(m.group(0)):
                found.append(("personal email", no))
                break
        for kind, value in env_secrets:
            if re.search(r"(?<![0-9A-Za-z])" + re.escape(value) + r"(?![0-9A-Za-z])", line):
                found.append((kind, no))
    return found


# ---- Y5-H-3: the same keys in a wrapping (before: 42 of 300 made-up secrets in 20 forms were found) ----------------
# Only shapes that nothing else has, plus the exact values: words like "token" or an e-mail address count in plain text alone.
SHAPES = [(kind, rx) for kind, rx in PATTERNS if kind not in ("password or secret setting", "Telegram chat id", "private key")]
# Each shape has a beginning that a plain search finds quickly.
STARTS = tuple("nvapi- gsk_ AIza ghp_ gho_ ghu_ ghs_ ghr_ github_pat_ sk- :AA AKIA xoxa- xoxb- xoxp- xoxr- xoxs- GOCSPX- glpat- pina_".split())
GLUE = re.compile(r"""["']\s*(?:[+,\\.]\s*|\\?\n\s*)?["']""")
BASE64 = re.compile(r"[A-Za-z0-9+/_-]{24,}(?:\r?\n[A-Za-z0-9+/_-]{4,})*={0,2}")
HEX = re.compile(r"(?:[0-9a-fA-F]{2}){20,}")
LARGEST, DEEPEST = 60_000_000, 4


def _shapes(text, env_secrets):
    """Kinds of the unmistakable secrets in a text; quick, without line numbers."""
    found = {kind for kind, rx in SHAPES if rx.search(text)} if any(start in text for start in STARTS) else set()
    for kind, value in env_secrets:
        # A chat id is a plain number: inside packed or joined text only longer values count.
        if len(value) >= 16 and value in text:
            found.add(kind)
    return found


def _printable(data):
    text = data.decode("latin-1")
    return text if text and sum(" " <= c <= "~" or c in "\r\n\t" for c in text) >= .95 * len(text) else ""


def _unwrapped(text):
    """The text in other readings: pieces put together, codes read, backwards."""
    if '"' in text or "'" in text:
        yield GLUE.sub("", text)
    if "%" in text and re.search(r"(?:%[0-9A-Fa-f]{2}){8,}|%3A", text):
        yield unquote(text)
    if "\\u00" in text or "\\x" in text:
        yield re.sub(r"\\(?:u00|x)([0-9a-fA-F]{2})", lambda m: chr(int(m[1], 16)), text)
    if "&#" in text:
        yield html.unescape(text)
    if any(start[::-1] in text for start in STARTS):
        yield text[::-1]
    for match in HEX.finditer(text):
        yield _printable(bytes.fromhex(match[0]))
    for match in BASE64.finditer(text):
        coded = re.sub(r"\s", "", match[0]).rstrip("=").translate({45: 43, 95: 47})
        try:
            yield _printable(base64.b64decode(coded[:len(coded) - (len(coded) % 4 == 1)] + "=" * (-len(coded) % 4)))
        except ValueError:
            continue


def scan_wrapped(text, env_secrets):
    """{kind} of secrets that only show when a wrapping is taken off."""
    found = set()
    for reading in _unwrapped(text):
        if reading:
            found |= _shapes(reading, env_secrets)
    backwards = [(kind, value[::-1]) for kind, value in env_secrets]
    return found | {kind for kind, value in backwards if len(value) >= 16 and value in text}


def _decoded(data):
    """Text of any file; Windows files with two bytes a letter are read as such."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "ignore")
    return data.decode("utf-8", "ignore")


def scan_bytes(name, data, env_secrets, depth=0):
    """[(kind, where)] inside a picture, PDF, packed file or bundle."""
    found, lower = set(), name.lower()
    if depth > DEEPEST or len(data) > LARGEST:
        return []
    if data[:2] == b"\x1f\x8b":
        try:
            inner = zlib.decompressobj(31).decompress(data, LARGEST)
            return scan_bytes(re.sub(r"\.gz$", "", name), inner, env_secrets, depth + 1)
        except zlib.error:
            return []
    if data[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as bundle:
                for entry in bundle.infolist():
                    if entry.file_size <= LARGEST:
                        found |= {(kind, f"{entry.filename} {where}".strip()) for kind, where in scan_bytes(entry.filename, bundle.read(entry), env_secrets, depth + 1)}
        except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, zlib.error):
            pass
        return sorted(found)
    picture = data[:4] in (b"\x89PNG", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1", b"GIF8", b"RIFF", b"%PDF") or b"\0" in data[:4000] and data[:2] not in (b"\xff\xfe", b"\xfe\xff")
    if not picture:
        text = _decoded(data)
        lines = [(kind, f"line {no}") for kind, no in scan_text(text, env_secrets)]
        return lines or [(kind, "wrapped") for kind in sorted(scan_wrapped(text, env_secrets))]
    if any(start.encode() in data for start in STARTS) or any(value.encode() in data for _kind, value in env_secrets if len(value) >= 16):
        # In the noise of a picture a short beginning can stand by chance; only long printable runs are text.
        runs = "\n".join(run.decode("ascii") for run in re.findall(rb"[ -~]{20,}", data))
        found |= {(kind, "inside") for kind in _shapes(runs, env_secrets)}
    if data[:4] == b"%PDF":
        for part in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
            if part[1][:1] == b"x":
                try:
                    page = zlib.decompressobj().decompress(part[1], 5_000_000)
                except zlib.error:
                    continue
                if any(start.encode() in page for start in STARTS) or any(value.encode() in page for _kind, value in env_secrets if len(value) >= 16):
                    found |= {(kind, "inside") for kind in _shapes(page.decode("latin-1"), env_secrets)}
    return sorted(found)


def _scan_db(path, env_secrets):
    found = []
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        for table in tables:
            for row_no, row in enumerate(conn.execute(f'SELECT * FROM "{table}"'), 1):
                text = "\n".join(str(v) for v in row if isinstance(v, (str, int)))
                kinds = {kind for kind, _ in scan_text(text, env_secrets)} or scan_wrapped(text, env_secrets)
                for value in row:
                    if isinstance(value, bytes):
                        kinds |= {kind for kind, _ in scan_bytes("", value, env_secrets)}
                for kind in sorted(kinds):
                    found.append((kind, f"table {table}, row {row_no}"))
        conn.close()
    except sqlite3.Error:
        found.append(("unreadable database", "-"))
    return found


def scan_file(path, env_secrets=None):
    """Return [(kind, where)] for one file."""
    env_secrets = _env_secrets() if env_secrets is None else env_secrets
    if _opaque_state(path):
        return []
    lower = path.lower()
    # The name itself is public too.
    named = [(kind, "name") for kind in sorted(_shapes(os.path.basename(path), env_secrets))]
    if lower.endswith(".enc"):
        return named
    if lower.endswith(".db") or lower.endswith(".sqlite"):
        return named + _scan_db(path, env_secrets)
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return named
    return named + scan_bytes("", data, env_secrets)


def _opaque_state(path):
    # Ciphertext and pointer metadata are not text. Plaintext DB/status/locks
    # remain scanned before encryption, including the mandatory --save scan.
    name = os.path.basename(os.fspath(path))
    return is_private_state(path) and (name.startswith("products.version")
                                      or "products.tar.gz.enc" in os.fspath(path))


def _walk(paths, root):
    for p in paths:
        if _opaque_state(p):
            continue
        full = os.path.join(root, p)
        if os.path.isdir(full):
            for d, dirs, files in os.walk(full):
                dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not _opaque_state(os.path.relpath(os.path.join(d, x), root))]
                for name in files:
                    if _opaque_state(os.path.relpath(os.path.join(d, name), root)):
                        continue
                    yield os.path.relpath(os.path.join(d, name), root)
        elif os.path.exists(full):
            yield os.path.relpath(full, root)


def load_allow(path=ALLOW_FILE):
    rules = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if "|" in line:
                    pattern, kind = (x.strip() for x in line.split("|", 1))
                    rules.append((pattern, kind))
    except OSError:
        pass
    return rules


def _allowed(rel, kind, rules):
    return any(fnmatch.fnmatch(rel, pattern) and (k == "*" or k == kind) for pattern, k in rules
               if not kind.startswith("exact value"))   # a real secret value is never allowed


def scan(paths=None, root=None, allow=None):
    """Return [(file, where, kind)] that are NOT allowed."""
    root = root or BASE_DIR
    allow = load_allow(os.path.join(root, ".secret_guard_allow")) if allow is None else allow
    env_secrets = _env_secrets()
    out = []
    for rel in sorted(set(_walk(paths or ["."], root))):
        if rel.startswith(".git" + os.sep) or rel == ".secret_guard_allow":
            continue
        for kind, where in scan_file(os.path.join(root, rel), env_secrets):
            # Tests write their made-up keys in two pieces on purpose; the real values are still searched there.
            if where == "wrapped" and rel.startswith("tests" + os.sep) and not kind.startswith("exact value"):
                continue
            if not _allowed(rel, kind, allow):
                out.append((rel, where, kind))
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    paths = SAVE_PATHS if argv[:1] == ["--save"] else (argv or None)
    findings = scan(paths)
    if not findings:
        print("Secret guard: clean (no tokens, keys, passwords, chat ids or personal emails found).")
        return 0
    print(f"Secret guard: BLOCKED - {len(findings)} possible secret(s). Values are not shown.")
    for rel, where, kind in findings[:50]:
        print(f"  {rel} ({where}): {kind}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
