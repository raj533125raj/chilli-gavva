"""brain_roster.py - the 84 workers of the owner's plan (16 October 2026): who, does what, never what, checked by whom, last result.

A file is no worker, a result is: every role names the saved rows that prove its work. No row in 14 days needs one reason that is TRUE
today (its test is a query: "no sale yet" ends with the first sale). Neither: the role is a problem and gate B1 stays open.
"""
import datetime as dt
import re
import sqlite3
from contextlib import closing

import brain_trace
import guardrails

FRESH_DAYS = 14
TEAMS = (('control', 'Control', 13), ('improve', 'Improve', 11), ('product', 'Product line', 35), ('marketing', 'Marketing', 18),
         ('after', 'Sale tarvata', 7))


# ---- what proves a result: SQL that gives the newest time ('' or NULL = never) ------------------------------------------------------
def T(table, column, where='1'):
    return f'SELECT MAX({column}) FROM {table} WHERE {where}'


def S(name):
    return T('brain_trace', 'ts', f"role='{name}' AND ok=1")


def F(*endings):
    """A finished pack holds this file."""
    return ("SELECT MAX(b.ts) FROM product_builds b JOIN product_deliveries d ON d.approval_id=b.approval_id WHERE d.status IN ('ready','prepared') AND ("
            + ' OR '.join(f"d.files LIKE '%{end}\"%'" for end in endings) + ')')


def COUNCIL(stage):
    return T('council_debates', 'ts', f"stage='{stage}'")


def TASK(kind):
    return T('tasks', 'finished_ts', f"kind='{kind}' AND status='done'")


def JOB(cube):
    return T('marketing_jobs', 'ts', f"cube='{cube}' AND state='done'")


# ---- reasons: (query that must give 0 or nothing, words). Without a query the reason is a decision that always holds ------------------
SALES = 'SELECT COUNT(*) FROM gumroad_sales'
NO_SALE = (SALES, 'inka sale ledu')
NO_LISTED = ('SELECT COUNT(*) FROM gumroad_success', 'inka shop lo pack ledu')
NO_READY = ("SELECT COUNT(*) FROM product_deliveries WHERE status IN ('ready','prepared')", 'inka ready pack ledu')


def OFF(cube):
    return (f"SELECT 1-on_flag=0 FROM marketing_switches WHERE cube='{cube}'", 'meeru OFF chesaru')


