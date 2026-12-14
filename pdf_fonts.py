"""Embed the repository's OFL Inter TrueType faces without optional packages."""
from functools import lru_cache
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent / 'fonts'


@lru_cache(maxsize=2)
def face(bold=False):
    name = 'Inter-Bold' if bold else 'Inter-Regular'
    data = (ROOT / (name + '.ttf')).read_bytes()
    def u16(offset): return struct.unpack_from('>H', data, offset)[0]
    def i16(offset): return struct.unpack_from('>h', data, offset)[0]
    def u32(offset): return struct.unpack_from('>I', data, offset)[0]
    tables = {}
    for i in range(u16(4)):
        offset = 12 + 16 * i
        tag = data[offset:offset + 4].decode('ascii')
        tables[tag] = (u32(offset + 8), u32(offset + 12))
    head, _ = tables['head']; hhea, _ = tables['hhea']; hmtx, _ = tables['hmtx']
    units, metrics = u16(head + 18), u16(hhea + 34)
    cmap, _ = tables['cmap']
    choices = []
    for i in range(u16(cmap + 2)):
        offset = cmap + 4 + i * 8
        platform, encoding = u16(offset), u16(offset + 2)
        table = cmap + u32(offset + 4)
        if (platform == 3 and encoding in (1, 10) or platform == 0) and u16(table) in (4, 12):
            choices.append((u16(table), table))
    if not choices:
        raise ValueError('Inter font lacks a Unicode cmap')
    fmt, cmap_table = max(choices)
    def glyph(code):
        if fmt == 12:
            for i in range(u32(cmap_table + 12)):
                off = cmap_table + 16 + 12 * i
                first, last, start = u32(off), u32(off + 4), u32(off + 8)
                if first <= code <= last:
                    return start + code - first
            return 0
        segments = u16(cmap_table + 6) // 2
        ends = cmap_table + 14
        starts = ends + 2 * segments + 2
        deltas, ranges = starts + 2 * segments, starts + 4 * segments
        for i in range(segments):
            if u16(starts + i * 2) <= code <= u16(ends + i * 2):
                delta, distance = i16(deltas + i * 2), u16(ranges + i * 2)
                if distance == 0:
                    return (code + delta) % 65536
                mapped = u16(ranges + i * 2 + distance + 2 * (code - u16(starts + i * 2)))
                return (mapped + delta) % 65536 if mapped else 0
        return 0
    widths = []
    for byte in range(32, 256):
        char = bytes([byte]).decode('cp1252', errors='replace')
        index = glyph(ord(char))
        widths.append(round(u16(hmtx + 4 * min(index, metrics - 1)) * 1000 / units))
    bbox = [round(i16(head + 36 + i * 2) * 1000 / units) for i in range(4)]
    return {'name': name, 'data': data, 'compressed': zlib.compress(data, 9), 'widths': widths,
            'bbox': bbox, 'ascent': round(i16(hhea + 4) * 1000 / units),
            'descent': round(i16(hhea + 6) * 1000 / units)}


def embed(objects, bold=False):
    """Append descriptor/font bytes; return the simple TrueType font dictionary."""
    font = face(bold)
    # ASCIIHex wraps compressed font bytes: binary is never mistaken for buyer
    # text (including amount/secret checks), and standard PDF readers decode it.
    payload = font['compressed'].hex().encode('ascii') + b'>'
    objects.append(b'<< /Length %d /Length1 %d /Filter [/ASCIIHexDecode /FlateDecode] >>\nstream\n' %
                   (len(payload), len(font['data'])) + payload + b'\nendstream')
    file_id = len(objects)
    objects.append(f"<< /Type /FontDescriptor /FontName /{font['name']} /Flags 32 "
                   f"/FontBBox [{' '.join(map(str, font['bbox']))}] /ItalicAngle 0 /Ascent {font['ascent']} "
                   f"/Descent {font['descent']} /CapHeight {font['ascent']} /StemV {120 if bold else 80} /FontFile2 {file_id} 0 R >>")
    descriptor_id = len(objects)
    return (f"<< /Type /Font /Subtype /TrueType /BaseFont /{font['name']} /Encoding /WinAnsiEncoding "
            f"/FirstChar 32 /LastChar 255 /Widths [{' '.join(map(str, font['widths']))}] /FontDescriptor {descriptor_id} 0 R >>")
