"""One owner message budget shared by every automatic Telegram transport."""
import contextvars
import datetime as dt
import hashlib
import json
import re
import sqlite3

import guardrails
import notification_hours

DELIVERING = contextvars.ContextVar('budgeted_delivery', default=False)
DATABASE = contextvars.ContextVar('notification_database', default=None)
EVENING_ONLY = 'Agent board: owner choice kavali'


RETURNING = contextvars.ContextVar('returning_card', default=False)


def short_notice(text):
    """Bound automatic owner output; detailed events remain available in /more."""
    pieces = re.split(r'(https?://\S+)', str(text))
    for i in range(0,len(pieces),2):
        pieces[i] = re.sub(r'\b[\w.-]+\.(?:py|yml|yaml|json|sqlite|db)\b', 'Robot check', pieces[i])
        pieces[i] = re.sub(r'\b\w+_\w+\b|\b[A-Za-z]+Error\b', 'Robot check', pieces[i])
    from owner_words import clean
    text = clean(''.join(pieces))
    lines, action = [], None
    for line in text.splitlines():
        before, marker, after = line.partition('Next:')
        if before.strip(): lines.append(before.strip())
        if marker and action is None: action = after.split('Next:',1)[0].strip()
    next_line = 'Next: ' + (action or '/more pampandi; details chudandi.')[:300]
    body = '\n'.join(lines[:4])[:3500-len(next_line)-1].rstrip()
    return '\n'.join(([body] if body else []) + [next_line])


def connect(db_path=None):
    conn = guardrails.connect(db_path or DATABASE.get())
    conn.execute('CREATE TABLE IF NOT EXISTS message_events(day TEXT, hash TEXT, category TEXT, text TEXT, '
                 'PRIMARY KEY(day,hash))')
    if 'carded' not in {row[1] for row in conn.execute('PRAGMA table_info(message_events)')}:
        conn.execute('ALTER TABLE message_events ADD COLUMN carded INTEGER NOT NULL DEFAULT 0')
    conn.execute('CREATE TABLE IF NOT EXISTS message_sends(day TEXT, hash TEXT, kind TEXT, '
                 'PRIMARY KEY(day,hash))')
    columns={row[1] for row in conn.execute('PRAGMA table_info(message_sends)')}
    if 'delivered' not in columns:
        conn.execute('ALTER TABLE message_sends ADD COLUMN delivered INTEGER NOT NULL DEFAULT 0')
    if 'ts' not in columns:   # B12-D: when the card really reached the owner (/status shows it)
        conn.execute('ALTER TABLE message_sends ADD COLUMN ts TEXT')
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS message_card_day ON message_sends(day,kind) "
                 "WHERE kind IN ('morning','evening')")
    return conn


def day(now=None):
    return notification_hours.local_now(now).date().isoformat()


def category(text):
    lower = text.lower()
    if 'optional' in lower or any(word in lower for word in ('workers scripts:edit', 'openrouter', 'freellmapi', 'google code', 'pinterest token', 'pinterest trial-access', 'pinterest setup')):
        return 'optional'
    if 'council' in lower and any(word in lower for word in ('reject', 'vague', 'needs fix')):
        return 'council'
    if 'proposal' in lower or 'self-improvement' in lower:
        return 'proposal'
    if 'trend' in lower:
        return 'trend'
    if 'draft' in lower:
        return 'draft'
    if 'post' in lower or 'pin' in lower:
        return 'post'
    return 'robot'


def immediate(text):
    return text.startswith(('Sale vachindi', 'Gumroad lo pettanu', 'Robot 3 gantalu aagindi'))


def routine_threshold_note(text):
    """A31 no-action score notes duplicate the card counts; real alarms stay visible."""
    import telegram_diagnostics
    value = str(text).strip()
    if incident_kind(value) or telegram_diagnostics.looks_like_error(value):
        return False
    if value == 'Nothing to notify (below threshold or not configured).':
        return True
    return bool(re.match(r'^(?:draft|idea|trend|score)\b[^\n]*\bbelow\s+(?:the\s+)?threshold\b', value, re.I))


def enqueue(text, db_path=None, now=None, group=None):
    if routine_threshold_note(text):
        return True  # No owner action; score/rejection facts already live in the normal card/state.
    import public_export
    text = public_export.scrub_text(str(text))[:3500]
    digest = hashlib.sha256(text.encode()).hexdigest()
    with connect(db_path) as conn:
        conn.execute('INSERT OR IGNORE INTO message_events(day,hash,category,text) VALUES(?,?,?,?)',
                     (day(now), digest, group or category(text), text))
        conn.execute('DELETE FROM message_events WHERE day < ?',
                     ((notification_hours.local_now(now).date()-dt.timedelta(days=8)).isoformat(),))
    return True


