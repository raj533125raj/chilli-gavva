"""docx_writer.py — real Word files with the standard library only (T2-B-1).

Real styles, real bullets and numbering, tab stops, header and footer, links, page breaks, lines that stay
together, A4 and US Letter. The part list and the order of every element follow the Office Open XML schema, so
Word, Google Docs and LibreOffice open the file without a repair message. The same input gives the same bytes.

    doc = Doc("Letter", LOOKS["classic"], title="Resume")
    doc.para("Maya Example", "Title")
    doc.heading("Experience")
    doc.split("Office Assistant, Northside Clinic", "2022 - 2026", bold=True)
    doc.bullet("Sorted 60 letters a day ...")
    doc.save(path)

Text may hold **bold** parts and [words](https://address) links. A plain [hint] stays a visible hint.
"""
import re
import zipfile
from xml.sax.saxutils import escape, quoteattr

PAPER = {"A4": (11906, 16838), "Letter": (12240, 15840)}         # twentieths of a point
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_REL = _R
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_WHEN = (2026, 1, 1, 0, 0, 0)                                      # a fixed file date: same input = same file

# One look = fonts, colour, heading form and spacing. Only fonts every office program has or replaces well.
LOOKS = {
    "classic": {"font": "Georgia", "head_font": "Georgia", "accent": "1F2933", "size": 21, "title": 40,
                "title_align": "center", "heading": "rule", "caps": True, "margin": 1080},
    "modern": {"font": "Calibri", "head_font": "Calibri", "accent": "1E5A7A", "size": 22, "title": 52,
               "title_align": "left", "heading": "bar", "caps": False, "margin": 1080},
    "fresh": {"font": "Arial", "head_font": "Arial", "accent": "386641", "size": 20, "title": 44,
              "title_align": "left", "heading": "top", "caps": False, "margin": 1080},
    "bridge": {"font": "Cambria", "head_font": "Calibri", "accent": "823625", "size": 22, "title": 44,
               "title_align": "left", "heading": "band", "caps": True, "margin": 1080},
    "guide": {"font": "Calibri", "head_font": "Calibri", "accent": "1E3A8A", "size": 22, "title": 48,
              "title_align": "left", "heading": "rule", "caps": False, "margin": 1080},
}
_INLINE = re.compile(r"\*\*(.+?)\*\*|\[([^\]]+)\]\((https?://[^)\s]+|mailto:[^)\s]+)\)")
_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")      # characters XML 1.0 does not allow


def _clean(text):
    return escape(_BAD.sub("", str(text)))


