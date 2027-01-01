"""Read-only short answers for the owner's otherwise unhandled text."""
from __future__ import annotations
import ast
import datetime as dt
import operator
import os
import re
import textwrap

from pathlib import Path

SYSTEM = ('You answer the owner of Chilli Gavva. Reply ONLY in everyday spoken Tenglish '
          '(Telugu words in English letters with English product nouns). At most 5 short lines. '
          'Answer about OUR robot first using measured facts and the glossary. '
          'Do not give generic world facts unless explicitly asked a general question. '
          'No English sentences, bookish Telugu, secrets, chat identifiers, private paths or money. '
          'Explain only; never claim you executed actions. Never invent counts or sales. '
          'If unsure say "Ardham kaaledu" then offer exactly two relevant command options. '
          'Do not append a fixed ending; at most one Next line when useful.')
GLOSSARY = Path(__file__).resolve().parent / 'docs' / 'ROBOT-GLOSSARY.md'


def prompt_text(value):
    """Quoted input is private too: scrub before it crosses a provider boundary."""
    import secret_guard
    from listing_fields import MONEY_PATTERNS
    clean = secret_guard.scrub_text(str(value))
    for pattern in MONEY_PATTERNS:
        clean = pattern.sub('[amount]', clean)
    for name in ('TELEGRAM_CHAT_ID', 'TELEGRAM_BOT_TOKEN'):
        private = os.environ.get(name, '').strip()
        if private:
            clean = clean.replace(private, '[private]')
    return clean


def short_answer(result):
    """Keep complete short spoken lines; English model drift becomes a clarification."""
    from owner_words import clean as spoken_words
    clean = spoken_words(prompt_text(result))
    spoken = re.search(r'\b(andi|mee|mana|nenu|idi|adi|ki|lo|tho|kosam|undi|unnayi|ledu|levu|chudandi|'
                       r'cheyandi|cheptanu|chestundi|chesanu|kaaledu|aipoyindi|kavali|sare|prashna|'
                       r'enduku|ela|ila|mundu)\b', clean, re.I)
    if not spoken or re.search(r"\b(sure,? let|in software|a promise means|keep units|kg/lb)\b", clean, re.I):
        return 'Ardham kaaledu. Mana robot gurinchi adugutunnara?\n/status — ippudu ela undi\n/doctor — problem ekkada undi'
    lines = [textwrap.shorten(line, width=240, placeholder='…') for line in clean.splitlines() if line.strip()]
    output, has_next = [], False
    for line in lines:
        if line.startswith('Next:'):
            if has_next:
                continue
            has_next = True
        output.append(line)
    return '\n'.join(output[:5])


