"""Y3-B-1: every line that really reached the phone in tools/phone_answers.py, each once, the hardest first.

    python tools/phone_answers.py --json A.json && python tools/phone_lines.py A.json [--all] [N]

Hard = words a person without computer knowledge does not use, English sentences, code, long lines. A reading aid, no law."""
import collections
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]
os.environ.setdefault('CHILLI_TEST', '1')
TECH = re.compile(r'\b(?:probe|sellable|gate|token|secrets?|worker|webhook|queue|cycle|runs?|fallbacks?|api|oauth|scopes?|schema|vacuum|integrity|threshold|approval|'
                  r'provider|metadata|variants?|assets?|slots?|repository|variables?|guards?|workflow|cache|config|settings|status|update|summary|pipeline|'
                  r'measured|recorded|unknown|mapped|optional|lint|seo|qa|css|html|url|uri|docs?|cubes?|captain|runners?|db|kv|env|json|log|report|console|property|prefix|verification|tag)\b', re.I)


def hard(line):
    import owner_lines_check
    if re.match(r'https?://\S+$', line):
        return 0
    return (3 * len({w.lower() for w in TECH.findall(line)}) + 5 * bool(owner_lines_check.problems(line)) + max(0, len(line) - 120) // 40
            + 4 * len(re.findall(r'\b\w+_\w+\b|\b\w+\.(?:py|json|db|md|txt)\b', line)))


def lines(found, copied=()):
    """{line with # for numbers: [how often, one real example, commands]} of the messages he reads (texts to copy are left out)."""
    out = {}
    for row in found:
        for text in row['answer']:
            for line in text.split('\n'):
                line = line.strip()
                key = re.sub(r'\d+', '#', line)
                if len(line) < 4 or row['command'] in copied:
                    continue
                seen = out.setdefault(key, [0, line, collections.Counter()])
                seen[0] += 1
                seen[2][row['command']] += 1
    return out


COPIED = ('/listnext', '/upload', '/kit', '/drafts community', '/storekit')


def main(argv):
    found = lines(json.loads(Path(argv[0]).read_text()), COPIED)
    most = next((int(a) for a in argv[1:] if a.isdigit()), 100)
    rows = sorted(((hard(line), n, line, commands) for n, line, commands in found.values()), key=lambda r: (-r[0], -r[1]))
    for marks, n, line, commands in rows if '--all' in argv else rows[:most]:
        print(f"{marks} x{n} {commands.most_common(1)[0][0]} | {line[:260]}")
    print(f'{len(rows)} different lines; hard (6 marks or more): {sum(r[0] >= 6 for r in rows)}')


if __name__ == '__main__':
    main(sys.argv[1:])
