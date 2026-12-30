"""What is different on GitHub's machine, copied for a test run on any other machine (Y2-E-3).

    names()  : the environment names that a step on GitHub really sees, with made-up values
    MACHINE  : loaded into every test program: four processors, 14 GB of free disk, and file names with the right capital
               letters (a Mac opens Readme.md for README.md, GitHub does not)

Loaded only when Y2_GITHUB is set (tools/ci_parity.py sets it); on GitHub itself it changes nothing.
"""
import sys
from pathlib import Path

PROCESSORS, FREE = 4, 14 * 10 ** 9

MACHINE = r'''
def _y2_github():
    import os, sys
    root = os.environ.get("Y2_GITHUB")
    if not root:
        return
    import shutil
    os.cpu_count = lambda: 4
    real = shutil.disk_usage
    def disk_usage(path):
        found = real(path)
        free = min(found.free, 14 * 10 ** 9)
        return type(found)(max(found.total, free), max(found.total, free) - free, free)
    shutil.disk_usage = disk_usage
    root = os.path.realpath(root)
    names, busy = {}, []
    def listed(folder, fresh):
        if fresh or folder not in names:
            busy.append(1)
            try:
                names[folder] = set(os.listdir(folder))
            except OSError:
                names[folder] = set()
            finally:
                busy.pop()
        return names[folder]
    def hook(event, args):
        if event != "open" or busy or not isinstance(args[0], str) or not args[0]:
            return
        path = os.path.normpath(os.path.join(os.getcwd(), args[0]))
        if not path.startswith(root + os.sep):
            return
        folder = root
        for part in path[len(root) + 1:].split(os.sep):
            if part not in listed(folder, False) and part not in listed(folder, True):
                if part.lower() in {name.lower() for name in names[folder]}:
                    raise FileNotFoundError(2, "No such file or directory (other capital letters)", args[0])
                return
            folder = os.path.join(folder, part)
    sys.addaudithook(hook)
_y2_github()
'''


def names(work, repo):
    """No secret and no real value: every one of them is made up, every file lies in `work`."""
    folder = Path(work) / 'github-files'
    folder.mkdir(parents=True, exist_ok=True)
    env = {'GITHUB_' + name: value for name, value in {
        'ACTION': '__run_7', 'ACTIONS': 'true', 'ACTOR': 'somebody', 'API_URL': 'https://api.github.com', 'EVENT_NAME': 'schedule',
        'GRAPHQL_URL': 'https://api.github.com/graphql', 'JOB': 'cycle', 'REF': 'refs/heads/main', 'REF_NAME': 'main', 'REF_TYPE': 'branch',
        'REPOSITORY': 'somebody/some-robot', 'REPOSITORY_OWNER': 'somebody', 'RETENTION_DAYS': '90', 'RUN_ATTEMPT': '1', 'RUN_ID': '1',
        'RUN_NUMBER': '1', 'SERVER_URL': 'https://github.com', 'SHA': '0' * 40, 'TRIGGERING_ACTOR': 'somebody', 'WORKFLOW': 'agent-cycle'}.items()}
    for name in ('ENV', 'OUTPUT', 'PATH', 'STATE', 'STEP_SUMMARY'):
        path = folder / name.lower()
        path.touch()
        env['GITHUB_' + name] = str(path)
    (folder / 'event.json').write_text('{}')
    env.update(GITHUB_EVENT_PATH=str(folder / 'event.json'), GITHUB_WORKSPACE=str(repo), CI='true', RUNNER_ARCH='X64', RUNNER_OS='Linux',
               RUNNER_NAME='GitHub Actions 7', RUNNER_ENVIRONMENT='github-hosted', ImageOS='ubuntu24', ImageVersion='1', USER='runner', LOGNAME='runner',
               SHELL='/bin/bash', DEBIAN_FRONTEND='noninteractive', XDG_CONFIG_HOME=str(folder / 'config'), Y2_GITHUB=str(repo))
    return env


def written(work):
    """What the tests wrote into the files of the real run: {name: size}. Must be empty."""
    folder = Path(work) / 'github-files'
    return {path.name: path.stat().st_size for path in sorted(folder.glob('*'))
            if path.is_file() and path.name != 'event.json' and path.stat().st_size}


if __name__ == '__main__':
    print('\n'.join(sorted(names(sys.argv[1], sys.argv[2]))))
