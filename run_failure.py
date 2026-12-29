"""Safe workflow summaries and a failure streak saved independently of the database."""
import argparse
import ast
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

import notify
import secret_guard
import telegram_diagnostics

ROOT = Path(__file__).resolve().parent
STEPS = {
    "key": "Check the database key",
    "decrypt": "Open the database",
    "unpack": "Unpack private products",
    "health": "AI health check",
    "tests": "Run tests first",
    "scheduler": "Run scheduled recipe",
    "cycle": "Run one agent cycle",
    "inbox": "Telegram inbox",
    "export": "Export approved content",
    "build": "Build product files from approved drafts",
    "pack": "Pack private products",
    "save": "Save state",
    "report": "Report minutes to the alarm clock",
    "workflow": "Workflow setup",
}
PENDING = "The step stopped before it finished (possibly a timeout)."
TEST_TIMEOUT_FALLBACK = "Tests time teesukunnayi; robot paatha manchi code tho nadichindi\nNext: /health chudandi."
UNKNOWN = "The step could not finish."
KEY_MISSING = "The database key is not configured."
ERRORS = {
    "AssertionError": "AssertionError: a check failed.",
    "FileNotFoundError": "FileNotFoundError: a required file is missing.",
    "ModuleNotFoundError": "ModuleNotFoundError: a required Python module is missing.",
    "ImportError": "ImportError: a required Python module could not load.",
    "PermissionError": "PermissionError: access was refused.",
    "TimeoutError": "TimeoutError: a request timed out.",
    "CryptError": "CryptError: the encrypted file could not be opened.",
    "OperationalError": "OperationalError: a database operation failed.",
    "JSONDecodeError": "JSONDecodeError: a response could not be read.",
    "RuntimeError": "RuntimeError: the step could not finish.",
    "TypeError": "TypeError: a value had an unexpected type.",
    "ValueError": "ValueError: a value could not be read.",
    "OSError": "OSError: a file or connection could not be opened.",
}
SETUP_TOOLS = {"pdftoppm", "pdftocairo", "poppler-utils", "Pillow", "apt-get",
               "python3", "bash", "git", "openssl", "required file or tool", "Python module"}
SETUP_PROBLEMS = {"setup problem: " + tool for tool in SETUP_TOOLS}
AUTOFIX_STARTED = "Auto-fix: started"
# A test FILE (not one test) that could not be imported, or that was still running at the time limit.
# ... or whose shared setup (setUpClass / setUpModule) crashed before any of its tests could run.
LOAD_SUFFIX = " (could not load)"
TIMEOUT_SUFFIX = " (timed out)"
SETUP_SUFFIX = " (setup failed)"
FILE_SUFFIXES = (LOAD_SUFFIX, TIMEOUT_SUFFIX, SETUP_SUFFIX)
FIXTURES = ("setUpClass", "tearDownClass", "setUpModule", "tearDownModule")
# tools/run_tests_chunked.py prints one such line for a test that failed once and passed when run again alone.
FLAKY_LINE = re.compile(r"FLAKY (?:(?:test_\w+|" + "|".join(FIXTURES) + r") \(tests\.[\w.]+\)|tests\.test_\w+(?:\.\w+)*)")


def autofix_not_started(reason):
    return "Auto-fix: not started — " + reason


# One plain Tenglish line per auto-fix message, so the owner knows what to do (or that there is
# nothing to do). Fixed wording only; chosen from the fixed English text, never from private details.
TENGLISH_STARTED = ("Kotha code lo oka test fail ayyindi. Robot paatha manchi code tho nadusthondi — "
                    "meeru emi cheyakkarledu. Auto-fix try chestondi.\nNext: /health chudandi.")
TENGLISH_SETUP = "Robot problem ni gurthinchindi; safe code check chesthundi. Next: /health"
TENGLISH_REPAIR_STOPPED = "Auto-fix poorthi kaaledu; robot safe code check chesthundi. Next: /health"
TENGLISH_TRIED = "Auto-fix try chestondi; meeru emi cheyakkarledu. Next: /status"
TENGLISH_NOT_STARTED = TENGLISH_SETUP
FIXED = "Auto-fix pani chesindi ✅\nNext: /health chudandi."
TENGLISH_LINES = (
    ("Auto-fix ready: ", "Fix tests pass ayyayi; robot check chestondi. Next: /status"),
    ("Auto-fix didn't work", TENGLISH_REPAIR_STOPPED),
    ("Auto-fix tried 3 times", TENGLISH_REPAIR_STOPPED),
    ("Auto-fix gave up", TENGLISH_REPAIR_STOPPED),
    ("This auto-fix button is no longer current", "Ee button paathadi. Next: /status"),
    ("This auto-fix request is no longer open", "Ee fix already close leda merge ayyindi. Next: /status"),
)


