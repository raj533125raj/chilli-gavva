"""live_doc_packs.py — the new files of the seven live document packs (T2-I): 22, 30, 56, 57, 58, 89, 90.

Each pack is built from specs/live_docs/<number>.json into a WAITING place (<products>/next/). Nothing that buyers or the
shop see is touched: the current folder and its ZIP stay as they are, no database is written, nothing is uploaded.
The file upgrade of chat T1 asks ready_zip(number), uploads it, and calls confirmed(number, sha) after Gumroad has shown
the new file. Only after that may the texts of the shop follow the new facts.

No switch is needed here: without a caller nothing happens.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

NUMBERS = (22, 30, 56, 57, 58, 89, 90)
SPECS = Path(__file__).resolve().parent / "specs" / "live_docs"
RECEIPT = "next.json"


def spec(number):
    return json.loads((SPECS / f"{int(number)}.json").read_text(encoding="utf-8"))


# A file that only the new pack has: its presence proves that the texts below are about these files.
PROOF = {22: "-ink-saving-A4.pdf", 57: "-content-calendar.xlsx"}


def written(pack, facts):
    """Lead push139: what a person wrote about one of the seven packs (title, first sentence, who it is for, what is inside),
    or {} for every other pack and for the old files. file_facts.read puts it into the facts of the pack."""
    number = re.match(r"(\d+)-", Path(pack).name)
    if not number or int(number[1]) not in NUMBERS:
        return {}
    data = spec(number[1])
    if data["short_name"] + PROOF.get(int(number[1]), "-layouts.zip") not in facts.get("buyer_files", ()):
        return {}
    listing = data["listing"]
    first, *middle, last = listing["description"].split("\n\n")
    return {"title": listing["title"], "opening": first, "who": listing["buyer"],
            "thing": re.split(r",| with | for ", listing["title"])[0].lower().replace(" printable", ""),
            "points": [line[2:] for block in middle for line in block.split("\n") if line.startswith("- ")],
            "note": last.replace("Personal use only.", "").strip(),
            "tags": [t for t in listing.get("tags", ()) if 2 <= len(t) <= 19]}      # the shop's limit for one tag


def _place(products_dir):
    return Path(products_dir) / "next"


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _inside(path):
    """Buyer file names of a ZIP without folders."""
    with zipfile.ZipFile(path) as archive:
        return {os.path.basename(name) for name in archive.namelist() if not name.endswith("/")}


def problems(number, folder, new_zip, old_zip=None):
    """Everything that would make the new files a bad exchange; [] = ready."""
    import doc_depth
    import product_qa_deep
    import truth_check
    data = spec(number)
    out = list(truth_check.check(str(folder))["problems"])
    out += [str(p) for p in product_qa_deep.check_folder(folder)["problems"]]
    if data["kind"] in ("planner", "resume") and not data.get("new_topic"):
        out += doc_depth.problems(folder, data["kind"])
    if old_zip and Path(old_zip).is_file() and not data.get("new_topic"):      # a file a buyer knows by name is still there
        gone = {n for n in _inside(old_zip) if n.endswith((".pdf", ".docx", ".xlsx"))} - _inside(new_zip)
        out += [f"the old pack had {name}, the new one does not" for name in sorted(gone)]
    return out


def build(number, products_dir, old_zip=None):
    """Build and prove the new version of one pack. Returns its receipt; a finished one is not built twice."""
    import product_builder as pb
    from docx_writer import steady_zip
    data = spec(number)
    target = _place(products_dir) / str(number)
    kept = receipt(number, products_dir)
    if kept and kept["revision"] == data["revision"] and kept["state"] in ("ready", "confirmed"):
        return kept
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:               # half a pack is never seen
        folder = pb.build_product(data, number, out_dir=temp, folder_name=f"{number}-{data['short_name']}")
        pb.truth_check_folder(number, folder, db_path=os.path.join(temp, "scratch.db"), out_dir=temp, notify_fn=lambda _text: True)
        new_zip = Path(temp) / "upload" / folder / "product.zip"
        if new_zip.is_file():
            steady_zip(new_zip)
        found = problems(number, Path(temp) / folder, new_zip, old_zip) if new_zip.is_file() else ["no product.zip: the pack was refused"]
        info = {"number": number, "revision": data["revision"], "state": "needs fix" if found else "ready", "problems": found[:8],
                "sha256": "" if found else _sha(new_zip), "folder": folder, "title": data["listing"]["title"]}
        fresh = Path(temp) / "done"
        fresh.mkdir()
        shutil.move(str(Path(temp) / folder), str(fresh / folder))
        if new_zip.is_file():
            shutil.copyfile(new_zip, fresh / "product.zip")
        (fresh / RECEIPT).write_text(json.dumps(info, indent=1), encoding="utf-8")
        if target.exists():                                                    # our own older waiting copy, never the live pack
            os.replace(target, Path(temp) / "older")
        os.replace(fresh, target)
    return info


def receipt(number, products_dir):
    try:
        return json.loads((_place(products_dir) / str(number) / RECEIPT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def ready_zip(number, products_dir):
    """(path, sha256) of a proven new ZIP that waits for its upload, or None. A changed ZIP is never handed out."""
    info = receipt(number, products_dir)
    path = _place(products_dir) / str(number) / "product.zip"
    if not info or info["state"] != "ready" or not path.is_file() or _sha(path) != info["sha256"]:
        return None
    return path, info["sha256"]


def confirmed(number, products_dir, sha256):
    """Called after the shop has shown the new file. Only the right file counts. Returns True when noted."""
    info = receipt(number, products_dir)
    if not info or info["state"] != "ready" or info["sha256"] != sha256:
        return False
    info["state"] = "confirmed"
    path = _place(products_dir) / str(number) / RECEIPT
    waiting = path.with_suffix(".tmp")
    waiting.write_text(json.dumps(info, indent=1), encoding="utf-8")
    os.replace(waiting, path)
    return True
