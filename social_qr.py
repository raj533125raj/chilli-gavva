"""U4-H: a QR code picture of a link, drawn by our own code (byte mode, error level M, versions 1 to 9; no extra package)."""
from pathlib import Path

# version -> (error codewords per block, [data codewords of each block])
BLOCKS = {1: (10, [16]), 2: (16, [28]), 3: (26, [44]), 4: (18, [32] * 2), 5: (24, [43] * 2), 6: (16, [27] * 4), 7: (18, [31] * 4),
          8: (22, [38] * 2 + [39] * 2), 9: (22, [36] * 3 + [37] * 2)}
ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46]}

EXP, LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    EXP[_i], LOG[_x] = _x, _i
    _x = (_x << 1) ^ (0x11d if _x & 128 else 0)
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def _mul(a, b):
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def _error(data, count):
    poly = [1]
    for i in range(count):
        poly = [a ^ _mul(b, EXP[i]) for a, b in zip(poly + [0], [0] + poly)]
    rest = list(data) + [0] * count
    for i in range(len(data)):
        lead = rest[i]
        for j, p in enumerate(poly):
            rest[i + j] ^= _mul(p, lead)
    return rest[len(data):]


def _codewords(raw):
    for version, (ec, blocks) in BLOCKS.items():
        if len(raw) + 2 <= sum(blocks):
            break
    else:
        raise ValueError('link too long for the QR picture')
    bits = '0100' + format(len(raw), '08b') + ''.join(format(b, '08b') for b in raw) + '0000'
    room = sum(blocks) * 8
    bits = bits[:room]
    bits += '0' * (-len(bits) % 8)
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    data += [(236, 17)[i % 2] for i in range(sum(blocks) - len(data))]
    parts, at = [], 0
    for size in blocks:
        parts.append(data[at:at + size])
        at += size
    checks = [_error(p, ec) for p in parts]
    out = [p[i] for i in range(max(blocks)) for p in parts if i < len(p)] + [c[i] for i in range(ec) for c in checks]
    return version, out


def _bch(value, poly, size):
    rest = value << size
    while rest.bit_length() > size:
        rest ^= poly << (rest.bit_length() - size - 1)
    return value << size | rest


MASKS = (lambda r, c: (r + c) % 2, lambda r, c: r % 2, lambda r, c: c % 3, lambda r, c: (r + c) % 3, lambda r, c: (r // 2 + c // 3) % 2,
         lambda r, c: r * c % 2 + r * c % 3, lambda r, c: (r * c % 2 + r * c % 3) % 2, lambda r, c: ((r + c) % 2 + r * c % 3) % 2)


def _penalty(grid):
    n, score = len(grid), 0
    for lines in (grid, list(zip(*grid))):
        for line in lines:
            text = ''.join(map(str, line))
            for run in text.replace('01', '0 1').replace('10', '1 0').split():
                score += len(run) - 2 if len(run) >= 5 else 0
            score += 40 * sum(text[i:i + 11] in ('10111010000', '00001011101') for i in range(n - 10))
    score += 3 * sum(grid[r][c] == grid[r + 1][c] == grid[r][c + 1] == grid[r + 1][c + 1] for r in range(n - 1) for c in range(n - 1))
    return score + 10 * int(abs(sum(map(sum, grid)) * 20 / n / n - 10))


def matrix(text):
    """Rows of 0 and 1 (1 = dark)."""
    version, words = _codewords(text.encode('utf-8'))
    n = 17 + 4 * version
    grid, fixed = [[0] * n for _ in range(n)], [[False] * n for _ in range(n)]

    def put(r, c, v):
        if 0 <= r < n and 0 <= c < n:
            grid[r][c], fixed[r][c] = int(v), True

    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8):
                ring = max(abs(r - 3), abs(c - 3))
                put(r0 + r, c0 + c, ring in (0, 1, 3))
    for i in range(8, n - 8):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for r0 in ALIGN[version]:
        for c0 in ALIGN[version]:
            if not fixed[r0][c0] or (6 in (r0, c0) and 8 < max(r0, c0) < n - 8):
                for r in range(-2, 3):
                    for c in range(-2, 3):
                        put(r0 + r, c0 + c, max(abs(r), abs(c)) != 1)
    if version >= 7:
        info = _bch(version, 0x1f25, 12)
        for i in range(18):
            put(n - 11 + i % 3, i // 3, info >> i & 1)
            put(i // 3, n - 11 + i % 3, info >> i & 1)

    def form(mask):
        info = _bch(0 << 3 | mask, 0x537, 10) ^ 0x5412       # 0 = error level M
        for i in range(15):
            bit = info >> i & 1
            put(i if i < 6 else i + 1 if i < 8 else n - 15 + i, 8, bit)
            put(8, n - 1 - i if i < 8 else 15 - i if i < 9 else 14 - i, bit)
        put(n - 8, 8, 1)

    form(0)
    bits = ''.join(format(w, '08b') for w in words)
    at, col, up = 0, n - 1, True
    places = []
    while col > 0:
        col -= col == 6
        for r in (range(n - 1, -1, -1) if up else range(n)):
            for c in (col, col - 1):
                if not fixed[r][c]:
                    places.append((r, c, int(bits[at]) if at < len(bits) else 0))
                    at += 1
        col, up = col - 2, not up
    best = None
    for mask, rule in enumerate(MASKS):
        form(mask)
        for r, c, v in places:
            grid[r][c] = v ^ (rule(r, c) == 0)
        score = _penalty(grid)
        if best is None or score < best[0]:
            best = score, [row[:] for row in grid]
    return best[1]


def picture(link, path, title, line, size=1080):
    """A card with the title, the code and one line; dark on white with a wide border, so every phone reads it."""
    import social_art as art
    rf, Image, ImageDraw = art._tools()
    rows = matrix(link)
    unit = 720 // (len(rows) + 8)
    side = unit * (len(rows) + 8)
    canvas = Image.new('RGB', (size, size + 90), art.GREEN)
    draw = ImageDraw.Draw(canvas)
    for text, weight, px, y, colour in ((title, 'bold', 84, 130, 'white'), (line, 'semibold', 46, size + 30, art.YELLOW)):
        font = rf.get_font(weight, px)
        while rf.text_w(text, font) > size - 100:
            px -= 2
            font = rf.get_font(weight, px)
        draw.text((size // 2, y), text, font=font, fill=colour, anchor='mm')
    left, top = (size - side) // 2, 240
    draw.rounded_rectangle((left - 20, top - 20, left + side + 20, top + side + 20), 30, fill='white')
    for r, row in enumerate(rows):
        for c, dark in enumerate(row):
            if dark:
                x, y = left + (c + 4) * unit, top + (r + 4) * unit
                draw.rectangle((x, y, x + unit - 1, y + unit - 1), fill=(10, 14, 22))
    canvas.save(Path(path), optimize=True)
    return str(path)
