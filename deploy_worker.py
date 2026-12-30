"""Update the existing alarm Worker through the official API, preserving bindings and cron."""
import datetime as dt
from email import policy
from email.parser import BytesParser
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent
SCRIPT = 'chilli-gavva-clock'
KEEP = ['secret_text', 'plain_text', 'kv_namespace']
PERMISSION = 'Cloudflare token ki Workers Scripts:Edit permission kavali'


def source_version(source=None):
    source = (ROOT/'deploy/cloudflare_alarm_worker.js').read_text() if source is None else source
    normalized = re.sub(r'(?m)^const CODE_HASH = "[0-9a-f]{12}";\n', '', source)
    return hashlib.sha256(normalized.encode()).hexdigest()[:12]


def versioned_source(source):
    return re.sub(r'(?m)^const CODE_HASH = "[0-9a-f]{12}";',
                  'const CODE_HASH = "' + source_version(source) + '";', source)


class APIError(Exception):
    def __init__(self, status=0):
        self.status = status
        super().__init__('Cloudflare request did not complete')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def bundle_from_response(raw, content_type, entry=None):
    if not content_type.lower().startswith('multipart/'):
        return {'entry': entry or 'worker.js', 'modules': {entry or 'worker.js': raw.decode('utf-8')}}
    message = BytesParser(policy=policy.default).parsebytes(b'Content-Type: '+content_type.encode()+b'\r\nMIME-Version: 1.0\r\n\r\n'+raw)
    modules = {}
    for part in message.iter_parts():
        name = part.get_filename() or part.get_param('name', header='content-disposition')
        if not name or name == 'metadata':
            continue
        if not re.fullmatch(r'[A-Za-z0-9_./-]+', name) or '..' in Path(name).parts or name.startswith('/'):
            raise APIError()
        modules[name] = part.get_payload(decode=True).decode('utf-8')
    entry = entry or (next(iter(modules)) if len(modules) == 1 else None)
    if not entry or entry not in modules:
        raise APIError()
    return {'entry': entry, 'modules': modules}


def multipart(bundle, metadata):
    boundary = 'robot_' + uuid.uuid4().hex
    parts = []
    for name, content, kind in [('metadata', json.dumps(metadata), 'application/json')] + [
            (name, text, 'application/javascript+module') for name,text in bundle['modules'].items()]:
        parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{name}"\r\n'
                      f'Content-Type: {kind}\r\n\r\n').encode()+content.encode()+b'\r\n')
    return b''.join(parts)+f'--{boundary}--\r\n'.encode(), 'multipart/form-data; boundary='+boundary


class Cloudflare:
    def __init__(self, account, token, opener=None):
        if not re.fullmatch('[0-9a-fA-F]{32}', account) or not token:
            raise APIError()
        self.base = 'https://api.cloudflare.com/client/v4/accounts/'+account+'/workers/scripts/'+SCRIPT
        self.token = token
        self.opener = opener or urllib.request.build_opener(NoRedirect()).open
    def request(self, method, suffix='', body=None, content_type=None):
        headers = {'Authorization':'Bearer '+self.token, 'User-Agent':'chilli-gavva-worker-deploy'}
        if content_type:
            headers['Content-Type'] = content_type
        request = urllib.request.Request(self.base+suffix, data=body, method=method, headers=headers)
        try:
            with self.opener(request, timeout=20) as response:
                raw = response.read(2*1024*1024+1)
                if len(raw)>2*1024*1024:
                    raise APIError()
                return raw, response.headers.get('Content-Type','application/javascript')
        except urllib.error.HTTPError as exc:
            raise APIError(exc.code) from None
        except (OSError, ValueError):
            raise APIError() from None
    def json(self, method, suffix='', body=None, content_type=None):
        raw,_ = self.request(method,suffix,body,content_type)
        try:
            reply=json.loads(raw)
            if reply.get('success') is not True:
                raise APIError()
            return reply['result']
        except (ValueError, KeyError, AttributeError):
            raise APIError() from None
    def settings(self):
        found=self.json('GET','/settings')
        if not isinstance(found,dict):       # Y5-G-1: an answer in a new form: leave the alarm clock alone
            raise APIError()
        return found
    def source(self, settings):
        raw,kind = self.request('GET')
        try:
            return bundle_from_response(raw,kind,settings.get('main_module'))
        except (ValueError,UnicodeError):
            raise APIError() from None
    def upload(self, bundle, settings):
        metadata={'main_module':bundle['entry'],'keep_bindings':KEEP,
                  'bindings':[b for b in settings.get('bindings',[]) if b.get('name')=='STATE']}
        for key in ('compatibility_date','compatibility_flags','usage_model','limits','logpush','observability'):
            if key in settings:
                metadata[key]=settings[key]
        body,kind=multipart(bundle,metadata)
        self.json('PUT',body=body,content_type=kind)
    def health(self, url):
        if not re.fullmatch(r'https://[^/@?#\s]+(?::[0-9]+)?',url.rstrip('/')):
            return False
        try:
            request=urllib.request.Request(url.rstrip('/')+'/',headers={'User-Agent':'chilli-gavva-health'})
            with self.opener(request,timeout=15) as response:
                return response.read(256).decode('utf-8').strip()=='Chilli Gavva clock is running.'
        except (OSError,ValueError):
            return False


