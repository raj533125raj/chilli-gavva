"""Accessible, editable, password-free workbook presentation for builder helpers."""
from __future__ import annotations

import copy
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape

from product_builder import Workbook as BaseWorkbook, _xlsx_styles, _write_zip, _col

NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
Q = '{' + NS + '}'
ET.register_namespace('', NS)


def styles(locale='us'):
    root = ET.fromstring(_xlsx_styles(locale))   # Q1-D-1: 'in' = DD/MM/YYYY dates, no dollar sign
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
    def __init__(self, title='Workbook', paper='A4', locale='us'):
        super().__init__(locale=locale)
        if paper not in ('A4', 'Letter'):
            raise ValueError('paper must be A4 or Letter')
        self.title, self.paper = str(title), paper
        self.names = {}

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
        if sheet.get('formula_validations') or sheet.get('number_limits'):
            validation = xml.find(Q + 'dataValidations')
            if validation is None:
                validation = ET.Element(Q + 'dataValidations')
                margins = xml.find(Q + 'pageMargins')
                xml.insert(list(xml).index(margins), validation)
            for sqref, source in sheet.get('formula_validations', []):
                item = ET.SubElement(validation, Q + 'dataValidation', type='list', allowBlank='1', showErrorMessage='1', sqref=sqref)
                ET.SubElement(item, Q + 'formula1').text = source
            for sqref, low, high in sheet.get('number_limits', []):
                item = ET.SubElement(validation, Q + 'dataValidation', type='decimal', operator='between',
                                     allowBlank='1', showErrorMessage='1', errorStyle='stop', sqref=sqref)
                ET.SubElement(item, Q + 'formula1').text = str(low)
                ET.SubElement(item, Q + 'formula2').text = str(high)
            validation.set('count', str(len(validation)))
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
        files['xl/styles.xml'] = styles(self.locale)
        workbook = ET.fromstring(files['xl/workbook.xml'])
        for element, sheet in zip(workbook.find(Q + 'sheets'), self.sheets):
            if sheet.get('hidden'):
                element.set('state', 'hidden')
        defined = ET.Element(Q + 'definedNames')
        for name, formula in self.names.items():
            ET.SubElement(defined, Q + 'definedName', name=name).text = formula
        for i, sheet in enumerate(self.sheets):
            title = "'" + sheet['name'].replace("'", "''") + "'!$1:$1"
            ET.SubElement(defined, Q + 'definedName', name='_xlnm.Print_Titles', localSheetId=str(i)).text = title
        workbook.insert(list(workbook).index(workbook.find(Q + 'calcPr')), defined)
        files['xl/workbook.xml'] = ET.tostring(workbook, encoding='unicode')
        chart_count = 0
        types = ET.fromstring(files['[Content_Types].xml'])
        CT = '{http://schemas.openxmlformats.org/package/2006/content-types}'
        for index, sheet in enumerate(self.sheets, 1):
            if not sheet.get('chart'):
                continue
            chart_count += 1
            chart = sheet['chart']
            drawing = chart_count
            xml = ET.fromstring(files[f'xl/worksheets/sheet{index}.xml'])
            ET.SubElement(xml, Q + 'drawing', {'{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id': 'rIdChart'})
            files[f'xl/worksheets/sheet{index}.xml'] = ET.tostring(xml, encoding='unicode')
            files[f'xl/worksheets/_rels/sheet{index}.xml.rels'] = _relationships(
                'rIdChart', 'drawing', f'../drawings/drawing{drawing}.xml')
            files[f'xl/drawings/_rels/drawing{drawing}.xml.rels'] = _relationships(
                'rIdChart', 'chart', f'../charts/chart{chart_count}.xml')
            row = int(chart.get('row', 26))
            files[f'xl/drawings/drawing{drawing}.xml'] = f'''<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
 xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"
 xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><xdr:twoCellAnchor>
 <xdr:from><xdr:col>0</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{row}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>
 <xdr:to><xdr:col>5</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{row + 16}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>
 <xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="2" name="Monthly chart"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>
 <xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">
 <c:chart r:id="rIdChart"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor></xdr:wsDr>'''
            files[f'xl/charts/chart{chart_count}.xml'] = _chart_xml(chart)
            for name, kind in [(f'/xl/charts/chart{chart_count}.xml', 'drawingml.chart'),
                               (f'/xl/drawings/drawing{drawing}.xml', 'drawing')]:
                mime = 'application/vnd.openxmlformats-officedocument.' + kind + '+xml'
                ET.SubElement(types, CT + 'Override', PartName=name, ContentType=mime)
        files['[Content_Types].xml'] = ET.tostring(types, encoding='unicode')
        _write_zip(path, files)


def _relationships(identity, kind, target):
    return ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="{identity}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{kind}" '
            f'Target="{target}"/></Relationships>')


def _chart_xml(chart):
    title = escape(chart['title'])
    categories, values = escape(chart['categories']), escape(chart['values'])
    return f'''<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
 <c:chart><c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r><a:t>{title}</a:t></a:r></a:p></c:rich></c:tx></c:title>
 <c:plotArea><c:layout/><c:barChart><c:barDir val="col"/><c:grouping val="clustered"/>
 <c:ser><c:idx val="0"/><c:order val="0"/><c:tx><c:v>{title}</c:v></c:tx>
 <c:spPr><a:solidFill><a:srgbClr val="40566B"/></a:solidFill></c:spPr>
 <c:cat><c:strRef><c:f>{categories}</c:f></c:strRef></c:cat>
 <c:val><c:numRef><c:f>{values}</c:f></c:numRef></c:val></c:ser><c:gapWidth val="100"/><c:axId val="10"/><c:axId val="20"/></c:barChart>
 <c:catAx><c:axId val="10"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:axPos val="b"/><c:crossAx val="20"/>
 <c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/></c:catAx>
 <c:valAx><c:axId val="20"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:axPos val="l"/><c:majorGridlines/>
 <c:numFmt formatCode="0.00" sourceLinked="0"/><c:crossAx val="10"/><c:crosses val="autoZero"/></c:valAx>
 </c:plotArea><c:plotVisOnly val="1"/><c:dispBlanksAs val="zero"/></c:chart></c:chartSpace>'''


def _column(address):
    total = 0
    for char in address:
        if char.isdigit():
            break
        total = total * 26 + ord(char) - 64
    return total
