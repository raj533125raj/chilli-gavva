"""U2-G: a client's change wish ('add a column phone, rename Status to State, blue please') applied to a read order.

apply(order, text, today) -> [what was not understood]. Every change becomes a requirement or alters one, so the proof looks for it.
What no rule understands becomes a point of the kind 'other': the order stays open until the owner looked at it.
"""
import datetime as dt
import re

import order_read as R

PART = re.compile(r'(?i)\s*(?:[;\n]|(?<=[.!?])\s|,\s+(?=(?:us letter|a4|title|start(?:ing)?|colou?r|amounts? in|week starts)\b)|(?:,|,?\s+(?:and|also|then|plus))\s+(?=(?:please\s+)?(?:also\s+)?(?:add|remove|delete|rename|change|make|drop|take|replace|call|use|set|start)\b))\s*')
REMOVE = re.compile(r'(?i)^(?:please\s+)?(?:remove|delete|drop|take (?:out|away)|leave out|without|no|i (?:do not|don\'t) need)\s+(?:the\s+|my\s+)?(?:(columns?|tabs?|sections?|pages?|lines?|box(?:es)?)\s+)?(?:called\s+)?["“]?(.+?)["”]?(?:\s+(columns?|tabs?|sections?|pages?|lines?|box(?:es)?))?(?:\s+(?:from|in|on)\s+(?:the\s+)?["“]?(.+?)["”]?(?:\s+tab)?)?$')
RENAME = re.compile(r'(?i)^(?:please\s+)?(?:rename|change|call|replace)\s+(?:the\s+|my\s+)?(?:(?:columns?|tabs?|sections?|names?|words?)\s+)?["“]?(.+?)["”]?\s+(?:to|into|with|as|by|->)\s+["“]?(.+?)["”]?$')
ADD = re.compile(r'(?i)^(?:please\s+)?(?:also\s+)?(?:add|include|put in|i (?:also )?(?:need|want)|one more|we need)\s+(?:an?\s+|the\s+|another\s+|one more\s+|two\s+|new\s+|extra\s+)*(columns?|tabs?|sections?|box(?:es)?|fields?)\s*(?:for|called|named|with|:)?\s*(?:the\s+)?(.+)$')
PLACE = re.compile(r'(?i)\s+(?:to|in|into|on)\s+(?:the\s+|my\s+)?["“]?([^"”]+?)["”]?(?:\s+(?:tab|page|sheet))?$')
WITH = re.compile(r'(?i)\s*(?::|\bwith(?: the)?(?: columns?)?\b)\s*')
GLOBAL = {'currency', 'app', 'year', 'first_month', 'rows', 'colour', 'start', 'week_start', 'paper', 'count', 'logo'}


def _same(a, b):
    clean = lambda t: re.sub(r'[^\w]+', ' ', t.lower()).strip().rstrip('s')
    return clean(a) == clean(b)


def _number(order):
    for n, req in enumerate(order['reqs'], 1):
        req.setdefault('n', n)


def _add_req(order, **req):
    req['n'] = max([r.get('n') or 0 for r in order['reqs']] or [0]) + 1      # old numbers stay: 'skip 7' keeps its meaning
    order['reqs'].append(req)


