"""Accessible, editable, password-free workbook presentation for builder helpers."""
from __future__ import annotations

import copy
import re
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape

from product_builder import Workbook as BaseWorkbook, _xlsx_styles, _write_zip, _col, _xml

NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
Q = '{' + NS + '}'


# T1-G-1: named styles after the 27 shared ones (9 plain, 9 grey formula twins, 9 blue input twins).
(S_BAND, S_SECTION, S_KPI_LABEL, S_KPI_MONEY, S_KPI_NUM, S_KPI_TEXT, S_MONTH, S_PCT, S_INT, S_CALC_HEADER, S_NOTE,
 S_SHOW_MONEY, S_SHOW_DATE, S_SHOW_TEXT, S_SHOW_BOLD, S_CHOICE, S_KPI_PCT, S_CALC_TEXT, S_QUESTION, S_ANSWER) = range(27, 47)
ACCENT = '#2F5597'
SOFT_INK = 'FF5B6770'


def _mix(colour, share):
    """The colour mixed with white; share 0 = white, 1 = the colour."""
    rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return ''.join(f'{round(255 - (255 - c) * share):02X}' for c in rgb)


def styles(locale='us', accent=ACCENT):
    root = ET.fromstring(_xlsx_styles(locale))   # Q1-D-1: 'in' = DD/MM/YYYY dates, no dollar sign
    accent = accent if len(str(accent)) == 7 else ACCENT
    dark, soft = 'FF' + accent[1:].upper(), 'FF' + _mix(accent, .12)

    def add(parent, xml):
        parent.append(ET.fromstring(f'<x xmlns="{NS}">{xml}</x>')[0])
        parent.set('count', str(len(parent)))
        return len(parent) - 1

    fills = root.find(Q + 'fills')
    fill = lambda rgb: add(fills, f'<fill><patternFill patternType="solid"><fgColor rgb="{rgb}"/><bgColor indexed="64"/></patternFill></fill>')
    for old, new in (('FF2F5597', dark), ('FFD9D9D9', 'FFF0F2F4')):      # header band in the pack colour, quieter grey
        for node in fills.iter(Q + 'fgColor'):
            if node.get('rgb') == old:
                node.set('rgb', new)
    blue = fill('FFE8F2FA')
    soft_fill, calc_head, choice = fill(soft), fill('FF' + _mix('#46525C', .92)), fill('FFFFF4CF')
    fonts = root.find(Q + 'fonts')

    def font(size, colour, bold=False, italic=False):
        return add(fonts, '<font>' + ('<b/>' if bold else '') + ('<i/>' if italic else '')
                   + f'<sz val="{size}"/><color rgb="{colour}"/><name val="Calibri"/></font>')
    white18, section, label = font(18, 'FFFFFFFF', True), font(12, dark, True), font(10, SOFT_INK)
    big, note, bold11 = font(16, dark, True), font(10, SOFT_INK, italic=True), font(11, 'FF1F2933', True)
    borders = root.find(Q + 'borders')
    side = lambda tag: f'<{tag} style="thin"><color rgb="FFD5DCE1"/></{tag}>'
    line = add(borders, '<border>' + ''.join(map(side, ('left', 'right', 'top', 'bottom'))) + '<diagonal/></border>')
    formats = root.find(Q + 'numFmts')
    ET.SubElement(formats, Q + 'numFmt', numFmtId='166', formatCode='mmm yyyy')
    formats.set('count', str(len(formats)))
    xfs = root.find(Q + 'cellXfs')
    for i, xf in enumerate(xfs):
        xf.set('applyProtection', '1')
        ET.SubElement(xf, Q + 'protection', locked='1' if i >= 9 or i in (1, 5, 6) else '0')
    for base in list(xfs)[:9]:
        xf = copy.deepcopy(base)
        xf.set('fillId', str(blue)); xf.set('applyFill', '1')
        xf.find(Q + 'protection').set('locked', '0')
        xfs.append(xf)
    for i, xf in enumerate(xfs):                     # table cells get a thin grid, headings and free text do not
        if i % 9 in (0, 2, 3, 7, 8) and i >= 9 or i == 1:
            xf.set('borderId', str(line)); xf.set('applyBorder', '1')
    ET.SubElement(xfs[1], Q + 'alignment', wrapText='1', vertical='center')
    xfs[1].set('applyAlignment', '1')
    xfs[1][:] = sorted(xfs[1], key=lambda e: e.tag != Q + 'alignment')   # alignment precedes protection

    def named(number=0, font_id=0, fill_id=0, border=0, horizontal=None, wrap=False, locked=True, vertical='center'):
        xf = ET.SubElement(xfs, Q + 'xf', numFmtId=str(number), fontId=str(font_id), fillId=str(fill_id), borderId=str(border),
                           xfId='0', applyNumberFormat='1', applyFont='1', applyFill='1', applyBorder='1', applyAlignment='1',
                           applyProtection='1')
        align = ET.SubElement(xf, Q + 'alignment', vertical=vertical)
        if horizontal:
            align.set('horizontal', horizontal)
        if wrap:
            align.set('wrapText', '1')
        ET.SubElement(xf, Q + 'protection', locked='1' if locked else '0')
    grey = 3
    for spec in (dict(font_id=white18, fill_id=2), dict(font_id=section, fill_id=soft_fill),                       # band, section
                 dict(font_id=label, fill_id=soft_fill, horizontal='center'),                                      # KPI label
                 dict(number=164, font_id=big, fill_id=soft_fill, horizontal='center'),
                 dict(number=3, font_id=big, fill_id=soft_fill, horizontal='center'),
                 dict(font_id=big, fill_id=soft_fill, horizontal='center'),
                 dict(number=166, fill_id=grey, border=line, horizontal='left'),                                    # month
                 dict(number=9, fill_id=grey, border=line), dict(number=3, fill_id=grey, border=line),              # percent, whole
                 dict(font_id=1, fill_id=calc_head, border=line, wrap=True),                                        # calculated header
                 dict(font_id=note, wrap=True, vertical='top'),
                 dict(number=164, border=line), dict(number=165, border=line), dict(border=line), dict(font_id=bold11, border=line),
                 dict(font_id=bold11, fill_id=choice, border=line, locked=False),                                   # month choice
                 dict(number=9, font_id=big, fill_id=soft_fill, horizontal='center'),
                 dict(fill_id=grey, border=line), dict(font_id=bold11, wrap=True), dict(font_id=section, wrap=True, horizontal='right')):
        named(**spec)
    xfs.set('count', str(len(xfs)))
    dxfs = ET.SubElement(root, Q + 'dxfs', count='3')
    for ink, paper in (('FF8C1717', 'FFF8DEDE'), ('FF7A4B00', 'FFFFEFC9'), ('FF1E5B34', 'FFDDF1E3')):   # stop, soon, good
        dxf = ET.SubElement(dxfs, Q + 'dxf')
        node = ET.SubElement(dxf, Q + 'font')
        ET.SubElement(node, Q + 'b')
        ET.SubElement(node, Q + 'color', rgb=ink)
        pattern = ET.SubElement(ET.SubElement(dxf, Q + 'fill'), Q + 'patternFill', patternType='solid')
        ET.SubElement(pattern, Q + 'fgColor', rgb=paper)
        ET.SubElement(pattern, Q + 'bgColor', rgb=paper)
    return _xml(root)