class Doc:
    def __init__(self, paper="Letter", look=None, title="", header="", footer="", subject=""):
        if paper not in PAPER:
            raise ValueError("paper must be A4 or Letter")
        self.paper, self.look, self.title, self.subject = paper, dict(look or LOOKS["guide"]), title, subject
        self.header, self.footer = header, footer
        self.body, self.links, self.lists, self._open_list = [], [], 0, False
        self._break = False

    # ---- text -----------------------------------------------------------------------------------------
    @property
    def width(self):
        return PAPER[self.paper][0] - 2 * self.look["margin"]

    def _run(self, text, bold=False, props=""):
        inside = ("<w:b/>" if bold else "") + props
        parts = str(text).split("\t")
        body = "<w:tab/>".join(f'<w:t xml:space="preserve">{_clean(part)}</w:t>' if part else "" for part in parts)
        return f"<w:r>{f'<w:rPr>{inside}</w:rPr>' if inside else ''}{body}</w:r>"

    def _runs(self, text, bold=False):
        out, at, text = [], 0, str(text)
        for match in _INLINE.finditer(text):
            if match.start() > at:
                out.append(self._run(text[at:match.start()], bold))
            if match.group(1) is not None:
                out.append(self._run(match.group(1), True))
            else:
                self.links.append(match.group(3))
                run = self._run(match.group(2), bold, '<w:rStyle w:val="Hyperlink"/>') if not bold else \
                    f'<w:r><w:rPr><w:rStyle w:val="Hyperlink"/><w:b/></w:rPr><w:t xml:space="preserve">{_clean(match.group(2))}</w:t></w:r>'
                out.append(f'<w:hyperlink r:id="rLink{len(self.links)}" w:history="1">{run}</w:hyperlink>')
            at = match.end()
        if at < len(text) or not out:
            out.append(self._run(text[at:], bold))
        return "".join(out)

    def _p(self, style, runs, keep_next=False, extra=""):
        """extra = already ordered pPr children that come after keepLines / pageBreakBefore."""
        ppr = "" if style == "Normal" else f'<w:pStyle w:val="{style}"/>'
        ppr += "<w:keepNext/>" if keep_next else ""
        ppr += "<w:pageBreakBefore/>" if self._break else ""
        self._break = False
        ppr += extra
        self.body.append(f"<w:p>{f'<w:pPr>{ppr}</w:pPr>' if ppr else ''}{runs}</w:p>")

    def para(self, text, style="Normal", keep_next=False, bold=False):
        self._open_list = False
        self._p(style, self._runs(text, bold), keep_next)

    def heading(self, text, level=1):
        self._open_list = False
        self._p(f"Heading{level}", self._runs(text))               # keepNext is part of the heading styles

    def split(self, left, right, bold=False, style="Entry"):
        """One line: left text, and right text at the right margin (a real tab stop, no table)."""
        self._open_list = False
        self._p(style, self._runs(left, bold) + '<w:r><w:tab/></w:r>' + self._runs(right), True)

    @staticmethod
    def _list(number):
        """The list is named in the paragraph too: some programs ignore a list that only the style names."""
        return f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{number}"/></w:numPr>'

    def bullet(self, text, keep_next=False):
        self._open_list = False
        self._p("ListBullet", self._runs(text), keep_next, self._list(1))

    def check(self, text):
        self._open_list = False
        self._p("ListCheck", self._runs(text), extra=self._list(2))

    def number(self, text):
        """The next step of the current numbered list; any other paragraph ends the list (the next starts at 1)."""
        if not self._open_list:
            self.lists += 1
        self._p("ListNumber", self._runs(text), extra=self._list(10 + self.lists))
        self._open_list = True

    def page_break(self):
        """The next paragraph starts a new page (no empty paragraph is left behind)."""
        self._open_list, self._break = False, True

    def table(self, rows, widths, header=True):
        """A simple grid with a repeated header row. widths = shares of the text width."""
        self._open_list = False
        if self._break:                                            # a table cannot carry a page break itself
            self._p("Small", self._run(""))
        total = sum(widths)
        cols = [int(self.width * w / total) for w in widths]
        line = "".join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="A9B4BC"/>'
                       for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
        out = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(cols)}" w:type="dxa"/><w:tblBorders>{line}</w:tblBorders>'
               '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="100" w:type="dxa"/>'
               '<w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
               + "".join(f'<w:gridCol w:w="{w}"/>' for w in cols) + "</w:tblGrid>"]
        for index, row in enumerate(rows):
            head = header and index == 0
            out.append('<w:tr><w:trPr><w:cantSplit/>' + ("<w:tblHeader/>" if head else "") + "</w:trPr>")
            for width, cell in zip(cols, row):
                shade = f'<w:shd w:val="clear" w:color="auto" w:fill="{self.tint()}"/>' if head else ""
                out.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shade}</w:tcPr>'
                           f'<w:p><w:pPr><w:pStyle w:val="Cell"/></w:pPr>{self._runs(cell, head)}</w:p></w:tc>')
            out.append("</w:tr>")
        self.body.append("".join(out) + "</w:tbl>")
        self._p("Small", self._run(""))                            # Word needs a paragraph after a table

    def tint(self, share=0.88):
        rgb = [int(self.look["accent"][i:i + 2], 16) for i in (0, 2, 4)]
        return "".join(f"{round(c + (255 - c) * share):02X}" for c in rgb)

    # ---- parts ----------------------------------------------------------------------------------------
    def _style(self, sid, name, ppr="", rpr="", based="Normal", following="", kind="paragraph"):
        return (f'<w:style w:type="{kind}" w:styleId="{sid}"><w:name w:val="{name}"/>'
                + (f'<w:basedOn w:val="{based}"/>' if based else "")
                + (f'<w:next w:val="{following}"/>' if following else "") + "<w:qFormat/>"
                + (f"<w:pPr>{ppr}</w:pPr>" if ppr else "") + (f"<w:rPr>{rpr}</w:rPr>" if rpr else "") + "</w:style>")

    def _styles(self):
        k = self.look
        size, accent = k["size"], k["accent"]
        fonts = '<w:rFonts w:ascii="{0}" w:hAnsi="{0}" w:eastAsia="{0}" w:cs="{0}"/>'
        head = fonts.format(k["head_font"])

        def border(side, weight, space):
            return f'<w:pBdr><w:{side} w:val="single" w:sz="{weight}" w:space="{space}" w:color="{accent}"/></w:pBdr>'
        form = {"rule": border("bottom", 8, 2), "bar": border("left", 36, 8), "top": border("top", 8, 4),
                "band": f'<w:shd w:val="clear" w:color="auto" w:fill="{self.tint(.86)}"/>'}[k["heading"]]
        caps = "<w:caps/>" if k["caps"] else ""
        spaced = '<w:spacing w:val="20"/>' if k["caps"] else ""
        align = f'<w:jc w:val="{k["title_align"]}"/>'
        right = f'<w:tabs><w:tab w:val="right" w:pos="{self.width}"/></w:tabs>'
        styles = [
            '<w:docDefaults><w:rPrDefault><w:rPr>' + fonts.format(k["font"]) + f'<w:sz w:val="{size}"/>'
            f'<w:szCs w:val="{size}"/><w:lang w:val="en-US" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
            '</w:docDefaults>',
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>',
            '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/>'
            '<w:uiPriority w:val="1"/><w:semiHidden/></w:style>',
            self._style("Title", "Title", f'<w:keepNext/><w:spacing w:before="0" w:after="40" w:line="240" w:lineRule="auto"/>{align}',
                        f'{head}<w:b/><w:color w:val="{accent}"/><w:sz w:val="{k["title"]}"/>', following="Normal"),
            self._style("Subtitle", "Subtitle", f'<w:spacing w:before="0" w:after="60"/>{align}',
                        f'{head}<w:color w:val="{accent}"/><w:sz w:val="{size + 4}"/>', following="Normal"),
            self._style("Contact", "Contact line", f'<w:spacing w:before="0" w:after="120"/>{align}', f'<w:sz w:val="{size - 1}"/>'),
            self._style("Heading1", "heading 1", f'<w:keepNext/><w:keepLines/>{form}<w:spacing w:before="220" w:after="90"/>'
                        '<w:outlineLvl w:val="0"/>', f'{head}<w:b/>{caps}<w:color w:val="{accent}"/>{spaced}<w:sz w:val="{size + 4}"/>',
                        following="Normal"),
            self._style("Heading2", "heading 2", '<w:keepNext/><w:keepLines/><w:spacing w:before="160" w:after="60"/>'
                        '<w:outlineLvl w:val="1"/>', f'{head}<w:b/><w:color w:val="{accent}"/><w:sz w:val="{size + 1}"/>',
                        following="Normal"),
            self._style("Entry", "Entry line", f'<w:keepNext/><w:keepLines/>{right}<w:spacing w:before="90" w:after="30"/>'),
            self._style("ListBullet", "List Bullet", '<w:keepLines/><w:numPr><w:numId w:val="1"/></w:numPr>'
                        '<w:spacing w:before="0" w:after="50"/><w:ind w:left="340" w:hanging="260"/>'),
            self._style("ListCheck", "List Check", '<w:keepLines/><w:numPr><w:numId w:val="2"/></w:numPr>'
                        '<w:spacing w:before="0" w:after="70"/><w:ind w:left="420" w:hanging="340"/>'),
            self._style("ListNumber", "List Number", '<w:keepLines/><w:spacing w:before="0" w:after="70"/>'
                        '<w:ind w:left="420" w:hanging="340"/>'),
            self._style("Hint", "Hint", '<w:spacing w:before="0" w:after="80"/>', '<w:i/><w:color w:val="52606B"/>'
                        f'<w:sz w:val="{size - 2}"/>'),
            self._style("Cell", "Table cell", '<w:spacing w:before="40" w:after="40" w:line="240" w:lineRule="auto"/>',
                        f'<w:sz w:val="{size - 2}"/>'),
            self._style("Small", "Small", '<w:spacing w:before="0" w:after="0" w:line="200" w:lineRule="exact"/>', '<w:sz w:val="16"/>'),
            self._style("Header", "header", f'{right}<w:spacing w:after="0"/>', '<w:color w:val="52606B"/><w:sz w:val="17"/>'),
            self._style("Footer", "footer", f'{right}<w:spacing w:after="0"/>', '<w:color w:val="52606B"/><w:sz w:val="17"/>'),
            self._style("Hyperlink", "Hyperlink", rpr='<w:color w:val="0B5394"/><w:u w:val="single"/>',
                        based="DefaultParagraphFont", kind="character"),
        ]
        return f'{_HEAD}<w:styles xmlns:w="{_W}">' + "".join(styles) + "</w:styles>"

    def _numbering(self):
        def level(kind, text, font=""):
            rpr = f'<w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}" w:hint="default"/></w:rPr>' if font else ""
            hang = ("340", "260") if kind == "bullet" and text == "\u2022" else ("420", "340")
            return (f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{kind}"/><w:lvlText w:val="{text}"/>'
                    f'<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{hang[0]}" w:hanging="{hang[1]}"/></w:pPr>{rpr}</w:lvl>')
        # Every numbered list has its own definition: it starts at 1 in every program, without an override.
        kinds = [(1, level("bullet", "\u2022")), (2, level("bullet", "\u2610", "Segoe UI Symbol"))]
        kinds += [(11 + i, level("decimal", "%1.")) for i in range(self.lists)]
        out = [f'<w:abstractNum w:abstractNumId="{number}"><w:multiLevelType w:val="singleLevel"/>{body}</w:abstractNum>'
               for number, body in kinds]
        out += [f'<w:num w:numId="{number}"><w:abstractNumId w:val="{number}"/></w:num>' for number, _body in kinds]
        return f'{_HEAD}<w:numbering xmlns:w="{_W}">' + "".join(out) + "</w:numbering>"

    def _edge(self, tag, text):
        """Header or footer; the footer ends with 'Page X of Y' (real page fields)."""
        def field(code):
            return (f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {code} </w:instrText></w:r>'
                    '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>')
        runs = self._run(text)
        if tag == "ftr":
            runs += '<w:r><w:tab/></w:r>' + self._run("Page ") + field("PAGE") + self._run(" of ") + field("NUMPAGES")
        style = "Footer" if tag == "ftr" else "Header"
        return (f'{_HEAD}<w:{tag} xmlns:w="{_W}" xmlns:r="{_R}"><w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr>{runs}</w:p></w:{tag}>')

    def parts(self):
        """{part name: xml text} of the whole package."""
        wide, high = PAPER[self.paper]
        margin = self.look["margin"]
        refs = ('<w:headerReference w:type="default" r:id="rHeader"/>' if self.header else "") + \
               ('<w:footerReference w:type="default" r:id="rFooter"/>' if self.footer else "")
        section = (f'<w:sectPr>{refs}<w:pgSz w:w="{wide}" w:h="{high}"/><w:pgMar w:top="{margin}" w:right="{margin}" '
                   f'w:bottom="{margin}" w:left="{margin}" w:header="560" w:footer="560" w:gutter="0"/></w:sectPr>')
        types = [("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"), ("settings", "settings")]
        rels = [("rStyles", "styles", "styles.xml"), ("rNumbering", "numbering", "numbering.xml"),
                ("rSettings", "settings", "settings.xml")]
        out = {"word/document.xml": f'{_HEAD}<w:document xmlns:w="{_W}" xmlns:r="{_R}"><w:body>{"".join(self.body)}{section}'
                                    '</w:body></w:document>',
               "word/styles.xml": self._styles(), "word/numbering.xml": self._numbering(),
               "word/settings.xml": f'{_HEAD}<w:settings xmlns:w="{_W}"><w:zoom w:percent="100"/><w:defaultTabStop w:val="720"/>'
                                    '<w:characterSpacingControl w:val="doNotCompress"/><w:compat><w:compatSetting '
                                    'w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'
                                    '</w:compat></w:settings>'}
        if self.header:
            out["word/header1.xml"] = self._edge("hdr", self.header)
            types.append(("header1", "header"))
            rels.append(("rHeader", "header", "header1.xml"))
        if self.footer:
            out["word/footer1.xml"] = self._edge("ftr", self.footer)
            types.append(("footer1", "footer"))
            rels.append(("rFooter", "footer", "footer1.xml"))
        package = "http://schemas.openxmlformats.org/package/2006"
        out["word/_rels/document.xml.rels"] = (
            f'{_HEAD}<Relationships xmlns="{package}/relationships">'
            + "".join(f'<Relationship Id="{rid}" Type="{_REL}/{kind}" Target="{target}"/>' for rid, kind, target in rels)
            + "".join(f'<Relationship Id="rLink{i}" Type="{_REL}/hyperlink" Target={quoteattr(url)} TargetMode="External"/>'
                      for i, url in enumerate(self.links, 1)) + "</Relationships>")
        out["docProps/core.xml"] = (
            f'{_HEAD}<cp:coreProperties xmlns:cp="{package}/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{_clean(self.title)}</dc:title><dc:subject>{_clean(self.subject)}</dc:subject></cp:coreProperties>')
        word = "application/vnd.openxmlformats-officedocument.wordprocessingml"
        out["[Content_Types].xml"] = (
            f'{_HEAD}<Types xmlns="{package}/content-types"><Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
            + "".join(f'<Override PartName="/word/{part}.xml" ContentType="{word}.{kind}+xml"/>' for part, kind in types)
            + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
        out["_rels/.rels"] = (
            f'{_HEAD}<Relationships xmlns="{package}/relationships"><Relationship Id="rId1" Type="{_REL}/officeDocument" '
            f'Target="word/document.xml"/><Relationship Id="rId2" Type="{package}/relationships/metadata/core-properties" '
            'Target="docProps/core.xml"/></Relationships>')
        return out

    def save(self, path):
        parts = self.parts()
        order = ["[Content_Types].xml", "_rels/.rels"] + sorted(set(parts) - {"[Content_Types].xml", "_rels/.rels"})
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in order:
                info = zipfile.ZipInfo(name, _WHEN)
                info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                archive.writestr(info, parts[name].encode("utf-8"))
        return path


def steady_zip(path):
    """Write a finished ZIP (also .xlsx) again with one fixed date, so the same input gives the same file every day."""
    import os
    with zipfile.ZipFile(path) as archive:
        parts = [(info.filename, archive.read(info)) for info in archive.infolist()]
    fresh = f"{path}.new"
    with zipfile.ZipFile(fresh, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in parts:
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            archive.writestr(info, data)
    os.replace(fresh, path)


def plain_sheet_names():
    """Call before a workbook is written. Python keeps ONE list of XML short names for the whole program; after a
    sitemap was written, workbooks came out with <ns0:sheet> instead of <sheet>, which some readers do not open."""
    import xml.etree.ElementTree as ET
    ET.register_namespace("", "http://schemas.openxmlformats.org/spreadsheetml/2006/main")
