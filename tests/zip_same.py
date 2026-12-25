"""Compare office files by what is inside. The packed bytes depend on the compression library of the machine (the Mac, GitHub and the
lead's cloud have different ones), so equal files may have different bytes and a byte test turns red on the next machine."""
import io
from pathlib import Path
import zipfile


def _pixels(data):
    from PIL import Image
    with Image.open(io.BytesIO(data)) as image:
        return image.size, image.mode, image.tobytes()


def inside(source):
    """{name: content} of a .xlsx, .docx or .zip given as bytes or path; pictures as their pixels, files in files the same way."""
    data = source if isinstance(source, bytes) else Path(source).read_bytes()
    found = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in archive.infolist():
            raw = archive.read(info)
            low = info.filename.lower()
            found[info.filename] = _pixels(raw) if low.endswith('.png') else inside(raw) if low.endswith(('.xlsx', '.docx', '.zip')) else raw
    return found


def differences(left, right):
    """Names of the parts that are not the same ([] = the same file)."""
    left, right = inside(left), inside(right)
    return sorted(name for name in left.keys() | right.keys() if left.get(name) != right.get(name))
