"""Make the committed pictures and files of the free pages (site_assets/). Needs Pillow, Poppler and Node; the site
build itself only copies the finished files.

    python3 tools/make_site_assets.py            # everything
    python3 tools/make_site_assets.py tools      # share pictures of the tools
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw  # noqa: E402

import free_tools  # noqa: E402
import mockups  # noqa: E402

OUT = ROOT / 'site_assets'
SIZE = (1200, 630)
COLORS = {'budget': '#175749', 'debt-payoff': '#8a3a26', 'job-search': '#2a4379', 'small-business': '#6a4a14',
          'students': '#59397c', 'planners-2027': '#1b6272', '': '#1d2b2a'}


def wrap(draw, text, font, width):
    lines, line = [], ''
    for word in str(text).split():
        test = (line + ' ' + word).strip()
        if draw.textlength(test, font=font) > width and line:
            lines.append(line)
            line = word
        else:
            line = test
    return lines + [line] if line else lines


def text_block(draw, xy, text, size, width, fill, weight='bold', max_lines=9, least=20):
    """Wrapped text that shrinks until it fits; returns the y below it."""
    while True:
        font = mockups.font(weight, size)
        lines = wrap(draw, text, font, width)
        if (len(lines) <= max_lines and all(draw.textlength(l, font=font) <= width for l in lines)) or size <= least:
            break
        size -= 2
    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += round(size * 1.24)
    return y


def base_card(kind, title, line, topic):
    image = Image.new('RGB', SIZE, COLORS[topic])
    draw = ImageDraw.Draw(image)
    draw.text((64, 58), kind, font=mockups.font('bold', 26), fill='#ffffff')
    y = text_block(draw, (64, 150), title, 62, 470, '#ffffff', max_lines=4)
    text_block(draw, (64, y + 18), line, 29, 470, '#ffffff', 'regular', max_lines=4)
    draw.text((64, 548), 'Chilli Gavva', font=mockups.font('bold', 28), fill='#ffffff')
    return image, draw


def save(image, name):
    path = OUT / 'share' / (name + '.jpg')
    path.parent.mkdir(parents=True, exist_ok=True)
    for quality in (88, 80, 70, 60):
        image.save(path, 'JPEG', quality=quality, optimize=True, progressive=True)
        if path.stat().st_size <= 110 * 1024:
            break
    return path


def default_values(tool):
    """The start values of the form, as the page's own script reads them."""
    out = {}
    for f in tool['fields']:
        if f['kind'] == 'rows':
            out[f['name']] = [{k: (v or 0) if t == 'number' else v for (k, _l, t), v in zip(f['cols'], row)} for row in f['rows']]
        elif f['kind'] == 'days':
            out[f['name']] = f['value'].split(',')
        else:
            out[f['name']] = f['value']
    return out


def real_result(tool):
    """What the page shows for its start values: run by Node with the page's own functions."""
    run = free_tools.RUN_JS
    num = run[run.index('function num'):run.index('function read')]
    code = tool['js'] + tool['show'] + num + 'var v=' + json.dumps(default_values(tool)) + ';console.log(JSON.stringify(show(calc(v),v)));'
    return json.loads(subprocess.run(['node', '-e', code], capture_output=True, text=True, check=True, timeout=30).stdout)


