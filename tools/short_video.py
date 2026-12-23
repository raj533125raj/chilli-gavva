"""T5-C-1 (was CXLD-1): a 12-20 second vertical (1080x1920) video from a product's REAL pages.

Scenes (short_motion, Pillow):
  1      hook: big words from the first moment + the real cover
  2..4   the real preview pages, moving slowly, each with one short line
  last   end card: "Free sample — link in bio" (only when a free sample exists, else "See every page — link in bio")
No music and no audio track at all (-an), so there is never a licence question. At most 15 MB.
The video is encoded with ffmpeg when it is there. GitHub's Ubuntu image has none: agent.yml fetches a small copy in a
run that may send a video (tg_shorts.due) and names it in SHORT_VIDEO_FFMPEG. Without ffmpeg the still pictures and the caption are saved and the result says why there is no video.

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
MIN_SECONDS, MAX_SECONDS = 12, 20
HOOK_SECONDS, PAGE_SECONDS, END_SECONDS = 2.5, 3.5, 3.0
MAX_BYTES = 15 * 1024 * 1024
OPENERS = ('Look inside the file', 'Real pages, as they open', 'Keep a clean copy first')
END_SAMPLE = 'Free sample — link in bio'
END_FULL = 'See every page — link in bio'
VIDEO_FILE = 'short.mp4'


def ffmpeg_path(env=None):
    env = os.environ if env is None else env
    configured = env.get('SHORT_VIDEO_FFMPEG', '').strip()
    if configured:
        return configured if Path(configured).is_file() and os.access(configured, os.X_OK) else ''
    # Lead fix push128: honour the given env's PATH (an empty PATH means 'no ffmpeg').
    return shutil.which('ffmpeg', path=env.get('PATH', os.defpath)) or ''


def plan(page_count):
    """Seconds per frame: hook, pages, end card; always 12-20 s in total."""
    pages = max(1, min(int(page_count), 3))
    seconds = [HOOK_SECONDS] + [PAGE_SECONDS] * pages + [END_SECONDS]
    total = sum(seconds)
    target = min(max(total, MIN_SECONDS), MAX_SECONDS)
    seconds = [round(s * target / total, 2) for s in seconds]
    seconds[-1] = round(target - sum(seconds[:-1]), 2)   # rounding never pushes the total outside 12-20 s
    return seconds


def short_title(title):
    """'Budget Sheet - Digital Files and Personal Use Guide' -> 'Budget Sheet' (the words before the first dash)."""
    return re.split(r'\s+[-–—|]\s+', title, maxsplit=1)[0].strip() or title


def best_pages(pack_dir):
    """Up to 3 DIFFERENT preview pages; the instructions page goes last (it says the least about the product)."""
    import hashlib
    found, seen = [], set()
    for path in sorted(Path(pack_dir).glob('preview-*.png')):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if re.fullmatch(r'preview-[1-9]\.png', path.name) and digest not in seen:
            seen.add(digest)
            found.append(path)
    return (found[1:] + found[:1])[:3] if len(found) > 1 else found


def frames(pack_dir, out_dir, sample=False, script=None):
    """Draw the scenes from the pack's real files. Returns (still picture paths, on-screen texts, prepared scenes, seconds).
    CUI-1: a checked script (short_scripts) gives the hook and the lines; the pictures are always the pack's own."""
    import channel_art
    import pin_ready
    import reel_frames as rf
    import sell_ready
    import short_motion
    pack_dir, out_dir = Path(pack_dir), Path(out_dir)
    listing = pin_ready.read_listing(pack_dir)
    title = rf.sanitize_text(listing.get('title') or '') or pack_dir.name.replace('-', ' ').title()
    cover, pages = pack_dir / 'cover.png', best_pages(pack_dir)
    if not cover.is_file() or not pages:
        raise ValueError('cover.png and preview pages are needed for a video')
    script = script or {}
    lines = list(script.get('on_screen') or [])[:3]
    lines += [t for t in OPENERS if t not in lines]
    seconds = plan(len(pages))
    end_text = END_SAMPLE if sample else END_FULL
    short = short_title(title)
    plan_scenes = short_motion.scenes(short, rf.sanitize_text(script.get('hook') or ''), cover, pages, lines, end_text, seconds)
    texts = [scene['text'] for scene in plan_scenes]
    if any(sell_ready.check_money_text(t) for t in texts + [short]):
        raise ValueError('money text on a video frame')
    theme = channel_art.topic(title)
    ready = [short_motion.prepare(scene, theme, i, len(plan_scenes)) for i, scene in enumerate(plan_scenes)]
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob('frame-*.png'):
        old.unlink()
    files = []
    for number, scene in enumerate(ready, 1):
        target = out_dir / f'frame-{number}.png'
        short_motion.still(scene).save(target, 'PNG', optimize=True)
        files.append(target)
    return files, texts, ready, seconds