# ---- spreadsheets ---------------------------------------------------------------------------------------------
def _sheet(order, part):
    tabs = order['spec']['tabs']
    tab_of = lambda name: next((t for t in tabs if name and (_same(t['name'], name) or _same(t['en'], name))), None)
    found = REMOVE.match(part)
    if found:
        kind, name, where = (found[1] or found[3] or '').lower(), found[2], tab_of(found[4])
        done = False
        if not kind.startswith('column'):
            tab = tab_of(name)
            if tab and len(tabs) > 1:
                tabs.remove(tab)
                order['reqs'] = [r for r in order['reqs'] if r.get('tab') != tab['name']]
                return True
        for name in [i.strip() for i in re.split(r',|\band\b', name) if i.strip()]:
            for tab in ([where] if where else tabs):
                column = next((c for c in tab['columns'] if _same(c['name'], name) or _same(c['en'], name)), None)
                if column and len(tab['columns']) > 1:
                    tab['columns'].remove(column)
                    order['reqs'] = [r for r in order['reqs'] if not (r['kind'] == 'column' and r['tab'] == tab['name'] and r['column'] == column['name'])]
                    done = True
                    break
        return done
    found = ADD.match(part)
    if found and found[1].lower().startswith('tab'):
        name, _, cols = WITH.sub('\x00', found[2], count=1).partition('\x00')
        made = R._tab_name(name)
        if not made or tab_of(made[0]) or len(tabs) >= R.MAX_TABS:
            return False
        columns = [R._as_column(i) for i in (R.item(p) for p in R.split_list(cols)) if i] or [R.column(c) for c in ('Date:date', 'Name', 'Notes')]
        tabs.append({'name': made[0][:31], 'en': made[1], 'columns': columns, 'ours': False, 'base': ''})
        _add_req(order, kind='tab', text=f'A tab "{made[0]}"', tab=made[0][:31])
        for c in columns:
            _add_req(order, kind='column', text=f'{made[0]}: column "{c["name"]}"', tab=made[0][:31], column=c['name'], options=list(c['options']))
        return True
    if found and tabs:
        rest, tab = found[2], tabs[0]
        place = PLACE.search(rest)
        if place and tab_of(place[1]):
            tab, rest = tab_of(place[1]), rest[:place.start()]
        made = [R._as_column(i) for i in (R.item(p) for p in R.split_list(rest)) if i]
        new = [c for c in made if not any(_same(c['name'], k['name']) for k in tab['columns'])]
        if not made or len(tab['columns']) + len(new) > R.MAX_COLUMNS:
            return False
        for c in new:
            tab['columns'].append(c)
            _add_req(order, kind='column', text=f'{tab["name"]}: column "{c["name"]}"' + (f' with a menu ({", ".join(c["options"])})' if c['options'] else ''), tab=tab['name'], column=c['name'], options=list(c['options']))
        return True
    found = RENAME.match(part)
    if found:
        old, new = found[1], found[2].strip(' .')[:31]
        tab = tab_of(old)
        if tab:
            for req in order['reqs']:
                if req.get('tab') == tab['name']:
                    req['text'], req['tab'] = req['text'].replace(tab['name'], new), new
            tab['name'] = new
            return True
        for tab in tabs:
            column = next((c for c in tab['columns'] if _same(c['name'], old)), None)
            if column:
                for req in order['reqs']:
                    if req['kind'] == 'column' and req['tab'] == tab['name'] and req['column'] == column['name']:
                        req['text'], req['column'] = f'{tab["name"]}: column "{new}"', new
                if _same(column['en'], column['name']) and not re.search(r'(?i)status|paid|price|quantity|date|amount|cost|category', column['en']):
                    column['en'] = new
                column['name'] = new
                return True
    return False


# ---- printables -------------------------------------------------------------------------------------------------
def _planner(order, part):
    pages = order['spec']['pages']
    found = REMOVE.match(part)
    if found:
        name = found[2]
        page = next((p for p in pages if _same(p['title'], name)), None)
        if page and len(pages) > 1:
            pages.remove(page)
            order['reqs'] = [r for r in order['reqs'] if r.get('page') != page['title']]
            return True
        for page in pages:
            for s in list(page['sections']):
                if _same(s['heading'], name) and len(page['sections']) > 1:
                    page['sections'].remove(s)
                elif any(_same(c, name) for c in s['columns']) and len(s['columns']) > 1:
                    s['columns'] = [c for c in s['columns'] if not _same(c, name)]
                else:
                    continue
                order['reqs'] = [r for r in order['reqs'] if not (r['kind'] == 'section' and r['page'] == page['title'] and any(_same(w, name) for w in r['words']))]
                return True
        return False
    found = ADD.match(part)
    if found and pages and not found[1].lower().startswith('tab'):
        made = [i for i in (R.item(p) for p in R.split_list(PLACE.sub('', found[2]))) if i]
        page = pages[0]
        table = next((s for s in page['sections'] if s['type'] == 'table'), None)
        if not made:
            return False
        for new in made:
            if table and found[1].lower().startswith(('column', 'field')):
                if len(table['columns']) >= 8:
                    return False
                table['columns'].append(new[0])
            elif len(page['sections']) >= 9:
                return False
            else:
                page['sections'].append(R._own_section(new))
            _add_req(order, kind='section', text=f'{page["title"]}: "{new[0]}"', page=page['title'], words=[new[0]])
        return True
    found = RENAME.match(part)
    if found:
        old, new, done = found[1], found[2].strip(' .')[:40], False
        if _same(old, order['spec']['title']) or re.fullmatch(r'(?i)(?:the )?title', old):
            return _title(order, new)
        for page in pages:
            for s in page['sections']:
                if _same(s['heading'], old):
                    s['heading'], done = new, True
                if any(_same(c, old) for c in s['columns']):
                    s['columns'], done = [new if _same(c, old) else c for c in s['columns']], True
        for req in order['reqs']:
            if done and req['kind'] == 'section' and any(_same(w, old) for w in req['words']):
                req['words'] = [new if _same(w, old) else w for w in req['words']]
                req['text'] = f'{req["page"]}: ' + ', '.join(f'"{w}"' for w in req['words'])
        return done
    return False


