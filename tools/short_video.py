"""CXLD-1: a 15-25 second vertical (1080x1920) slideshow video from a product's REAL pages.

Frames (Pillow, in the pack's own cover colours):
  1      hook: the real cover + the product title
  2..4   the real preview pages, each with one on-screen line from the listing's "What you get"
  last   end card: "Free sample — link in bio" (only when a free sample exists, else "See every page — link in bio")
No music and no audio track at all (-an), so there is never a licence question.
The video is encoded with ffmpeg when it is installed (GitHub's Ubuntu runner has it); without ffmpeg the
frames, timing list and caption are still saved and the result says why there is no video.

    python3 tools/short_video.py PACK_DIR OUT_DIR [--sample]
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

WIDTH, HEIGHT = 1080, 1920
MIN_SECONDS, MAX_SECONDS = 15, 25
HOOK_SECONDS, PAGE_SECONDS, END_SECONDS = 3.0, 4.0, 4.0
END_SAMPLE = 'Free sample — link in bio'
END_FULL = 'See every page — link in bio'
VIDEO_FILE = 'short.mp4'


def ffmpeg_path(env=None):
    env = os.environ if env is None else env
    configured = env.get('SHORT_VIDEO_FFMPEG', '').strip()
    if configured:
        return configured if Path(configured).is_file() and os.access(configured, os.X_OK) else ''
    # Lead fix push128: honour the given env's PATH (an empty PATH means 'no ffmpeg'); GitHub runners do have ffmpeg.
    return shutil.which('ffmpeg', path=env.get('PATH', os.defpath)) or ''


def plan(page_count):
    """Seconds per frame: hook, pages, end card; always 15-25 s in total."""
    pages = max(1, min(int(page_count), 3))
    seconds = [HOOK_SECONDS] + [PAGE_SECONDS] * pages + [END_SECONDS]
    total = sum(seconds)
    target = min(max(total, MIN_SECONDS), MAX_SECONDS)
    seconds = [round(s * target / total, 2) for s in seconds]
    seconds[-1] = round(target - sum(seconds[:-1]), 2)   # rounding never pushes the total outside 15-25 s
    return seconds


def _frame(theme):
    from PIL import Image
    return Image.new('RGB', (WIDTH, HEIGHT), theme['bg'])


def _fit_lines(text, weight, start, minimum, max_lines=3):
    import reel_frames as rf
    lines, font = rf.fit_text(text, weight, start, minimum, WIDTH - 2 * rf.SAFE_MARGIN_LR, max_lines)
    return lines, font, len(lines) * rf.line_h(font)


def _draw_lines(draw, lines, font, y, color):
    import reel_frames as rf
    for line in lines:
        draw.text((rf.SAFE_MARGIN_LR, y), line, font=font, fill=color)
        y += rf.line_h(font)
    return y


def _scaled(path, max_w, max_h):
    from PIL import Image
    with Image.open(path) as page:
        page = page.convert('RGB')
        ratio = min(max_w / page.width, max_h / page.height)
        return page.resize((max(1, int(page.width * ratio)), max(1, int(page.height * ratio))), Image.LANCZOS)


def _card(theme, text, image_path, weight='bold', start=64, minimum=36, color='text', below=None):
    """Text over a real page image, the whole block centred on the tall frame."""
    import reel_frames as rf
    from PIL import ImageDraw
    frame = _frame(theme)
    draw = ImageDraw.Draw(frame)
    lines, font, text_h = _fit_lines(text, weight, start, minimum)
    gap = 48
    max_w = WIDTH - 2 * rf.SAFE_MARGIN_LR
    image = _scaled(image_path, max_w, HEIGHT - 2 * rf.SAFE_MARGIN_TB - text_h - gap - 160) if image_path else None
    block = text_h + (gap + image.height if image else 0)
    sub = _fit_lines(below, 'semibold', 44, 28) if below else None
    if sub:
        block += gap + sub[2]
    y = max(rf.SAFE_MARGIN_TB, (HEIGHT - block) // 2)
    y = _draw_lines(draw, lines, font, y, theme[color])
    if image:
        y += gap
        frame.paste(image, ((WIDTH - image.width) // 2, y))
        y += image.height
    if sub:
        _draw_lines(draw, sub[0], sub[1], y + gap, theme['accent'])
    return frame


def frames(pack_dir, out_dir, sample=False, script=None):
    """Draw the frames from the pack's real files. Returns (frame paths, on-screen texts).
    CUI-1: a checked Cowork script (short_scripts.for_link) gives the hook and the on-screen lines; the
    pictures are always the pack's own cover and rendered pages."""
    import pin_ready
    import reel_frames as rf
    pack_dir, out_dir = Path(pack_dir), Path(out_dir)
    listing = pin_ready.read_listing(pack_dir)
    title = rf.sanitize_text(listing.get('title') or '') or pack_dir.name.replace('-', ' ').title()
    cover = pack_dir / 'cover.png'
    previews = [p for p in sorted(pack_dir.glob('preview-*.png')) if re.fullmatch(r'preview-[1-9]\.png', p.name)][:3]
    if not cover.is_file() or not previews:
        raise ValueError('cover.png and preview pages are needed for a video')
    items = pin_ready.buyer_items(listing, 3) or []
    script = script or {}
    if script.get('on_screen'):
        items = list(script['on_screen'])[:3]
    theme = rf.pick_reel_theme(cover)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob('frame-*.png'):
        old.unlink()
    texts, paths = [], []

    hook = rf.sanitize_text(script.get('hook') or '')
    paths.append(_card(theme, hook or title, cover, start=72, minimum=40, below=title if hook else None))
    texts.append(hook or title)
    for index, page in enumerate(previews):
        line = items[index] if index < len(items) else f'Real page {index + 1} of the pack'
        paths.append(_card(theme, line, page, start=60, minimum=34, color='accent'))
        texts.append(line)
    end_text = END_SAMPLE if sample else END_FULL
    paths.append(_card(theme, end_text, None, start=88, minimum=48, below=title))
    texts.append(end_text)

    files = []
    for number, image in enumerate(paths, 1):
        target = out_dir / f'frame-{number}.png'
        image.save(target, 'PNG', optimize=True)
        files.append(target)
    import sell_ready
    if any(sell_ready.check_money_text(t) for t in texts):
        raise ValueError('money text on a video frame')
    return files, texts