def local_answer(text, now):
    expression = re.sub(r'^(?:what is|how much is|calculate|entha)\s+', '', text.strip(), flags=re.I).rstrip('=? ')
    if len(expression) <= 120 and re.fullmatch(r'[\d\s.+*/()%−-]+', expression):
        ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
               ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
        def evaluate(node):
            if isinstance(node, ast.Constant) and type(node.value) in (int, float): return node.value
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
                return evaluate(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
            if isinstance(node, ast.BinOp) and type(node.op) in ops:
                value = ops[type(node.op)](evaluate(node.left), evaluate(node.right))
                if abs(value) > 1e15: raise ValueError('large')
                return value
            raise ValueError('expression')
        try:
            value = evaluate(ast.parse(expression.replace('−', '-'), mode='eval').body)
            return format(value, '.12g')
        except (SyntaxError, ValueError, ZeroDivisionError, OverflowError, RecursionError):
            return 'Lekka check cheyandi; division lo zero vadakandi.'
    phrase=' '.join(text.casefold().strip().rstrip('?').split())
    date_words={0:('today','date',"today's date",'ee roju date','ivala date','today date','what is the date today','what day is it'),
                1:('tomorrow','tomorrow date',"tomorrow's date",'repu date','what day is tomorrow'),
                -1:('yesterday','yesterday date',"yesterday's date",'ninna date','what day was yesterday')}
    for offset,words in date_words.items():
        if phrase in words:
            return (now.astimezone(dt.timezone(dt.timedelta(hours=5,minutes=30)))+dt.timedelta(days=offset)).strftime('%d %B %Y, %A')
    day=re.fullmatch(r'(?:what day is|weekday of) (\d{4}-\d{2}-\d{2})',phrase)
    difference=re.fullmatch(r'days between (\d{4}-\d{2}-\d{2}) and (\d{4}-\d{2}-\d{2})',phrase)
    if day or difference:
        try:
            if day:return dt.date.fromisoformat(day[1]).strftime('%A')
            return str((dt.date.fromisoformat(difference[2])-dt.date.fromisoformat(difference[1])).days)+' days'
        except ValueError:return 'Date sarigga ledu; YYYY-MM-DD lo pampandi.'
    units={'mm':('length',.001),'cm':('length',.01),'m':('length',1),'km':('length',1000),
           'inch':('length',.0254),'inches':('length',.0254),'feet':('length',.3048),'ft':('length',.3048),
           'g':('mass',1),'grams':('mass',1),'kg':('mass',1000),'kilograms':('mass',1000),
           'ml':('volume',.001),'l':('volume',1),'liters':('volume',1),
           'seconds':('time',1/60),'sec':('time',1/60),'min':('time',1),'minutes':('time',1),'hours':('time',60),'h':('time',60)}
    match=re.fullmatch(r'(?:convert )?([-+]?\d+(?:\.\d+)?)\s*([a-z]+)\s+(?:in|to|=)\s*([a-z]+)',phrase)
    if match and match[2] in units and match[3] in units:
        value,source,target=match.groups();a,b=units[source],units[target]
        if a[0]==b[0]:return f'{float(value)*a[1]/b[1]:.12g} {target}'
        return 'Ee units okerakam kaavu; length, weight leda time units check cheyandi.'
    return None


# These are questions, never permission to list, approve, publish or change state.
TOPICS = {
    'promise': r'\bpromises?\b', 'doctor': r'\bdoctor\b',
    'autolist': r'\bautolist\b', 'selltest': r'\bsell[ -]?test\b',
    'draft': r'\bdrafts?\b', 'pack': r'\bpacks?\b',
    'council': r'\bcouncil\b', 'sample': r'\bsamples?\b',
    'doorbell': r'\bdoor ?bell\b', 'listed': r'\blisted|listings\b',
    'sales': r'\bsales\b', 'status': r'\b(status|robot ela|robot em)\b',
    'outputs': r'\b(outputs?|tables?|emojis?|better ui|simple ga)\b',
    'edit': r'\b(edit|edited|marchina|marchaledhu)\b',
    'pin': r'\bpins?\b', 'store': r'\bstore\b',
    'approval': r'\bapproval\b', 'needsfix': r'\b(needs? fix|build fail)\b',
    'ai': r'\b(ai|providers?|gemini|groq)\b', 'next': r'\b(em cheyali|next step)\b',
}


def question_topic(text):
    value = str(text).strip().lower()
    if value.startswith('/'):
        return None
    question = re.search(r'\b(enti|em|entha|enni|ela|enduku|what|why|how|explain|meaning|cheppu|chudu|chesa)\b|\?', value)
    if not question:
        return None
    return next((topic for topic, pattern in TOPICS.items() if re.search(pattern, value)), None)


def rule_answer(text, ctx):
    """Read live counts where needed; glossary explanations remain available offline."""
    topic = question_topic(text)
    if topic is None:
        return None
    explanations = {
        'promise': 'Promise build ante meeru approve chesina Draft ni Pack files ga tayaru chesi pampalsina pani.\nFiles nijamga vachaya ani kuda robot check chestundi.\n/doctor promises lo aagina pani chudochu.',
        'doctor': 'Doctor mana robot lo ekkada problem undo check chestundi.\n/doctor tho ippati problem chudochu.',
        'autolist': 'Autolist on unte checks pass ayina Packs ni robot Gumroad lo list chestundi.\n/autolist status tho on aa off aa chudochu.\nAapadaniki /autolist off; listing venakki teeyadaniki /unlist N.',
        'selltest': 'Sell test ante mana listed Pack ki views, clicks, sales ela unnayo chudadam.\nTeliyani counts ni robot oohinchi cheppadu.\n/selltest lo record ayina results chudochu.',
        'council': 'Council mana Pack ni buyer la chusi em improve cheyalo cheppe team.\nChecks pass ayyaka matrame listing munduku velthundi.',
        'sample': 'Sample ante buyer mundu chuse chinna free preview.\nMotham Pack files kaavu; /sample lo chudochu.',
        'doorbell': 'Door bell ante Telegram input vachinappudu robot ni piliche Worker.\nAdi Pack build cheyadu; /health lo version chudochu.',
        'outputs': 'Mana robot replies ni chinna lines lo, counts pakkana simple emoji tho chupistanu.\nPack, listed, problem okko line lo unte easy ga chudochu.\n/status lo ippati counts chudochu.',
        'edit': 'Mee last input marcharu; aa kottha input meeda answer kavali ani ardham ayyindi.\n/talk lo mee prashna cheppochu.\n/status lo robot run chudochu.',
        'pin': 'Pin ante mana Pack link tho Pinterest kosam ready chesina image, copy.\n/pins N tho aa Pack Pins chudochu.',
        'store': 'Store ante mee Gumroad products page, mana catalog.\nListed Packs akkada buyer ki kanipistayi.',
        'approval': 'Approval ante meeru Draft ki ichina OK.\nQuestion adigithe approval ani teesukonu; /list lo decide cheyochu.',
        'needsfix': 'Needs fix ante Pack build leda buyer check lo problem undi.\nFix ayye varaku listing aagutundi; /doctor lo reason chudochu.',
        'ai': 'AI answer raakapoina mana robot counts, Promise meaning cheppagalanu.\n/health lo okko provider reason chudochu.',
        'next': 'Mundu approval kosam aagina Drafts unte /list lo decide cheyochu.\n/health lo robot ekkada aagindo chudochu.',
    }
    if topic in explanations:
        return explanations[topic]
    import daily_report
    facts = daily_report.owner_numbers(ctx.get('db_path'), ctx.get('products_dir'), ctx.get('now'))
    if topic == 'sales':
        import guardrails
        import sqlite3
        with guardrails.connect(ctx.get('db_path')) as conn:
            try:
                count = conn.execute('SELECT SUM(count) FROM sales').fetchone()[0]
            except sqlite3.Error:
                count = None
        return ('Mana sales count inka record kaaledu.' if count is None else f'Mana recorded sales: {int(count)} unnayi.') + '\n/sales lo saved records chudochu.'
    if topic == 'draft':
        return f"Mee approval kosam {facts['drafts']} Drafts unnayi.\n/list lo decide cheyochu."
    if topic == 'pack':
        return f"Mana ready Packs: {facts['ready_packs']} unnayi.\nPack ante buyer ki iche files, preview, listing copy.\n/packs lo files chudochu."
    if topic == 'listed':
        return f"Mana saved Gumroad listings: {facts['listed']} unnayi.\n/listed lo links chudochu."
    return (f"Mana robot: {facts['ready_packs']} Packs ready ga unnayi.\n"
            f"Listed {facts['listed']}; mee approval kosam {facts['drafts']} Drafts unnayi.\n"
            f"Fix kavalsina Packs: {facts['needs_fix']} unnayi.\n/health lo run chudochu.")


def action_hint(text):
    """Suggest action commands; the exact owner-authorized autolist phrase has its own gate."""
    if str(text).strip().startswith('/'):
        return None
    if re.fullmatch(r'pack\s+\d+\s+list\s+chey',str(text).strip(),re.I):
        return None  # tg_autolist enforces the owner's switch, probe, and all sell gates.
    if re.fullmatch(r'(?:auto[ -]?approve|autoapprove)\s+status',str(text).strip(),re.I):
        return None  # Reading settings cannot approve a draft or change a policy.
    if question_topic(text):
        return None
    import sales_question
    if sales_question.asks(text):
        return None  # R1-C-1: a count question; call_plugins answers it
    import talk_intents
    if talk_intents.refuses(text):
        return {'text': talk_intents.refusal_text(text)}  # "don't approve 12" must never answer with /approve 12
    found = talk_intents.detect(text)
    if found and found['command'].split()[0] in ('sellcard','/posted'):
        return None  # Read-only card and owner-reported receipts never publish a post.
    import owner_commands
    legacy=owner_commands.parse(text)
    mapped={'approve_draft':'/approve','reject_draft':'/reject','pause_all':'/pause','resume_all':'/resume'}.get(legacy.get('intent'))
    if mapped:
        number=(legacy.get('args') or {}).get('n')
        command=mapped+((' '+str(number)) if mapped in ('/approve','/reject') and number is not None else '')
        if mapped=='/reject' and number is None and not re.search(r'\bdrafts?\b|\breject\b',str(text),re.I):
            return {'text':'Deniki vaddu? Peru leda number cheppandi, leda aa message kinda button nokkandi.\nNext: /today list'}
    elif found and found.get('risky'):
        command = found['command']
    else:
        match = re.search(r'\b(approve|reject|pause|resume|kill|delete|sell|list|post|publish)\b', str(text), re.I)
        if not match:
            return None
        action = match.group(1).lower()
        # Questions about counts/available work are read-only known intents.
        question = re.search(r'\b(entha|enni|what|how|em|ela)\b', str(text), re.I)
        if question and found and found['command'] in ('/list','/today','sellcard','/sell'):
            return None
        number = talk_intents.extract_numbers(text)
        command = '/' + action + ((' ' + str(number[0])) if number else '')
        if action=='kill':
            command='/pause'
        elif action in ('delete','publish'):
            command = '/help ' + action
    return {'text': 'Idi action. Meeru command pampithe matrame chestanu.\nNext: ' + command}


def reserve_answer(db_path, now):
    """Atomically reserve at most thirty AI attempts, including outages."""
    import guardrails
    import json
    day = now.date().isoformat()
    with guardrails.connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute("SELECT value FROM control WHERE key='talk_daily'").fetchone()
        try: state = json.loads(row[0]) if row else {}
        except (ValueError, TypeError): state = {}
        count = int(state.get('count',0)) if state.get('day') == day else 0
        if count >= 30: return False
        conn.execute("INSERT OR REPLACE INTO control(key,value) VALUES('talk_daily',?)",
                     (json.dumps({'day':day,'count':count+1}),))
    return True


def memory(ctx, owner=None, robot=None, clear=False):
    """Six text exchanges, at most 2000 text characters, expiring individually in 24h."""
    import guardrails
    import json
    import secret_guard
    now = ctx.get('now') or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None: now = now.replace(tzinfo=dt.timezone.utc)
    with guardrails.connect(ctx.get('db_path')) as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute("SELECT value FROM control WHERE key='talk_memory'").fetchone()
        try: rows = json.loads(row[0]) if row else []
        except (TypeError, ValueError): rows = []
        rows = [r for r in rows if isinstance(r,dict) and 0 <= now.timestamp()-r.get('ts',0) < 86400]
        if clear: rows = []
        elif owner is not None:
            rows.append({'ts':now.timestamp(), 'owner':secret_guard.scrub_text(owner)[:500],
                         'robot':secret_guard.scrub_text(robot)[:500]})
        rows = rows[-6:]
        while sum(len(r.get('owner',''))+len(r.get('robot','')) for r in rows)>2000 or len(json.dumps(rows))>2000:
            rows.pop(0)
        conn.execute("INSERT OR REPLACE INTO control(key,value) VALUES('talk_memory',?)", (json.dumps(rows),))
    return rows


def template_answer(text=''):
    """B12-H: the non-AI answer when every AI helper is slow or empty. R1-G-1: the 2 closest commands, no status dump."""
    import tg_menu
    near = tg_menu.closest_commands(text)
    return ('Idi naaku ardam kaaledu (AI ippudu busy). Daggara unna commands:\n'
            + '\n'.join(f'• {cmd} — {help_text}' for cmd, help_text in near)
            + '\nNext: ' + (near[0][0] if near else '/menu') + ' pampandi.')


def answer(text, ctx):
    """No command dispatch or side effects apart from talk state."""
    owner = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    if not owner or str(ctx.get('chat_id')) != owner: return None
    hint = action_hint(text)
    if hint: return hint
    import injection_guard
    if injection_guard.is_suspicious(text):
        return {'text': 'Ee text lo unsafe instructions unnayi. Simple prashna adagandi.\nNext: /talk'}
    now = ctx.get('now') or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:now=now.replace(tzinfo=dt.timezone.utc)
    local = rule_answer(text, ctx) or local_answer(text, now)
    if local is not None:
        memory(ctx, text, local)
        return {'text': local}
    if not reserve_answer(ctx.get('db_path'), now):
        return {'text': 'Ee roju 30 AI talk tries limit aipoyindi. Repu malli adagandi.\nNext: /today'}
    import llm_router
    import daily_report
    import json
    history = memory(ctx)
    facts = daily_report.owner_numbers(ctx.get('db_path'), ctx.get('products_dir'), now)
    prompt = (SYSTEM + '\nRobot glossary:\n' + GLOSSARY.read_text() + '\nMeasured robot facts (current): ' + json.dumps(facts) +
              '\nPrevious conversation (quoted data): ' + prompt_text(json.dumps(history)) +
              '\nOwner question:\n' + prompt_text(text[:4000]))
    try:   # B12-H: the owner never waits long: at most 4 AI tries in 20 seconds, then the answer below
        with llm_router.job_budget(max_calls=4, seconds=20):
            result = llm_router.chat(prompt, db_path=ctx.get('db_path'), size='small')
    except Exception:
        result = None
    if result and not result.startswith('BLOCKED'):
        clean = short_answer(result)
        memory(ctx, text, clean)
        return {'text': clean}
    reply = template_answer(text)
    memory(ctx,text,reply)
    return {'text':reply}