def accepted(text, db_path=None):
    """S1-L-1: True when this one-time notice needs no second try although send() said False: it waits for the card, or
    it was already handed to Telegram and no answer came (then its text also goes to /more, so it is never lost)."""
    import notify
    import public_export
    text = notify._scrub_outgoing(text)
    with connect(db_path) as conn:
        tried = conn.execute('SELECT 1 FROM message_sends WHERE hash=?', (hashlib.sha256(text.encode()).hexdigest(),)).fetchone()
        if tried is None:
            queued = conn.execute('SELECT 1 FROM message_events WHERE hash=?',
                                  (hashlib.sha256(public_export.scrub_text(text)[:3500].encode()).hexdigest(),)).fetchone()
            return queued is not None and not immediate(text)     # an immediate one still goes out in the morning
    return enqueue(text, db_path)


# Q4-A-1: the 16 Dec save incident reached the owner as 3 different urgent messages ("Save aagindi ... emi poledu",
# a Doctor card with the raw save error, "Robot 3 gantalu aagindi"). One incident = ONE calm message, the other
# alerts of the same incident wait for the card (/more), and ONE "fixed" message when the save works again.
SAVE_INCIDENT = ('save aagindi', 'save failed', 'push rejected', 'encrypt failed', 'save avvatledu',
                 'paatha manchi code dorakaledu', 'robot 3 gantalu aagindi')
SAVE_FIXED = ('save malli ok',)
INCIDENT_TEXT = ('Save aagindi — robot paatha code tho nadustundi, emi poledu.\n'
                 'Nenu malli try chestunna; fix ayyaka okka message vastundi.\n'
                 'Next: /health chudandi.')
FIXED_TEXT = 'Save malli OK ✅ — robot maamuluga nadustundi.\nNext: emi cheyyakkarledu.'


def incident_kind(text):
    lower = str(text).lower()
    if any(word in lower for word in SAVE_FIXED):
        return 'fixed'
    if any(word in lower for word in SAVE_INCIDENT):
        return 'open'
    return ''


def _incident_connect(db_path=None):
    conn = connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS message_incidents(name TEXT PRIMARY KEY, opened TEXT, '
                 'closed TEXT, held INTEGER NOT NULL DEFAULT 0)')
    return conn


def incident_state(db_path=None):
    """{'opened','closed','held'} of the save incident, or {} when there was none."""
    with _incident_connect(db_path) as conn:
        row = conn.execute("SELECT opened,closed,held FROM message_incidents WHERE name='save'").fetchone()
    return dict(zip(('opened', 'closed', 'held'), row)) if row else {}


def _incident(text, db_path=None, now=None):
    """(held, text_to_send, digest_salt) for one urgent alert."""
    which = incident_kind(text)
    if not which:
        return False, text, ''
    moment = notification_hours.local_now(now).astimezone(dt.timezone.utc)
    stamp = moment.isoformat()
    with _incident_connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute("SELECT opened,closed FROM message_incidents WHERE name='save'").fetchone()
        is_open = bool(row and row[0] and not row[1])
        if which == 'fixed':
            if not is_open:
                return False, text, ''   # no open incident: an ordinary one-off line
            conn.execute("UPDATE message_incidents SET closed=? WHERE name='save'", (stamp,))
            return False, FIXED_TEXT, '|fixed:' + row[0]
        if is_open:
            conn.execute("UPDATE message_incidents SET held=held+1 WHERE name='save'")
            held = True
        else:
            held = False
        if not held:
            conn.execute("INSERT INTO message_incidents(name,opened,closed,held) VALUES('save',?,NULL,0) "
                         "ON CONFLICT(name) DO UPDATE SET opened=excluded.opened, closed=NULL, held=0", (stamp,))
    if held:
        enqueue(text, db_path, now, group='robot')   # details stay in /more, never a second phone message
        return True, text, ''
    return False, INCIDENT_TEXT, '|open:' + stamp


