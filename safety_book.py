"""safety_book.py - every way a robot run has failed until now, as a closed list the robot itself can read.

One code per cause: how to know it (words of the step's own output), what it means in plain words, what the robot does about it, how many
runs to wait, and when a person is needed. The Doctor, /doctor and the public line of codes (safety_codes.py) all use this list, so a reason
never has to be guessed again. docs/Y5-FAILURES.md tells when each one really happened.

A code is public. The words it was found by, names, numbers and addresses never leave this function.
"""
import re

# code: (steps it can happen in ('' = any), pattern, cause, what the robot does by itself, runs to wait, who is needed after that)
# The first pattern that fits wins, so the exact ones stand before the general ones.
BOOK = {
    'key_missing': ('key decrypt workflow', r'DB_KEY (?:is )?not set|database key is not configured|saved key Settings check',
                    'the key of the database is not there', 'nothing runs, nothing is changed', 0, 'owner'),
    'key_wrong': ('', r'decrypt failed: the DB_KEY is wrong|encrypted file could not be opened', 'the saved database does not open with this key', 'nothing runs, nothing is changed', 1, 'lead'),
    'save_guard': ('save inbox autolist', r'Secret guard: BLOCKED', 'something that looks like a key or an address was about to be saved', 'the save is refused, the next run tries again', 1, 'lead'),
    'save_pack': ('save', r'Private pack or secret check failed', 'the listing step ended before its last check, so nothing may be saved', 'the next run does the work again', 1, 'lead'),
    'save_moved': ('save inbox', r'Someone else saved newer state|Main history changed|Could not replay this run', 'another run or a new code push saved at the same time', 'the newer state stays, the next run goes on from it', 1, 'lead'),
    'save_push': ('save inbox', r'Could not save state after a retry|Main did not move; check workflow write|remote rejected|failed to push|pre-receive hook declined|GH001|exceeds GitHub.s file size', 'GitHub did not take the save', 'the next run saves again', 2, 'lead'),
    'save_backup': ('save inbox', r'Backup check: FAIL|Backup missing leda empty|open/match check fail|Restore drill', 'the new save did not open again in the check', 'the old save stays, the next run saves again', 1, 'lead'),
    'save_compare': ('save', r'Could not check state changes', 'old and new state could not be compared', 'the next run compares again', 2, 'lead'),
    'pack_missing': ('unpack save pack', r'No verified products snapshot|products parts|Products (?:snapshot|checksum|storage|upload|API|asset)|Local products do not match|Product (?:bundle|tree)', 'the saved product files are not complete or not reachable',
                     'the last good copy is used, the next run loads again', 2, 'lead'),
    'disk_full': ('', r'No space left on device|Errno 28|disk full', 'the machine has no room left', 'the next run starts on an empty machine', 1, 'lead'),
    'test_limit': ('tests', r'test_chunk_timeout|chunk .{0,40}timed out|step stopped before it finished', 'the tests of new code did not end in time', 'the last good code runs', 2, 'lead'),
    'test_red': ('tests', r'(?m)^(?:FAIL|ERROR): |FAILED \(|Failed tests: ', 'a test of new code is red', 'the last good code runs; the auto-repair looks at it', 1, 'lead'),
    'selfcheck': ('inbox', r'Telegram self-check', 'one of the owner commands gave no good answer in the daily check', 'the other commands work', 1, 'lead'),
    'telegram_other_reader': ('', r'409 \(another program|HTTP=409|terminated by other getUpdates|webhook is active', 'another program reads the same bot', 'messages wait at Telegram', 1, 'owner'),
    'telegram_key': ('', r'401 \(bot token|getMe HTTP=401', 'Telegram does not accept the key of the bot', 'the rest of the robot works', 0, 'owner'),
    'telegram_down': ('', r'Telegram updates could not be read|Telegram acknowledgement failed|(?:api\.telegram|Telegram)[^\n]{0,80}(?:HTTP=?\s?(?:429|5\d\d)|timed? ?out)', 'Telegram did not answer', 'messages wait at Telegram, the next run reads them', 3, 'lead'),
    'module_missing': ('', r'ModuleNotFoundError|a required Python module|cannot import name', 'a part of the program is missing (old and new code mixed, or a forgotten file)', 'the last good code runs, or the new code is taken back after two runs', 1, 'lead'),
    'file_missing': ('', r"can't open file|FileNotFoundError|required file (?:is missing|or tool)", 'a file that a step needs is not there', 'the last good code runs, or the new code is taken back after two runs', 1, 'lead'),
    'machine_setup': ('', r'setup problem: |(?:^|\n)E: |Failed to fetch|apt-get.{0,40}(?:failed|error)', 'the machine of GitHub could not load its tools', 'the next run tries on another machine', 2, 'lead'),
    'db_locked': ('', r'database is locked', 'two parts wrote into the database at once', 'the next run does it again', 1, 'lead'),
    'db_problem': ('', r'OperationalError|DatabaseError|disk image is malformed|no such (?:table|column)', 'the database refused a question of the program', 'the next run tries again; the saved copy is untouched', 1, 'lead'),
    'service_limit': ('', r'HTTP(?: Error|=)? ?429|Too Many Requests|rate limit', 'a free service said: too many questions', 'that part waits, the rest goes on', 3, 'lead'),
    'service_down': ('', r'HTTP(?: Error|=)? ?50[0234]|URLError|Connection(?:Reset|Refused|Aborted)?Error|connection (?:reset|refused)|name resolution|Network is unreachable|no route', 'a service on the internet did not answer',
                     'the next run asks again', 3, 'lead'),
    'answer_strange': ('', r'JSONDecodeError|a response could not be read', 'a service answered with something unreadable', 'the next run asks again', 2, 'lead'),
    'time_limit': ('', r'step stopped before it finished|time limit|timed? ?out|TimeoutError|TimeoutExpired', 'the step did not end in its time', 'the next run does it again', 2, 'lead'),
    'code_error': ('', r'(?m)^(?:[\w.]+\.)?(?:Attribute|Name|Type|Key|Index|Value|Syntax|Indentation|Assertion|UnboundLocal|Import|ZeroDivision|Recursion|Runtime)Error\b|a check failed|unexpected type|value could not be read', 'a mistake in the program',
                   'the last good code runs, or the new code is taken back after two runs', 1, 'lead'),
}
# Steps that never reach the robot's own program; GitHub only says that they failed.
MACHINE = {'checkout': 'code_load', 'python': 'machine_setup', 'install': 'machine_setup', 'fallback': 'old_code_switch', 'restore_code': 'old_code_switch'}
MORE = {
    'code_load': ('GitHub did not hand out the code in time', 'the next run loads it again', 2, 'lead'),
    'old_code_switch': ('the change between new and old code did not work', 'the next run starts fresh', 1, 'lead'),
    'unknown': ('a new kind of failure', 'the next run tries again', 1, 'lead'),
    'none': ('no failure', '', 0, ''),
}
CODES = tuple(BOOK) + tuple(MORE)


def code_of(step, output):
    """The code of a failed step. Only this word may be shown in public."""
    text = str(output or '')[-256 * 1024:]
    for code, (steps, pattern, *_rest) in BOOK.items():
        if (not steps or step in steps.split()) and re.search(pattern, text, re.I if '(?m)' not in pattern else 0):
            return code
    return 'unknown'


def machine_code(outcomes):
    """The code when a step outside the robot's program failed: 'checkout=failure install=success ...'."""
    found = dict(pair.split('=', 1) for pair in str(outcomes or '').split() if '=' in pair)
    return next((code for name, code in MACHINE.items() if found.get(name) == 'failure'), '')


def facts(code):
    """{'cause', 'robot', 'wait', 'who'} in plain words; an unknown word is a new kind of failure."""
    row = BOOK[code][2:] if code in BOOK else MORE.get(code, MORE['unknown'])
    return dict(zip(('cause', 'robot', 'wait', 'who'), row))