# id | team | name | module.function | checker | cube switch | proof | reasons | DOES | NEVER
ROLES = (
    ('manager', 'control', 'Pipeline manager', 'workforce.ensure_daily_plan', 'gates', 'executive', (S('manager'), TASK('plan')), (),
     'ee run lo mundu em cheyalo plan chestadu', 'sonta ga product cheyadu'),
    ('board', 'control', 'Message board', 'agent_board.run', 'manager', '', (T('agent_board_posts', 'ts'), S('board')),
     (("SELECT COUNT(*) FROM council_debates WHERE stage='council_summary' AND verdict<>'PASS'", 'adagalsina prasna ledu'),),
     'workers madhya questions, answers pettadu', '3 rounds kanna ekkuva matladanivvadu'),
    ('gates', 'control', 'Gate & retry', 'stage_gate.record', 'doctor', '', (T('stage_gate_events', 'ts'),), (),
     'prati step ki pass/fail, 3 tries', 'nalugo try ivvadu'),
    ('clock', 'control', 'Scheduler', 'brain_duty.clock', 'doctor', '', (S('clock'),), (), 'robot time ki vachhinda chustadu', 'rendu runs okesari nadapadu'),
    ('router', 'control', 'AI router', 'llm_router.chat', 'limits', '', (T('brain_trace', 'ts', "company<>'' AND ok=1"), T('provider_log', 'day', 'ok>0')), (),
     'pani ki sari aina AI ni enchukuntadu', 'paid AI vadadu'),
    ('limits', 'control', 'Limit watcher', 'guardrails.calls_today', 'router', '', (T('usage_log', 'day'),), (), 'AI calls lekka', 'limit datanivvadu'),
    ('desk', 'control', 'Telegram desk', 'telegram_inbox.run', 'approvals', '', (T('message_sends', 'day'), T('button_log', 'ts')), (),
     'mee messages, buttons', 'vere vallaki message pampadu'),
    ('reporter', 'control', 'Daily reporter', 'daily_report.maybe_send', 'desk', '', (T('message_sends', 'day', "kind IN ('morning','evening')"),), (),
     'morning, evening report', 'lekkalu kalpinchadu'),
    ('approvals', 'control', 'Approval queue', 'guardrails.request_approval', 'desk', '', (T('approvals', 'ts'),), (), 'decision list pettadu', 'sonta ga approve cheyadu'),
    ('secrets', 'control', 'Secret guard', 'secret_guard.scrub_text', 'scanner', '', (S('secrets'),), (), 'keys, private matter dachestadu', 'key ni bayataki vadaladu'),
    ('scanner', 'control', 'Security scanner', 'security_watch.run_weekly', 'secrets', '', (T('security_watch', 'ts'),), (), 'prati varam security check', 'rules loose cheyadu'),
    ('rest', 'control', 'Rest window', 'rest_window.in_rest_window', 'clock', '', (S('rest'),), (), 'rojuki 2 sarlu 6 nimushala rest', 'rest lo AI ni pilavadu'),
    ('status', 'control', 'Status card', 'status_card.snapshot', 'desk', '', (S('status'),), (), 'present status numbers', 'private matter chupinchadu'),

    ('tool_scout', 'improve', 'Tool scout', 'rd_scout.scout', 'proposals', '', (T('rd_proposals', 'ts'), S('tool_scout')), (), 'free tools kotha versions chustadu', 'sonta ga install cheyadu'),
    ('sources', 'improve', 'Source keeper', 'brain_duty.sources', 'tool_scout', '', (S('sources'),), (), 'news sources panichestunnaya chustadu', 'login unna site ki velladu'),
    ('ranker', 'improve', 'Idea ranker', 'scout.score_candidate', 'critic', 'research', (T('scout_ideas', 'ts', 'total_score IS NOT NULL'),), (), 'ideas ki marks', 'okate idea ni malli pampadu'),
    ('reverse', 'improve', 'Reverse engineer', '', '', '', (), (('', 'vere valla files teravadam copy avutundi; manam teravamu'),), 'vere valla product ela chesaro chudadam', 'copy cheyadu'),
    ('licences', 'improve', 'Licence checker', 'security_watch.check_asset_licences', 'scanner', '', (T('security_watch', 'ts', "report LIKE '%icen%'"),), (), 'fonts, tools licence check', 'licence teliyanidi vadadu'),
    ('proposals', 'improve', 'Proposal writer', 'improver_loop.generate_proposals', 'approvals', '', (T('learned_rules', 'created_ts'), T('doctor_proposals', 'ts')), (), 'manchi rule ni proposal ga rastadu', 'sonta ga code marchadu'),
    ('approver', 'improve', 'Approval desk', 'guardrails.decide', 'desk', '', (T('approvals', 'decided_ts'),), (), 'mee yes/no ni raastadu', 'mee badulu yes cheppadu'),
    ('builder', 'improve', 'Feature builder', 'coder.propose', 'approvals', 'product', (T('code_verification', 'ts'), TASK('code_proposal')),
     (("SELECT COUNT(*) FROM tasks WHERE kind='code_proposal' AND status='queued'", 'mee yes unna code pani ledu'),), 'code proposal rastadu', 'mee yes lekunda code marchadu'),
    ('feedback', 'improve', 'Feedback reader', 'brain_memory.harvest', 'prompts', '', (S('feedback'),), (), 'prati no nunchi lesson teesukuntadu', 'peru, mail dachukodu'),
    ('prompts', 'improve', 'Prompt improver', 'brain_better.review', 'critic', '', (S('prompts'), T('prompt_history', 'ts')), (), 'kotha prompt ni sagam drafts meeda try chestadu', 'proof lekunda marchadu'),
    ('doctor', 'improve', 'Doctor', 'doctor.detect_all_stuck_items', 'approvals', '', (T('doctor_cases', 'ts'),), (("SELECT COUNT(*) FROM tasks WHERE status='failed'", 'fail aina pani ledu'),), 'aagina pani ni lepadu', 'data delete cheyadu'),

    ('trends', 'product', 'Trend scout', 'trend.run_trend', 'ranker', 'research', (S('trends'),), (), 'kotha trends', 'private pages chudadu'),
    ('season', 'product', 'Season watcher', 'season.active', 'ranker', '', (S('season'),), (), 'ee season ki em kavalo', 'ayipoyina season ki cheyadu'),
    ('niches', 'product', 'Niche strategist', 'niche_topics.fresh_tasks', 'ranker', 'research', (T('niche_topics', 'used_ts'), T('niche_scout_weeks', 'week')), (), 'e buyers ki cheyalo', 'cheppina topic malli ivvadu'),
    ('rivals', 'product', 'Competitor researcher', 'workforce.step_research', 'ranker', 'research', (TASK('research'),), (), 'market lo em unnayo rastadu', 'vere valla text copy cheyadu'),
    ('reviews', 'product', 'Review miner', 'review_miner.mine', 'updater', '', (T('review_items', 'ts'),), (NO_SALE,), 'buyer matalu nunchi pani list', 'review kalpinchadu'),
    ('why_us', 'product', '"Why us" questioner', 'product_council.run_buyer', 'last_gate', 'qa', (COUNCIL('buyer_voice'),), (), 'free template badulu idi enduku ani adugutadu', 'kaaranam lekunda oppukodu'),
    ('spec', 'product', 'Spec writer', 'product_builder.parse_spec', 'gates', 'content', (T('stage_gate_events', 'ts', "stage='spec' AND ok=1"),), (), 'pack plan rastadu', 'cheyaleni format rayadu'),
    ('critic', 'product', 'Debate critic', 'product_council.run_critic', 'last_gate', 'qa', (COUNCIL('critic'),), (), 'tappulu proof tho cheptadu', 'proof lekunda no cheppadu'),
    ('writer', 'product', 'Content writer', 'workforce.step_draft', 'critic', 'content', (TASK('draft'),), (), 'Draft rastadu', 'abaddham promise rayadu'),
    ('examples', 'product', 'Example writer', 'sheet_samples.example_tab', 'truth', 'content', (F('.xlsx'),), (NO_READY,), 'nimpina example rows', 'nijam vyakti peru vadadu'),
    ('layout', 'product', 'Layout designer', 'pdf_design.render_page', 'layout_check', '', (F('.pdf'),), (NO_READY,), 'page layout', 'text ni cut cheyadu'),
    ('style', 'product', 'Style painter', 'premium_covers.style_for', 'pictures_check', '', (F('thumbnail.png'),), (NO_READY,), 'colours, style', 'brand logo vadadu'),
    ('dates', 'product', 'Date engine', 'product_year.edition_year', 'layout_check', '', (S('dates'),), (), 'calendar, year lekka', 'paatha year ammadu'),
    ('pdf', 'product', 'PDF builder', 'pdf_design.build_planner_pdf', 'layout_check', '', (F('.pdf'),), (NO_READY,), 'PDF chestadu', 'khali page pettadu'),
    ('sheet', 'product', 'Sheet builder', 'sheet_check.check_workbook', 'truth', '', (F('.xlsx'),), (NO_READY,), 'Excel/Sheets chestadu', 'macro pettadu'),
    ('document', 'product', 'Document builder', 'deep_docs.word_files', 'truth', '', (F('.docx', 'notion-import.zip'),), (NO_READY, ("SELECT COUNT(*) FROM approvals WHERE kind='public_draft' AND status='approved' AND (payload LIKE '%DOCX%' OR payload LIKE '%Notion%')", 'ippudu Word/Notion Draft ledu')), 'Word, Notion files', 'link leni file ivvadu'),
    ('spelling', 'product', 'Spelling', 'brain_duty.spelling', 'description', '', (S('spelling'),), (NO_READY,), 'spelling, rendu sarlu vachhina words', 'artham marchadu'),
    ('layout_check', 'product', 'Layout check', 'design_check.check_folder', 'gates', '', (T('design_scores', 'day'),), (NO_READY,), 'page cut, overlap chustadu', 'chudakunda ok cheppadu'),
    ('truth', 'product', 'Truth checker', 'truth_check.check', 'last_gate', '', (T('stage_gate_events', 'ts', "stage='truth'"),), (), 'promise = file ani chustadu', 'file lekunda ok cheppadu'),
    ('buyer_parent', 'product', 'Test buyer: hurry lo unna parent', 'brain_buyers.ask', 'critic', '', (S('buyer_parent'),), (NO_READY,), 'file ni 5 nimushallo vadagalama chustadu', 'files teravakunda matladadu'),
    ('buyer_books', 'product', 'Test buyer: jagratha accountant', 'brain_buyers.ask', 'critic', '', (S('buyer_books'),), (NO_READY,), 'totals, formulas chustadu', 'files teravakunda matladadu'),
    ('buyer_phone', 'product', 'Test buyer: phone unna student', 'brain_buyers.ask', 'critic', '', (S('buyer_phone'),), (NO_READY,), 'phone lo teruchukuntunda chustadu', 'files teravakunda matladadu'),
    ('price', 'product', 'Pricing', 'price_advice.compute', 'approvals', '', (T('price_advice', 'updated'),), (NO_LISTED,), 'price salaha', 'mee yes lekunda price marchadu'),
    ('title', 'product', 'Title', 'title_tournament.run', 'words', '', (T('title_tournament', 'ts'),), (NO_LISTED,), '5 titles lo best', 'brand peru vadadu'),
    ('description', 'product', 'Description', 'listing_description.make', 'compliance', '', (F('listing.md'),), (NO_READY,), 'shop text', 'file lo lenidi rayadu'),
    ('words', 'product', 'Search words', 'keyword_bank.build_keyword_bank', 'compliance', '', (T('title_tournament', 'ts'), F('listing.md')), (NO_READY,), 'buyers vetike matalu', 'sambandham leni tag pettadu'),
    ('faq', 'product', 'FAQ', 'faq_builder.build_faq', 'compliance', '', (T('marketing_ready', 'ts', "parts LIKE '%\"faq\": \"ok\"%'"),), (NO_READY,), 'buyer questions ki answers', 'file lo lenidi cheppadu'),
    ('page_pictures', 'product', 'Page pictures', 'example_pages.example_pages', 'pictures_check', '', (F('preview-1.png'),), (NO_READY,), 'nijam pages photos', 'lenidi chupinchadu'),
    ('cover', 'product', 'Cover', 'gumroad_images.cover_image', 'pictures_check', '', (F('cover.png'),), (NO_READY,), 'cover', 'vere valla photo vadadu'),
    ('previews', 'product', 'Previews', 'sell_previews.make', 'pictures_check', '', (F('preview-3.png'),), (NO_READY,), 'shop previews', 'page ni marchi chupinchadu'),
    ('pins', 'product', 'Pins', 'pin_variants.extract_pack_info', 'pictures_check', '', (T('marketing_ready', 'ts', "parts LIKE '%\"pins\": \"ok\"%'"), F('pinterest.png')), (NO_READY,), 'pin pictures', 'sonta ga post cheyadu'),
    ('pictures_check', 'product', 'Picture check', 'brain_duty.pictures', 'gates', '', (S('pictures_check'),), (NO_READY,), 'pictures size, khali kaada', 'chudakunda ok cheppadu'),
    ('compliance', 'product', 'Compliance', 'brain_reader.read', 'last_gate', '', (S('compliance'), T('claim_removals', 'at')), (), 'income, medical, legal promise aaputadu', 'anumanam unte vadaladu'),
    ('last_gate', 'product', 'Last gate', 'brain_gate.decide', 'approvals', '', (S('last_gate'), COUNCIL('council_summary')), (), '"needs work" tho modalu, proof tho pass', 'proof lekunda pass cheyadu'),
    ('packer', 'product', 'Publish packer', 'upload_pack.make', 'last_gate', '', (T('launch_packs', 'ts', "status='ready'"),), (NO_READY,), 'ZIP + listing', 'sagam pack pampadu'),

    ('launch', 'marketing', 'Launch planner', 'marketing.first_week.plan', 'manager', 'captain', (T('first_week_plans', 'ts'),), (NO_LISTED, OFF('captain')), 'modati varam plan', 'sonta ga post cheyadu'),
    ('store_words', 'marketing', 'Store search words', 'seo_helper.build_keyword_set', 'compliance', '', (F('listing.md'),), (NO_READY,), 'shop tags', 'brand tag pettadu'),
    ('site_words', 'marketing', 'Site search words', 'seo_meta.propose_seo_meta_plan', 'compliance', 'site_seo', (JOB('site_seo'), T('site_pages', 'built_ts')), (NO_LISTED, OFF('site_seo')), 'site page matalu', 'abaddham meta rayadu'),
    ('pin_writer', 'marketing', 'Pin writer', 'pin_words.entries', 'compliance', 'pinterest', (T('marketing_ready', 'ts', "parts LIKE '%\"pins\": \"ok\"%'"),), (NO_READY,), 'pin text', 'income promise rayadu'),
    ('pin_boards', 'marketing', 'Pin boards', 'pin_boards.build_board_plan', 'pin_writer', 'pinterest', (JOB('pinterest'),), (NO_LISTED, OFF('pinterest')), 'e board lo e pin', 'spam cheyadu'),
    ('pin_plan', 'marketing', 'Pin schedule', 'pin_queue.release', 'pin_writer', 'pinterest', (T('pinterest_daily', 'day'), JOB('pinterest')), (NO_LISTED, OFF('pinterest')), 'rojuki konni pins', 'limit datadu'),
    ('channel', 'marketing', 'Channel writer', 'channel_plan.run', 'compliance', 'telegram_channel', (T('channel_log', 'day'), JOB('telegram_channel')), (NO_LISTED, OFF('telegram_channel')), 'channel post', 'raatri post cheyadu'),
    ('memes', 'marketing', 'Meme keeper', 'meme_channel.run', 'channel', '', (T('meme_queue', 'posted_ts'),), (("SELECT COUNT(*) FROM meme_queue WHERE state='waiting'", 'meeru pampina meme ledu'),), 'mee memes post', 'sonta meme cheyadu'),
    ('samples', 'marketing', 'Free samples', 'free_sample.build', 'truth', 'free_sample_funnel', (JOB('free_sample_funnel'),), (NO_LISTED, OFF('free_sample_funnel')), 'free sample files', 'full pack free ivvadu'),
    ('newsletter', 'marketing', 'Newsletter', 'marketing.community.make_email', 'approvals', 'email_followers', (T('email_drafts', 'day'),), (NO_LISTED, ('SELECT COUNT(*) FROM email_drafts', 'inka followers leru'), OFF('email_followers')), 'mail Draft', 'sonta ga mail pampadu'),
    ('community', 'marketing', 'Community helper', 'marketing.community.make_community', 'approvals', 'community_drafts', (JOB('community_drafts'),), (NO_LISTED, OFF('community_drafts')), 'community answers Draft', 'sonta ga post cheyadu'),
    ('outreach', 'marketing', 'Outreach list', 'partners.today', 'approvals', '', (T('partner_log', 'sent_day'), S('outreach')), (NO_LISTED,), 'evari ni adagalo list', 'sonta ga message pampadu'),
    ('affiliates', 'marketing', 'Affiliate finder', 'marketing.community.affiliate_done', 'approvals', 'affiliate', (JOB('affiliate'),), (NO_LISTED, OFF('affiliate')), 'affiliate settings gurthu chestadu', 'account cheyadu'),
    ('reels', 'marketing', 'Reels writer', 'short_scripts.for_topic', 'compliance', 'short_video', (T('social_week', 'day'), JOB('short_video')), (NO_LISTED, OFF('short_video')), 'reel script', 'music copy cheyadu'),
    ('captions', 'marketing', 'Captions writer', 'marketing_auto.pack_marketing_dir', 'compliance', '', (T('marketing_ready', 'ts', "parts LIKE '%\"captions\": \"ok\"%'"),), (NO_READY,), 'captions', 'fake review rayadu'),
    ('facebook', 'marketing', 'Facebook writer', 'social_texts.filled', 'compliance', '', (T('social_week', 'day'),), (NO_LISTED,), 'Facebook text', 'sonta ga post cheyadu'),
    ('shorts', 'marketing', 'Shorts writer', 'short_scripts.for_link', 'compliance', 'short_video', (T('shorts_sent', 'day'), JOB('short_video')), (NO_LISTED, OFF('short_video')), 'Shorts script', 'sonta ga upload cheyadu'),
    ('analytics', 'marketing', 'Analytics', 'marketing.analytics.count', 'reporter', 'analytics', (JOB('analytics'), T('channel_visits', 'day')), (NO_LISTED, OFF('analytics')), 'views, visits lekka', 'buyer peru chupinchadu'),

    ('support', 'after', 'Support reply', 'aftersale_drafts.support_reply', 'approvals', '', (T('aftersale_events', 'sale_ts'),), (NO_SALE,), 'buyer ki reply Draft', 'sonta ga pampadu'),
    ('review_watch', 'after', 'Review watcher', 'aftersale_drafts.watch_ratings', 'feedback', '', (T('aftersale_reviews', 'ts'),), (NO_SALE, ('SELECT COUNT(*) FROM aftersale_reviews', 'inka review ledu')), 'ratings chustadu', 'review adukkodu'),
    ('refunds', 'after', 'Refund watcher', 'gumroad_sales.watch', 'ledger', '', (T('gumroad_sales', 'ts', 'active=0'),), (NO_SALE, ('SELECT COUNT(*) FROM gumroad_sales WHERE active=0', 'refund ledu')), 'refund ni book lo rastadu', 'dabbu pampadu'),
    ('updater', 'after', 'Product updater', 'file_upgrade.run', 'truth', '', (T('file_upgrades', 'day'), T('live_rebuilds', 'day')), (NO_LISTED, ("SELECT COUNT(*) FROM product_update_tasks WHERE state='open'", 'update kavalsina pack ledu')), 'paatha pack ni better file tho marchadu', 'check leni file pettadu'),
    ('variants', 'after', 'Variants', 'pack_variants.propose', 'approvals', '', (T('approvals', 'ts', "title LIKE '%variant%' OR title LIKE '%edition%'"),), (NO_SALE, NO_LISTED), 'best pack ki inko type', 'okate pack rendu sarlu pettadu'),
    ('bundles', 'after', 'Bundles', 'bundle_builder.suggest_bundles', 'truth', '', (T('bundle_text_queue', 'day'),), (("SELECT MAX(0,COUNT(*)-1) FROM gumroad_success", 'bundle ki rendu packs kavali'),), 'rendu mudu packs kalipi', 'lenidi bundle lo cheppadu'),
    ('ledger', 'after', 'Ledger', 'sales_ledger.record_sale', 'refunds', '', (T('sales', 'ts'),), (NO_SALE,), 'sales book', 'dabbu kadapadu'),
)
BY_ID = {row[0]: row for row in ROLES}