def owner_text(text):
    """Keep repair diagnostics in logs; send only plain owner instructions."""
    text = str(text or "")
    if text.startswith("Chilli Gavva: run FAILED"):
        last = text.rstrip().splitlines()[-1]
        if last.startswith('Owner check: ') and last[13:] in STEPS.values():
            return 'Run aagindi: ' + last[13:] + '. GitHub Actions lo aa step log chudandi — /health'
        if "Robot code: fallback" in text:
            return TENGLISH_STARTED
        return (TENGLISH_TRIED if last == AUTOFIX_STARTED or
                last == autofix_not_started("already tried in the last 24 h") else TENGLISH_NOT_STARTED)
    return next((line for prefix, line in TENGLISH_LINES if text.startswith(prefix)), text)


def owner_send(message, state_path=None):
    """Queue the workflow transition once; the next card carries its Tenglish update.

    V6-E-1: this step runs AFTER the state was saved, so a line written only into the database was lost with the GitHub
    machine. It is also kept in the failure state (which survives); deliver_notes() puts it into the next run's database.
    A run on old code has its own line (old_code_notice) and is not told a second time."""
    import message_diet
    text = owner_text(message)
    if state_path is not None and text not in (TENGLISH_STARTED, TEST_TIMEOUT_FALLBACK):
        doc = state_document(state_path)
        notes = [note for note in doc.get("card_notes") or [] if isinstance(note, str) and note != text]
        doc["card_notes"] = (notes + [text])[-5:]
        write_state(state_path, doc)
    return message_diet.enqueue(text)


def deliver_notes(state_path, db_path=None, now=None):
    """Move the kept lines into the database of the running robot. Returns how many."""
    import message_diet
    doc = state_document(state_path)
    notes = [note for note in doc.pop("card_notes", None) or [] if isinstance(note, str)]
    if notes:
        for note in notes:
            message_diet.enqueue(note, db_path, now)
        write_state(state_path, doc)
    return len(notes)


# ---- V6-E-1: "old code is running" -------------------------------------------------------------
OLD_CODE_AFTER = 2   # runs in a row
OLD_CODE_TRIES = 3   # runs that may try to deliver one line; an unclear answer is not repeated for ever
OLD_CODE_OVER = "Robot malli kotha code tho nadustondi \u2705\nNext: emi cheyyakkarledu."


def plain_test(name):
    """'test_u6_money.Money.test_a_refund_is_counted_once' -> 'a refund is counted once' (whole file: its topic)."""
    base, suffix = split_test_name(str(name))
    parts = base.split(".")
    words = parts[-1].removeprefix("test_") if len(parts) > 1 else re.sub(r"^test_(?:[a-z]+\d+[a-z]*_|[a-z]\d*_)?", "", base)
    words = " ".join(words.replace("_", " ").split())[:70].rstrip()
    return (words or "robot check") + (" (time lo avvaledu)" if suffix == TIMEOUT_SUFFIX else "")


def old_code_text(summary):
    names = parse_failed_tests(summary)
    if names:
        more = f" + {len(names) - 1} more" if len(names) > 1 else ""
        why = f"kotha code lo '{plain_test(names[0])}'{more} test pass avvaledu"
    elif PENDING in summary and extract_step_name(summary) == STEPS["tests"]:
        why = "kotha code tests time lo avvaledu"
    else:
        why = "kotha code check pass avvaledu"
    return (f"Robot paatha manchi code tho nadustondi: {why}. Meeru emi cheyyakkarledu; fix ayyaka cheptanu.\n"
            "Next: /health chudandi.")


def send_now(text):
    """Straight to the owner's chat, through the same daily limits as every other message."""
    import message_diet
    configured, token, chat_id = notify._telegram_configured()
    return bool(configured and message_diet.dispatch(text, lambda value: notify._post(token, chat_id, value), kind="urgent"))


