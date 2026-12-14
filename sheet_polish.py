"""Accessible, editable, password-free workbook presentation for builder helpers."""
from __future__ import annotations

import copy
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from product_builder import Workbook as BaseWorkbook, _xlsx_styles, _write_zip, _col

NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
Q = '{' + NS + '}'
ET.register_namespace('', NS)


def styles():
    root = ET.fromstring(_xlsx_styles())
    fills = root.find(Q + 'fills')
    fills.append(ET.fromstring('<fill><patternFill patternType="solid"><fgColor rgb="FFE8F2FA"/>'
                               '<bgColor indexed="64"/></patternFill></fill>'))
    fills.set('count', str(len(fills)))
    xfs = root.find(Q + 'cellXfs')
    for i, xf in enumerate(xfs):
        xf.set('applyProtection', '1')
        ET.SubElement(xf, Q + 'protection', locked='1' if i >= 9 or i in (1, 5, 6) else '0')
    for base in list(xfs)[:9]:
        xf = copy.deepcopy(base)
        xf.set('fillId', '4'); xf.set('applyFill', '1')
        xf.find(Q + 'protection').set('locked', '0')
        xfs.append(xf)
    xfs.set('count', str(len(xfs)))
    dxfs = ET.SubElement(root, Q + 'dxfs', count='1')
    dxf = ET.SubElement(dxfs, Q + 'dxf')
    font = ET.SubElement(dxf, Q + 'font')
    ET.SubElement(font, Q + 'b')
    ET.SubElement(font, Q + 'color', rgb='FF8C1717')
    fill = ET.SubElement(dxf, Q + 'fill')
    pattern = ET.SubElement(fill, Q + 'patternFill', patternType='solid')
    ET.SubElement(pattern, Q + 'fgColor', rgb='FFF8DEDE')
    ET.SubElement(pattern, Q + 'bgColor', indexed='64')
    return ET.tostring(root, encoding='unicode')


class Workbook(BaseWorkbook):
    """Same small builder interface, with explicit input cells and print variants."""
    def __init__(self, title='Workbook', paper='A4'):
        super().__init__()
        if paper not in ('A4', 'Letter'):
            raise ValueError('paper must be A4 or Letter')
        self.title, self.paper = str(title), paper

    @staticmethod
    def input(sheet, row, col, style=0, value=None):
        sheet['cells'][row, col] = (value, style + 18, None)

    def _sheet_xml(self, sheet):
        xml = ET.fromstring(super()._sheet_xml(sheet))
        # sheetPr precedes sheetViews; fitToPage is needed in addition to pageSetup.
        properties = ET.Element(Q + 'sheetPr')
        ET.SubElement(properties, Q + 'pageSetUpPr', fitToPage='1')
        xml.insert(0, properties)
        data = xml.find(Q + 'sheetData')
        rows = {int(row.get('r')): row for row in data}
        for (r, c), (value, style, formula) in sheet['cells'].items():
            if formula or value not in (None, ''):
                continue
            row = rows.get(r)
            if row is None:
                row = ET.SubElement(data, Q + 'row', r=str(r)); rows[r] = row
            ref = _col(c) + str(r)
            ET.SubElement(row, Q + 'c', r=ref, s=str(style))
        for row in data:
            row[:] = sorted(row, key=lambda cell: _column(cell.get('r')))
        data[:] = sorted(data, key=lambda row: int(row.get('r')))
        # ECMA-376 order: sheetData, protection, filter, CF, validation, margins, setup, header/footer.
        index = list(xml).index(data) + 1
        protection = ET.Element(Q + 'sheetProtection', sheet='1', objects='1', scenarios='1',
                                selectLockedCells='0', selectUnlockedCells='0', formatCells='0',
                                formatColumns='0', formatRows='0', autoFilter='0', sort='0')
        xml.insert(index, protection); index += 1
        for sqref, formula in sheet.get('conditions', []):
            cf = ET.Element(Q + 'conditionalFormatting', sqref=sqref)
            rule = ET.SubElement(cf, Q + 'cfRule', type='expression', dxfId='0', priority=str(index))
            ET.SubElement(rule, Q + 'formula').text = formula.lstrip('=')
            xml.insert(index, cf); index += 1
        ET.SubElement(xml, Q + 'pageSetup', paperSize='9' if self.paper == 'A4' else '1',
                      orientation='landscape' if len(sheet.get('widths', [])) > 5 else 'portrait',
                      fitToWidth='1', fitToHeight='0', blackAndWhite='1')
        header = ET.SubElement(xml, Q + 'headerFooter')
        ET.SubElement(header, Q + 'oddHeader').text = '&C' + self.title.replace('&', '&&')[:90]
        ET.SubElement(header, Q + 'oddFooter').text = '&L' + self.paper + '&RPage &P of &N'
        return ET.tostring(xml, encoding='unicode')

    def save(self, path):
        # Reuse packaging from the shared stdlib writer; only presentation is replaced.
        super().save(path)
        with zipfile.ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        files['xl/styles.xml'] = styles()
        workbook = ET.fromstring(files['xl/workbook.xml'])
        defined = ET.Element(Q + 'definedNames')
        for i, sheet in enumerate(self.sheets):
            title = "'" + sheet['name'].replace("'", "''") + "'!$1:$1"
            ET.SubElement(defined, Q + 'definedName', name='_xlnm.Print_Titles', localSheetId=str(i)).text = title
        workbook.insert(list(workbook).index(workbook.find(Q + 'calcPr')), defined)
        files['xl/workbook.xml'] = ET.tostring(workbook, encoding='unicode')
        _write_zip(path, files)


def _column(address):
    total = 0
    for char in address:
        if char.isdigit():
            break
        total = total * 26 + ord(char) - 64
    return total