def _reader(db_path):
    return sqlite3.connect(guardrails._effective_db(db_path), timeout=5)


def _value(conn, sql):
    try:
        row = conn.execute(sql).fetchone()
        return row[0] if row else None
    except sqlite3.Error:             # the table is not there: that never happened yet
        return None


def _day(value):
    """'2026-12-28', an ISO week '2026-W52' (its Monday) or None."""
    value = str(value or '')
    week = re.fullmatch(r'(\d{4})-W(\d\d)', value)
    try:
        return dt.date.fromisocalendar(int(week[1]), int(week[2]), 1) if week else dt.date.fromisoformat(value[:10])
    except ValueError:
        return None


def state(role, conn, now=None):
    """{'last': date or None, 'group': 'works' | 'reason' | 'problem', 'reason': words}"""
    today = brain_trace.utc(now).date()
    days = [day for day in (_day(_value(conn, sql)) for sql in role[6]) if day and day <= today]
    last = max(days, default=None)
    if last and (today - last).days <= FRESH_DAYS:
        return dict(last=last, group='works', reason='')
    for sql, words in role[7]:
        if not sql or not _value(conn, sql):
            if words == OFF('')[1] and _value(conn, sql) is None:
                continue                                                       # no switch row: nobody switched it off
            return dict(last=last, group='reason', reason=words)
    return dict(last=last, group='problem', reason='14 rojulu ga result ledu' if last else 'inka result ledu')