def old_code_notice(status, state_path, summary_path, send=None, env=None, now=None):
    """ONE line when two runs in a row used the old code, ONE when it is over, never more. Returns the line sent or None.

    Other failing tests, more runs and more days stay the same incident. At night the line waits for the morning."""
    env = os.environ if env is None else env
    mode = env.get("ROBOT_FALLBACK")
    if status == "cancelled" or mode not in ("fallback", "current"):
        return None
    doc = state_document(state_path)
    case = doc.get("old_code") if isinstance(doc.get("old_code"), dict) else {}
    if mode == "fallback":
        if case.get("over"):   # it came back before the good news went out: still the same story for the owner
            case = {"runs": case.get("runs", 0), "told": True}
        case["runs"] = int(case.get("runs", 0)) + 1
        text = None
        if case["runs"] >= OLD_CODE_AFTER and not case.get("told"):
            text = old_code_text(read_summary(summary_path) if Path(summary_path).exists() else "")
    else:
        text = OLD_CODE_OVER if case.get("told") else None
        if text and not case.get("over"):
            case.update(over=True, tries=0)
        elif not text:
            case = {}
    sent = None
    import notification_hours
    if text and not notification_hours.quiet(now):
        case["tries"] = int(case.get("tries", 0)) + 1
        try:
            delivered = (send or send_now)(text) is not False
        except Exception:
            delivered = False
        sent = text if delivered else None
        if delivered or case["tries"] >= OLD_CODE_TRIES:
            case = {} if mode == "current" else {"runs": case["runs"], "told": True}
    if case:
        doc["old_code"] = case
    else:
        doc.pop("old_code", None)
    write_state(state_path, doc)
    return sent


def setup_problem(output):
    # Only fixed tool names cross into alerts; paths and arbitrary module names stay private.
    for line in output.splitlines():
        # "<interpreter>: can't open file '...'": the interpreter exists, the named FILE is missing. Its name/path
        # differs per machine (python3, python3.11, /opt/hostedtoolcache/.../python3), so never report the tool.
        if re.search(r"can't open file .*No such file or directory", line, re.I):
            continue
        if re.search(r"FileNotFoundError|command not found|not found|No such file|missing tool", line, re.I):
            for tool in ("pdftoppm", "pdftocairo", "poppler-utils", "python3", "bash", "git", "openssl"):
                if re.search(r"(?<![\w.-])" + re.escape(tool) + r"(?![\w.-])", line):
                    return "setup problem: " + tool
            if "listing images skipped" in line and "FileNotFoundError" in line:
                return "setup problem: pdftoppm"
        if re.search(r"(?:ModuleNotFoundError|ImportError):.*(?:'PIL'|'Pillow')", line):
            return "setup problem: Pillow"
        if re.search(r"(?:apt(?:-get)?:.*(?:fail|error)|E: (?:Unable to|Failed to|Could not)|"
                     r"(?:apt|apt-get).*?(?:failed|exit (?:code|status) [1-9]))", line, re.I):
            return "setup problem: apt-get"
    # "python3: can't open file '...': [Errno 2] No such file or directory": the command line itself
    # (a workflow step) names a file that is not there. The interpreter's name differs per machine.
    if re.search(r"FileNotFoundError:|command not found|missing tool|"
                 r"can't open file .*No such file or directory", output, re.I):
        return "setup problem: required file or tool"
    if "ModuleNotFoundError:" in output:
        return "setup problem: Python module"
    return None


def safe_detail(detail, env=None):
    if re.fullmatch(r"Telegram self-check failed cases: [0-9]{1,4}(?:,[0-9]{1,4}){0,19}", detail):
        return detail
    if detail.startswith("Failed tests: "):
        names = safe_test_names(detail[14:].split(", "), env)
        return "Failed tests: " + ", ".join(names) if names else UNKNOWN
    allowed = {*ERRORS.values(), *SETUP_PROBLEMS, PENDING, UNKNOWN, KEY_MISSING,
               "A command could not complete its work.", "Telegram self-check could not finish."}
    return detail if detail in allowed else UNKNOWN


PREFIX_MAP = {
    "v5c_alerts": "run_failure.py",
    "alerts": "run_failure.py",
    "run_failure": "run_failure.py",
    "control_inbox": "control_inbox.py",
    "public_status": "export_status.py",
    "export_status": "export_status.py",
}


def split_test_name(name):
    """('test_x.Class.test_y', '') or ('test_x', ' (could not load)' / ' (timed out)' / ' (setup failed)')."""
    for suffix in FILE_SUFFIXES:
        if isinstance(name, str) and name.endswith(suffix):
            return name[:-len(suffix)], suffix
    return name, ""