def encode(frame_files, seconds, out_dir, ffmpeg, runner=subprocess.run):
    """ffmpeg concat slideshow, H.264, 30 fps, no audio. Returns the video path."""
    out_dir = Path(out_dir)
    listing = out_dir / 'frames.txt'
    lines = []
    for path, length in zip(frame_files, seconds):
        lines += [f"file '{Path(path).name}'", f'duration {length}']
    lines.append(f"file '{Path(frame_files[-1]).name}'")   # concat demuxer needs the last frame twice
    listing.write_text('\n'.join(lines) + '\n')
    target = out_dir / VIDEO_FILE
    temp = out_dir / ('.tmp-' + VIDEO_FILE)
    command = [ffmpeg, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', listing.name,
               '-vf', f'scale={WIDTH}:{HEIGHT},format=yuv420p,fps=30', '-c:v', 'libx264', '-an',
               '-movflags', '+faststart', '-t', str(round(sum(seconds), 2)), temp.name]
    result = runner(command, cwd=str(out_dir), capture_output=True, text=True, timeout=300)
    if result.returncode != 0 or not temp.is_file() or temp.stat().st_size < 1024:
        if temp.exists():
            temp.unlink()
        raise RuntimeError('ffmpeg failed: ' + (result.stderr or '')[-200:])
    temp.replace(target)
    return target


def duration(video, ffmpeg, runner=subprocess.run):
    """Seconds read back from the encoded file (ffmpeg -i prints 'Duration: hh:mm:ss.xx')."""
    result = runner([ffmpeg, '-i', str(video)], capture_output=True, text=True, timeout=60)
    match = re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', result.stderr or '')
    if not match:
        return None
    return int(match[1]) * 3600 + int(match[2]) * 60 + float(match[3])


def make(pack_dir, out_dir, sample=False, env=None, runner=subprocess.run, script=None):
    """Frames + caption always; the MP4 when ffmpeg exists. Returns a result dict (never a fake video)."""
    out_dir = Path(out_dir)
    files, texts = frames(pack_dir, out_dir, sample, script)
    seconds = plan(len(files) - 2)
    script = script or {}
    caption = '\n'.join([script.get('caption') or texts[0], 'What you see: ' + '; '.join(texts[1:-1]), texts[-1],
                         ' '.join(script.get('hashtags') or ['#digitaldownload', '#printable', '#organization'])])
    (out_dir / 'caption.txt').write_text(caption + '\n')
    result = {'frames': [str(p) for p in files], 'seconds': seconds, 'total': round(sum(seconds), 2),
              'end_card': texts[-1], 'video': None, 'reason': '', 'cowork': bool(script)}
    ffmpeg = ffmpeg_path(env)
    if not ffmpeg:
        result['reason'] = 'ffmpeg ledu: frames + caption ready, video skip'
    else:
        video = encode(files, seconds, out_dir, ffmpeg, runner)
        measured = duration(video, ffmpeg, runner)
        if measured is not None and not MIN_SECONDS - 0.5 <= measured <= MAX_SECONDS + 0.5:
            video.unlink()
            raise RuntimeError(f'video length {measured:.1f}s outside 15-25 s')
        result['video'] = str(video)
        result['measured'] = measured
    (out_dir / 'video.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack_dir')
    parser.add_argument('out_dir')
    parser.add_argument('--sample', action='store_true')
    args = parser.parse_args(argv)
    result = make(args.pack_dir, args.out_dir, args.sample)
    print(result['video'] or result['reason'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