def look(db_path=None, now=None):
    """[(role row, state)] of all 84."""
    with closing(_reader(db_path)) as conn:
        return [(role, state(role, conn, now)) for role in ROLES]


def measure(db_path=None, now=None):
    """Daily job: saves the counts for gate B1."""
    found = look(db_path, now)
    today = brain_trace.utc(now).date()
    result = dict(works=sum(s['group'] == 'works' for _r, s in found), reason=sum(s['group'] == 'reason' for _r, s in found),
                  problem=[r[0] for r, s in found if s['group'] == 'problem'], today=sum(s['last'] == today for _r, s in found))
    brain_trace.save('roster', result, db_path, now)
    return result


def gate(db_path=None, now=None):
    saved = brain_trace.load('roster', db_path, now, 2)
    if not saved:
        return None
    good = saved['works'] + saved['reason']
    return {'id': 'B1', 'now': f"{len(ROLES)} lo {good} ({saved['works']} pani, {saved['reason']} kaaranam)", 'ok': good == len(ROLES)}


# ---- the owner's view: /cubes ---------------------------------------------------------------------------------------------------------
MARK = {'works': '✅', 'reason': '💤', 'problem': '🟡'}
PER_PAGE = 3


def switch_of(name):
    """The switch that really stops this worker, '' when nothing may stop it alone."""
    return BY_ID[name][5] if name in BY_ID else ''