def encode(ready, seconds, out_dir, ffmpeg, runner=subprocess.run, fps=None):
    """Numbered pictures -> H.264 without any sound track. Returns the video path; the pictures are removed again."""
    import tempfile
    import short_motion
    out_dir = Path(out_dir)
    fps = fps or short_motion.FPS
    target = out_dir / VIDEO_FILE
    temp = out_dir / ('.tmp-' + VIDEO_FILE)
    with tempfile.TemporaryDirectory(dir=out_dir) as folder:
        short_motion.write_motion(ready, folder, fps)
        command = [ffmpeg, '-y', '-loglevel', 'error', '-f', 'image2', '-framerate', str(fps),
                   '-i', str(Path(folder) / 'm-%04d.jpg'), '-vf', f'scale={WIDTH}:{HEIGHT},format=yuv420p', '-c:v', 'libx264',
                   '-crf', '23', '-maxrate', '5M', '-bufsize', '10M', '-an', '-movflags', '+faststart',
                   '-t', str(round(sum(seconds), 2)), temp.name]
        result = runner(command, cwd=str(out_dir), capture_output=True, text=True, timeout=300)
    if result.returncode != 0 or not temp.is_file() or temp.stat().st_size < 1024:
        if temp.exists():
            temp.unlink()
        raise RuntimeError('ffmpeg failed: ' + (result.stderr or '')[-200:])
    if temp.stat().st_size > MAX_BYTES:
        temp.unlink()
        raise RuntimeError('video is over 15 MB')
    temp.replace(target)
    return target


def duration(video, ffmpeg, runner=subprocess.run):
    """Seconds read back from the encoded file (ffmpeg -i prints 'Duration: hh:mm:ss.xx')."""
    result = runner([ffmpeg, '-i', str(video)], capture_output=True, text=True, timeout=60)
    match = re.search(r'Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)', result.stderr or '')
    if not match:
        return None
    return int(match[1]) * 3600 + int(match[2]) * 60 + float(match[3])


def caption_text(texts, script=None, title='', link=''):
    """Ready caption: one line about it, what is shown, the end line (or the link) and exactly 5 hashtags."""
    import channel_art
    import short_scripts
    script = script or {}
    base = {'money': '#budgetsheet #moneytips', 'job': '#resumetips #jobsearch', 'study': '#studytips #studentplanner',
            'work': '#freelancetips #smallbusiness', 'pet': '#petcare #pettracker', 'event': '#eventplanning #checklist',
            'plan': '#planner #weeklyplanner'}[channel_art.topic_key(title or texts[0])].split()
    tags = list(dict.fromkeys(list(script.get('hashtags') or []) + base + ['#digitaldownload', '#printable', '#organization',
                                                                            '#template', '#shorts']))
    tags = [t for t in tags if short_scripts._tag_ok(t)][:5]
    return '\n'.join([script.get('caption') or texts[0], ('Steps: ' if script.get('on_screen') else 'What you see: ') + '; '.join(texts[1:-1]) + '.', link or texts[-1],
                      ' '.join(tags)])


def make(pack_dir, out_dir, sample=False, env=None, runner=subprocess.run, script=None):
    """Stills + caption always; the MP4 when ffmpeg exists. Returns a result dict (never a fake video)."""
    import short_motion
    out_dir = Path(out_dir)
    files, texts, ready, seconds = frames(pack_dir, out_dir, sample, script)
    script = script or {}
    (out_dir / 'caption.txt').write_text(caption_text(texts, script, ready[-1]['sub']) + '\n')
    result = {'frames': [str(p) for p in files], 'seconds': seconds, 'total': round(sum(seconds), 2), 'texts': texts,
              'title': ready[-1]['sub'], 'end_card': texts[-1], 'video': None, 'reason': '', 'cowork': bool(script)}
    if (out_dir / VIDEO_FILE).is_file():
        (out_dir / VIDEO_FILE).unlink()                      # an older video never passes for the new one
    ffmpeg = ffmpeg_path(env)
    if not ffmpeg:
        result['reason'] = 'ffmpeg ledu: frames + caption ready, video skip'
    else:
        fps = int((os.environ if env is None else env).get('SHORT_VIDEO_FPS') or short_motion.FPS)
        video = encode(ready, seconds, out_dir, ffmpeg, runner, fps)
        measured = duration(video, ffmpeg, runner)
        if measured is not None and not MIN_SECONDS - 0.5 <= measured <= MAX_SECONDS + 0.5:
            video.unlink()
            raise RuntimeError(f'video length {measured:.1f}s outside 12-20 s')
        result['video'] = str(video)
        result['measured'] = measured
        result['bytes'] = video.stat().st_size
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
