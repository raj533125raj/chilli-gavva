"""Helpers that several test files need, once (Y2-F-2)."""
import functools
import os
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

try:
    from PIL import Image
except ImportError:            # the files that draw skip themselves without Pillow
    Image = None

import daily_report
import guardrails


def _first_image(pack):
    for pattern in ("cover*.png", "cover*.jpg", "preview*.png", "art*.png", "*.png", "*.jpg"):
        for path in sorted(pack.glob(pattern)):
            if path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
                return path
    return None


def _write_small_cover(source, cover):
    with Image.open(source) as image:
        image = image.convert("RGB")
        image.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
        image.save(cover, "PNG", compress_level=6)


def _stage_images(pack):
    cover = pack / "cover.png"
    if not cover.is_file():
        source = _first_image(pack)
        if source is not None:
            _write_small_cover(source, cover)
    if not any(pack.glob("preview*")):
        if cover.is_file():
            shutil.copyfile(cover, pack / "preview-1.png")
        else:
            source = _first_image(pack)
            if source is not None:
                _write_small_cover(source, pack / "preview-1.png")


def _buyer_files(kind, pack):
    if kind == "notion":
        return [path for path in pack.iterdir()
                if path.is_file() and "workspace-import.zip" in path.name]
    keep_names = {"README.md", "README.txt", "LICENSE.txt", "HOW_TO_IMPORT.md",
                  "README-HOW-TO-INSTALL.txt", "PRINTING.txt"}
    skip_names = {"product.zip", "listing.md", "listing.txt", "checklist.txt",
                  "spec.json", "listing.json", "product.json", "cover_image_idea.txt"}
    owner_prefixes = ("cover", "preview", "thumbnail", "pinterest", "mockup")
    files = []
    for path in sorted(pack.iterdir()):
        if not path.is_file() or path.name in skip_names or path.name.startswith(owner_prefixes):
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg"} and path.stat().st_size > 2_000_000:
            continue
        if path.name in keep_names or path.suffix.lower() in {
                ".pdf", ".xlsx", ".docx", ".zip", ".html", ".png", ".jpg", ".jpeg"}:
            files.append(path)
    return files


def _marketing_assets(marketing_root, pack):
    target = marketing_root / pack.name
    cover = pack / "cover.png"
    if not cover.is_file():
        cover = _first_image(pack)
    data = cover.read_bytes() if cover is not None else b"\x89PNG\r\n\x1a\n"
    for folder, name in (("carousel", "slide-1.png"), ("pins", "pin-1.png"),
                         ("reel", "frame-1.png"), ("covers", "cover-1.png")):
        (target / folder).mkdir(parents=True, exist_ok=True)
        (target / folder / name).write_bytes(data)
    (target / "blog.md").write_text("Blog", encoding="utf-8")
    (target / "LAUNCH.md").write_text("Launch", encoding="utf-8")
    return target


def _is_single_color(path):
    with Image.open(path) as im:
        colors = im.convert("RGB").getcolors(maxcolors=1_000_000)
    return colors is not None and len(colors) <= 1


def _is_mostly_one_color(path, threshold=0.92):
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        colors = rgb.getcolors(maxcolors=1_000_000) or []
    if not colors:
        return True
    total = sum(count for count, _ in colors)
    dominant = max(count for count, _ in colors)
    return (dominant / max(1, total)) >= threshold


def _approvals(db):
    conn = guardrails.connect(db)
    import real_pack_cache
    for index, kind in real_pack_cache.KINDS.items():
        conn.execute(
            "INSERT OR REPLACE INTO approvals "
            "(id, ts, kind, title, payload, status, review) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (index, "2026-11-15T00:00:00", "public_draft",
             f"Draft: {kind} real pack", "PRODUCT NAME: real pack", "approved", ""),
        )
    conn.commit()
    conn.close()


def media_brain_patch():
    """process_updates imports media_brain (-> llm_router, Python 3.10+ syntax). Text and buttons never use it,
    so on an older local Python an empty stand-in is used; CI (3.11) loads the real module."""
    try:
        import media_brain  # noqa: F401
        return []
    except Exception:
        return [mock.patch.dict(sys.modules, {"media_brain": types.ModuleType("media_brain")})]


def _isolated_last_run_line(reply):
    """Lead fix push126: on GitHub RUNNER_TEMP holds the real run state and agent_data.db is the real database, so
    these honesty checks must not read them (runs #1091-#1102 kept running old code because of that)."""
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "empty.db")
        guardrails.connect(db).close()
        env = {k: v for k, v in os.environ.items() if k != "RUNNER_TEMP"}
        with mock.patch.dict(os.environ, env, clear=True):
            return daily_report.last_run_line(reply, db_path=db, state_path=os.path.join(tmp, "missing.json"))


_CHECKED = []


def _checked_once(command, **more):
    """/selfcheck plays every command in a program of its own (6 seconds; tests/test_cxea_selfcheck.py is about that). The first
    one of a test file is real; the others ask the same question again and get its answer."""
    output = Path(command[-1])
    if _CHECKED:
        output.write_bytes(_CHECKED[0])
        return subprocess.CompletedProcess(command, 0, b"", b"")
    done = subprocess.run(command, **more)
    if done.returncode == 0 and output.is_file():
        _CHECKED.append(output.read_bytes())
    return done


def one_self_check():
    """Put this around the commands of a test: `self.enterContext(one_self_check())`."""
    import telegram_selfcheck
    return mock.patch.object(telegram_selfcheck, "run", functools.partial(telegram_selfcheck.run, runner=_checked_once))
