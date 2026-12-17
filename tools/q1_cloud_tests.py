"""Q1-A-1: which tests need poppler (pdftoppm / pdftotext), and how each one depends on it.

Two kinds, found by reading the test files (nothing is run, nothing is written):
  skip   - the test (or class) is skipped without poppler: on a Mac without it, it proves nothing.
  silent - the test still runs without poppler but on LESS input (for example the 7-day buffer test leaves the
           PDF planner kinds out). These are the dangerous ones: they pass locally and fail in the cloud.
GitHub CI installs poppler-utils (.github/workflows), so every test here runs in the cloud.

Usage: python tools/q1_cloud_tests.py [--prefix test_p1_]   (prints one line per test file)
"""
import argparse
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = re.compile(r"mockups\.available\(\)|visual_qa\.available\(\)|which\(\s*['\"]pdf(?:toppm|totext)['\"]\s*\)")
SKIP = re.compile(r"skipUnless|skipIf|skipTest")


def poppler_here():
    return bool(shutil.which("pdftoppm") and shutil.which("pdftotext"))


def scan(tests_dir=None, prefix="test_"):
    """[{file, line, kind, code}] for every poppler gate in test files whose name starts with prefix."""
    tests_dir = Path(tests_dir or ROOT / "tests")
    rows = []
    for path in sorted(tests_dir.glob(prefix + "*.py")):
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        for number, line in enumerate(lines, 1):
            if not GATE.search(line):
                continue
            near = " ".join(lines[max(0, number - 2):number + 2])
            kind = "skip" if SKIP.search(near) else "silent"
            rows.append({"file": path.name, "line": number, "kind": kind, "code": line.strip()[:120]})
    return rows


def report(rows, here=None):
    here = poppler_here() if here is None else here
    out = [f"poppler on this machine: {'yes' if here else 'no'} (GitHub CI: yes, installs poppler-utils)"]
    for row in rows:
        out.append(f"{row['kind']:6} {row['file']}:{row['line']}  {row['code']}")
    silent = sum(1 for r in rows if r["kind"] == "silent")
    out.append(f"{len(rows)} poppler gates; {silent} silent (pass locally on less input; only the cloud sees all)")
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prefix", default="test_")
    args = parser.parse_args(argv)
    print(report(scan(prefix=args.prefix)))


if __name__ == "__main__":
    main()
