"""Sunday niche proposals from local evidence; only owner decisions seed rotation."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sqlite3

import guardrails
from status_card import IST, query, utc

ROOT = Path(__file__).resolve().parent
FORMATS = {'sheets': ('niche_freelancer_trackers', 'Freelancer Trackers Agent'),
           'planner': ('niche_adhd_planners', 'ADHD Planners Agent'),
           'dated_planner': ('niche_planners_2027', '2027 Planners Agent'),
           'resume': ('niche_resume_bundle', 'Resume Bundle Agent')}
FIELDS = ('buyer', 'job', 'format', 'why', 'first_product_idea')
PROMPT = ('Propose at most three specific new digital-product buyer niches. Return only a JSON list; '
          'each object has buyer, job, format, why, first_product_idea. Use formats sheets, planner, '
          'dated_planner or resume. Be concrete about one buyer and one task. No income promises, '
          'prices, personal information, brands, medical or legal advice. No web research.')


def connect(db_path=None):
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS niche_scout_weeks(week TEXT PRIMARY KEY, status TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS niche_scout_proposals(identity TEXT PRIMARY KEY, approval_id INTEGER UNIQUE, '
                 'week TEXT NOT NULL, data TEXT NOT NULL, activated INTEGER NOT NULL DEFAULT 0)')
    conn.commit()
    return conn


def clean(proposal):
    import keyword_bank
    import secret_guard
    import workforce
    if not isinstance(proposal, dict) or set(proposal) != set(FIELDS) or proposal.get('format') not in FORMATS:
        return None
    result = {}
    for key in FIELDS:
        value = proposal[key]
        if not isinstance(value, str) or not value.strip() or len(value) > 220 or '\n' in value:
            return None
        value = value.strip()
        if (secret_guard.scan_text(value, env_secrets=[]) or workforce.off_limits(value)
                or keyword_bank.contains_brand_or_money(value) or re.search(r'https?://|@|\bNext:', value, re.I)):
            return None
        result[key] = value
    if len(result['buyer'].split()) < 2 or len(result['job'].split()) < 3:
        return None
    import topic_identity
    found = topic_identity.match(result['first_product_idea'] + ' ' + result['job'])
    if found:
        result['buyer'] = found['buyer']
        result['job'] = found['job']
        result['first_product_idea'] = found['title_buyer'] + ' ' + found['job']
    else:
        result['first_product_idea'] = topic_identity.tidy(result['first_product_idea'])
    return result


def identity(proposal):
    return hashlib.sha256((proposal['buyer'] + '|' + proposal['job']).casefold().encode()).hexdigest()


def local_candidates(db_path=None, products_dir=None, now=None):
    import keyword_bank
    import product_builder
    import season
    now = utc(now)
    with connect(db_path) as conn:
        rows = query(conn, "SELECT a.id,a.title,a.payload,COALESCE(d.status,'') FROM approvals a "
                     "LEFT JOIN product_deliveries d ON d.approval_id=a.id WHERE a.kind='public_draft'")
        if not rows:
            rows = [(*r, '') for r in query(conn, "SELECT id,title,payload FROM approvals WHERE kind='public_draft'")]
        metrics = query(conn, 'SELECT aid,MAX(views),SUM(sales) FROM pack_numbers GROUP BY aid')
        numbers = {r[0]: (r[1], r[2]) for r in metrics}
        rejects = dict(query(conn, "SELECT approval_id,COUNT(*) FROM council_debates WHERE verdict IN ('RETRY','REJECT') GROUP BY approval_id"))
    bank = keyword_bank.build_keyword_bank(Path(products_dir or ROOT / 'exported_content/products'))
    terms = [r['keyword'] for r in bank.get('keywords', []) if 4 <= len(r.get('keyword', '')) <= 65][:30]
    candidates = []
    for aid, title, payload, delivery in rows:
        agent = product_builder.niche_of(title)
        if not agent:
            continue
        profile = product_builder.NICHES[agent]
        kind = profile.get('kind')
        if kind not in FORMATS:
            continue
        try:
            spec = json.loads(payload)
        except (ValueError, TypeError):
            spec = {}
        spec = spec if isinstance(spec, dict) else {}
        import topic_identity
        import draft_uniqueness
        buyer = spec.get('buyer') or draft_uniqueness.field(payload, ('BUYER',)) or profile['buyer']
        views, sales = numbers.get(aid, (None, None))
        rejected = rejects.get(aid, 0)
        seasonal = season.in_season(title, now.date())
        for term in terms:
            if term.casefold() in str(payload).casefold():
                continue  # propose an adjacent job, rather than duplicate the existing pack
            found = topic_identity.match(term + ' ' + str(payload) + ' ' + title)
            actual_buyer = found['buyer'] if found else buyer
            proposal = clean(dict(buyer=str(actual_buyer)[:100], job='organize ' + term + ' with a reusable workflow',
                format=kind, why=f'Own niche: {views if views is not None else "unknown"} views, '
                f'{sales if sales is not None else "unknown"} sales, {rejected} council objections; '
                + ('season relevant' if seasonal else 'keyword bank gap'),
                first_product_idea=term.title() + ' ' + kind.replace('_', ' ') + ' for ' + str(actual_buyer)[:90]))
            if proposal:
                score = (sales or 0) * 20 + min(views or 0, 1000) / 100 - rejected * 2 + int(seasonal) * 3 + int(delivery in ('ready', 'prepared'))
                candidates.append((score, proposal))
    return [p for _, p in sorted(candidates, key=lambda row: (-row[0], identity(row[1])))][:30]


def owner_text(proposal):
    return '\n'.join(['Niche proposal: ' + proposal['buyer'][:90],
                      'Pani: ' + proposal['job'][:120],
                      'Format: ' + proposal['format'] + ' · Why: ' + proposal['why'][:120],
                      'First Pack: ' + proposal['first_product_idea'][:150],
                      'Next: /list lo Approve leda Reject nokkandi.'])


def pending_cards(db_path=None):
    """Private owner cards, separate from the public-safe status payload."""
    with connect(db_path) as conn:
        rows = conn.execute("SELECT p.approval_id,p.data FROM niche_scout_proposals p JOIN approvals a "
                            "ON a.id=p.approval_id WHERE a.status='pending' ORDER BY p.approval_id DESC LIMIT 3").fetchall()
    cards = []
    for aid, raw in rows:
        proposal = clean(json.loads(raw))
        if proposal:
            cards.append(dict(id=aid, text=owner_text(proposal)))
    return cards


def activate(db_path=None, now=None):
    import niche_topics
    now = utc(now)
    niche_topics.connect(db_path).close()
    with connect(db_path) as conn:
        rows = conn.execute("SELECT p.identity,p.data FROM niche_scout_proposals p JOIN approvals a "
                            "ON a.id=p.approval_id WHERE a.status='approved' AND p.activated=0").fetchall()
        activated = 0
        for key, raw in rows:
            proposal = clean(json.loads(raw))
            if not proposal:
                continue
            niche, agent = FORMATS[proposal['format']]
            idea = proposal['first_product_idea'] + '; buyer: ' + proposal['buyer'] + '; job: ' + proposal['job']
            conn.execute("INSERT OR IGNORE INTO niche_topics(niche,idea,status,source,ts) VALUES(?,?,'new','owner-niche',?)",
                         (niche, idea, now.isoformat()))
            conn.execute('UPDATE niche_scout_proposals SET activated=1 WHERE identity=?', (key,))
            activated += 1
        return activated


def run(db_path=None, products_dir=None, now=None, brainstorm=None):
    now = utc(now)
    activated = activate(db_path, now)
    try:   # CTJ-1: research niches that scored >= 25/35 (niche_scores.py) join their agent's pool once
        __import__('niche_scores').seed(db_path, now)
    except (ImportError, sqlite3.Error, ValueError):
        pass
    try:   # P1-I-1: the two January types (>= 25/35) join their agent's pool once, same approval path
        __import__('niche_scores_jan').seed(db_path, now)
    except (ImportError, sqlite3.Error, ValueError):
        pass
    try:   # Q1-B-1: February season ideas (>= 25/35) join their agent's pool once, 15 Dec - 7 Feb only
        __import__('niche_scores_feb').seed(db_path, now)
    except (ImportError, sqlite3.Error, ValueError):
        pass
    if now.astimezone(IST).weekday() != 6:
        return dict(proposed=0, activated=activated)
    week = now.astimezone(IST).date().isoformat()
    with connect(db_path) as conn:
        claimed = conn.execute("INSERT OR IGNORE INTO niche_scout_weeks VALUES(?,'running')", (week,)).rowcount
    if not claimed:
        return dict(proposed=0, activated=activated)
    candidates = local_candidates(db_path, products_dir, now)
    if brainstorm is None and guardrails.can_call_llm(db_path):
        import llm_router
        brainstorm = lambda prompt: llm_router.chat(prompt, db_path=db_path, size='small')
    if brainstorm is not None:
        try:
            reply = brainstorm(PROMPT)
            extra = json.loads(reply) if isinstance(reply, str) else reply
            if isinstance(extra, list):
                candidates += [p for item in extra[:3] if (p := clean(item))]
        except (ValueError, TypeError, OSError, RuntimeError):
            pass
    count = 0
    with connect(db_path) as conn:
        for proposal in candidates:
            key = identity(proposal)
            if conn.execute('SELECT 1 FROM niche_scout_proposals WHERE identity=?', (key,)).fetchone():
                continue
            text = owner_text(proposal)
            cur = conn.execute("INSERT INTO approvals(ts,kind,title,payload,review) VALUES(?,'niche_proposal',?,?,?)",
                               (now.isoformat(), 'Niche: ' + proposal['buyer'][:100], json.dumps(proposal), text))
            conn.execute('INSERT INTO niche_scout_proposals(identity,approval_id,week,data) VALUES(?,?,?,?)',
                         (key, cur.lastrowid, week, json.dumps(proposal)))
            count += 1
            if count == 3:
                break
        conn.execute("UPDATE niche_scout_weeks SET status='done' WHERE week=?", (week,))
    try:   # Q1-D-1: once a week, variant Drafts of the top packs (owner approves each; at most 3 in total)
        import pack_variants
        variants = pack_variants.propose(db_path, products_dir)
        if variants:
            import message_diet
            message_diet.enqueue(pack_variants.card_text(variants), db_path, now, group='proposal')
    except (ImportError, sqlite3.Error, ValueError, OSError):
        pass
    if count:
        import message_diet
        message_diet.enqueue(f'Niche proposals {count} vachayi. Next: /list lo Approve leda Reject nokkandi.',
                             db_path, now, group='proposal')
    return dict(proposed=count, activated=activated)