class Workbook(BaseWorkbook):
    """Same small builder interface, with explicit input cells and print variants."""
    def __init__(self, title='Workbook', paper='A4', locale='us', accent=ACCENT):
        super().__init__(locale=locale)
        if paper not in ('A4', 'Letter'):
            raise ValueError('paper must be A4 or Letter')
        self.title, self.paper = str(title), paper
        self.names = {}
        self.accent = accent

    @staticmethod
    def input(sheet, row, col, style=0, value=None):
        sheet['cells'][row, col] = (value, style + 18, None)

    def _sheet_xml(self, sheet):
        xml = ET.fromstring(super()._sheet_xml(sheet))
        # sheetPr precedes sheetViews; fitToPage is needed in addition to pageSetup.
        properties = ET.Element(Q + 'sheetPr')
        if sheet.get('tab_color'):
            ET.SubElement(properties, Q + 'tabColor', rgb='FF' + sheet['tab_color'].lstrip('#').upper())
        if sheet.get('gridlines') is False:
            xml.find(Q + 'sheetViews/' + Q + 'sheetView').set('showGridLines', '0')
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
        saved = sheet.get('values') or {}
        for row in data:
            row[:] = sorted(row, key=lambda cell: _column(cell.get('r')))
            height = (sheet.get('heights') or {}).get(int(row.get('r')))
            if height:
                row.set('ht', str(height)); row.set('customHeight', '1')
            for cell in row if saved else ():
                value = saved.get(cell.get('r'))
                if value is not None and cell.find(Q + 'f') is not None:
                    if isinstance(value, bool):
                        cell.set('t', 'b'); value = int(value)
                    elif isinstance(value, str):
                        cell.set('t', 'str')
                    ET.SubElement(cell, Q + 'v').text = f'{value:.10g}' if isinstance(value, float) else str(value)
        data[:] = sorted(data, key=lambda row: int(row.get('r')))
        # ECMA-376 order: sheetData, protection, filter, CF, validation, margins, setup, header/footer.
        index = list(xml).index(data) + 1
        protection = ET.Element(Q + 'sheetProtection', sheet='1', objects='1', scenarios='1',
                                selectLockedCells='0', selectUnlockedCells='0', formatCells='0',
                                formatColumns='0', formatRows='0', autoFilter='0', sort='0')
        xml.insert(index, protection); index += 1
        if sheet.get('filter'):
            xml.insert(index, ET.Element(Q + 'autoFilter', ref=sheet['filter'])); index += 1
        if sheet.get('merges'):
            merged = ET.Element(Q + 'mergeCells', count=str(len(sheet['merges'])))
            for ref in sheet['merges']:
                ET.SubElement(merged, Q + 'mergeCell', ref=ref)
            xml.insert(index, merged); index += 1
        for sqref, formula, *look in sheet.get('conditions', []):
            cf = ET.Element(Q + 'conditionalFormatting', sqref=sqref)
            rule = ET.SubElement(cf, Q + 'cfRule', type='expression', dxfId=str(look[0] if look else 0), priority=str(index))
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
                      fitToWidth='1', fitToHeight='0')
        header = ET.SubElement(xml, Q + 'headerFooter')
        ET.SubElement(header, Q + 'oddHeader').text = '&C' + self.title.replace('&', '&&')[:90]
        ET.SubElement(header, Q + 'oddFooter').text = '&L' + self.paper + '&RPage &P of &N'
        return _xml(xml)

    def save(self, path):
        # Reuse packaging from the shared stdlib writer; only presentation is replaced.
        super().save(path)
        with zipfile.ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        files['xl/styles.xml'] = styles(self.locale, self.accent)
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
        for i, sheet in enumerate(self.sheets):
            if sheet.get('filter'):
                ref = re.sub(r'([A-Z]+)(\d+)', r'$\1$\2', sheet['filter'])
                ET.SubElement(defined, Q + 'definedName', name='_xlnm._FilterDatabase', localSheetId=str(i), hidden='1').text = (
                    "'" + sheet['name'].replace("'", "''") + "'!" + ref)
        workbook.insert(list(workbook).index(workbook.find(Q + 'calcPr')), defined)
        files['xl/workbook.xml'] = _xml(workbook)
        chart_count = drawing = 0
        types = ET.fromstring(files['[Content_Types].xml'])
        CT = '{http://schemas.openxmlformats.org/package/2006/content-types}'
        REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
        mime = 'application/vnd.openxmlformats-officedocument.'
        for index, sheet in enumerate(self.sheets, 1):
            charts = sheet.get('charts') or ([sheet['chart']] if sheet.get('chart') else [])
            if not charts:
                continue
            drawing += 1
            xml = ET.fromstring(files[f'xl/worksheets/sheet{index}.xml'])
            ET.SubElement(xml, Q + 'drawing', {REL: 'rIdChart'})
            files[f'xl/worksheets/sheet{index}.xml'] = _xml(xml)
            files[f'xl/worksheets/_rels/sheet{index}.xml.rels'] = _relationships(
                [('rIdChart', 'drawing', f'../drawings/drawing{drawing}.xml')])
            anchors, links = [], []
            for n, chart in enumerate(charts, 1):
                chart_count += 1
                links.append((f'rId{n}', 'chart', f'../charts/chart{chart_count}.xml'))
                anchors.append(_anchor(chart, n))
                files[f'xl/charts/chart{chart_count}.xml'] = _chart_xml(chart, self.accent)
                ET.SubElement(types, CT + 'Override', PartName=f'/xl/charts/chart{chart_count}.xml',
                              ContentType=mime + 'drawingml.chart+xml')
            files[f'xl/drawings/_rels/drawing{drawing}.xml.rels'] = _relationships(links)
            files[f'xl/drawings/drawing{drawing}.xml'] = (
                '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">' + ''.join(anchors) + '</xdr:wsDr>')
            ET.SubElement(types, CT + 'Override', PartName=f'/xl/drawings/drawing{drawing}.xml', ContentType=mime + 'drawing+xml')
        files['[Content_Types].xml'] = _xml(types)
        _write_zip(path, files)