def repo_file(path):
    """A path from a traceback as a repo file name ('state_guard.py'), or None. Only names of files
    that exist in this repo (never tests, hidden folders, private products) may reach an alert."""
    try:
        candidate = Path(str(path))
        if candidate.is_absolute():
            candidate = Path(os.path.realpath(str(candidate))).relative_to(Path(os.path.realpath(str(ROOT))))
        name = candidate.as_posix()
        parts = candidate.parts
        if (not parts or len(name) > 120 or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./-]*\.py", name)
                or ".." in parts or parts[0] in ("tests", "exported_content")
                or any(part.startswith(".") for part in parts)
                or not (ROOT / candidate).is_file() or secret_guard.scan_text(name, env_secrets=[])):
            return None
        return name
    except (OSError, ValueError):
        return None


def likely_file_from_output(output):
    """The repo file the errors point at: the deepest repo (non-test) file of each traceback, the most
    frequent one wins. None when no traceback reaches product code (a plain failed assertion)."""
    counts, last = {}, None
    output = str(output)
    dump = output.rfind("Fatal Python error")
    if dump >= 0:
        # The stack printed when a chunk hit its time limit ("most recent call first", no error line):
        # the first repo file in it is where the code was stuck.
        stuck = next((name for name in (repo_file(path) for path in
                                        re.findall(r'File "([^"\n]+\.py)", line [0-9]+ in ', output[dump:]))
                      if name), None)
        if stuck:
            counts[stuck] = 1
        output = output[:dump]
    for line in output.splitlines():
        if "Traceback (most recent call last)" in line:
            last = None
            continue
        frame = re.search(r'File "([^"]+\.py)", line [0-9]+', line)
        if frame:
            last = repo_file(frame.group(1)) or last
        elif last and re.match(r"^(?:[\w.]+\.)?[A-Za-z]+(?:Error|Exception)\b", line.strip()):
            counts[last] = counts.get(last, 0) + 1
            last = None
    return max(counts, key=counts.get) if counts else None


