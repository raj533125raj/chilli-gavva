"""Embed the repository's OFL Inter TrueType faces without optional packages."""
from functools import lru_cache
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parent / 'fonts'


def slim(data, tables, chars):
    """The same TrueType face with the outlines of these {character code: glyph number} only (V1-N-4).

    Glyph numbers, widths and hinting stay as they are; the outlines nobody can print are left out, and so are
    the tables a PDF reader does not use. That takes about nine tenths off every font inside a PDF.
    """
    def part(tag):
        start, length = tables[tag]
        return data[start:start + length]
    head, glyf, loca, metrics = bytearray(part('head')), part('glyf'), part('loca'), part('hmtx')
    count = struct.unpack_from('>H', part('maxp'), 4)[0]
    long_format = struct.unpack_from('>h', head, 50)[0]
    spots = struct.unpack_from(f'>{count + 1}I', loca) if long_format else [2 * n for n in struct.unpack_from(f'>{count + 1}H', loca)]
    keep, open_ones = set(), {0, *chars.values()}
    while open_ones:                                         # an accented letter is made of other glyphs: keep those too
        glyph = open_ones.pop()
        keep.add(glyph)
        shape = glyf[spots[glyph]:spots[glyph + 1]]
        if len(shape) < 10 or struct.unpack_from('>h', shape)[0] >= 0:
            continue
        place, more = 10, True
        while more:
            flags, other = struct.unpack_from('>HH', shape, place)
            if other not in keep:
                open_ones.add(other)
            place += 4 + (4 if flags & 1 else 2) + (8 if flags & 0x80 else 4 if flags & 0x40 else 2 if flags & 8 else 0)
            more = bool(flags & 0x20)
    shapes, places = bytearray(), [0]
    for glyph in range(count):
        if glyph in keep:
            shape = glyf[spots[glyph]:spots[glyph + 1]]
            shapes += shape + b'\0' * (-len(shape) % 4)
        places.append(len(shapes))
    struct.pack_into('>h', head, 50, 1)
    struct.pack_into('>I', head, 8, 0)
    wide = struct.unpack_from('>H', part('hhea'), 34)[0]
    new_metrics = bytearray(len(metrics))
    for glyph in keep | {wide - 1}:                           # the last full entry also counts for all glyphs after it
        at, size = (4 * glyph, 4) if glyph < wide else (4 * wide + 2 * (glyph - wide), 2)
        new_metrics[at:at + size] = metrics[at:at + size]
    codes = sorted(chars)
    ends, segments = codes + [0xFFFF], len(codes) + 1
    power = 1
    while power * 2 <= segments:
        power *= 2
    deltas = [(chars[c] - c) % 65536 for c in codes] + [1]
    body = struct.pack('>4H', 2 * segments, 2 * power, power.bit_length() - 1, 2 * (segments - power))
    body += struct.pack(f'>{segments}H', *ends) + b'\0\0' + struct.pack(f'>{segments}H', *ends) + struct.pack(f'>{segments}H', *deltas) + bytes(2 * segments)
    cmap = struct.pack('>HHHHI', 0, 1, 3, 1, 12) + struct.pack('>3H', 4, 6 + len(body), 0) + body
    new = {'cmap': cmap, 'glyf': bytes(shapes), 'head': bytes(head), 'hmtx': bytes(new_metrics), 'loca': struct.pack(f'>{count + 1}I', *places),
           'post': struct.pack('>I', 0x30000) + part('post')[4:32]}
    new.update({tag: part(tag) for tag in ('cvt ', 'fpgm', 'hhea', 'maxp', 'prep', 'OS/2') if tag in tables})

    def total(block):
        block += b'\0' * (-len(block) % 4)
        return sum(struct.unpack(f'>{len(block) // 4}I', block)) & 0xFFFFFFFF
    power = 1
    while power * 2 <= len(new):
        power *= 2
    table_of_parts, blocks, start = data[:4] + struct.pack('>4H', len(new), 16 * power, power.bit_length() - 1, 16 * (len(new) - power)), b'', 12 + 16 * len(new)
    for tag in sorted(new):
        table_of_parts += tag.encode() + struct.pack('>3I', total(new[tag]), start + len(blocks), len(new[tag]))
        if tag == 'head':
            head_at = start + len(blocks)
        blocks += new[tag] + b'\0' * (-len(new[tag]) % 4)
    font = bytearray(table_of_parts + blocks)
    struct.pack_into('>I', font, head_at + 8, (0xB1B0AFBA - total(bytes(font))) & 0xFFFFFFFF)
    return bytes(font)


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
    widths, used = [], {}
    for byte in range(32, 256):
        char = bytes([byte]).decode('cp1252', errors='replace')
        index = glyph(ord(char))
        if index:
            used[ord(char)] = index
        widths.append(round(u16(hmtx + 4 * min(index, metrics - 1)) * 1000 / units))
    small = slim(data, tables, used)                # every letter of the encoding, nothing else
    bbox = [round(i16(head + 36 + i * 2) * 1000 / units) for i in range(4)]
    return {'name': name, 'data': small, 'compressed': zlib.compress(small, 9), 'widths': widths,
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