def _title(order, name):
    order['spec']['title'] = order['title'] = name
    for req in order['reqs']:
        if req['kind'] == 'title':
            req.update(title=name, text=f'The title "{name}" on the cover')
    return True


# ---- resumes -------------------------------------------------------------------------------------------------------
def _resume(order, text):
    """A change of a resume: 'replace X with Y', 'remove X', or new facts in the client's words."""
    import order_resume
    person, left = order['spec']['person'], []

    def everywhere(change):
        hit = False
        for key in ('name', 'headline'):
            new = change(person[key])
            hit, person[key] = hit or new != person[key], new or ''
        contact = [change(c) for c in person['contact']]
        hit, person['contact'] = hit or contact != person['contact'], [c for c in contact if c]
        sections = []
        for kind, name, content in person['sections']:
            if kind == 'text':
                new = change(content)
            elif kind == 'jobs':
                new = [(change(r), change(f), change(d), [p for p in map(change, points) if p]) for r, f, d, points in content]
                new = [j for j in new if j[0]]
            elif kind == 'facts':
                new = [f for f in (tuple(change(p) for p in row) for row in content) if f[0]]
            else:
                new = [c for c in map(change, content) if c]
            hit = hit or new != content
            if new:
                sections.append((kind, name, new))
        person['sections'] = sections
        return hit
    for part in [p.strip(' .') for p in re.split(r'[;\n]|(?<=[a-z0-9)][.!?])\s+(?=[A-Z])', text) if p.strip(' .')]:
        found = RENAME.match(part)
        if found and everywhere(lambda t, a=found[1], b=found[2]: re.sub(rf'(?i)(?<!\w){re.escape(a)}(?!\w)', lambda _m: b, t) if t else t):
            continue
        found = re.match(r'(?i)^(?:please\s+)?(?:remove|delete|take out|drop)\s+(?:the\s+|my\s+)?(?:lines?\s+|skills?\s+|jobs?\s+)?["“]?(.+?)["”]?(?:\s+(?:line|skill|job))?$', part)
        if found and everywhere(lambda t, a=found[1]: '' if t and a.lower() in t.lower() else t):
            continue
        new = order_resume.read(re.sub(r'(?i)^(?:please\s+)?(?:also\s+)?(?:add|include|put in|write)(?:\s+that)?\s+', '', part))
        got = bool(new['targets'] or new['sections'] or new['fields'] or new['name'])
        for key, value in new['fields'].items():
            person['fields'][key] = value
        if new['fields']:
            person['contact'] = [person['fields'][k] for k in ('city', 'phone', 'email', 'link') if person['fields'].get(k)]
        person['name'] = new['name'] or person['name']
        person['targets'] += new['targets']
        for kind, name, content in new['sections']:
            at = next((i for i, s in enumerate(person['sections']) if s[1] == name), None)
            if at is None:
                person['sections'].append((kind, name, content))
            else:
                old = person['sections'][at][2]
                person['sections'][at] = (kind, name, old + ' ' + content if kind == 'text' else list(old) + [c for c in content if c not in old])
        if not got:
            left.append(part)
    person['sections'].sort(key=lambda s: order_resume.ORDER.index(s[1]))
    fresh = dict(order, reqs=[])
    others = [r for r in order['reqs'] if r['kind'] == 'other']
    reqs, _ask, _parts = R.resume_reqs(person, fresh, order['spec']['paper'])
    order['spec']['letters'] = max(1, len(person['targets'])) if person['targets'] else 0
    order['reqs'] = reqs + others
    for n, req in enumerate(order['reqs'], 1):
        req['n'] = n
    return left


# ---- all ------------------------------------------------------------------------------------------------------------
ONLY = re.compile(r'(?i)\bonly\s+(?:with\s+)?(?:these|those|the|my)?\s*(?:(?:\w+\s+)?(?:tabs?|sheets?|parts?))?\s*(?:are|is)?\s*:?\s*([^.;\n]+)')


