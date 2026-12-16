"""Strict print contract for PDFs emitted by the product factory (stdlib only)."""
from pathlib import Path
import re
import zlib

TABLET_MARGIN = 5 * 72 / 25.4  # screen-content safe inset, also used by the visual audit


def is_factory_pdf(data):
    return b'/ChilliPrint (X23)' in data or b'/Producer (Chilli Gavva Product Builder)' in data


_CONTENTS_RX = re.compile(r"(?i)^(?:table of contents|contents|inside this pack|what.s inside|start here)\b"
                          r"|^Pages? \d+(?:-\d+)?$")


def _has_contents_list(parsed):
    """True when one of the first two pages shows a contents list (a heading or 'Page N' labels)."""
    return any(_CONTENTS_RX.search(text.strip()) for page in parsed[:2] for *_, text in page["items"])


def check(path):
    import pdf_design
    import truth_check
    import design_check
    path = Path(path)
    data = path.read_bytes()
    if not is_factory_pdf(data):
        return []
    problems = []
    def add(kind, detail, page=0):
        problems.append({'file': path.name, 'page': page, 'kind': 'print_' + kind, 'detail': detail})
    if len(data) > pdf_design.MAX_PDF_BYTES:
        add('size_limit', 'PDF exceeds the printable file size cap')
    objects = {int(i): body for i, body in re.findall(rb'(\d+) 0 obj\n(.*?)\nendobj', data, re.S)}
    pages = {i: body for i, body in objects.items() if re.search(rb'/Type\s*/Page\b', body)}
    fonts = [body for body in objects.values() if re.search(rb'/Type\s*/Font\b', body)]
    for font in fonts:
        descriptor = re.search(rb'/FontDescriptor (\d+) 0 R', font)
        desc = objects.get(int(descriptor[1]), b'') if descriptor else b''
        ref = re.search(rb'/FontFile2 (\d+) 0 R', desc)
        stream = objects.get(int(ref[1]), b'') if ref else b''
        try:
            head, body = stream.split(b'\nstream\n', 1)
            length = re.search(rb'/Length (\d+)', head)
            if not length:
                raise ValueError('missing font byte length')
            payload = body[:int(length[1])]
            if b'/ASCIIHexDecode' in head:
                payload = bytes.fromhex(payload.rstrip(b'>').decode('ascii'))
            if b'/FlateDecode' in head:
                decoder = zlib.decompressobj()
                payload = decoder.decompress(payload, 4 * 1024 * 1024)
                if decoder.unconsumed_tail or not decoder.eof:
                    raise ValueError('font decompression bound')
            if not payload.startswith((b'\x00\x01\x00\x00', b'true', b'OTTO')):
                raise ValueError('font bytes missing')
        except (ValueError, UnicodeError, zlib.error):
            add('font_not_embedded', 'A font does not resolve to a valid embedded font file')
    if not fonts:
        add('font_not_embedded', 'PDF has no usable embedded font')
    parsed = truth_check._pdf_pages(path)
    boxes = re.findall(rb'/MediaBox \[0 0 ([\d.]+) ([\d.]+)\]', data)
    # The tablet builder shares the factory producer, but its real canvas is
    # landscape and navigation is an internal tab graph on EVERY page. Validate
    # that contract as well as fonts/size/content; do not mistake it for paper.
    # P1-F-1: the same canvas turned to portrait (834 x 1194) is the planner's portrait edition. Every
    # page must be ONE tablet canvas; the full tab contract below applies to both shapes.
    tablet = bool(parsed) and len(boxes) == len(parsed) and any(
        all(abs(float(w) - cw) < 1 and abs(float(h) - ch) < 1 for w, h in boxes)
        for cw, ch in ((1194, 834), (834, 1194)))
    if len(pages) > 1:
        if not tablet and not any(b'/Type /Outlines' in body for body in objects.values()):
            add('navigation', 'Multi-page printable has no bookmarks')
        links = [body for body in objects.values() if b'/Subtype /Link' in body]
        # B12-U1: only a PDF that SHOWS a contents list must make it clickable. A print set with one
        # full-bleed design per page (wall art) has no contents list, so there is nothing to link.
        if not links and _has_contents_list(parsed):
            add('navigation', 'Contents list has no clickable page links')
        for link in links:
            target = re.search(rb'/Dest \[(\d+) 0 R', link)
            if not target or int(target[1]) not in pages:
                add('navigation', 'Contents link points to a missing page')
    if tablet:
        links = truth_check.pdf_link_facts(data)
        if (links['pages'] != len(parsed) or links['min_links'] < truth_check.LINK_TABS_MIN
                or links['bad'] or links['external']):
            add('navigation', 'Tablet pages require valid internal year/month tabs on every page')
    for index, page in enumerate(parsed, 1):
        width, height = map(float, boxes[index - 1]) if index <= len(boxes) else (0, 0)
        if not tablet and not any(abs(width - w) < 1 and abs(height - h) < 1 for w, h in pdf_design.PAGE_SIZES.values()):
            add('paper_size', 'Printable is neither A4 nor US Letter', index)
        if not tablet and not any(t == f'Page {index} of {len(parsed)}' for _, _, _, _, t in page['items']):
            add('page_numbers', 'Page number is missing or has the wrong position/total', index)
        for font, size, x, y, text in page['items']:
            margin = TABLET_MARGIN if tablet else 35.5
            if x < margin or y < margin or y > height - margin or x + pdf_design.text_width(text, size, font == 'F2') > width - margin:
                add('safe_margin', 'Text is outside the tablet canvas' if tablet else 'Text is outside the half-inch print margin', index)
                break
        if index > 1 and (page['low'] is None or page['low'] > height / 2):
            add('blank_half_page', 'The lower half of an inside page has no useful content', index)
    for index, colors in enumerate(design_check.text_contrast(str(path)), 1):
        if design_check.contrast_problem(colors):
            add('contrast', 'Text contrast is too low for a grayscale print', index)
    return problems