def tool_picture(tool):
    image, draw = base_card('FREE TOOL', tool['short'], tool['line'], tool['topic'])
    result = real_result(tool)
    draw.rounded_rectangle((590, 60, 1140, 570), 26, fill='#ffffff')
    y, table = 96, result.get('tables', [None])[0]
    bare = not (result.get('rows') or table or result.get('texts'))
    if bare:
        y = 190
    if result['big']:
        y = text_block(draw, (626, y), result['big'], 60 if bare else 40, 478, '#1d2b2a', max_lines=3) + 14
    head, rows = result.get('head'), result.get('rows')
    if table:
        y = text_block(draw, (626, y), table['name'], 36, 478, '#1d2b2a') + 14
        head, rows = table['head'], table['rows']
    if rows:
        if len(head) == 6:
            head = [h[:3] for h in head]
        cols = len(head)
        first = {2: 330, 3: 250}.get(cols, 478 // cols)
        widths = [first] + [(478 - first) // max(1, cols - 1)] * (cols - 1)
        if cols == 2 and tool['slug'] == 'resume-keyword-match':
            widths = [239, 239]
        size = 24 if cols <= 4 else 19 if cols == 6 else 20
        room = 540
        for n, row in enumerate([head] + rows):
            font = mockups.font('bold' if n == 0 else 'regular', size)
            cells = [wrap(draw, c, font, w - 14) for c, w in zip(row, widths)]
            height = max(max(len(c) for c in cells) * round(size * 1.3), 1) + 18
            if table:
                height = max(height, 58 if n else 40)
            if y + height > room:
                break
            x = 626
            for cell, w in zip(cells, widths):
                for k, part in enumerate(cell):
                    draw.text((x + 4, y + 8 + k * round(size * 1.3)), part, font=font, fill='#1d2b2a')
                x += w
            y += height
            draw.line((626, y, 1104, y), fill='#cfd8d2', width=2)
    else:
        text = result['texts'][0][1].replace('\n\n', ' ') if result.get('texts') else result['line']
        text_block(draw, (626, y), text, 34 if bare else 27, 478, '#43524e', 'regular', max_lines=9)
    return save(image, 'tool-' + tool['slug'])


def hub_picture(name, kind, title, line, pictures, topic=''):
    """Overview picture: the title and four of its own pages."""
    image, draw = base_card(kind, title, line, topic)
    for n, path in enumerate(pictures[:4]):
        with Image.open(path) as opened:
            small = opened.convert('RGB')
            small.thumbnail((262, 235))
        x, y = 590 + (n % 2) * 282, 150 + (n // 2) * 165
        image.paste('#ffffff', (x - 3, y - 3, x + small.width + 3, y + small.height + 3))
        image.paste(small, (x, y))
    return save(image, name)


def make_tools():
    made = [tool_picture(t) for t in free_tools.TOOLS]
    hub_picture('tools', 'FREE TOOLS', 'Free tools for money, work and study', f'{len(made)} small tools that run inside the page.', made)
    return made


def shrink_pdf(source, target, title):
    """Only the letters that are used stay in the file (about 800 KB becomes 20 KB). Needs pdftocairo."""
    subprocess.run(['pdftocairo', '-pdf', str(source), str(target)], check=True, timeout=60)
    text = subprocess.run(['pdftotext', str(target), '-'], capture_output=True, text=True, check=True).stdout
    if 'Free page from Chilli Gavva' not in text:
        raise SystemExit(f'{title}: words are missing in the small file')


def printable_picture(item, page):
    image, draw = base_card('FREE PRINTABLE', item['short'], item['line'], item['topic'])
    sheet = page.resize((round(page.width * 590 / page.height), 590), Image.Resampling.LANCZOS)
    x = 1140 - sheet.width - 30
    draw.rectangle((x + 8, 48, x + sheet.width + 8, 638), fill='#101817')
    image.paste(sheet, (x, 40))
    return save(image, 'printable-' + item['slug'])


def make_printables():
    import tempfile
    import free_printables as fp
    folder = OUT / 'printables'
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    with tempfile.TemporaryDirectory() as temp:
        for _page, name, draw in fp.FILES:
            for size in fp.SIZES:
                raw = Path(temp) / 'raw.pdf'
                draw(size).save(str(raw), title=name)
                shrink_pdf(raw, folder / f'{name}-{size}.pdf', name)
        for item in fp.PRINTABLES:
            shot = Path(temp) / item['slug']
            subprocess.run(['pdftoppm', '-png', '-singlefile', '-r', '150', str(folder / (fp.files_of(item['slug'])[0] + '-Letter.pdf')), str(shot)],
                           check=True, timeout=60)
            with Image.open(str(shot) + '.png') as opened:
                page = opened.convert('RGB')
            framed = page.resize((600, 776), Image.Resampling.LANCZOS)
            ImageDraw.Draw(framed).rectangle((0, 0, 599, 775), outline='#cfd8d2')
            framed.save(folder / (item['slug'] + '.jpg'), 'JPEG', quality=82, optimize=True, progressive=True)
            made.append(printable_picture(item, page))
    hub_picture('printables', 'FREE PRINTABLES', 'One-page PDFs to print at home', f'{len(made)} pages in A4 and US Letter.', made)
    return made


def make_topics():
    """Topic pictures: the topic's name and up to four of its own free tools and pages."""
    import free_printables as fp
    import site_extras as sx
    import topic_pages
    made = []
    for slug, page in topic_pages.PAGES.items():
        shots = [OUT / 'share' / f"tool-{t['slug']}.jpg" for t in free_tools.TOOLS if t['topic'] == slug]
        shots += [OUT / 'share' / f"printable-{p['slug']}.jpg" for p in fp.PRINTABLES if p['topic'] == slug]
        made.append(hub_picture('topic-' + slug, 'FREE TOOLS AND PAGES', sx.TOPICS[slug][0], page['title'], shots, slug))
    hub_picture('guides', 'GUIDES', 'Guides for money, work and study', 'Short guides, sorted by topic.', made)
    return made


def make_shop():
    """Share picture of the home and help pages."""
    shots = [OUT / 'share' / (n + '.jpg') for n in ('tool-debt-payoff-calculator', 'printable-calendar-2027', 'printable-monthly-budget',
                                                    'tool-resume-keyword-match')]
    return [hub_picture('shop', 'CHILLI GAVVA', 'Simple sheets and printables', 'For money, work, study and planning.', shots)]


def main(argv):
    steps = {'shop': make_shop, 'tools': make_tools, 'printables': make_printables, 'topics': make_topics}
    for name in argv or ('tools', 'printables', 'topics', 'shop'):
        print(name, len(steps[name]()), 'files')


if __name__ == '__main__':
    main(sys.argv[1:])
