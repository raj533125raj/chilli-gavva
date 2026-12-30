"""tools/depth_report.py - T1-A-1: how much is really inside a product.zip.

For any product.zip (or a folder with buyer files): tabs, usable rows of each log tab, formulas, formula errors,
charts, drop-downs, colour rules, PDF pages, words in documents, size. Read-only; no network.

  python3 tools/depth_report.py path/to/product.zip [...]   # table for these files
  python3 tools/depth_report.py --types [--only sheets,biz_sheets]   # build every type of tools/sell_proof.py (temp folder)
  python3 tools/depth_report.py --drafts                    # every proven spreadsheet draft of draft_writer
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
GUIDE = re.compile(r'(?i)^(?:start here|instructions?|how to.*|read ?me|settings|lists|example.*|dashboard.*|contents)$')
CHECK_DAY = dt.date(2027, 1, 8)      # a fixed day, so two measurements of one file always agree


def _row(ref):
    return int(re.sub(r'\D', '', ref))


def _column(ref):
    return re.sub(r'\d', '', ref)


def sheet_kind(name, head, formula_columns, key_rows, prepared):
    """'guide', 'calculated' (the workbook fills in the key column) or 'log' (the buyer adds rows).
    key_rows: rows whose key cell already holds a text; prepared: all prepared rows."""
    if GUIDE.match(name.strip()) or len(head) < 2:
        return 'guide'
    typed = [h for h, letter in head[1:] if letter not in formula_columns and not re.search(r'(?i)\bnotes?\b', h)]
    if head[0][1] in formula_columns or (prepared and formula_columns and len(key_rows) * 2 >= len(prepared)
                                         and (not typed or len(key_rows) >= 10)):
        return 'calculated'
    return 'log'


def workbook_depth(data, errors=True):
    """Facts of one .xlsx (bytes)."""
    import sheet_check
    out = {'tabs': [], 'log_rows': {}, 'list_rows': {}, 'formulas': 0, 'errors': 0, 'charts': 0, 'dropdowns': 0, 'colour_rules': 0,
           'start_here': False, 'example_rows': 0, 'dashboard_charts': 0}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        out['charts'] = sum(bool(re.fullmatch(r'xl/charts/chart\d+\.xml', n)) for n in names)
        book = ET.fromstring(archive.read('xl/workbook.xml'))
        rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))}
        rid = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
        defined, lists = {n.get('name'): n.text or '' for n in book.iter(NS + 'definedName')}, set()
        for sheet in book.findall(NS + 'sheets/' + NS + 'sheet'):
            typed_keys = set()
            name, target = sheet.get('name'), rels[sheet.get(rid)]
            member = target.lstrip('/') if target.startswith('/') else 'xl/' + target
            xml = ET.fromstring(archive.read(member))
            hidden = sheet.get('state') == 'hidden'
            if not hidden:
                out['tabs'].append(name)
            head, formula_cells, typed_rows, ready = [], {}, set(), {}
            for cell in xml.iter(NS + 'c'):
                ref, formula = cell.get('r'), cell.find(NS + 'f')
                value = cell.findtext(NS + 'v') or ''.join(t.text or '' for t in cell.iter(NS + 't'))
                if formula is not None:
                    out['formulas'] += 1
                    formula_cells.setdefault(_column(ref), set()).add(_row(ref))
                elif _row(ref) == 1 and value:
                    head.append((value, _column(ref)))
                else:                                # an empty prepared cell or a typed value
                    ready.setdefault(_column(ref), set()).add(_row(ref))
                    if value:
                        typed_rows.add(_row(ref))
                        if head and _column(ref) == head[0][1]:
                            typed_keys.add(_row(ref))
            validations = list(xml.iter(NS + 'dataValidation'))
            out['dropdowns'] += sum(v.get('type') == 'list' for v in validations)
            out['colour_rules'] += len(list(xml.iter(NS + 'cfRule')))
            low = name.lower()
            out['start_here'] |= low in ('start here', 'instructions')
            if low.startswith('example'):
                out['example_rows'] = max(out['example_rows'], _filled_rows(xml))
            if 'dashboard' in low and any(n.endswith(Path(member).name + '.rels') for n in names):
                drawing = archive.read('xl/worksheets/_rels/' + Path(member).name + '.rels').decode()
                for number in re.findall(r'drawings/(drawing\d+\.xml)', drawing):
                    out['dashboard_charts'] += archive.read('xl/drawings/_rels/' + number + '.rels').decode().count('/charts/')
            formula_columns = {c for c, rows in formula_cells.items() if rows - {1}}
            key = head[0][1] if head else 'A'
            prepared = {r for rows in list(formula_cells.values()) + [ready.get(key, set())] for r in rows if r > 1}
            total = prepared & _total_rows(xml)
            prepared = {r for r in prepared if not total or r < min(total)}
            for validation in validations:           # a drop-down that reads another tab's first column: that tab is a list
                source = re.fullmatch(r"'?([^'!]+)'?!\$A\$\d+:\$A\$\d+", validation.findtext(NS + 'formula1') or '')
                source = source or re.fullmatch(r"'?([^'!]+)'?!\$A\$\d+:\$A\$\d+", defined.get(validation.findtext(NS + 'formula1') or '', ''))
                if source and source[1] != name:
                    lists.add(source[1])
            key_rows = typed_rows & typed_keys & prepared
            if sheet_kind(name, head, formula_columns, key_rows, prepared) == 'log' and not hidden:
                out['log_rows'][name] = len(prepared)
        out['list_rows'] = {n: r for n, r in out['log_rows'].items() if n in lists and r < 200}
        out['log_rows'] = {n: r for n, r in out['log_rows'].items() if n not in out['list_rows']}
    if errors:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'book.xlsx'
            path.write_bytes(data)
            _values, problems = sheet_check.Book(path, CHECK_DAY).calculate()
            out['errors'] = len(problems)
    return out


def _total_rows(xml):
    """Rows whose first cell starts with "total" (the tab is read once, not once for every row)."""
    seen, rows = set(), set()
    for cell in xml.iter(NS + 'c'):
        ref = cell.get('r') or ''
        if ref[:1] == 'A' and ref[1:].isdigit() and ref not in seen:
            seen.add(ref)
            if re.match(r'(?i)total', ''.join(t.text or '' for t in cell.iter(NS + 't'))):
                rows.add(int(ref[1:]))
    return rows


def _filled_rows(xml):
    """Example rows with at least 3 filled cells (typed or calculated), without the heading rows."""
    rows = {}
    for cell in xml.iter(NS + 'c'):
        if cell.find(NS + 'f') is not None or cell.findtext(NS + 'v') or any(t.text for t in cell.iter(NS + 't')):
            rows[_row(cell.get('r'))] = rows.get(_row(cell.get('r')), 0) + 1
    return max(0, sum(n >= 3 for n in rows.values()) - 1)


def _docx_words(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        text = re.sub(r'<[^>]+>', ' ', archive.read('word/document.xml').decode('utf-8', 'ignore'))
    return len(re.findall(r'\w+', text))


def measure(source, errors=True):
    """Depth of a product.zip (or a folder of buyer files). The deepest workbook speaks for the pack."""
    source = Path(source)
    files = {}
    if source.is_dir():
        files = {p.name: p.read_bytes() for p in sorted(source.iterdir()) if p.is_file() and not p.is_symlink()
                 and p.suffix.lower() in ('.xlsx', '.pdf', '.docx', '.zip', '.txt', '.md', '.csv')}
        size = sum(map(len, files.values()))
    else:
        with zipfile.ZipFile(source) as archive:
            files = {i.filename: archive.read(i) for i in archive.infolist() if not i.is_dir()}
        size = source.stat().st_size
    books = {n: workbook_depth(d, errors) for n, d in files.items() if n.lower().endswith('.xlsx')}
    main = max(books.values(), key=lambda b: (b['formulas'], len(b['tabs'])), default=None)
    pages = {n: len(re.findall(rb'/Type\s*/Page\b', d)) for n, d in files.items() if n.lower().endswith('.pdf')}
    row = {'files': sorted(files), 'size_kb': round(size / 1024, 1), 'pdf_pages': max(pages.values(), default=0),
           'words': sum(_docx_words(d) for n, d in files.items() if n.lower().endswith('.docx')), 'workbooks': len(books)}
    if main:
        row.update(main, tab_count=len(main['tabs']), errors=sum(b['errors'] for b in books.values()),
                   min_log_rows=min(main['log_rows'].values(), default=None))
    return row


@contextlib.contextmanager
def _no_pictures():
    """Listing pictures are not part of the buyer ZIP: skip them, so a measurement takes seconds."""
    import product_builder as pb
    from unittest.mock import patch
    with patch.object(pb, 'write_listing_images', lambda folder, spec=None: []):
        yield


def build_zip(spec, aid, root):
    """Build one product through product_builder and zip exactly its buyer files. Returns the ZIP path."""
    import product_builder as pb
    with _no_pictures():
        name = pb.build_product(spec, aid, str(root))
    folder = Path(root) / name
    wanted = set(pb.listed_files((folder / 'listing.md').read_text(encoding='utf-8')))
    target = folder / 'product.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.iterdir()):
            keep = path.suffix.lower() in ('.pdf', '.xlsx') or path.name in wanted or path.name in (
                'README.md', 'README.txt', 'LICENSE.txt')
            if path != target and keep and not path.name.startswith(('cover', 'preview')):
                pb.zip_file(archive, path)
    return target


def proven_specs():
    """[(job, spec)] for every proven spreadsheet draft and buyer angle of the no-AI writer."""
    import draft_writer
    import product_builder as pb
    out = []
    for spec in draft_writer.PROVEN:
        if spec['kind'] != 'sheets':
            continue
        text = draft_writer.compose(spec, spec['angles'][0])
        text = text[0] if isinstance(text, tuple) else text
        built, why = pb.fallback_spec('Budget Sheets Agent', text)
        if built is None:
            raise ValueError(f"{spec['job']}: {why}")
        out.append((spec['job'], built))
    return out


def _one(job):
    kind, name = job
    os.environ.setdefault('CHILLI_TEST', '1')
    import time
    started = time.time()
    with tempfile.TemporaryDirectory(prefix='depth-') as temp:
        if kind == 'type':
            from tools import sell_proof
            spec = sell_proof.spec_for(name)
        else:
            spec = dict(proven_specs())[name]
        try:
            row = measure(build_zip(spec, 1, temp))
        except Exception as error:                   # one broken type must not hide the others
            row = {'error': f'{type(error).__name__}: {error}'[:200]}
    return dict(row, name=name, seconds=round(time.time() - started, 1))


HEAD = ('Pack', 'Tabs', 'Rows per log tab', 'Formulas', 'Errors', 'Charts', 'Drop-downs', 'Colour rules', 'Example rows',
        'PDF pages', 'Words', 'KB', 'Sec')


def table(rows):
    lines = ['| ' + ' | '.join(HEAD) + ' |', '|' + '---|' * len(HEAD)]
    for r in rows:
        if r.get('error'):
            lines.append(f"| {r['name']} | {r['error']} |" + ' |' * (len(HEAD) - 2))
            continue
        logs = sorted(set((r.get('log_rows') or {}).values()))
        span = '-' if not logs else str(logs[0]) if len(logs) == 1 else f'{logs[0]}-{logs[-1]}'
        cells = [r['name'], r.get('tab_count', '-'), span] + [r.get(k, '-') for k in (
            'formulas', 'errors', 'charts', 'dropdowns', 'colour_rules', 'example_rows')]
        cells += [r['pdf_pages'] or '-', r['words'] or '-', r['size_kb'], r.get('seconds', '-')]
        lines.append('| ' + ' | '.join(map(str, cells)) + ' |')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('files', nargs='*', type=Path)
    parser.add_argument('--types', action='store_true')
    parser.add_argument('--drafts', action='store_true')
    parser.add_argument('--only', default='')
    parser.add_argument('--jobs', type=int, default=1, help='builds at the same time')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    os.environ.setdefault('CHILLI_TEST', '1')
    rows = [dict(measure(p), name=p.parent.name if p.name == 'product.zip' else p.name) for p in args.files]
    only = {s.strip() for s in args.only.split(',') if s.strip()}
    jobs = []
    if args.types:
        from tools import sell_proof
        jobs += [('type', k) for k in sell_proof.FORMAT_ORDER if not only or k in only]
    if args.drafts:
        jobs += [('draft', name) for name, _ in proven_specs() if not only or name in only]
    if jobs:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max(1, args.jobs)) as pool:
            rows += list(pool.map(_one, jobs))
    print(json.dumps(rows, indent=1, ensure_ascii=False) if args.json else table(rows))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