def _when(last, today):
    if last is None:
        return 'inka ledu'
    days = (today - last).days
    return 'ee roju' if days == 0 else 'ninna' if days == 1 else f'{days} rojula mundu'


def line(role, found, today, off=()):
    text = f"{'⏸' if role[5] and role[5] in off else MARK[found['group']]} {role[2]}: {role[8]}. Last: {_when(found['last'], today)}"
    return text + (f" ({found['reason']})" if found['reason'] and found['group'] != 'works' else '')


def _off(db_path):
    import robot_cubes
    return {row['id'] for row in robot_cubes.roster(db_path) if row['state'] != 'on'}


def overview(db_path=None, now=None):
    """(text, keyboard) - the whole firm in four lines."""
    found, today = look(db_path, now), brain_trace.utc(now).date()
    good = {team: sum(r[1] == team and s['group'] != 'problem' for r, s in found) for team, _n, _s in TEAMS}
    works, sleeps = (sum(s['group'] == g for _r, s in found) for g in ('works', 'reason'))
    bad = [r[2] for r, s in found if s['group'] == 'problem']
    lines = [f"AI firm: {len(found)} lo {sum(s['last'] == today for _r, s in found)} ee roju pani chesaru, {works} 14 rojula lo.",
             f"💤 Kaaranam tho nidra: {sleeps}. 🟡 Chudalsinavi: {len(bad)}" + (f" ({', '.join(bad[:3])})" if bad else ''),
             ' · '.join(f'{n} {name} {good[team]}/{size}' for n, (team, name, size) in enumerate(TEAMS, 1)),
             'Next: /cube ' + ('problem' if bad else '1')]
    return '\n'.join(lines), [[f'/cube {n}' for n in range(1, 6)], ['/cube problem', '/cube switches']]


