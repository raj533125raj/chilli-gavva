"""Q1-E-1: print one buyer-ready line per ready pack for the lead (read-only).

Usage: python tools/q1_buyer_ready.py [products_dir]
Example output:  #31 buyer-ready 6/6
                 #33 buyer-ready 5/6 (bar 6): how-to page
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import buyer_ready  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    lines = buyer_ready.lines(argv[0] if argv else None)
    print("\n".join(lines) if lines else "No ready packs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
