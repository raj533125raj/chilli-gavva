"""V5-G-1: the hardest owner sentences, said again as one speaks. Used by owner_words.clean, the place every owner message passes; the code of
the other parts stays as it is. {n} = whatever stood there (a number, a name). tests/test_v5_words.py: every old text still exists in the
code, every new one is shorter or equal, spoken, without office words, and keeps its commands."""
import re

from today_words_more import MORE

EASY = [                                                                   # (as the code writes it, as he reads it)
    ('Store setup Draft; owner review cheyandi.', 'Store maatalu ready. Okkasari chadavandi.'),
    ('5 Name ideas, Bio, About, FAQ, Refund draft, Pack order, profile + cover pictures. Meere Settings lo pettandi.', 'perlu 5, store maatalu, photos. Meeru store lo paste cheyali.'),
    ('E pack kosam FAQ kavali? Send /faq <pack_number> (e.g. /faq 1).', 'E pack kosam FAQ kavali? /faq <pack_number>, ante /faq 1 laaga.'),
    ('E pack kosam lint check kavali? Send /lint <pack_number> (e.g. /lint 1).', 'E pack kosam lint check kavali? /lint <pack_number>, ante /lint 1 laaga.'),
    ('E pack kosam SEO score kavali? Send /seo <pack_number> (e.g. /seo 1).', 'E pack kosam SEO score kavali? /seo <pack_number>, ante /seo 1 laaga.'),
    ('E pack kosam versions chudali? Send /versions <pack_number> (e.g. /versions 1).', 'E pack kosam versions chudali? /versions <pack_number>, ante /versions 1 laaga.'),
            ('No cases recorded yet. All robot agents healthy!', 'Tappulu emi levu. Robot baagundi.'),
    ('No recent run summary file found. (Clean state).', 'Inka emi rasi ledu.'),
    ('/health tho system check chudandi leda /undo tho chivari action revert cheyandi.', '/health (robot baagunda chudandi)'),
    ('Report PDF pampadaniki send_document ledu; owner setup check cheyali.', 'PDF ippudu pampalekapoya. Konchem tarvata malli adagandi.'),
    ('Report PDF build fail ayyindi ({n}). Owner check cheyali.', 'PDF build fail ayyindi. Repu malli adagandi.'),
    ('File download cheyadam kudaraledu (download_file missing in ctx).', 'File teesukolekapoya. Malli pampandi.'),
    ('File download fail ayyindi leda size 2 MB minchindi. Max 2 MB allow chestham.', 'File raaledu (fail). 2 MB kante chinna file pampandi.'),
    ('SVG files support ledu. Kevalam PNG, JPG leda WEBP images matrame pampandi.', 'SVG file kudaradu. PNG leda JPG photo pampandi.'),
    ('Asset #{n} file data read cheyadam kudaraledu.', 'File #{n} teravaledu. Malli pampandi.'),
    ('Asset #{n} kanipinchaledu. /assets chusi correct number ivvandi.', 'File #{n} kanipinchaledu. /assets lo number chudandi.'),
    ('Asset #{n} kanipinchaledu leda delete avvaledu.', 'File #{n} kanipinchaledu, teeseyaledu.'),
    ('Deletion cancel chesam.', 'Sari, cancel chesam.'),
    ('Private DB lo bhadram ga pettam (repo lo raadu).', 'Mee daggare untundi, bayata kanipinchadu.'),
    ('Kotha image pampadaniki: photo leda document attach chesi \'idi logo\' leda \'idi icon\' caption ivvandi.', 'Kotha photo pampi, kinda "idi logo" leda "idi icon" ani rayandi.'),
    ('Pack #{n} marketing folder inka create avvaledu. `python3 make_marketing.py --pack {m}` run cheyandi.', 'Pack #{n} marketing folder inka create avvaledu. Robot chestundi.'),
    ('Pack #{n} kosam inka store kits generate avvaledu. `/kit {m}` choodandi.', 'Pack #{n} store kits generate avvaledu. /kit {m} nokkandi.'),
    ('Pack #{n} store kits generate cheyadam lo error vachindi:', 'Pack #{n} store maatalu tayaru avvaledu:'),
    ('Pack #{n} landing zip tayaru cheyadam lo error:', 'Pack #{n} web page tayaru avvaledu:'),
    ('Pack #{n} directory kanipinchaledu.', 'Pack #{n} files dorakaledu.'),
    ('Pack #{n} product.zip file inka ready kaledu.', 'Pack #{n} file inka ready kaaledu.'),
    ('Pack #{n} ready upload pack dorakaledu. Sell cheyagalige packs kosam /sell ani pampandi.', 'Pack #{n} dorakaledu. Ready vi chudataniki /sell'),
    ('Pack #{n} ready upload pack dorakaledu. Packs kosam /launch leda /sell pampandi.', 'Pack #{n} ready upload pack dorakaledu. Ready vi: /sell'),
    ('Bundle folder bundles folder bayata vachindi — pampadam aapesanu.', 'Bundle file lo tappu undi, pampaledu.'),
    ('Dhayachesi pack number mention cheyandi (e.g. `/ready 1`).', 'Ye pack? Ila rayandi: /ready 1'),
    ('Pack #{n} kanipinchaledu. Ready packs chudadaniki `/ready` ani type cheyandi.', 'Pack #{n} kanipinchaledu. Unna packs ki /ready nokkandi.'),
    ('Pack Gumroad lo pettadaniki mundu check: `/preflight N`', 'Store lo pettemundu check: /preflight 1'),
    ('Number lekunda pampithe recent packs ivi:', 'Kotha packs ivi:'),
    ('Post plan ledu. Ee command run cheyadaniki valid plan kavali.', 'Post plan ledu. Robot chestundi.'),
    ('({n}) ki posts schedule avaledu. Send /post tomorrow to check repati posts.', '({n}) ki posts schedule avaledu. Repati vi: /post tomorrow'),
    ('Post {n} mark cheyatam kudaraledu.', 'Post {n} rasukolekapoya. Malli pampandi.'),
    ('Post plan .ics calendar file (manual posting schedule, RFC 5545).', 'Post plan .ics calendar file. Phone lo teravandi.'),
    ('Private ops dashboard HTML document (no secrets, counts only).', 'Private ops dashboard. Browser lo teravandi.'),
    ('Runs per day: Tasks record avvaledu / calm ga undi', 'Panulu emi rasi levu'),
    ('Failures & Retries: Anni smooth ga run ayyayi, zero failures!', 'Tappulu levu, anni baaga nadichayi'),
    ('Last 7 days lo direct AI usage log ledu', '7 rojullo emi rasi ledu'),
    ('Upload packs ready: {n} packs Gumroad/Topmate kosam ready', 'Ready packs: {n}'),
    ('Teams report ippudu chupinchalekapoyanu ({n}). /doctor chudandi.', 'Teams lekka ippudu raaledu. /doctor nokkandi.'),
    ('Pinterest board plan ready ga undi: mottham {n} boards create cheyandi.', 'Pinterest lo {n} boards cheyandi.'),
    ('{n} pins ni {m} slots lo neat ga map chesam. Each pin 1 leda 2 boards lo post avtundi. Manual ga Pinterest lo create chesi save cheyandi.', '{n} pins ivi ye board lo vellalo kinda undi.'),
                    ('*Robot Settings (Owner Configuration)*', 'Robot Settings:'),
    ('*Product Niches Status:*', 'Robot chese products:'),
    ('*Robot Run Slots:*', 'Robot pani chese times:'),
    ('*Auto-Approve Settings (BINNY-V3C)*', 'Drafts ki robot OK cheppadam:'),
    ('Score Threshold:', 'Entha marks vasthe OK:'),
    ('Daily Limit: {n} drafts per day', 'Rojuki {n} drafts varaku'),
    ('Today Auto-Approved:', 'Ee roju robot OK chesinavi:'),
    ('Waiting drafts, enni ganta, enduku inka wait', 'Ye draft enduku aagindo chupista'),
    ('key ledu (GROQ_API_KEY or CF_API_TOKEN + CF_ACCOUNT_ID).', 'ippudu ledu; type cheyandi.'),
    ('Timeout leda archived Scout proposal maatrame restore cheyagalanu.', 'Time ayipoyina draft ne malli teeyagalanu.'),
    ('Timeout ayina Scout product Draft malli waiting lo pettadaniki /restore N pampandi.', 'Time ayipoyina draft ni malli teeyadaniki: /restore 5'),
    ('Listing fixes inka levu. Robot live listings ni files tho check chestundi.', 'Store lo baagu cheyalsinavi levu. Robot roju chustundi.'),
    ('Public store check inka jaragaledu (roju okasari).', 'Store inka chudaledu; robot roju okasari chustundi.'),
    ('kotha ideas levu (vaaraniki okasari tool release notes chustundi).', 'kotha ideas levu. Vaaraniki okasari chusta.'),
    ('Draft files ready ayyaka matrame.', 'photos ready ayyaka ne post avtundi.'),
    ('Trends — full saved details:', 'Janam vethukutunnavi:'),
    ('Saved trends inka levu; next research cycle lo chustanu.', 'Inka emi levu. Robot malli vethukutundi.'),
    ('Ee period lo sales emi record avvaledu (0 sales).', 'Ee rojullo sales emi levu (0).'),
    ('Kothadi add cheyadaniki:', 'Sale vasthe ila rayandi:'),
    ('Next steps kosam /packs or /today choodandi!', 'Tarvata pani: /today'),
    ('Command execute cheyadaniki `{n}` ani pampandi, leda `/menu` choodandi.', 'Avunu ante {n} ani pampandi, kaakapothe /help'),
    ('Chat lo pampakandi; GitHub Secrets lo matrame (docs/YOUTUBE-STEPS.md).', 'Chat lo pampakandi, GitHub lo matrame pettandi.'),
    ('Self-check ippudu nadusthondi.', 'Commands anni check chestunna.'),
    ('Telegram reply send avvaledu. Mallee try cheyandi.', 'Reply vellaledu. Malli pampandi.'),
    ('Approval kosam drafts levu. Ippudu ee packs ni Gumroad lo pettochu:', 'Drafts levu. Ee packs Gumroad lo pettochu:'),
    ('Clean now leda Check copy button enchukondi.', 'emi cheyakkarledu; baagundi.'),
    ('Recent changes em levu (queue empty).', 'Emi maaraledu.'),
    ('Quiet hours marchu', 'raatri messages vaddu'),
    ('Threshold marchandi (e.g.', 'entha marks (ila:'),
]