def dispatch(text, send, db_path=None, now=None, kind=None):
    """Reserve before delivery; an uncertain Telegram response never repeats."""
    if kind not in ('morning', 'evening') and routine_threshold_note(text):
        return False
    try:   # Y3-F-1: he is away; only a sale, a full stop of the robot or a waiting buyer is told now
        import away_mode
        if not DELIVERING.get() and not RETURNING.get() and away_mode.holds(text, kind, db_path, now):
            if kind not in ('morning', 'evening'):
                enqueue(text, db_path, now)
            return False
    except ImportError:   # last_green keeps THIS file while older code has no away_mode
        pass
    import cycle_safety
    if (kind or ('urgent' if immediate(text) else 'queued')) != 'urgent' and cycle_safety.paused(db_path or DATABASE.get()):
        enqueue(text, db_path, now)
        return False
    if DELIVERING.get():
        return send(text)
    # Y3 (owner's list): at night nothing but a sale. An alarm waits for 08:00; if the trouble is over by then, he never needed it.
    if notification_hours.quiet(now) and not str(text).startswith('Sale vachindi'):
        enqueue(text, db_path, now)
        return False
    if kind is None and not immediate(text):
        enqueue(text, db_path, now)
        return False  # Accepted for the card, but no immediate Telegram delivery.
    kind = kind or 'urgent'
    today = day(now)
    salt = ''
    if kind == 'urgent':
        held, text, salt = _incident(text, db_path, now)
        if held:
            return False
    digest = hashlib.sha256((str(text) + salt).encode()).hexdigest()
    with connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM message_sends WHERE day=? AND hash=?', (today,digest)).fetchone():
            return False
        count = conn.execute('SELECT COUNT(*) FROM message_sends WHERE day=?', (today,)).fetchone()[0]
        urgent = conn.execute("SELECT COUNT(*) FROM message_sends WHERE day=? AND kind='urgent'", (today,)).fetchone()[0]
        if count >= 6 or kind == 'urgent' and urgent >= 4:
            enqueue_later = True
        else:
            enqueue_later = False
            try:
                conn.execute('INSERT INTO message_sends(day,hash,kind) VALUES(?,?,?)', (today,digest,kind))
            except sqlite3.IntegrityError:
                return False
    if enqueue_later:
        enqueue(text, db_path, now)
        return False
    import daily_receipts
    # Unit-test databases are ephemeral even under CI. Explicit injected API
    # tests below exercise the real Git-ref protocol, including crash recovery.
    env = {} if guardrails._TEST_DATABASE is not None else None
    if not daily_receipts.message_claim(today,digest,kind,db_path or DATABASE.get(),env=env):
        return False
    marker = DELIVERING.set(True)
    try:
        delivered=bool(send(short_notice(text)))
        if delivered:
            daily_receipts.confirm_message(today,digest,db_path or DATABASE.get(),env=env)
            with connect(db_path) as conn:
                conn.execute('UPDATE message_sends SET delivered=1, ts=? WHERE day=? AND hash=?',
                             (notification_hours.local_now(now).astimezone(dt.timezone.utc).isoformat(),today,digest))
            try:
                import runtime_health
                runtime_health.record_message(db_path or DATABASE.get(),digest,today,kind)
            except OSError:pass  # The reservation still prevents a second delivery.
        return delivered
    finally:
        DELIVERING.reset(marker)


