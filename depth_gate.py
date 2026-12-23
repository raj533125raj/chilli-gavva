"""depth_gate.py - T1-A-2: is a spreadsheet pack deep enough to sell?

check(folder) -> (ok, [reasons in simple words]). The folder may be a product folder (the .xlsx files) or an upload pack
(product.zip). Only spreadsheet products are measured; a planner PDF, a resume kit or wall art always passes here.
A NEW pack under the minimum is held with its reason (docs/T1-HANDOFF-stage_gate.patch); live packs are only reported.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import zipfile

MIN_TABS, MIN_LOG_ROWS, MIN_LIST_ROWS, MIN_FORMULAS = 6, 200, 15, 300
MIN_CHARTS, MIN_DROPDOWNS, MIN_EXAMPLE_ROWS = 1, 3, 8
SHEET_KINDS = {'sheets', 'biz_sheets', 'debt_payoff', 'couples_budget', 'family_budget', 'freelance_budget',
               'freelance_set_aside', 'sinking_funds', 'job_application'}


def _kind(folder):
    try:
        return json.loads((Path(folder) / 'build-format.json').read_text(encoding='utf-8')).get('format')
    except (OSError, ValueError, AttributeError):
        return None


def _names(source):
    source = Path(source)
    if source.is_dir():
        return [p.name for p in source.iterdir() if p.is_file()]
    with zipfile.ZipFile(source) as archive:
        return archive.namelist()


def is_sheet_pack(folder, source=None):
    """A product whose main thing is a workbook. A kit with Word files, or a planner with a small sheet, is not one."""
    kind = _kind(folder)
    if kind:
        return kind in SHEET_KINDS
    names = [n.lower() for n in _names(source or folder)]
    if not any(n.endswith('.xlsx') for n in names) or any(n.endswith('.docx') for n in names):
        return False
    stems = [Path(n).stem for n in names if n.endswith('.xlsx')]
    # A PDF beside the workbook is its guide (same name) or a planner of its own (another name).
    return all(any(Path(n).stem.startswith(s) for s in stems) or 'guide' in n for n in names if n.endswith('.pdf'))


def reasons(row):
    """What is missing, from the numbers of tools.depth_report.measure."""
    out = []
    if row.get('error'):
        return ['workbook cannot be read: ' + row['error']]
    if not row.get('workbooks'):
        return ['no workbook in the pack']
    if row['tab_count'] < MIN_TABS:
        out.append(f"{row['tab_count']} tabs, needs {MIN_TABS}")
    for name, rows in row['log_rows'].items():
        if rows < MIN_LOG_ROWS:
            out.append(f'tab "{name}" has {rows} ready rows, needs {MIN_LOG_ROWS}')
    for name, rows in row.get('list_rows', {}).items():
        if rows < MIN_LIST_ROWS:
            out.append(f'list tab "{name}" has {rows} ready rows, needs {MIN_LIST_ROWS}')
    if row['formulas'] < MIN_FORMULAS:
        out.append(f"{row['formulas']} formulas, needs {MIN_FORMULAS}")
    if row['dashboard_charts'] < MIN_CHARTS:
        out.append('no dashboard with a chart')
    if row['dropdowns'] < MIN_DROPDOWNS:
        out.append(f"{row['dropdowns']} drop-down lists, needs {MIN_DROPDOWNS}")
    if row['errors']:
        out.append(f"{row['errors']} formulas show an error")
    if not row['start_here']:
        out.append('no Start Here tab')
    if row['example_rows'] < MIN_EXAMPLE_ROWS:
        out.append(f"filled example has {row['example_rows']} rows, needs {MIN_EXAMPLE_ROWS}")
    return out


def check(folder):
    """(True, []) = deep enough (or not a spreadsheet); (False, [reasons]) = hold it. Never raises on a bad file."""
    from tools import depth_report
    folder = Path(folder)
    archive = folder if folder.suffix.lower() == '.zip' else folder / 'product.zip'
    source = archive if archive.is_file() else folder
    try:
        if not is_sheet_pack(folder if folder.is_dir() else folder.parent, source):
            return True, []
        found = reasons(depth_report.measure(source))
    except Exception as error:                       # an unreadable pack is never "deep enough"
        return False, [f'pack cannot be measured ({type(error).__name__})']
    return not found, found


def line(folder):
    """One short line for a report: '' when the pack is fine."""
    ok, why = check(folder)
    return '' if ok else 'Depth: ' + '; '.join(why[:3])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folders', nargs='+', type=Path)
    bad = 0
    for folder in parser.parse_args(argv).folders:
        ok, why = check(folder)
        bad += not ok
        print(f"{folder}: {'deep enough' if ok else 'HOLD - ' + '; '.join(why)}")
    return int(bool(bad))


if __name__ == '__main__':
    sys.exit(main())