def page(which, number=1, db_path=None, now=None):
    """(text, keyboard) of one team (1-5) or 'problem'; at most five lines."""
    today, off = brain_trace.utc(now).date(), _off(db_path)
    if which == 'problem':
        name, rows = 'Chudalsinavi', [(r, s) for r, s in look(db_path, now) if s['group'] == 'problem']
    else:
        team, name, _size = TEAMS[int(which) - 1]
        rows = [(r, s) for r, s in look(db_path, now) if r[1] == team]
    if not rows:
        return 'Andaru panichestunnaru, chudalsinadi ledu.\nNext: /cubes', None
    pages = -(-len(rows) // PER_PAGE)
    number = max(1, min(pages, int(number)))
    part = rows[(number - 1) * PER_PAGE:number * PER_PAGE]
    following = f'/cube {which} {number + 1}' if number < pages else '/cubes'
    keys = [[key] for key in dict.fromkeys(f"/cube {r[5]} {'on' if r[5] in off else 'off'}" for r, _s in part if r[5])]
    return '\n'.join([f'{name} {number}/{pages}:'] + [line(r, s, today, off) for r, s in part] + ['Next: ' + following]), keys + [[following]]


def table(found):
    """The roster as three Markdown tables for docs/Y4-ROSTER.md (simple English)."""
    out = []
    for group, title in (('works', 'Works: a result in the last 14 days'), ('reason', 'Sleeps for a reason that is true today'), ('problem', 'Problem: no result and no reason')):
        rows = [(r, s) for r, s in found if s['group'] == group]
        out += [f'\n## {title} ({len(rows)})\n', '| Team | Worker | Code | Checked by | Last | Reason |', '|---|---|---|---|---|---|']
        out += [f"| {r[1]} | {r[2]} | {('`' + r[3] + '`') if r[3] else 'no code, on purpose'} | {r[4] or '-'} | {s['last'] or 'never'} | {s['reason'] or '-'} |" for r, s in rows]
    return '\n'.join(out)