def _anchor(chart, number):
    """Where one chart sits: 0-based column and row of its corners."""
    col, row = int(chart.get('col', 0)), int(chart.get('row', 26))
    to_col, to_row = int(chart.get('to_col', col + 5)), int(chart.get('to_row', row + 16))
    mark = lambda tag, c, r: (f'<xdr:{tag}><xdr:col>{c}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{r}</xdr:row>'
                              f'<xdr:rowOff>0</xdr:rowOff></xdr:{tag}>')
    return ('<xdr:twoCellAnchor>' + mark('from', col, row) + mark('to', to_col, to_row) +
            f'<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="{number + 1}" name="Chart {number}" '
            f'descr="{escape(chart["title"])}"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>'
            '<xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic>'
            '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
            f'<c:chart r:id="rId{number}"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor>')


def _relationships(rows):
    return ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(
        f'<Relationship Id="{identity}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{kind}" '
        f'Target="{target}"/>' for identity, kind, target in rows) + '</Relationships>')


def _chart_xml(chart, accent=ACCENT):
    """An ordinary bar chart (columns, or side bars with bars=True), one or two series; opens in Excel and Google Sheets."""
    title = escape(chart['title'])
    categories = escape(chart['categories'])
    series = chart.get('series') or [(chart['title'], chart['values'])]
    colours = [str(chart.get('colour') or accent).lstrip('#').upper(), 'D98E32', '7A8B99']
    small = '<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="900"/></a:pPr><a:endParaRPr lang="en-US"/></a:p></c:txPr>'
    body = ''.join(
        f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx><c:v>{escape(name)}</c:v></c:tx>'
        f'<c:spPr><a:solidFill><a:srgbClr val="{colours[i % 3]}"/></a:solidFill></c:spPr><c:invertIfNegative val="0"/>'
        f'<c:cat><c:strRef><c:f>{categories}</c:f></c:strRef></c:cat><c:val><c:numRef><c:f>{escape(values)}</c:f></c:numRef></c:val></c:ser>'
        for i, (name, values) in enumerate(series))
    side = bool(chart.get('bars'))
    legend = '<c:legend><c:legendPos val="b"/><c:overlay val="0"/></c:legend>' if len(series) > 1 else ''
    grid = '<c:majorGridlines><c:spPr><a:ln w="6350"><a:solidFill><a:srgbClr val="E1E6EA"/></a:solidFill></a:ln></c:spPr></c:majorGridlines>'
    return f'''<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
 <c:chart><c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="1200" b="1"/></a:pPr><a:r><a:rPr lang="en-US" sz="1200" b="1"/><a:t>{title}</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>
 <c:autoTitleDeleted val="0"/><c:plotArea><c:layout/><c:barChart><c:barDir val="{'bar' if side else 'col'}"/><c:grouping val="clustered"/><c:varyColors val="0"/>
 {body}<c:gapWidth val="60"/><c:axId val="10"/><c:axId val="20"/></c:barChart>
 <c:catAx><c:axId val="10"/><c:scaling><c:orientation val="{'maxMin' if side else 'minMax'}"/></c:scaling><c:delete val="0"/><c:axPos val="{'l' if side else 'b'}"/>{small}<c:crossAx val="20"/>
 <c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/></c:catAx>
 <c:valAx><c:axId val="20"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="{'b' if side else 'l'}"/>{grid}
 <c:numFmt formatCode="#,##0" sourceLinked="0"/>{small}<c:crossAx val="10"/><c:crosses val="{'max' if side else 'autoZero'}"/></c:valAx>
 </c:plotArea>{legend}<c:plotVisOnly val="1"/><c:dispBlanksAs val="zero"/></c:chart></c:chartSpace>'''


def _column(address):
    total = 0
    for char in address:
        if char.isdigit():
            break
        total = total * 26 + ord(char) - 64
    return total
