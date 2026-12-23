"""Small shared tools for the files of a custom order: no maker's name inside, pictures of PDF pages, safe names."""
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

# Same length on both sides: a PDF keeps its table of byte positions.
_PDF_WORDS = ((b'Chilli Gavva Product Builder', b'PDF'.ljust(28)), (b'Chilli Gavva robot', b' ' * 18), (b'Chilli Gavva', b' ' * 12),
              (b'/ChilliStyle', b'/LayoutStyle'), (b'/ChilliPrint', b'/LayoutPrint'))


def neutral(path):
    """A client's file names nobody but the client: our shop name leaves the document properties."""
    path = Path(path)
    if path.suffix == '.pdf':
        data = path.read_bytes()
        for old, new in _PDF_WORDS:
            assert len(old) == len(new)
            data = data.replace(old, new)
        path.write_bytes(data)
    elif path.suffix in ('.docx', '.xlsx'):
        with zipfile.ZipFile(path) as archive:
            parts = [(info, archive.read(info.filename)) for info in archive.infolist()]
        if any(b'Chilli Gavva' in data for _info, data in parts):
            with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
                for info, data in parts:
                    archive.writestr(info, data.replace(b'Chilli Gavva robot', b'').replace(b'Chilli Gavva', b''))
    return path


def slug(text, fallback='order'):
    return re.sub(r'[^a-z0-9]+', '-', str(text).lower()).strip('-')[:40].strip('-') or fallback


def fits_pdf(text):
    """True when our PDF font has every letter (Western European letters only)."""
    try:
        str(text).encode('cp1252')
        return True
    except UnicodeEncodeError:
        return False


def tool(name):
    found = shutil.which(name)
    return found or next((p for p in (f'/opt/homebrew/bin/{name}', f'/usr/local/bin/{name}', f'/usr/bin/{name}') if Path(p).is_file()), None)


def pdf_pages(path, pages, width=900):
    """Pillow pictures of these pages (1, 2 ...). An empty list when Poppler is not on this computer."""
    program = tool('pdftoppm')
    if not program:
        return []
    from PIL import Image
    out = []
    with tempfile.TemporaryDirectory() as temp:
        for number in pages:
            base = str(Path(temp) / f'p{number}')
            done = subprocess.run([program, '-png', '-singlefile', '-f', str(number), '-l', str(number), '-scale-to-x', str(width), '-scale-to-y', '-1',
                                   str(path), base], capture_output=True, timeout=60)
            if done.returncode == 0 and Path(base + '.png').is_file():
                with Image.open(base + '.png') as image:
                    out.append(image.convert('RGB'))
    return out