def claim(name, db_path=None, now=None):
    """V5-E-1: a part that sends a file by itself (one short video) takes one of the 6 places of the day first. False = no
    place is left: it waits for tomorrow. The two cards keep their own places. Asked for by the owner = no claim needed."""
    today = day(now)
    digest = hashlib.sha256(('claim|' + str(name)).encode()).hexdigest()
    with connect(db_path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        kinds = [row[0] for row in conn.execute('SELECT kind FROM message_sends WHERE day=?', (today,))]
        if len(kinds) >= 4 or kinds.count('urgent') >= 2:   # two places stay free for a sale
            return False
        return conn.execute("INSERT OR IGNORE INTO message_sends(day,hash,kind) VALUES(?,?,'urgent')", (today, digest)).rowcount == 1


def sunday_extras(db_path=None, now=None, kind='evening'):
    """B11-E-1: the Sunday-only parts that used to make the Sunday card ~25 lines; shown by /more sunday."""
    parts=[]
    import optional_steps
    optional=optional_steps.summary(db_path,now)
    if optional:parts.append(optional)
    if kind!='evening':
        return parts
    try:   # S1-J-1: one honest visitors line first; S1-I-1: what the robot decided by accepted rules
        from marketing import traffic_report
        parts.append(traffic_report.visitors_line(db_path,now))
        import owner_todo
        parts.append(owner_todo.weekly_line(db_path,now))
    except Exception:
        pass
    try:   # S1-K-1: the New Year days, from real drafts only
        import new_year_plan
        parts.append(new_year_plan.sunday_line(now))
    except Exception:
        pass
    try:   # CND-2: Sunday keep/change price advice per listed pack (words only, never an amount)
        from marketing import pack_numbers
        price=pack_numbers.sunday_line(db_path,now)
    except Exception:
        price=''
    if price:parts.append(price)
    try:   # Q3-H-1: weekly traffic by source (site, pins, channel, sample); counts only, '?' = no counter
        from marketing import traffic_report
        traffic=traffic_report.sunday_line(db_path,now)
    except Exception:
        traffic=''
    if traffic:parts.append(traffic)
    import season   # COC-1: "Season: new-year planners (next 4 weeks)"
    season_line=season.line(now)
    if season_line:parts.append(season_line)
    import listing_discovery
    parts.append(listing_discovery.sunday_line(db_path,now))
    try:   # Q2-G-1: "Store: 9 visible / 25, 12 need fix — /todo" (public pages, read-only)
        parts.append(__import__('store_health').sunday_line(db_path,now))
    except Exception:
        pass
    pictures=__import__('tg_pictures').weekly_line(db_path)   # CUA-1 photos
    if pictures:parts.append(pictures)
    import paper_desk   # CUH-1: virtual paper desk week (percent only)
    paper=paper_desk.sunday_line(db_path,now)
    if paper:parts.append(paper)
    import doctor_recipes   # CUJ-1: which Doctor recipes really worked this week
    recipes=doctor_recipes.weekly_line(db_path,now)
    if recipes:parts.append(recipes)
    return [x for x in parts if x]


def sunday_details(db_path=None, now=None):
    parts=sunday_extras(db_path,now,'evening')
    try:   # P4-G-1: the weekly score card details
        import weekly_score
        parts=weekly_score.details(db_path,now)+parts
    except Exception:
        pass
    if not parts:
        return 'Ee Sunday extras levu.\nNext: /more'
    return 'Sunday extras:\n'+'\n'.join('- '+x for x in parts)+'\nNext: /more'


LINE_MAX = 160   # B11-E-1: about two phone rows per card line


def _overflow_connect(db_path=None):
    conn=guardrails.connect(db_path or DATABASE.get())
    conn.execute('CREATE TABLE IF NOT EXISTS card_overflow(day TEXT, kind TEXT, text TEXT, PRIMARY KEY(day,kind,text))')
    return conn


def fit(lines, kind, db_path=None, now=None):
    """B11-E-1: title + at most 3 body lines (the Next line makes 5), each <= LINE_MAX characters; repeating
    reminders once a week; whatever does not fit is saved for /more (never dropped)."""
    import card_reminders
    out,overflow=[lines[0]],[]
    for line in lines[1:]:
        parts=card_reminders.filter_parts([p for p in line.split('; ') if p.strip()],db_path,now,kind)
        kept=[]
        for part in parts:
            if not kept or len('; '.join(kept+[part]))<=LINE_MAX:kept.append(part)
            else:overflow.append(part)
        if kept:
            if len(out)<4:out.append('; '.join(kept))
            else:overflow.extend(kept)
    if overflow:
        with _overflow_connect(db_path) as conn:
            conn.executemany('INSERT OR IGNORE INTO card_overflow(day,kind,text) VALUES(?,?,?)',
                             [(day(now),kind,part) for part in overflow])
        out[-1]+=f'; +{len(overflow)} /more'
    return out


def overflow_lines(db_path=None, now=None):
    with _overflow_connect(db_path) as conn:
        return [row[0] for row in conn.execute('SELECT text FROM card_overflow WHERE day=? ORDER BY rowid',(day(now),))]


# T3-T5: one short evening line each, said once. This file stays the newest one even when the robot falls back to older
# code (last_green INFRA), so a part that is not there yet, or breaks, is left out and never stops the card (#2186).
EVENING_PARTS=('shop_pictures','shop_page','receipts','refund_choice','newyear_offer','discover_goal','sample_plan','site_visits',
               'kdp_books','order_desk','pin_factory','social_week','partners','keep_or_stop',   # U1-U6, silent until they exist
               'app_desk','second_shelves','india_desk','today_card','live_check',               # V1-V6
               'memory_watch','code_watch','owner_watch','brain_watch','safety_watch','money_watch')   # Y1-Y6


def evening_parts(db_path=None,now=None):
    """{module: line} of the parts that have news tonight."""
    found={}
    for name in EVENING_PARTS:
        try:
            line=__import__(name).evening_line(db_path,now)
        except Exception:
            continue
        if line:found[name]=str(line)
    return found


def parts_reported(names,db_path=None,now=None):
    """After the card was delivered: the same news is not told again tomorrow."""
    import inspect
    for name in names:
        try:
            mark=__import__(name).mark_reported
            mark(db_path,now) if len(inspect.signature(mark).parameters)>1 else mark(db_path)
        except Exception:
            continue


def card(kind, db_path=None, now=None, event_limit=None):
    """Short scheduled summary from real saved facts, with one owner action."""
    import daily_report
    import gumroad_autolist
    import gumroad_sales
    now = notification_hours.local_now(now).astimezone(dt.timezone.utc)
    facts = daily_report.product_path(db_path, now)
    sales = gumroad_sales.counts(db_path)
    with connect(db_path) as conn:
        events = dict(conn.execute('SELECT category,COUNT(*) FROM message_events WHERE carded=0 AND rowid<=? GROUP BY category',
                                  (event_limit if event_limit is not None else 9223372036854775807,)))
    title = 'Ee roju' if kind == 'morning' else 'Ee roju em ayyindi'
    lines = [title,
             f"Drafts {facts['drafts_waiting']} waiting; Packs {facts['built']} build ayyayi",
             f"Listed {gumroad_autolist.listed_today(db_path,now)}/2; Sales {sum(row['sales'] for row in sales if row['day']==day(now))}"]
    try:   # R1-A-4: 'Listed 0/2 — 5 packs title same undi' (evening: ready_queue.line says it)
        import ready_queue
        why = ready_queue.why_not_listed(db_path, now)
    except Exception:
        why = ''   # older code or a broken row never stops the card
    if why and kind == 'morning': lines[2] = lines[2].replace('/2;', '/2 — ' + why + ';', 1)
    if kind == 'evening':
        try:
            import product_repair
            import card_quiet
            import repair_holds
            repair = product_repair.last_daily_summary(db_path, now)
            ready = int(repair.get('repaired', 0) or 0)
            # B11-A-1: name the held packs (#N) and point to /fixes; the same words for 3 days -> /more only.
            held = card_quiet.show('repair_hold', repair_holds.card_line(db_path), db_path, now)
            line = '; '.join(x for x in ((f'Repair: {ready} packs READY ayyayi' if ready > 0 else ''), held) if x)
            if line:
                lines[2] += '; ' + line
        except Exception:
            pass
    import council_learning
    council=council_learning.pass_rate(db_path,now)
    lines[1]+='; Council pass '+(f'{council[0]/council[1]*100:.0f}% ({council[0]}/{council[1]})' if council else 'unknown')
    if kind=='evening':
        # CNB-2: Drafts reach the AI council only after the no-AI pre-check; the card shows both numbers.
        import product_council
        checked=product_council.precheck_counts(db_path,now)
        if checked and checked[1]:
            lines[1]+=f'; Pre-check stop {checked[1]}'
    if kind=='evening' and facts['council_rejected']:
        import robot_health
        import product_council
        reasons=robot_health.query(db_path,"SELECT reason,COUNT(*) AS n FROM council_approved_reviews "
            "WHERE status='rejected' AND ts>=? GROUP BY reason ORDER BY n DESC,reason LIMIT 1",
            ((now-dt.timedelta(days=1)).isoformat(),))
        reason=' ('+product_council.buyer_reason(reasons[0][0])+')' if reasons else ''
        lines[2]+=f"; Council {facts['council_rejected']} drafts reject chesindi{reason} — robot sari chestondi"
    names = {'draft':'Draft updates','post':'Post updates','robot':'Robot updates',
             'trend':'Trends','proposal':'Proposal updates','council':'Council rejections',
             EVENING_ONLY:'Owner choice (/todo)'}   # B11-F-1: say where to press
    summary = '; '.join(f'{names.get(k,k)} {v}' for k,v in sorted(events.items()) if k!='optional' and (k!='proposal' or notification_hours.local_now(now).weekday()==6) and (k!=EVENING_ONLY or kind=='evening'))
    if notification_hours.local_now(now).weekday()==6:
        import robot_health
        health=robot_health.snapshot(db_path,now)
        try:   # P4-G-1: listed / visitors / sales vs last week + the biggest blocker (details /more sunday)
            import weekly_score
            score='; '+weekly_score.line(db_path,now)
        except Exception:
            score=''
        # B11-E-1: Sunday extras (Optional setups, Price, Season, Discover, Gumroad profile, photos, paper desk,
        # recipes) live in /more sunday; the card only points there. Q4-H-1: the real-number score goes first.
        extras='; Sunday extras /more sunday lo undi' if sunday_extras(db_path,now,kind) else ''
        lines.append((summary+'; ' if summary else '')+f"Sunday: Robot health {health['score']}/100"+score+extras+f"; Rule proposals {facts['rule_proposals']}")   # Q4-F-1: one name per number
    elif summary:lines.append(summary)
    if kind=='evening':
        import gumroad_retitle
        retitled=gumroad_retitle.evening_line(db_path,now)
        if retitled:lines[2]+='; '+retitled
        import listing_repairs
        import card_quiet   # B11-A-3: an unchanged shop line for 3 days moves to /more
        news=evening_parts(db_path,now); pins=news.pop('pin_factory','')   # lead 30 Dec: told after the marketing line, which it pushed off the Sunday card
        shop='; '.join(x for x in (card_quiet.show('shop_check',listing_repairs.evening_line(db_path,now),db_path,now),listing_repairs.truth_evening_line(db_path,now),__import__('public_store').evening_line(db_path,now),__import__('site_health').evening_line(db_path,now),__import__('gumroad_samples').evening_line(db_path,now),__import__('selltest_auto').evening_line(db_path,now),__import__('design_check').evening_line(db_path,now),__import__('design_review').evening_line(db_path,now),__import__('pack_upgrade').evening_line(db_path,now),__import__('live_rebuild').evening_line(db_path),*news.values()) if x)  # CUD-1 day 7/14; CVA-1 design score; CVD-1 /pics; CVE-1 page; T3-T5 parts
        if shop:lines[2]+='; '+shop
        try:
            from marketing import captain
            marketing=captain.card_line(db_path,now)
        except ImportError:
            marketing=''
        if marketing:lines[2]+='; '+marketing
        if pins:lines[2]+='; '+pins
        import traffic_switches   # B11-H-1: 'Traffic 1/4 ON — /traffic' (weekly, or when the count changes)
        traffic=traffic_switches.count_line(db_path)
        if traffic:lines[2]+='; '+traffic
        # CNC-1: the READY -> listed flow ("Ready to list: 6 · listed today 2 · total 4") replaces the
        # "Listed n/2" part of the same line: the card stays at most 5 lines.
        import ready_queue
        queue=ready_queue.line(db_path,None,now)
        if queue:lines[2]=queue+lines[2][lines[2].index(';'):]
    if kind=='morning':
        # CND-1: at most ONE manual marketing action a day, e.g. "Ee roju: Reddit lo ee answer post cheyandi
        # (/drafts community)". It joins the last line before Next (the card stays <= 5 lines).
        try:
            from marketing import first_week
            action=first_week.owner_line(db_path,now)
        except Exception:
            action=''
        if action:
            if len(lines)>=4:lines[-1]+='; '+action
            else:lines.append(action)
        # B11-H-1: the long 'Traffic OFF: ...' morning line is gone; the evening card shows only the count.
    try:
        import owner_setup
        setup_line=owner_setup.card_line(db_path)
        burden=owner_setup.burden_line(db_path,now) if kind=='evening' else ''
        if burden:setup_line=(setup_line+'; ' if setup_line else '')+burden
    except ImportError:   # lead 22 Dec (#2186): last_green keeps THIS file while older code has no owner_setup
        setup_line=''
    if setup_line:lines[1]=setup_line+'; '+lines[1]
    quiet_card=False
    if kind=='evening':
        try:   # V5-E-2: with the card of the day ON the evening tells only news; tasks and unchanged facts wait in /more
            import today_card, today_quiet
            if today_card.is_on(db_path):
                lines,calm=today_quiet.split(lines,db_path,now)
                with _overflow_connect(db_path) as conn:
                    conn.executemany('INSERT OR IGNORE INTO card_overflow(day,kind,text) VALUES(?,?,?)',[(day(now),kind,x) for x in calm])
                quiet_card=True
        except Exception as exc:
            print(f'quiet evening skipped: {type(exc).__name__}')
    if kind=='evening':
        try:   # Y5: a dead key or a silent alarm clock is the first word of the card; at the end it fell behind '+N /more' every day
            first=__import__('safety_watch').urgent(db_path,now)
            if first:
                rest=[line for line in ('; '.join(p for p in line.split('; ') if p!=first) for line in lines[1:]) if line]
                lines=[lines[0],'; '.join([first]+rest[:1])]+rest[1:]
        except Exception as exc:
            print(f'urgent line skipped: {type(exc).__name__}')
    lines=fit(lines,kind,db_path,now)
    if quiet_card:
        return '\n'.join(lines+[today_quiet.next_line(db_path,now)])
    try:   # B11-F-1 / B12-U4: the ONE Next is /todo: the top 5 (one per kind) + how many more in /todo all
        import owner_todo
        shown,rest=owner_todo.shown_and_rest(db_path,now)
        waiting=len(shown)
    except Exception:
        waiting,rest=0,0
    lines.append((f'Next: /todo — Mee kosam {waiting} (inka {rest} /todo all).' if rest
                  else f'Next: /todo — Mee kosam {waiting} (Yes / No buttons).') if waiting
                 else 'Next: /more pampandi; details chudandi.')
    if kind == 'evening' and notification_hours.local_now(now).weekday() == 6:
        try:
            import make_next
            lines[-1] += '; ' + make_next.sunday_line(db_path, now)
        except ImportError:
            pass   # lead 23 Dec: same as owner_setup above (older code has no make_next)
    return '\n'.join(lines)


LATE_AFTER = {'morning': 630, 'evening': 1290}   # B12-D: window start (08:30 / 19:30) + 2 h, owner time


def _reserved(conn, card_day, kind):
    return conn.execute('SELECT 1 FROM message_sends WHERE day=? AND kind=?', (card_day, kind)).fetchone() is not None


def missed_evening(db_path=None, now=None):
    """Yesterday's day when its evening card never went out although the robot was alive that day (its morning
    card went out); '' otherwise. A card that was tried once (reserved) is never tried again."""
    yesterday = (notification_hours.local_now(now).date() - dt.timedelta(days=1)).isoformat()
    with connect(db_path) as conn:
        if _reserved(conn, yesterday, 'morning') and not _reserved(conn, yesterday, 'evening'):
            return yesterday
    return ''


def last_card(db_path=None):
    """(kind, UTC ISO time) of the last card that reached the owner, or None."""
    with connect(db_path) as conn:
        row = conn.execute("SELECT kind, ts FROM message_sends WHERE kind IN ('morning','evening') AND delivered=1 "
                           "AND ts IS NOT NULL ORDER BY ts DESC LIMIT 1").fetchone()
    return (row[0], row[1]) if row else None


def _late(text, yesterday):
    lines = str(text).split('\n')
    lines[0] = (lines[0] + ' (late) — ninna sayantram card raaledu; adi ee roju sayantram vastundi') if yesterday \
        else lines[0] + ' (late)'
    return '\n'.join(lines)


def scheduled(send, db_path=None, now=None):
    local = notification_hours.local_now(now)
    minute = local.hour*60+local.minute
    if notification_hours.quiet(now) or minute < 510 or minute >= 1320:
        return False
    kind = 'morning' if minute < 1170 else 'evening'
    try:   # Y3-F-1: nothing while he is away; ONE card on the first morning after the days he announced
        import away_mode
        back = away_mode.morning(db_path, now)
        if back is not None:
            if not back:
                return False
            token = RETURNING.set(True)
            try:
                sent = dispatch(back, send, db_path, now, kind)
            finally:
                RETURNING.reset(token)
            if sent:
                away_mode.stop(db_path)
            return sent
    except ImportError:
        pass
    if kind == 'morning':
        try:   # V5-B: the owner's card of the day (default OFF) takes the place of the old morning card; it asks for that yes once
            import today_card
            if today_card.run(db_path, now) or today_card.owns_morning(db_path):
                return today_card.state(db_path).get('sent') == day(now)
        except Exception as exc:
            print(f'today card skipped: {type(exc).__name__}')   # older code (last_green) or a broken part: the old card goes out
    # B12-D watchdog: when no run sent yesterday's evening card, this morning's card says so ONCE, marked (late);
    # the evening-only parts were never marked told, so they come on tonight's card. A card sent more than 2 h after
    # its window opened is marked (late) too.
    card_day = missed_evening(db_path, now) if kind == 'morning' else ''
    build = kind
    late = bool(card_day) or minute >= LATE_AFTER[kind]
    with connect(db_path) as conn:
        limit=conn.execute('SELECT COALESCE(MAX(rowid),0) FROM message_events').fetchone()[0]
    import gumroad_retitle, traffic_switches, listing_repairs
    if build=='evening':
        try:   # B11-A-1: once a day, a held pack whose files now pass the Truth Checker is marked READY
            import repair_holds; repair_holds.auto_resolve(db_path,None,now)
        except Exception:
            pass
    shop_rendered=set(); shop_token=listing_repairs.RENDERED.set(shop_rendered); import selltest_auto; decided=set(); decided_token=selltest_auto.RENDERED.set(decided)
    rendered=set(); token=gumroad_retitle.RENDERED.set(rendered); traffic_token=traffic_switches.RENDERED.set(set())
    import card_reminders; reminded=set(); reminder_token=card_reminders.RENDERED.set(reminded)
    told_parts=list(evening_parts(db_path,now)) if build=='evening' else []
    try:
        text=card(build,db_path,now,limit)
        if build=='evening':
            try:   # Y3-J-1: word for word yesterday's card is not sent again (the place of the day is taken, so nobody calls it late)
                import today_card, today_quiet
                if today_card.is_on(db_path) and today_quiet.nothing_new(text,db_path,now):
                    with connect(db_path) as conn:
                        conn.execute("INSERT OR IGNORE INTO message_sends(day,hash,kind,delivered,ts) VALUES(?,?,?,?,?)",(day(now),'quiet-evening-'+day(now),'evening',0,None))
                    return False
            except (ImportError,AttributeError):
                pass
        sent=traffic_switches.delivered(dispatch(_late(text,bool(card_day)) if late else text, send, db_path, now, kind),db_path)
        if card_day:   # yesterday's evening card is now told (or was tried): never again
            with connect(db_path) as conn:
                conn.execute("INSERT OR IGNORE INTO message_sends(day,hash,kind,delivered,ts) VALUES(?,?,?,?,?)",
                             (card_day,'late-evening-'+card_day,'evening',int(bool(sent)),None))
        if sent:
            card_reminders.mark_delivered(reminded,db_path)   # B11-E-1: the week starts only when it was sent
            if build=='evening':
                try:
                    import today_card, today_quiet
                    if today_card.is_on(db_path):today_quiet.remember(text,db_path,now); today_quiet.told(text,db_path,now)
                except Exception:pass
                gumroad_retitle.mark_reported(rendered,db_path)
                listing_repairs.mark_reported(shop_rendered,db_path); __import__('design_review').mark_reported(db_path); __import__('pack_upgrade').mark_reported(db_path); __import__('live_rebuild').mark_reported(db_path); parts_reported(told_parts,db_path,now); __import__('shop_front').mark_shown(db_path) if __import__('post_planner').owner_today(now).weekday()==6 else None  # CVD-1, CVF-1
            with connect(db_path) as conn:
                conn.execute('UPDATE message_events SET carded=1 WHERE rowid<=? AND (category NOT IN (?,?) OR ?) AND (category!=? OR ?)',
                             (limit,'optional','proposal',local.weekday()==6,EVENING_ONLY,build=='evening'))
        return sent
    finally:
        gumroad_retitle.RENDERED.reset(token)
        listing_repairs.RENDERED.reset(shop_token)
        selltest_auto.RENDERED.reset(decided_token)
        if build=='evening' and locals().get('sent'):
            selltest_auto.mark_reported(decided,db_path)   # CUD-1: only after the evening card was delivered
        traffic_switches.RENDERED.reset(traffic_token)
        card_reminders.RENDERED.reset(reminder_token)


def details(db_path=None, now=None):
    with connect(db_path) as conn:
        rows = conn.execute('SELECT text,category FROM message_events WHERE (day=? OR carded=0) AND category!=? ORDER BY rowid DESC LIMIT 20',
                            (day(now),'optional')).fetchall()
    sunday=notification_hours.local_now(now).weekday()==6
    parts=[row[0] for row in reversed(rows) if row[1]!='proposal' or sunday]
    import card_quiet   # B11-A-1: lines moved off the card because they did not change for 3+ days
    quiet=card_quiet.more_text(db_path,now)
    if quiet:parts.append(quiet)
    import product_council   # W6 add-on: the top reason today's Drafts stopped at the no-AI pre-check (read-only)
    stopped=getattr(product_council,'precheck_top_reason',lambda *a:None)(db_path,now)   # S1-M-1: older code has none
    if stopped:
        parts.append(f'Pre-check lo aagindi: {stopped[1]} Draft(s); top reason: {stopped[0][:140]}')
    extra=overflow_lines(db_path,now)   # B11-E-1: parts that did not fit on today's cards
    if extra:parts.append('Card lo pattanivi:\n'+'\n'.join('- '+x for x in extra))
    if sunday:
        import robot_health
        parts.append(robot_health.card(db_path,now))
        import optional_steps
        parts.extend(optional_steps.lines(db_path,now))
    return '\n\n'.join(parts) or 'Ee roju extra details ledu.\nNext: /status chudandi.'
