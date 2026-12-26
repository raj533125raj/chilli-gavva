"""CCI-3: build ten real sellable packs, one of each product family, ONCE per test run, in parallel, and share them.

test_ocg_all_commands_real_packs and test_och_secret_sweep both need the same packs
(tools/sell_proof.spec_for + product_builder.build_product, staged like the robot does). Building them
in each module cost about 90 s per module. This helper builds them once per process (the first caller
pays), with one worker process per pack group, and removes the folder at exit.

Y2-B: before, all 28 types were dressed here (about 300 s of work) although the commands look at one pack at a time.
That every single type can be sold is proven by test_cxw_product_integration.

Not a test module (no test_ prefix), so the runner does not collect it.
"""
from __future__ import annotations

import atexit
import concurrent.futures
import multiprocessing
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _path in (ROOT, ROOT / "tools"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

MAX_WORKERS = 4
# number -> type. Sheets, documents, print PDFs, a linked tablet PDF, pictures, cards, HTML and an app.
KINDS = dict(enumerate(("sheets", "notion", "resume", "planner", "digital_planner", "wall_art", "flashcards",
                        "email_signature", "offline_app", "biz_sheets"), 1))
_CACHE: dict = {}


def _build_one(task):
    """Worker: one real pack. Returns (kind, folder). Runs in its own process."""
    index, kind, products, build_db = task
    import sell_proof
    import test_cache
    alone = Path(build_db).parent / "alone" / kind      # same steps as tools/sell_proof.py, made once per test run
    facts = test_cache.dressed(sell_proof.spec_for(kind), index, alone)
    folder = facts["folder"]
    if facts["verdict"] != "ready":
        raise AssertionError(f"{kind}: truth check {facts['verdict']}: {facts['problems']}")
    if not facts["zip"]:
        raise AssertionError(f"{kind}: upload pack has no product.zip")
    for place in (folder, f"upload/{folder}", f"marketing/{folder}"):
        (Path(products) / place).parent.mkdir(parents=True, exist_ok=True)
        (alone / "products" / place).rename(Path(products) / place)
    return kind, folder


def real_packs():
    """(products folder, marketing folder) of the ten real packs. Built on the first call only."""
    if "packs" in _CACHE:
        return _CACHE["packs"]
    import sell_proof
    import marketing_auto
    root = Path(tempfile.mkdtemp(prefix="real_packs_"))
    atexit.register(shutil.rmtree, str(root), ignore_errors=True)
    products = root / "exported_content" / "products"
    products.mkdir(parents=True, exist_ok=True)
    build_db = str(root / "build.db")
    tasks = [(index, kind, str(products), build_db)
             for index, kind in KINDS.items()]
    # fork keeps the parent's already-imported modules and patches; it is the same code the robot runs
    context = multiprocessing.get_context("fork")
    workers = max(1, min(MAX_WORKERS, os.cpu_count() or 1, len(tasks)))
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=context) as pool:
        list(pool.map(_build_one, tasks))
    _CACHE["packs"] = (products, marketing_auto.marketing_root(products), build_db, root)
    return _CACHE["packs"]
