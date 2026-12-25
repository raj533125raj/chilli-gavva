#!/usr/bin/env python3
"""Take the old copy of the products (products.tar.gz.enc.parts, about 200 MB) out of the newest tree (Y1-C-1, for the lead).

  python3 tools/memory_light.py            says whether it is safe now; changes nothing
  python3 tools/memory_light.py --do       makes one local commit; pushing it stays a step of a person

Safe means, all measured now and nothing assumed:
  1. the last six saves in a row went to the release (products and database),
  2. the newest pair in the release is whole: size and check sum as the pointer says,
  3. a second archive of an earlier day is in the release too.
The parts stay in the history: the save that products.version names under "last_parts" can still be opened from there.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import state_store as store                      # noqa: E402
from scripts import product_parts                # noqa: E402


def doubts(root, client):
    """The reasons not to do it now; an empty list means safe."""
    pointer, found = json.loads((Path(root) / store.POINTER).read_text()), []
    if pointer.get('mode') != 'release' or pointer.get('dual', True) or not pointer.get('release_ok'):
        found.append('the products are still saved in parts')
    if not pointer.get('database') or not (pointer.get('database_saves') or {}).get('proven'):
        found.append('the database has not had six good saves in the release yet')
    assets = {a['name']: a for a in client.assets(client.release()['id']) if a.get('state') == 'uploaded'}
    for named in (pointer, pointer.get('database')):
        if named:
            asset = assets.get(named['asset'])
            if not asset or asset['size'] != named['size'] or named['sha256'] not in (str(asset.get('digest')) + str(asset.get('label'))):
                found.append(f"{named['asset']} in the release is not the one the pointer names")
    here = assets.get(pointer['asset'])
    if here and not any(name.startswith('products-') and str(a['created_at'])[:10] < str(here['created_at'])[:10] for name, a in assets.items()):
        found.append('there is no products archive of an earlier day in the release yet')
    return found


def take_out(root):
    def git(*args):
        return subprocess.run(['git', *args], cwd=root, check=True, capture_output=True, text=True).stdout
    if git('status', '--porcelain'):
        raise store.StoreError('the folder has unsaved changes')
    git('rm', '-r', '-q', '--cached', '--ignore-unmatch', product_parts.PARTS_DIR)
    git('commit', '-q', '-m', 'Y1-C: old copy of the products leaves the newest tree (release files are the copy)')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--do', action='store_true')
    args = parser.parse_args(argv)
    from tools.memory_back import reader
    try:
        found = doubts(ROOT, reader())
        if found:
            print('Not yet:\n- ' + '\n- '.join(found))
            return 1
        if args.do:
            take_out(ROOT)
        print('Done as one local commit. Look at it, then push it.' if args.do else 'Safe now. Use --do.')
        return 0
    except (store.StoreError, OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print('Nothing changed: ' + (str(exc) if isinstance(exc, store.StoreError) else type(exc).__name__))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
