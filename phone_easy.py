"""Y3-B-1: the lines that really reached the phone and that nobody without computer words can follow, said as one speaks.
The left side stands in the code, the right side is what he reads. Used only where a message leaves for his phone
(phone_edge, telegram_inbox.send_text), so files, records and logs keep their own words. Test: tests/test_y3_reasons.py."""

LINES = [
    ('⏸ Paused. From the next run, no AI work and no new drafts. ', '⏸ Aagipoyanu. Kotha pani cheyyanu, kotha drafts raavu. '),
    ('I will still answer here. Send /resume to start again.', 'Ikkada matladutha. Malli start: /resume'),
    ('▶️ Resumed. Work starts again on the next run.', '▶️ Malli pani start chesanu.'),
    ('📋 Last Run Summary (Safe Lines Only):', '📋 Chivari sari robot em chesindi:'),
    ('📦 *SELL READY GATE REPORT*', '📦 Ammadaniki ready ga unna packs'),
    ('Motham packs: {n} (Sellable: {m}, Almost:', 'Motham {n}: ready {m}, konchem pani undi:'),
    (', Not Yet:', ', inka ready kaadu:'),
    ('🟢 *SELLABLE NOW* (Direct ga list cheyochu):', '🟢 Ippude ammochu:'),
    ('🟡 *ALMOST READY* (Konni chinna fixes kavali):', '🟡 Konchem pani migilindi:'),
    ('🔴 *NOT YET* (Hard fails unnayi):', '🔴 Ippude ammalemu:'),
    ('Missing Pinterest pin variants', 'Pinterest photos inka levu'),
    ('Missing Instagram carousel slides', 'Instagram photos inka levu'),
    ('Missing reel frames or reel.txt', 'video photos inka levu'),
    ('Individual pack card chudadaniki `/ready N` ani type cheyandi.', 'Okko pack ki: /ready 5 laaga pampandi.'),
    ('🤖 Chilli Gavva Weekly Ops Summary ({n} days varaku -', '🤖 Ee {n} rojullo robot pani (varaku'),
    ('Owner ki tip: Next batch ready cheyadaniki packs & drafts review cheskondi.', 'Tip: /list lo drafts okasari chudandi.'),
    ('Marketing assets made:', 'Kotha photos, posts:'),
    ('Please specify a valid post number: /posted <number> (e.g. /posted 1)', 'Ye post chesaru? Number tho pampandi: /posted 1'),
    ('Send /pack <number> to view pack details.', 'Ye pack chudali? Number tho pampandi: /pack 5'),
    ('Send /marketing <pack number> (e.g. /marketing 5).', 'Ye pack ki? Number tho pampandi: /marketing 5'),
    ('Usage: /ab <pack> (to view) or /ab <pack> <title 1-5> <clicks> (to update).', 'Chudali ante /ab 5. Rayali ante /ab 5 2 30: pack 5 ki rendo peru 30 clicks vachayi.'),
    ('A/B Title Tracking:', 'Rendu perlalo edi baagundi:'),
    ('A/B Title Leaders:', 'Gelichina perlu:'),
    ('Inka clicks record avaledu.', 'clicks inka raaledu.'),
    ('No active learned rules.', 'Kotha rules inka levu.'),
    ('No drafts waiting. ✅', 'Mee kosam aagina drafts levu ✅'),
    ('{n} draft(s) waiting:', '{n} drafts mee kosam unnayi:'),
    ('Reply /view ID to read, /approve ID or /reject ID.', '✅ OK · ❌ vaddu · 👁 motham. Nokkakunte robot chestundi.'),
    ('Proposals waiting:', 'Robot adugutunna vishayalu:'),
    ('(product drafts kaadu)', '(ivi products kaavu)'),
    ('🗓️ *Ee Vaaram Summary (This Week)*:', '🗓️ Ee vaaram:'),
    ('• *Drafts*: {n} made,', '• Drafts: {n} chesanu,'),
    (' approved, {n} rejected', ' ki OK, {n} vaddu'),
    ('• *Upload packs ready*: {n} packs', '• Ammadaniki ready packs: {n}'),
    ('📊 *Product Pipeline Status*', '📊 Ee roju products pani'),
    ("*Today's Plan vs Done:*", 'Chesindi / cheyalsindi:'),
    ('*Current Backlog:*', 'Line lo unnavi:'),
    ('*Stuck Items:*', 'Aagipoyinavi:'),
    ('OFF (All operational alerts active)', 'OFF (raatri kuda messages raavochu)'),
    ('*Morning Post Time:*', 'Podduna post time:'),
    ('👯 Duplicate Content Report ({n} packs):', '👯 Okate laaga unna packs ({n} chusanu):'),
    ('Duplicate content ledu, ready packs antha clean ga distinct ga unnayi ✓.', 'Okate laaga unnavi levu ✓'),
    ('ante ekkuva duplicate unna pairs levu ✓.', 'ante ekkuva polika unna jantalu levu ✓'),
    ('Scout ideas database lo emi levu. Scout inka ideas search cheyaledu.', 'Kotha ideas inka levu. Robot vethukutundi.'),
    ('/dashboard tho ops status chudandi leda /ops tho summary chudandi.', '/next (tarvata chese products)'),
    ('/seokit 1 tho full SEO kit tayaru cheyandi leda /boards tho Pinterest plan chudandi.', '/boards (Pinterest plan)'),
    ('/seo 1 tho pack score chudandi leda /boards tho Pinterest plan chudandi.', '/boards (Pinterest plan)'),
    ('🩺 DB Care report', '🩺 Robot gnapakam baagunda'),
    ('Integrity:', 'Gnapakam:'),
    ('Teams report (last {n} rojulu) — real files / DB nunchi matrame:', 'Teams pani, {n} rojulu (nijam ga unnave):'),
    ('Cube marchalante owner command pampandi.', 'Ye team? Ila: /cube pinterest off'),
    ('Last-green fallbacks {n} ({m} recorded runs); AI uptime', 'Paata code ki {n} sarlu vellanu ({m} lo); AI pani chesindi'),
    ('Council pass rate', 'AI team OK cheppindi'),
    ('Runs green', 'baaga ayina panulu'),
    ('inka measured downloads/sales levu', 'inka teliyadu'), ('Best niche:', 'Baaga ammudayyedi:'),
    ('Biggest minus points:', 'Takkuva marks enduku:'),
    ('Run records levu', 'robot pani lekka ledu'), ('AI records levu', 'AI lekka ledu'), ('Council records levu', 'AI team lekka ledu'),
    ('normal buyer guards untayi.', 'maamulu check nadustundi.'),
    ('📦 Asset commands:', '📦 Mee photos, logo:'),
    (' - Saved assets list', ' anni chudandi'),
    (' - Retrieve asset', ' okati teesukondi'),
    (' - Delete asset', ' okati teeseyandi'),
    ('📦 Owner Assets emi levu.', '📦 Mee logo, photos inka levu.'),
    ('/assets pampandi; kavalsina Asset number enchukondi.', '/assets (number chudandi)'),
    ('no data yet', 'inka teliyadu'),
    ('Public posting kosam approved production access + OAuth token kavali; Trial Pins creator ki maatrame kanipinchavachu.',
     'Andariki kanipinchali ante Pinterest OK cheppali; appati varaku pins meeku matrame kanipistayi.'),
    ('Read-only test token posting ki saripodu.', 'Chadive thaalam tho post cheyaleru.'),
    ('Telegram lo public channel create cheyandi → bot ni Admin ga add cheyandi →', 'Telegram lo channel cheyandi → bot ni Admin cheyandi →'),
    ('(docs/CHANNEL-TENGLISH.md)', ''), ('(docs/PINTEREST-SETUP-TENGLISH.md)', ''), ('(docs/GOOGLE-SEARCH-TENGLISH.md)', ''),
    ('inka run avvaledu', 'inka jaragaledu'),
    ('Next batch ready cheyadaniki', 'Tarvata vi cheyadaniki'),
]
_RULES = []


def say(text):
    """The same message in spoken words; the private mark of a text stays."""
    from owner_private import OwnerPrivateText
    from today_words import easy, rules
    if not _RULES:
        _RULES.extend(rules(LINES))
    said = easy(text, _RULES)
    return OwnerPrivateText(said) if isinstance(text, OwnerPrivateText) else said
