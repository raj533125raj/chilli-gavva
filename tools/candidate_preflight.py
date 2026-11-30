"""Check candidate code with real encrypted state, or promote an exact tested SHA."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from state_paths import is_private_state


def stage_state(repo, source, ref, client=None):
    from tools.after_save_rehearsal import disposable, git
    repo = disposable(repo)
    source = Path(source).resolve()
    if repo == source: raise ValueError('State rehearsal must be isolated')
    names = git(source, 'ls-tree', '-r', '--name-only', ref).splitlines()
    names = [name for name in names if is_private_state(name)]
    if not {'agent_data.db.enc','products.version'} <= set(names):
        raise ValueError('Main has no complete encrypted state')
    for path in list(repo.iterdir()) + [repo/'web/data/status.json']:
        if is_private_state(path.relative_to(repo)):
            if path.is_dir() and not path.is_symlink(): shutil.rmtree(path)
            elif path.exists() or path.is_symlink(): path.unlink()
    # Remove the synthetic products link. The actual unpack command must restore
    # the real saved snapshot inside this checkout, never overwrite shared packs.
    products = repo/'exported_content/products'
    if products.is_symlink(): products.unlink()
    elif products.exists(): shutil.rmtree(products)
    for name in names:
        path = repo/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(subprocess.check_output(['git','show',ref+':'+name],cwd=source))
    # Release-only main snapshots need one authenticated READ before entering
    # the network-free world. Preserve the exact ciphertext/pointer/DB pair;
    # local parts let the unchanged workflow restore it without credentials.
    import state_store
    from scripts import product_parts
    pointer=state_store.validate(json.loads((repo/'products.version').read_text()))
    if pointer.get('mode') != 'parts':
        if not product_parts.join(str(repo/state_store.ARCHIVE),str(repo/product_parts.PARTS_DIR)):
            if client is None: raise ValueError('Release snapshot read access is unavailable')
            state_store.download_checked(pointer,client,repo/state_store.ARCHIVE)
        state_store.verify_local(repo)
        product_parts.split(str(repo/state_store.ARCHIVE),str(repo/product_parts.PARTS_DIR))
        names += [str(path.relative_to(repo)) for path in (repo/product_parts.PARTS_DIR).rglob('*') if path.is_file()]
    existing = git(repo, 'ls-files').splitlines()
    paths = sorted(set(names) | {name for name in existing if is_private_state(name)})
    git(repo, 'add', '-f', '-A', '--', *paths)
    if subprocess.run(['git','diff','--cached','--quiet'],cwd=repo).returncode:
        git(repo, 'commit', '-qm', 'candidate: isolated encrypted main snapshot')
    return repo


def promote(api, sha):
    """Only the official merge API can update main; no force/ref replacement."""
    if not re.fullmatch('[a-f0-9]{40}', sha): raise ValueError('Invalid tested revision')
    comparison = api.call('GET', '/compare/main...'+sha)
    files = comparison.get('files')
    if not isinstance(files,list) or len(files) >= 300:
        raise ValueError('Candidate scope is incomplete')
    for item in files:
        for name in (item.get('filename'), item.get('previous_filename')):
            if name and is_private_state(name): raise ValueError('Candidate changes live state')
    ahead = comparison.get('ahead_by')
    if type(ahead) is not int or ahead < 0: raise ValueError('Candidate ancestry is unknown')
    if ahead == 0: return 'already live'
    response = api.call('POST','/merges',{'base':'main','head':sha,
        'commit_message':'Promote runner-verified candidate '+sha})
    if not re.fullmatch('[a-f0-9]{40}', response.get('sha','')):
        raise ValueError('Main merge could not be confirmed')
    return response['sha']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action',required=True)
    dry = commands.add_parser('rehearse')
    dry.add_argument('--repo',required=True,type=Path)
    dry.add_argument('--state-source',type=Path,default=ROOT)
    dry.add_argument('--state-ref',default='origin/main')
    merge = commands.add_parser('promote')
    merge.add_argument('--sha',required=True)
    args = parser.parse_args(argv)
    if args.action == 'promote':
        from autofix import GitHub
        print('Candidate promotion: '+promote(GitHub(),args.sha))
    else:
        key = os.environ.get('DB_KEY','')
        if not key: raise ValueError('Encrypted state check needs its scoped key')
        from tools.workflow_rehearsal import rehearse
        import state_store
        token=os.environ.get('GITHUB_TOKEN')
        client=state_store.GitHub(os.environ.get('GITHUB_REPOSITORY',''),token) if token else None
        repo = stage_state(args.repo,args.state_source,args.state_ref,client=client)
        rehearse(repo,repo.parent/'real-products',real_key=key)
    return 0


if __name__ == '__main__': raise SystemExit(main())
