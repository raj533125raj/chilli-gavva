#!/usr/bin/env python3
"""V6-I-1: open the files a buyer gets in a real office program and look for what a buyer would see.

  python tools/office_check.py [--folder PRODUCT_FOLDER ...] [--kinds sheets resume] [--minutes 20] [--json FILE]

Without --folder one test product of every kind is built in a temporary folder. LibreOffice opens each workbook and each
document and calculates everything again. Looked for: cells with an error (#REF!, #NAME?, #DIV/0! ...), numbers that
do not fit (###), empty pages, and words of the file that are missing on the pages. Without LibreOffice nothing is
checked and the answer says so (code 0); with it, code 1 means that something was found.
"""
import argparse
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
for folder in (ROOT, ROOT / 'tools'):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

KINDS = ('.xlsx', '.docx')
PLACES = ('soffice', 'libreoffice', '/Applications/LibreOffice.app/Contents/MacOS/soffice')
SHEET = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
WORD = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
# "Always calculate again when an Excel file is opened": otherwise the numbers saved in the file would be believed.
SETTINGS = '''<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>
</oor:items>
'''


def program():
    return next((found for found in map(shutil.which, PLACES) if found), None)


def open_and_save(office, path, kind, home, seconds):
    """The file as the office program saves it again (kind: 'pdf' or 'xlsx')."""
    profile, out = Path(home) / 'profile', Path(tempfile.mkdtemp(dir=home))
    if not profile.exists():
        (profile / 'user').mkdir(parents=True)
        (profile / 'user' / 'registrymodifications.xcu').write_text(SETTINGS)
    subprocess.run([office, f'-env:UserInstallation={profile.as_uri()}', '--headless', '--norestore', '--convert-to', kind, '--outdir', str(out), str(path)],
                   check=True, capture_output=True, timeout=max(5, seconds))
    return next(out.glob('*.' + kind))


def error_cells(path):
    """['Sheet!B4 #REF!', ...] of a workbook."""
    found = []
    with zipfile.ZipFile(path) as book:
        names = [sheet.get('name') for sheet in ET.fromstring(book.read('xl/workbook.xml')).iter(SHEET + 'sheet')]
        for number, name in enumerate(names, 1):
            for cell in ET.fromstring(book.read(f'xl/worksheets/sheet{number}.xml')).iter(SHEET + 'c'):
                if cell.get('t') == 'e':
                    found.append(f"{name}!{cell.get('r')} {cell.findtext(SHEET + 'v')}")
    return found


def document_words(path):
    with zipfile.ZipFile(path) as document:
        body = ET.fromstring(document.read('word/document.xml'))
    return [''.join(text.text or '' for text in part.iter(WORD + 't')) for part in body.iter(WORD + 'p')]


def pages(pdf):
    text = subprocess.run(['pdftotext', '-layout', str(pdf), '-'], check=True, capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
    return text.split('\f')[:-1]


def _plain(text):
    return re.sub(r'\W+', '', text).lower()


def check_file(office, path, home, seconds=120):
    """What a buyer would stumble over in this one file: [] when it is good."""
    path, problems = Path(path), []
    try:
        if path.suffix == '.xlsx':
            cells = error_cells(open_and_save(office, path, 'xlsx', home, seconds))
            if cells:
                problems.append(f'{len(cells)} cells with an error: ' + ', '.join(cells[:5]))
        shown = pages(open_and_save(office, path, 'pdf', home, seconds))
    except (OSError, StopIteration, KeyError, ET.ParseError, zipfile.BadZipFile, subprocess.SubprocessError) as problem:
        return problems + [f'could not be opened: {type(problem).__name__}']
    empty = [str(number) for number, text in enumerate(shown, 1) if not text.strip()]
    if empty or not shown:
        problems.append('empty pages: ' + (', '.join(empty[:10]) or 'all'))
    narrow = sum(len(re.findall(r'#{3,}', text)) for text in shown)
    if narrow:
        problems.append(f'{narrow} numbers do not fit in their column (###)')
    if path.suffix == '.docx':
        seen = _plain(' '.join(shown))
        missing = [line.strip() for line in document_words(path) if len(_plain(line)) >= 3 and _plain(line) not in seen
                   and any(_plain(word) not in seen for word in line.split())]
        if missing:
            problems.append(f'{len(missing)} lines are not on the pages: ' + ' / '.join(line[:40] for line in missing[:3]))
    return problems


def files_of(folder, home):
    """The office files of a product: next to each other or inside its zip files."""
    found = {}
    for path in sorted(Path(folder).rglob('*')):
        if path.suffix in KINDS:
            found.setdefault(path.name, path)
        elif path.suffix == '.zip':
            with zipfile.ZipFile(path) as package:
                for member in package.infolist():
                    name = Path(member.filename).name
                    if Path(name).suffix in KINDS and name not in found:
                        target = Path(tempfile.mkdtemp(dir=home)) / name
                        target.write_bytes(package.read(member))
                        found[name] = target
    return found


def build(kinds, folder):
    """{kind: product folder} of one test product of every kind (or of the named kinds)."""
    import contextlib
    import product_builder
    import sell_proof
    made = {}
    for number, kind in enumerate(sell_proof.FORMAT_ORDER, 1):
        if kinds and kind not in kinds:
            continue
        with contextlib.redirect_stdout(io.StringIO()):
            made[kind] = Path(folder) / product_builder.build_product(sell_proof.spec_for(kind), 880000 + number, out_dir=str(folder))
    return made


def run(folders=(), kinds=(), minutes=20, office=None):
    """{'program': bool, 'files': {'product/file': [problems]}, 'not_checked': [...]}"""
    office = office or program()
    if not office or not shutil.which('pdftotext'):
        return {'program': False, 'files': {}, 'not_checked': ['LibreOffice or poppler is not on this machine']}
    end, answer = time.monotonic() + minutes * 60, {'program': True, 'files': {}, 'not_checked': []}
    with tempfile.TemporaryDirectory(prefix='office_') as home:
        chosen = {Path(folder).name: Path(folder) for folder in folders} or build(kinds, Path(home) / 'products')
        for label, folder in chosen.items():
            for name, path in files_of(folder, home).items():
                left = end - time.monotonic()
                if left < 5:
                    answer['not_checked'].append(f'{label}/{name}')
                else:
                    answer['files'][f'{label}/{name}'] = check_file(office, path, home, min(120, left))
    return answer


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--folder', nargs='*', default=())
    parser.add_argument('--kinds', nargs='*', default=())
    parser.add_argument('--minutes', type=float, default=20)
    parser.add_argument('--json', type=Path)
    args = parser.parse_args(argv)
    answer = run(args.folder, args.kinds, args.minutes)
    if args.json:
        args.json.write_text(json.dumps(answer, indent=1))
    bad = {name: problems for name, problems in answer['files'].items() if problems}
    print(f"Office check: {len(answer['files'])} files opened, {len(bad)} with a problem, {len(answer['not_checked'])} not checked")
    for name, problems in bad.items():
        print(' ', name, *problems, sep=' | ')
    for name in answer['not_checked'][:10]:
        print('  not checked:', name)
    return int(bool(bad))


if __name__ == '__main__':
    raise SystemExit(main())