def start_small(order, answers):
    """'Only customers, orders, stock' -> these tabs stay. A big order and any other yes -> its first three tabs."""
    tabs = order['spec'].get('tabs') or []
    keep = []
    for answer in answers:
        for found in ONLY.finditer(answer):
            names = [n for n in (R._tab_name(p) for p in R.split_list(found[1])) if n]
            keep += [t for t in tabs if t not in keep and any(_same(t['name'], n[0]) or _same(t['en'], n[1]) for n in names)]
    if not keep and order.get('too_big') and answers and not re.search(r'(?i)\b(?:all of (?:it|them)|everything|all tabs|not small|the whole)\b', ' '.join(answers)):
        keep = tabs[:3]
    if not keep or len(keep) == len(tabs):
        return
    names = {t['name'] for t in keep}
    order['spec']['tabs'] = [t for t in tabs if t in keep]
    order['reqs'] = [r for r in order['reqs'] if not r.get('tab') or r['tab'] in names]
    if order.pop('too_big', None):
        order.update(can='yes', reason='Everything on the list can be built.')
    _number(order)
    R.measure(order, len(keep))


def apply(order, text, today=None):
    """Changes the order in place. Returns the parts that no rule understood (they are in the list as 'other' now)."""
    today = today or dt.date.today()
    text = ' '.join(re.sub(r'(?m)^\s*(?:\d+[.)]|[-•*])\s*', '; ', text).split(' ')).strip(' ;')
    if order['service'] == 'resume':
        paper = re.search(r'(?i)\ba4\b|us letter', text)
        if paper:
            order['spec']['paper'] = 'A4' if paper[0].lower() == 'a4' else 'Letter'
        left = _resume(order, text)
        if paper:
            left = [p for p in left if not re.search(r'(?i)\ba4\b|us letter', p)]
    else:
        fresh = R.read(text, today, order['service'])
        taken = []
        if any(r['kind'] == 'paper' for r in fresh['reqs']) and _said('paper', text):
            order['reqs'] = [r for r in order['reqs'] if r['kind'] != 'paper']
        for req in fresh['reqs']:                             # currency, colour, paper, first day ...: the new wish wins
            if req['kind'] not in GLOBAL or req['kind'] in ('paper', 'count') and not _said(req['kind'], text):
                continue
            taken.append(req['kind'])
            old = next((r for r in order['reqs'] if r['kind'] == req['kind'] and r['kind'] != 'paper'), None)
            if old:
                old.update({k: v for k, v in req.items() if k != 'n'})
            else:
                _add_req(order, **{k: v for k, v in req.items() if k != 'n'})
        for kind, keys in {'currency': ['currency'], 'year': ['year'], 'first_month': ['first_month'], 'rows': ['rows'], 'colour': ['colour'], 'start': ['start'],
                           'week_start': ['first_weekday', 'week_said'], 'paper': ['papers'], 'count': ['count']}.items():
            if kind in taken:
                order['spec'].update({k: fresh['spec'][k] for k in keys if k in fresh['spec']})
        name = R._title(text)
        if name:
            _title(order, name)
        left = []
        for part in [p.strip(' .!') for p in PART.split(text) if p and p.strip(' .!')]:
            if (_sheet if order['service'] == 'sheet' else _planner)(order, part):
                continue
            if name and name in part or _only_global(part, taken):
                continue
            wishes = [(k, line) for k, words, line in R.W.WISHES if order['service'] == 'sheet' and R.has(words, part)]
            if wishes and not re.match(r'(?i)^(?:no|remove|without)\b', part):
                have = {r['kind'] for r in order['reqs']}
                for kind, line in wishes:
                    if kind not in have:
                        _add_req(order, kind=kind, text=line)
                continue
            if re.fullmatch(r'(?i)(?:hi|hello|thanks?(?: you)?|please|ok(?:ay)?|great|it (?:is|looks) (?:nice|good|great).*|(?:very )?nice|sorry|perfect|love it.*)', part):
                continue
            left.append(part)
    for part in left:
        _add_req(order, kind='other', text=part[:160])
    _number(order)
    return left


def _said(kind, text):
    return re.search(r'(?i)\ba4\b|letter' if kind == 'paper' else r'(?i)\d+\s*(?:\w+\s+)?(?:pages|sheets|days|weeks|months)|(?:whole|full|a|one) year', text)


def _only_global(part, taken):
    words = {'currency': r'euros?|dollars?|pounds?|rupees?|currency|[€£$₹]', 'app': r'excel|google', 'year': r'20\d\d', 'first_month': '|'.join(R.MONTHS), 'rows': r'\d+ rows',
             'colour': r'blue|green|red|orange|purple|pink|black|teal|brown|gr[ea]y', 'start': r'start|begin|from|first day|\d', 'week_start': r'sunday|monday', 'paper': r'a4|letter',
             'count': r'pages|days|weeks|months|year', 'logo': 'logo'}
    return any(re.search(rf'(?i)(?<!\w)(?:{words[k]})(?!\w)', part) for k in taken)