def _pattern(old):
    """The old sentence as a pattern: {n}, {m} = one short word or number; spaces may differ."""
    out = ''
    for piece in re.split(r'(\{[nm]\}|\s+)', old):
        if re.fullmatch(r'\{[nm]\}', piece):
            name = piece[1]
            out += f'(?P={name})' if f'(?P<{name}>' in out else f'(?P<{name}>[^\\s`()]{{1,40}})'
        else:
            out += r'\s+' if piece.isspace() else re.escape(piece)
    return out


def rules(pairs):
    return [(re.compile(_pattern(old)), new, old.split('{')[0].split()[0] if old.split('{')[0].split() else '') for old, new in pairs]


_RULES = rules(EASY + MORE)


def easy(text, _pairs=None):
    """The same message in spoken words; text without one of these sentences comes back unchanged."""
    text = str(text)
    for pattern, new, hint in _pairs or _RULES:
        if hint and hint not in text:
            continue
        text = pattern.sub(lambda m, new=new: new.replace('{n}', m.groupdict().get('n') or '').replace('{m}', m.groupdict().get('m') or ''), text)
    return text


# ---- G-2: ten hard places, each with something from everyday life ----------------------------------------------------
HARD = {
    'claim': ('Pinterest claim', 'Idi mee shop board meeda peru rayadam laantidi. Board meede ani Pinterest nammali kabatti chinna code adugutundi.\n'
              'Meeru aa code copy chesi ikkada pampandi, website lo nene pedatanu.', '/pinterest start', ('claim', 'html tag', 'meta tag')),
    'tax': ('Amazon tax form', 'Kotha udyogam lo cheraka mee PAN adugutaru kada, ide anthe. "Ee manishi evaru, ye desham" ani adugutaru.\n'
            'Nijam ga unnade rayandi. Doubt unte aapi mee tax person ni adagandi; nenu salaha ivvanu.', '/accounts kdp', ('tax form', 'tax', 'w8', 'w-8')),
    'admin': ('Channel admin', 'Mee inti thaalam okati ammakamaina manishi ki ivvadam laantidi. Robot ki thaalam unte ne channel lo rayagaladu.\n'
              'Channel → peru meeda nokkandi → Administrators → Add Admin → robot peru → Post Messages ON.', '/setup channel', ('channel admin', 'administrator', 'admin')),
    'rss': ('Pinterest feed', 'Paala packet roju inti ki vachinattu. Okkasari address isthe, roju kotha photos Pinterest ki ade velthayi.\n'
            'Meeru address okkasari paste chesthe chalu.', '/pinterest start', ('rss', 'feed', 'bulk')),
    'google': ('Google Search Console', 'Kotha shop terichaka post office lo address cheppadam laantidi. Appude vaallu mana daggariki manushulni pampagalaru.\n'
               'Address istaru, Google oka code istundi, aa code ikkada pampandi.', '/setup google', ('search console', 'sitemap', 'google')),
    'bank': ('Bank peru', 'Courier parcel meeda peru tappu unte tirigi vellipotundi kada, dabbu kuda anthe.\n'
             'Bank passbook lo unna spelling ne rayandi. Account number ikkada eppudu pampakandi.', '/accounts kdp', ('bank', 'payout', 'account number')),
    'pages': ('Website ON', 'Current connection ready ga undi, main switch veyali anthe.\n'
              'Page lo Source ane chota "GitHub Actions" enchukondi. Vere emi muttukokandi.', '/setup site', ('github pages', 'pages', 'website on', 'source')),
    'template': ('Notion duplicate', 'Xerox shop laaga: buyer mee page ni xerox teesukuntaru, mee asalu page meede untundi.\n'
                 'Share → Publish → "Duplicate as template" ON cheyandi.', '/partners notion', ('duplicate as template', 'duplicate', 'notion')),
    'refund': ('Refund rule', 'Battala shop lo "7 rojullo marchukovachu" ani board untundi kada, ide adi.\n'
               'Board unte buyer ki dhairyam. Konta mandi nijam ga adagochu, adi kuda nijame.', '/refund', ('refund rule', 'refund policy')),
    'verify': ('Phone code', 'ATM PIN laantidi. Site mee phone ki code pampistundi, adi meeru aa site lo ne rayali.\n'
               'Evaraina phone chesi adigina, ikkada adigina kuda cheppakandi.', '/accounts', ('phone code', 'otp', 'verification code', 'two step'))}


def explain(words):
    """The everyday example for one hard place, or None. '/help ante claim', 'claim ante enti?'"""
    said = ' '.join(re.sub(r'[^\w\s-]', ' ', str(words or '').lower()).split())
    best = [(len(name), key) for key, (_t, _x, _n, names) in HARD.items() for name in (key, *names) if re.search(r'\b' + re.escape(name) + r'\b', said)]
    if not best:
        return None
    title, text, nxt, _names = HARD[max(best)[1]]
    return f'{title}:\n{text}\nNext: {nxt}'
