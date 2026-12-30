"""What does this run do about its code? Decided from Git ancestry, the pass record and the answer of the test machines.

  fast      the code is proven (or only saved state and notes changed): the short guard tests
  waiting   new code, the machines of robot-tests.yml still play: work with the last good code, say nothing
  red       the machines found a failing test: name it again here, work with the last good code
  full      nobody can say (no answer for three hours, no good older code, forced): play every test here, as before
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.last_green import ensure_revision, reason_against
from state_paths import is_private_state

ROOT=Path(__file__).resolve().parents[1]
PATIENCE=3*3600      # seconds without an answer before the robot plays the tests itself
A_DAY=24*3600        # longest time that files of the shaky list (tools/test_diary.py) hold new code back
ASKS=2               # times the robot itself starts the test machines for the same code
WORKFLOW='robot-tests.yml'
FAIL_LINE=re.compile(r'(?:FAIL|ERROR): [\w.]+ \([\w.]+\)')


def state_only(path):
    return is_private_state(path) or path=='README.md' or path.startswith('docs/') and path.endswith('.md')


def run_git(repo,*args):
    return subprocess.run(['git',*args],cwd=repo,capture_output=True,check=False,timeout=25)


def covers(repo,tested,head):
    """True only when Git proves: head is the tested commit plus saved state and notes."""
    if not re.fullmatch('[0-9a-f]{40}',tested or '') or not head:return False
    if not ensure_revision(repo,tested):return False
    if run_git(repo,'merge-base','--is-ancestor',tested,head).returncode!=0:return False
    diff=run_git(repo,'diff','--name-only','--no-renames','-z',tested,head)
    if diff.returncode!=0:return False
    paths=diff.stdout.decode('utf-8',errors='replace').split('\0')
    return all(state_only(path) for path in paths if path)


def plan(repo=ROOT,baseline='',event='',reason='',force='no'):
    result=run_git(repo,'rev-parse','HEAD')
    head=result.stdout.decode().strip() if result.returncode==0 else ''
    if force.strip().lower() in {'yes','true','1'}:return head,True
    eligible=event=='schedule' or event=='workflow_dispatch' and reason in {'doorbell','manual','alarm','watchdog'}
    return head,not (eligible and covers(repo,baseline,head))


def read_answer(path):
    try:answer=json.loads(Path(path).read_text())
    except (OSError,ValueError,TypeError):return {}
    good=isinstance(answer,dict) and answer.get('form')==1 and answer.get('result') in ('green','red') and isinstance(answer.get('failed'),list)
    return answer if good else {}


def api(method,path,env,body=None,opener=urllib.request.urlopen):
    request=urllib.request.Request('https://api.github.com/repos/'+env['GITHUB_REPOSITORY']+path,method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={'Authorization':'Bearer '+env['GITHUB_TOKEN'],'Accept':'application/vnd.github+json','User-Agent':'robot-tests'})
    with opener(request,timeout=15) as response:
        text=response.read()
    return json.loads(text) if text else {}


def ask(repo,head,waiting,env,opener=urllib.request.urlopen):
    """Start the test machines when no run looks at this code. A merge made by the robot's own token starts none by itself."""
    if waiting.get('asked',0)>=ASKS or not env.get('GITHUB_TOKEN') or not re.fullmatch(r'[\w.-]+/[\w.-]+',env.get('GITHUB_REPOSITORY','')):return False
    try:
        runs=api('GET',f'/actions/workflows/{WORKFLOW}/runs?branch=main&per_page=10',env,opener=opener).get('workflow_runs',[])
        if any(run.get('status')!='completed' and covers(repo,run.get('head_sha',''),head) for run in runs):return False
        waiting['asked']=waiting.get('asked',0)+1      # counted first: an unclear answer may have started it
        api('POST',f'/actions/workflows/{WORKFLOW}/dispatches',env,{'ref':'main'},opener)
        return True
    except (OSError,ValueError,KeyError,AttributeError):
        return False


def decide(repo,head,answer,green,safety,now=None,env=None,opener=urllib.request.urlopen):
    """-> (suite, failing lines) for code without a pass record. safety is the independent cycle record; 'waiting' in it is ours."""
    now=time.time() if now is None else now
    if covers(repo,answer.get('sha',''),head):
        safety.pop('waiting',None)
        if answer['result']=='green':return 'fast',[]
        at=answer.get('at')
        if answer.get('known') is True and type(at) in (int,float) and 0<at<=now-A_DAY:return 'fast',[]
        return 'red',[line for line in answer['failed'] if isinstance(line,str) and FAIL_LINE.fullmatch(line)]
    if reason_against(repo,green,safety):return 'full',[]
    waiting=safety.get('waiting')
    if (not isinstance(waiting,dict) or not isinstance(waiting.get('since'),(int,float)) or waiting['since']>now
            or not covers(repo,waiting.get('sha',''),head)):
        waiting={'sha':head,'since':int(now),'asked':0}
    safety['waiting']=waiting
    if now-waiting['since']>=PATIENCE:
        # Once here, not in every run: when these tests end red too, the next runs work with the last good code and ask again.
        safety['waiting']={'sha':head,'since':int(now),'asked':0}
        return 'full',[]
    ask(repo,head,waiting,os.environ if env is None else env,opener)
    return 'waiting',[]


def read_text(path):
    try:return Path(path).read_text().strip()
    except (OSError,TypeError):return ''


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--repo',default=str(ROOT))
    parser.add_argument('--baseline-file',required=True)
    parser.add_argument('--event',default='')
    parser.add_argument('--reason',default='')
    parser.add_argument('--force',default='no')
    parser.add_argument('--answer-file',help='the answer of robot-tests.yml; without it the old two ways only')
    parser.add_argument('--green-file')
    parser.add_argument('--red-file',help='the failing test lines are written here')
    args=parser.parse_args(argv)
    try:head,run=plan(args.repo,read_text(args.baseline_file),args.event,args.reason,args.force)
    except (OSError,ValueError,subprocess.TimeoutExpired):head,run='',True
    suite='full' if run else 'fast'
    if run and head and args.answer_file and args.force.strip().lower() not in {'yes','true','1'}:
        try:
            import cycle_safety
            path=cycle_safety.path_for();safety=cycle_safety.read(path);before=json.dumps(safety,sort_keys=True)
            suite,failed=decide(args.repo,head,read_answer(args.answer_file),read_text(args.green_file),safety)
            if json.dumps(safety,sort_keys=True)!=before:cycle_safety.write(path,safety)
            if suite=='red' and args.red_file:Path(args.red_file).write_text('\n'.join(failed or ['The test machines found a failing check.'])+'\n')
        except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as problem:
            suite='full';print('No clear answer: '+type(problem).__name__)
    word={'fast':'false','waiting':'waiting'}.get(suite,'true')
    output=f'head={head}\nrun={word}\nsuite={suite}\n'
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a') as handle:handle.write(output)
    print(output,end='')
    print('Full unit suite required: '+str(suite=='full').lower())
    return 0


if __name__=='__main__':
    raise SystemExit(main())
