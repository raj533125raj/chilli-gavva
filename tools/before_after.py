"""Put two pictures side by side with the words Before and After. before_after.py OUT.jpg BEFORE AFTER [height] [title]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw  # noqa: E402
import mockups  # noqa: E402


def join(out, before, after, height=1300, names=('Before', 'After')):
    pictures = []
    for path in (before, after):
        with Image.open(path) as opened:
            image = opened.convert('RGB')
        pictures.append(image.crop((0, 0, image.width, min(image.height, round(image.width * 1.9)))))
    scaled = [p.resize((round(p.width * height / p.height), height), Image.Resampling.LANCZOS) for p in pictures]
    canvas = Image.new('RGB', (sum(p.width for p in scaled) + 90, height + 110), '#1d2b2a')
    draw, x = ImageDraw.Draw(canvas), 30
    for name, picture in zip(names, scaled):
        draw.text((x, 26), name, font=mockups.font('bold', 40), fill='#ffffff')
        canvas.paste(picture, (x, 90))
        x += picture.width + 30
    for quality in (88, 80, 70, 60, 50):
        canvas.save(out, 'JPEG', quality=quality, optimize=True)
        if Path(out).stat().st_size < 390 * 1024:
            return Path(out).stat().st_size


if __name__ == '__main__':
    print(join(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1300))
