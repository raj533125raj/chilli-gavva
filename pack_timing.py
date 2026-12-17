"""Q1-F-1: measure how long one pack takes to build, step by step, and prove the speed fix keeps the same output.

What the measurement found (3 real proven packs): the slowest step is drawing the listing pictures. One pack draws
them THREE times: once to write cover/preview PNGs (build), and twice more only to read their words for the
Truth Checker (after the build, and again inside the upload kit). The Truth Checker already keeps a cache of those
words, keyed by every file in the folder; between the 2nd and 3rd draw the only new files are the robot's own
reports (TRUTH_CHECK.md, LAUNCH_PACK.json), which the drawer never reads, so the cache always missed.

The fix (docs/Q1-HANDOFF-truth-image-cache.patch, for truth_check.py, not a Q1 file): leave REPORT_FILES out of the
cache key. Every check still runs; the 3rd draw is served the same words from the cache.
This module holds the measuring tool and the proof helpers the tests use. It changes nothing in a pack.
"""
import hashlib
import os
import time

REPORT_FILES = ("TRUTH_CHECK.md", "LAUNCH_PACK.json")   # written by the robot after the drawing; never drawn


def drawn_words(folder):
    """Every word the listing pictures show for this folder (drawn in memory, nothing written)."""
    import mockups
    mockups.DRAWN = []
    try:
        mockups.make_images(str(folder))
        return list(mockups.DRAWN)
    finally:
        mockups.DRAWN = None


def files_digest(folder, skip=()):
    """The same file-name + bytes digest the Truth Checker cache uses, optionally without some names."""
    digest = hashlib.blake2b(digest_size=20)
    for name in sorted(os.listdir(folder)):
        if name in skip:
            continue
        path = os.path.join(folder, name)
        digest.update(name.encode("utf-8", "replace") + b"\0")
        if os.path.isfile(path):
            with open(path, "rb") as handle:
                digest.update(hashlib.blake2b(handle.read(), digest_size=20).digest())
    return digest.digest()


class DrawCounter:
    """Counts listing-picture draws while active (a context manager around mockups.make_images)."""

    def __enter__(self):
        import mockups
        self.module, self.original, self.calls = mockups, mockups.make_images, 0

        def counted(*args, **kwargs):
            self.calls += 1
            return self.original(*args, **kwargs)
        mockups.make_images = counted
        return self

    def __exit__(self, *exc):
        self.module.make_images = self.original
        return False


def measure_pack(aid, niche, payload, db_path, out_dir):
    """Build one approved draft the way the pipeline does (rules spec, launch pack, upload kit, sell check).
    Returns {"build": s, "kit": s, "sell_ready": s, "draws": n, "folder": name, "status": ...}."""
    from unittest import mock
    import guardrails
    import launch_pack
    import product_builder
    import product_pipeline
    import sell_ready
    spec, why = product_builder.fallback_spec(niche, payload)
    if spec is None:
        raise ValueError(why)
    with guardrails.connect(db_path) as conn:
        conn.execute("INSERT INTO approvals (id, kind, title, payload, status) VALUES (?, 'public_draft', ?, ?, "
                     "'approved')", (aid, f"Draft: [{niche}] {spec['name']}", payload))
    with DrawCounter() as draws:
        start = time.perf_counter()
        with mock.patch.object(launch_pack, "is_eligible", return_value=True):
            result = launch_pack.build_launch_pack(aid, db_path=db_path, out_dir=out_dir, spec=spec)
        built = time.perf_counter()
        product_pipeline.prepare_upload(result["folder"], out_dir)
        kit = time.perf_counter()
        verdict = sell_ready.evaluate_pack(os.path.join(out_dir, result["folder"]))
        done = time.perf_counter()
    return {"build": round(built - start, 2), "kit": round(kit - built, 2), "sell_ready": round(done - kit, 2),
            "draws": draws.calls, "folder": result["folder"], "status": result["status"],
            "sell_status": verdict.get("status")}


def line(name, timing):
    return (f"{name}: build {timing['build']}s, kit {timing['kit']}s, sell check {timing['sell_ready']}s, "
            f"pictures drawn {timing['draws']}x")
