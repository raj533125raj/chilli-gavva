"""Conservative static import-risk list for Excel files used in Sheets / Numbers.

This is a safety list, not a claim that an import has been tested in either app.
Common scalar formulas and ordinary 2D charts are the portable baseline.
"""
import re
import xml.etree.ElementTree as ET
import zipfile

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
BASELINE_FUNCTIONS = set('IF IFERROR SUM SUMIF SUMIFS COUNT COUNTIF COUNTIFS COUNTA N MAX MIN ROUND ROUNDUP '
                         'ROUNDDOWN INT ABS OR AND NOT ISNUMBER NPER INDEX MATCH REPT DATE EDATE TEXT '
                         'AVERAGE AVERAGEIF SMALL LARGE TODAY YEAR MONTH DAY LEN WEEKDAY'.split())
ARRAY_FUNCTIONS = {'FILTER', 'SORT', 'SORTBY', 'UNIQUE', 'SEQUENCE', 'RANDARRAY', 'LET', 'LAMBDA',
                   'BYROW', 'BYCOL', 'MAP', 'REDUCE', 'SCAN', 'MAKEARRAY', 'TAKE', 'DROP', 'VSTACK', 'HSTACK'}


def check(path):
    issues = []
    def issue(feature, apps, detail):
        item = {'feature': feature, 'apps': apps, 'detail': detail}
        if item not in issues:
            issues.append(item)
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if any(n.lower().endswith('vbaproject.bin') for n in names):
            issue('macros', ['Google Sheets', 'Numbers'], 'VBA does not travel as working automation; remove or rebuild it')
        if any(n.startswith('xl/externalLinks/') for n in names):
            issue('external links', ['Google Sheets', 'Numbers'], 'Linked workbook values need a separate import check')
        if any(n.startswith(('xl/model/', 'xl/queryTables/', 'xl/connections')) for n in names):
            issue('data connections', ['Google Sheets', 'Numbers'], 'External data/model refresh needs a separate import check')
        for name in names:
            if name.startswith('xl/worksheets/') and name.endswith('.xml'):
                xml = ET.fromstring(archive.read(name))
                for f in xml.iter(NS + 'f'):
                    formula = f.text or ''
                    if f.get('t') in ('array', 'dataTable') or re.search(r'(?<=[A-Za-z0-9])#', formula):
                        issue('array formula', ['Numbers', 'Google Sheets'], 'Array/spill behavior requires an app import test')
                    funcs = {n.removeprefix('_XLFN.').removeprefix('_XLWS.') for n in re.findall(r'([A-Za-z_][A-Za-z0-9_.]*)\s*\(', formula.upper())}
                    if funcs & ARRAY_FUNCTIONS:
                        issue('dynamic array functions', ['Numbers', 'Google Sheets'], ', '.join(sorted(funcs & ARRAY_FUNCTIONS)))
                    if 'SUMPRODUCT' in funcs:
                        issue('array expressions', ['Numbers'], 'SUMPRODUCT with Excel range arithmetic needs an import test')
                    other = funcs - BASELINE_FUNCTIONS - ARRAY_FUNCTIONS - {'SUMPRODUCT'}
                    if other:
                        issue('function review', ['Google Sheets', 'Numbers'], ', '.join(sorted(other)))
                    if re.search(r'\[[^]]+\].*!', formula):
                        issue('external links', ['Google Sheets', 'Numbers'], 'Formula points to a different workbook')
            if name.startswith('xl/charts/') and name.endswith('.xml'):
                xml = ET.fromstring(archive.read(name))
                for node in xml.iter():
                    tag = node.tag.rsplit('}', 1)[-1]
                    if tag.endswith('Chart') and tag not in ('barChart', 'lineChart', 'pieChart', 'areaChart', 'scatterChart'):
                        issue('chart type', ['Google Sheets', 'Numbers'], tag + ' needs an import test')
    return issues