def connect(db_path=None):
    import guardrails
    conn=guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS worker_backup (sha TEXT PRIMARY KEY, bundle TEXT, settings TEXT, ts TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS worker_deploy_state (key TEXT PRIMARY KEY, value TEXT)')
    return conn


def get(conn,key,default=None):
    row=conn.execute('SELECT value FROM worker_deploy_state WHERE key=?',(key,)).fetchone()
    return json.loads(row[0]) if row else default


def put(conn,key,value):
    conn.execute('INSERT OR REPLACE INTO worker_deploy_state VALUES(?,?)',(key,json.dumps(value)))
    conn.commit()


def state_binding(settings):
    bindings=settings.get('bindings')
    return (isinstance(bindings,list) and all(b.get('type') in KEEP for b in bindings)
            and any(b.get('name')=='STATE' and b.get('type')=='kv_namespace' and b.get('namespace_id') for b in bindings))


def deploy(db_path=None, source_path=None, env=None, client=None, send=None, now=None, persist=None):
    env=os.environ if env is None else env
    if not env.get('CF_API_TOKEN') or not env.get('CF_ACCOUNT_ID') or not env.get('ALWAYS_ON_URL'):
        return 'not_configured'
    source=versioned_source(Path(source_path or ROOT/'deploy/cloudflare_alarm_worker.js').read_text())
    day=(now or dt.datetime.now(dt.timezone.utc)).date().isoformat()
    import notify
    send=send or notify.send
    with connect(db_path) as conn:
        client=client or Cloudflare(env['CF_ACCOUNT_ID'],env['CF_API_TOKEN'])
        try:
            settings=client.settings()
            if not state_binding(settings):
                return 'binding_refused'
            previous=client.source(settings)
            if previous['modules'][previous['entry']]==source:
                return 'latest'
            encoded=json.dumps(previous,sort_keys=True)
            sha=hashlib.sha256(encoded.encode()).hexdigest()
            safe_settings={k:v for k,v in settings.items() if k!='bindings'}
            conn.execute('INSERT OR IGNORE INTO worker_backup VALUES(?,?,?,?)',
                         (sha,encoded,json.dumps(safe_settings),day))
            conn.commit()
            # A live workflow persists the encrypted rollback copy before any upload.
            if persist:
                persist()
            current={'entry':previous['entry'],'modules':dict(previous['modules'])}
            current['modules'][current['entry']]=source
            attempted=False
            try:
                attempted=True
                client.upload(current,settings)
                if not state_binding(client.settings()) or not client.health(env['ALWAYS_ON_URL']):
                    raise APIError()
            except (APIError,OSError,ValueError) as exc:
                if isinstance(exc,APIError) and exc.status in (401,403):
                    raise
                if attempted:
                    client.upload(previous,settings)
                    put(conn,'status','rolled_back')
                    if persist: persist()
                    return 'rolled_back'
                raise
            put(conn,'status','latest')
            return 'updated'
        except APIError as exc:
            if exc.status in (401,403):
                put(conn,'status','permission_needed')
                conn.commit()
                import message_diet
                message_diet.enqueue(PERMISSION,db_path,now,group='optional')
                return 'permission_needed'
            return 'unavailable'


def persist_private_db():
    """The deployment step runs after Save state, so persist its private rollback ledger too."""
    commands=[[sys.executable,'sanitize_state.py'],[sys.executable,'secret_guard.py','--save'],
              [sys.executable,'scripts/db_crypt.py','encrypt'],
              [sys.executable,'backup_check.py','--saved-products']]
    for command in commands:
        subprocess.run(command,cwd=ROOT,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    subprocess.run(['git','add','agent_data.db.enc'],cwd=ROOT,check=True)
    if subprocess.run(['git','diff','--cached','--quiet'],cwd=ROOT).returncode:
        subprocess.run(['git','commit','-qm','agent: private alarm rollback state [skip ci]'],cwd=ROOT,check=True)
        subprocess.run(['bash','scripts/push_state.sh','agent_data.db.enc'],cwd=ROOT,check=True)


def content_mark(db_path=None):
    """A fingerprint of everything in the private database (its content, not its file)."""
    mark=hashlib.sha256()
    with contextlib.closing(connect(db_path)) as conn:
        for line in conn.iterdump():
            mark.update(line.encode('utf-8','surrogatepass'))
    return mark.hexdigest()


def main():
    persist=persist_private_db if os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('DB_KEY') else None
    before=content_mark() if persist else None
    result=deploy(persist=persist)
    # The state was saved a moment ago. A second whole copy is saved only when this step really wrote something new:
    # "permission needed", the same answer as half an hour before, is nothing new.
    if persist and result not in {'not_configured','latest','binding_refused'} and content_mark()!=before:
        persist()
    print('Door bell update: '+result)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