def read_likely_file(path):
    """The 'Likely file:' line a failed step saved next to its summary (checked again here)."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return None
    return next((name for name in (repo_file(line[13:].strip()) for line in lines
                                   if line.startswith("Likely file: ")) if name), None)


def likely_file_for_test(test_name):
    """Infer the likely repository source file under test from a test name."""
    if not test_name or not isinstance(test_name, str):
        return None
    test_name = split_test_name(test_name)[0]
    module = test_name.split(".")[0]
    name = module.removeprefix("test_")

    if name in PREFIX_MAP and (ROOT / PREFIX_MAP[name]).is_file():
        return PREFIX_MAP[name]
    if (ROOT / f"{name}.py").is_file():
        return f"{name}.py"

    m = re.match(r"^(?:[a-z]\d+[a-z]?|\d+|jn|ju|kc|ke|ki|v\d+[a-z]?)_(.+)$", name)
    if m:
        sub = m.group(1)
        if sub in PREFIX_MAP and (ROOT / PREFIX_MAP[sub]).is_file():
            return PREFIX_MAP[sub]
        if (ROOT / f"{sub}.py").is_file():
            return f"{sub}.py"

    test_path = ROOT / "tests" / f"{module}.py"
    if test_path.is_file():
        try:
            tree = ast.parse(test_path.read_text(encoding="utf-8"))
            candidates = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        base = alias.name.split(".")[0]
                        if (ROOT / f"{base}.py").is_file():
                            candidates.append(f"{base}.py")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    base = node.module.split(".")[0]
                    if (ROOT / f"{base}.py").is_file():
                        candidates.append(f"{base}.py")
            spec = [c for c in candidates if c not in ("notify.py", "secret_guard.py", "guardrails.py", "telegram_inbox.py")]
            if spec:
                return spec[0]
            if candidates:
                return candidates[0]
        except Exception:
            pass

    for p in ROOT.glob("*.py"):
        if p.name == "setup.py":
            continue
        stem = p.stem
        if (stem in name or name in stem) and len(stem) >= 4:
            return p.name
    return None


def parse_failed_tests(summary):
    for line in summary.splitlines():
        if line.startswith("Problem: Failed tests: "):
            raw = line[len("Problem: Failed tests: "):].strip()
            return [t.strip() for t in raw.split(",") if t.strip()]
    return []


def extract_step_name(summary):
    for line in summary.splitlines():
        if line.startswith("Step: "):
            return line[len("Step: "):].strip()
    return "workflow"


_TESTS_IN = {}   # test file -> (size and time stamp, its test names): one alert asks for the list up to 14 times


def known_tests():
    names = set()
    for path in (ROOT / "tests").glob("test_*.py"):
        try:
            info = path.stat()
            stamp = (info.st_size, info.st_mtime_ns, info.st_ino)
            kept = _TESTS_IN.get(path)
            if not kept or kept[0] != stamp:
                tree = ast.parse(path.read_text(encoding="utf-8"))
                kept = _TESTS_IN[path] = (stamp, [f"{path.stem}.{node.name}.{method.name}"
                                                  for node in tree.body if isinstance(node, ast.ClassDef)
                                                  for method in node.body
                                                  if isinstance(method, ast.FunctionDef) and method.name.startswith("test_")])
        except (OSError, SyntaxError, UnicodeError):
            continue
        names.update(kept[1])
    return names


def safe_test_names(names, env=None):
    env = os.environ if env is None else env
    secrets = [value for name, value in env.items() if value and
               re.search(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|ACCOUNT|NAMESPACE|CHAT_ID", name)]
    allowed = known_tests()
    result = []
    for name in names:
        base, suffix = split_test_name(name)
        known = (name in allowed if not suffix else
                 re.fullmatch(r"test_\w+", base) is not None and (ROOT / "tests" / f"{base}.py").is_file())
        if (known and len(name) <= 180 and name not in result
                and not any(value in name for value in secrets)
                and not secret_guard.scan_text(name, env_secrets=[])):
            result.append(name)
        if len(result) == 10:
            break
    return result


def problem(output, env=None):
    setup = setup_problem(output)
    if setup:
        return setup
    names = []
    # unittest prints "test_x.Class" under "discover -s tests" and "tests.test_x.Class" under the
    # chunked runner ("python3 -m unittest tests.test_x"); both mean the same test.
    for method, location in re.findall(r"^(?:FAIL|ERROR): ((?:tests\.)?test_\w+|" + "|".join(FIXTURES)
                                       + r") \(([\w.]+)\)", output, re.MULTILINE):
        method, location = method.removeprefix("tests."), location.removeprefix("tests.")
        if method in FIXTURES:
            names.append(location.split(".")[0] + SETUP_SUFFIX)   # "ERROR: setUpClass (test_x.Class)"
        elif location.startswith("unittest.loader._FailedTest"):
            names.append(method + LOAD_SUFFIX)           # the test file itself could not be imported
        elif method == "test_chunk_timeout" and location.endswith(".TimeoutError"):
            names.append(location[:-len(".TimeoutError")] + TIMEOUT_SUFFIX)   # chunked runner's time limit
        else:
            names.append(location if location.endswith("." + method) else location + "." + method)
    names = safe_test_names(names, env)
    if names:
        return "Failed tests: " + ", ".join(names)
    # Project the last recognized error onto fixed wording; never copy its private details.
    for line in reversed(output.splitlines()):
        match = re.match(r"^(?:[\w.]+\.)?([A-Za-z]+Error|CryptError):", line)
        if match:
            return ERRORS.get(match.group(1), UNKNOWN)
        if line.startswith("db_crypt:"):
            return ERRORS["CryptError"]
        if line.startswith(("fatal:", "error:")):
            return "A command could not complete its work."
    return UNKNOWN


def write_summary(path, step, detail, workflow_file=False, likely_file=None):
    text = f"Step: {STEPS.get(step, STEPS['workflow'])}\nProblem: {detail}\n"
    if workflow_file:
        text += "Workflow-file failure: yes\n"
    if likely_file:
        text += f"Likely file: {likely_file}\n"
    Path(path).write_text(text, encoding="utf-8")


def read_summary(path):
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        lines = []
    step = next((line[6:] for line in lines if line.startswith("Step: ") and line[6:] in STEPS.values()),
                STEPS["workflow"])
    detail = next((line[9:] for line in lines if line.startswith("Problem: ")), UNKNOWN)
    detail = safe_detail(detail)
    return f"Step: {step}\nProblem: {detail}"


def run_step(step, command, summary_path):
    started=time.monotonic()
    pending = not Path(summary_path).exists()
    if pending:
        write_summary(summary_path, step, PENDING)
    output = ""
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, errors="replace", check=False)
        output = result.stdout or ""
        # Keep the existing safe inbox diagnostic visible even on a successful command.
        for line in output.splitlines():
            if telegram_diagnostics.safe_line(line):
                print(line)
            if re.fullmatch(r"Control inbox diagnostic: request=(?:list_keys|write_receipt|read_receipt|read_request|unknown) "
                            r"HTTP=400 account_id=(?:valid|invalid) namespace_id=(?:valid|invalid)", line):
                print(line)
            match = re.fullmatch(r"Control inbox: KV (?:read|write) failed \(([^()]+)\)", line)
            if match and (match.group(1) in ERRORS or match.group(1) == "URLError"
                          or re.fullmatch(r"HTTP [1-5][0-9]{2}", match.group(1))
                          or match.group(1) == "HTTP 403 - check API token has Workers KV Storage Edit"):
                print(line)
            # push138: a test that failed once and passed when run again alone is named even on a green run.
            if step == "tests" and FLAKY_LINE.fullmatch(line):
                print(line)
        status, detail = result.returncode, problem(output) if result.returncode else None
    except OSError as error:
        output = f"{type(error).__name__}: {error}"
        status, detail = 1, problem(output)
    if status:
        workflow_file = any(name in output.lower() for name in
                            (".github/workflows/", "agent.yml", "autofix.yml"))
        write_summary(summary_path, step, detail, workflow_file, likely_file_from_output(output))
        # Keep the fixed-wording summary for alerts, but expose the real command failure in CI.
        # Prefix each line so untrusted output cannot inject GitHub workflow commands.
        for line in secret_guard.scrub_text(output).splitlines():
            if telegram_diagnostics.safe_line(line):
                continue  # Already printed once above, including failed inbox runs.
            print("Step output: " + line)
        print(read_summary(summary_path))
    else:
        if pending:
            Path(summary_path).unlink(missing_ok=True)
        print(f"{STEPS[step]}: done")
    import runtime_health
    runtime_health.record_step(Path(summary_path).parent/'robot-failure-state.json',step,status,detail,
                               time.monotonic()-started)
    if status:
        import red_run_doctor
        red_run_doctor.record(Path(summary_path).parent/'robot-failure-state.json', step,
                              output, read_summary(summary_path))
    return status if status > 0 else (1 if status else 0)


def read_state(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        count = data.get("consecutive_failures")
        return (count, data.get("alerted") is True) if type(count) is int and count >= 0 else (0, False)
    except (OSError, ValueError, AttributeError):
        return 0, False


def read_count(path):
    return read_state(path)[0]


def last_autofix_dispatch(path):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8")).get("last_autofix_dispatch")
        return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None
    except (OSError, ValueError, AttributeError):
        return None


def workflow_failure(path, summary):
    try:
        raw = Path(path).read_text(encoding="utf-8").lower()
    except (OSError, UnicodeError):
        raw = ""
    # A product test can mention "workflow" in its method name without testing a workflow file.
    modules = (re.findall(r"\b(test_\w+)\.\w+\.test_\w+", summary)
               + re.findall(r"\b(test_\w+) \((?:could not load|timed out|setup failed)\)", summary))
    return ("Workflow-file failure: yes".lower() in raw
            or any(name in raw for name in (".github/workflows/", "agent.yml", "autofix.yml"))
            or any("workflow" in module or module == "test_ci_parity" for module in modules)
            or summary.startswith(("Step: " + STEPS["key"], "Step: " + STEPS["workflow"]))
            or "\nProblem: setup problem: " in summary)


def state_document(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_state(path, data):
    path = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as handle:
        temporary = Path(handle.name)
        json.dump(data, handle)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def save_count(path, count, alerted=False, autofix_dispatch=None, extra=None):
    old = state_document(path)
    data = {"consecutive_failures": count, "alerted": alerted}
    last_dispatch = last_autofix_dispatch(path) if autofix_dispatch is None else autofix_dispatch
    if last_dispatch is not None:
        data["last_autofix_dispatch"] = last_dispatch
    for name in ("autofix_retry", "last_success_at", "last_successful_run", "last_run_failed_step",
                 "failure_groups", "last_alert_group", "last_alert_time", "had_failure_alert", "run_history", "test_timeout_fallback_notified", "last_timeout_fallback", "operational_health", "message_history",
                 "old_code", "card_notes", "held_updates", "held_said", "shadow"):
        if extra and name in extra:
            val = extra[name]
            if val is not None:
                data[name] = val
        elif name in old:
            data[name] = old[name]
    if extra:
        for k, v in extra.items():
            if k not in data and v is not None:
                data[k] = v
    write_state(path, data)


def links(env):
    server = env.get("GITHUB_SERVER_URL", "https://github.com")
    repository = env.get("GITHUB_REPOSITORY", "")
    run = env.get("GITHUB_RUN_ID", "")
    if not (re.fullmatch(r"https://[A-Za-z0-9.-]+", server)
            and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository)
            and re.fullmatch(r"[0-9]+", run)):
        return ""
    base = f"{server}/{repository}"
    return (f"robot-fix-runbook: {base}/blob/main/docs/robot-fix-runbook.md\n"
            f"{base}/actions/runs/{run}")


def start_autofix(state_path, summary_path, summary, count, alerted, env, current, dispatch):
    # Workflow/setup failures already have a safe owner route. Keep that guard
    # ahead of log classification rather than replacing its established signal.
    if workflow_failure(summary_path, summary):
        return autofix_not_started("setup/workflow problem needs a human")
    import red_run_doctor
    diagnosis = red_run_doctor.for_summary(state_path, summary)
    if diagnosis:
        if diagnosis['kind'] in {'api_down', 'save_error', 'time_limit'}:
            return 'Recovery: ' + diagnosis['action']
        if diagnosis['kind'] == 'unknown':
            return 'Owner check: ' + STEPS[diagnosis['step']]
    import autofix_retry
    prior = autofix_retry.saved_retry(state_path)
    if prior and prior.get('summary') == summary and prior.get('attempt', 0) >= 3 and prior.get('phase') in {'manual', 'exhausted'}:
        return autofix_not_started("lead check kavali")
    last = last_autofix_dispatch(state_path)
    if last is not None and current - last < 24 * 3600:
        return autofix_not_started("already tried in the last 24 h")
    if not env.get("GITHUB_TOKEN"):
        return autofix_not_started("no GitHub token")
    # Reserve before the API call: a timeout may still have started the workflow.
    save_count(state_path, count, alerted, autofix_dispatch=current)
    import autofix_retry
    request = autofix_retry.start_request(summary, env)
    autofix_retry.save_retry(state_path, request)
    return autofix_retry.dispatch_request(state_path, request, env, dispatch)


def finish(status, state_path, summary_path, send=None, env=None, dispatch=None, now=None):
    env = os.environ if env is None else env
    current = time.time() if now is None else now
    doc = state_document(state_path)
    previous, alerted = read_state(state_path)
    if status == "cancelled":
        save_count(state_path, previous, alerted)
        return previous

    summary = read_summary(summary_path) if Path(summary_path).exists() else ''
    timeout_fallback = (status == 'success' and env.get('ROBOT_FALLBACK') == 'fallback'
                        and extract_step_name(summary) == STEPS['tests'] and PENDING in summary)
    if timeout_fallback:
        # The current cycle really succeeded on verified green code. Retain
        # timeout diagnostics without turning them into a robot failure/repair.
        delivered = doc.get('test_timeout_fallback_notified') is True
        if not delivered:
            try:
                delivered = (send or notify.send)(TEST_TIMEOUT_FALLBACK) is not False
            except Exception:
                delivered = False
        save_count(state_path, 0, False, extra={
            'test_timeout_fallback_notified': delivered,
            'last_run_failed_step': None,
            'last_successful_run': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(current)),
            'last_timeout_fallback': current,
        })
        return 0

    failed = status == "failure" or Path(summary_path).exists()
    count = previous + 1 if failed else 0
    retry_reported = False

    if not failed:
        import autofix_retry
        autofix_retry.cancel(state_path, current)
        extra_updates = {
            "last_successful_run": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(current)),
            "last_run_failed_step": None,
            "test_timeout_fallback_notified": False,
            "failure_groups": {},
        }
        had_failure_alert = doc.get("had_failure_alert") is True
        if had_failure_alert:
            fixed_msg = FIXED
            try:
                (send or notify.send)(fixed_msg)
            except Exception:
                pass
            extra_updates["had_failure_alert"] = False
            extra_updates["last_alert_group"] = None
            extra_updates["last_alert_time"] = None
        save_count(state_path, 0, False, extra=extra_updates)
        return 0

    summary = read_summary(summary_path)
    step_name = extract_step_name(summary)
    failed_tests = parse_failed_tests(summary)
    group_key = f"{step_name}:" + ",".join(sorted(failed_tests))

    failure_groups = dict(doc.get("failure_groups") or {})
    initial_count = count - 1 if group_key not in failure_groups and count >= 2 else 0
    legacy_alert = None
    if alerted and not failure_groups:
        legacy_alert = doc.get("last_alert_time")
        if legacy_alert is None:
            legacy_alert = last_autofix_dispatch(state_path)
        if legacy_alert is None:
            legacy_alert = current
    group_info = dict(failure_groups.get(group_key) or {"count": initial_count, "first_seen": current, "last_alert": legacy_alert})
    group_info["count"] = group_info.get("count", 0) + 1
    failure_groups[group_key] = group_info

    last_alert_time = group_info.get("last_alert")
    # X26-O: one incident sends one alert until recovery, even across days.
    # Recovery clears groups so a later independent incident can alert again.
    should_alert = count >= 2 and last_alert_time is None

    extra_updates = {}
    if count >= 2 or doc.get("had_failure_alert") or "failure_groups" in doc or len(doc) > 2:
        extra_updates["failure_groups"] = failure_groups
        extra_updates["last_run_failed_step"] = step_name
    save_count(state_path, count, alerted, extra=extra_updates)

    if count == 1:
        print("temporary problem, will retry")
    elif should_alert:
        import autofix_retry
        outcomes = []
        autofix_retry.dispatch_due(state_path, env, current, dispatch, summary, report=outcomes.append)
        retry_reported = bool(outcomes)
        outcome = (outcomes[0] if outcomes else
                   start_autofix(state_path, summary_path, summary, count, alerted, env, current, dispatch))
        print(outcome)

        repeat_count = group_info["count"]
        count_display = repeat_count if repeat_count > 2 else count

        extra_detail = ""
        # A file the tracebacks really point at beats a guess from the test's name.
        likely_file = read_likely_file(summary_path)
        detail_lines = []
        if failed_tests:
            first_three = failed_tests[:3]
            likely_file = likely_file or likely_file_for_test(first_three[0])
            detail_lines.append("Failing tests: " + ", ".join(first_three))
        if likely_file:
            detail_lines.append(f"Likely file: {likely_file}")
        if detail_lines:
            extra_detail = "\n" + "\n".join(detail_lines)

        message = (f"Chilli Gavva: run FAILED {count_display} times in a row.\n"
                   + summary
                   + extra_detail
                   + "\nRobot code: " + ("fallback" if env.get("ROBOT_FALLBACK") == "fallback" else "current") + "\n"
                   + links(env) + "\n" + outcome)
        try:
            delivered = (send or notify.send)(message)
        except Exception:
            delivered = False
        if delivered:
            group_info["last_alert"] = current
            failure_groups[group_key] = group_info
            save_count(state_path, count, True, extra={
                "had_failure_alert": True,
                "failure_groups": failure_groups,
                "last_alert_group": group_key,
                "last_alert_time": current,
            })
        else:
            print("The repeated failure alert could not be delivered.")
    elif count >= 2:
        print("Repeated failure alert already delivered.")

    if failed:
        import autofix_retry
        if not retry_reported:
            autofix_retry.dispatch_due(state_path, env, current, dispatch, read_summary(summary_path))
        autofix_retry.notify_terminal(state_path, send, now=current)
    return count


def record_run(state_path, status, env=None, now=None):
    """Keep measured completed workflows in the already durable failure cache."""
    env=os.environ if env is None else env
    if status=='cancelled' or env.get('ROBOT_RAN')=='false':return
    stamp=time.time() if now is None else now
    doc=state_document(state_path)
    rows=doc.get('run_history',[])
    rows=rows if isinstance(rows,list) else []
    run_id=env.get('GITHUB_RUN_ID','')
    if not re.fullmatch('[0-9]+',run_id):run_id=str(stamp)
    rows=[r for r in rows if isinstance(r,dict) and type(r.get('stamp')) in (int,float)
          and math.isfinite(r['stamp']) and stamp-8*86400<=r['stamp'] and r.get('id')!=run_id]
    rows.append({'id':run_id,'stamp':stamp,'ok':status=='success','fallback':env.get('ROBOT_FALLBACK')=='fallback'})
    doc['run_history']=rows[-2000:]
    write_state(state_path,doc)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    run = commands.add_parser("run")
    run.add_argument("step", choices=STEPS)
    run.add_argument("command", nargs=argparse.REMAINDER)
    commands.add_parser("finish")
    args = parser.parse_args(argv)
    directory = Path(os.environ["RUNNER_TEMP"])
    summary = directory / "failure.txt"
    if args.action == "run":
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not command:
            parser.error("a command is required")
        return run_step(args.step, command, summary)
    status = os.environ.get("RUN_STATUS", "failure")
    if status == "success" and os.environ.get("ROBOT_RAN") == "false":
        status = "cancelled"
    state = directory / "robot-failure-state.json"
    record_run(state, status)
    finish(status, state, summary, send=lambda text: owner_send(text, state))
    old_code_notice(status, state, summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
