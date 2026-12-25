"""Gumroad buyer copy whose file list and compatibility come from the actual ZIP."""
import re
import zipfile
import draft_quality
import store_kits

UNSUPPORTED = re.compile(r'(?i)\b(?:testimonials?|five[- ]star|5[- ]star|best[- ]seller|proven|guaranteed|limited[- ]time|act now)\b|\bonly \d+ (?:left|remaining)\b')


# The sections of the page say these things from the real files (files, steps, size, license); in the story they are only noise.
_SAID_BELOW = re.compile(
    r"(?i)^(?:(?:files included|file format|delivered as|download size|download files total|verified contents|licen[cs]e|(?:for )?personal use only)\b"
    r"|(?:download and (?:extract|unzip)|open the included files|make a copy of the files|read the (?:instructions page|guide before)|"
    r"edit only the blank areas|the workbook includes formulas|includes both a4|a start here guide explains the intended buyer|do not resell)\b"
    r"|includes? \d+ (?:worksheets?|sheets?|tabs?|(?:printable )?pages)\b)")
_OWN_LINES = re.compile(r"(?i)^(?:what you get|file format|page count / size|licen[cs]e|file details):\s*$")
_MADE_FOR = re.compile(r"(?i)\bis made (?:specifically )?for (.+?)(?:,? so everything stays together in one place instead of a blank free template)?\.$")
_EDITABLE = {"xlsx", "docx", "csv", "md", "zip"}


def story(text, facts=None):
    """{'who', 'points', 'steps', 'text'}: the pack's own words for a buyer, every sentence once.

    A draft also speaks to our own checkers: it lists the files again, repeats the license, and its repairs added the same block a
    second and a third time (pack 8). who = "freelancers whose income changes every month"; points = what is inside; steps = its own
    way to use it, when it has one; text = the rest."""
    formats = set((facts or {}).get("formats") or ()) - set((facts or {}).get("extra_formats") or ())
    who, points, steps, lines, said, skip = "", [], [], [], set(), False
    for line in str(text or "").split("\n"):
        if _OWN_LINES.match(line.strip()):
            skip = True                     # "What you get:" and its list of file names: the section below names every file
            continue
        if skip and line.strip():
            continue
        skip, kept, how = False, [], False
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", line.strip()):
            sentence = " ".join(sentence.split())
            label = re.match(r"(?i)how to use:\s*", sentence)
            plain = sentence[label.end():] if label else sentence
            how = how or bool(label)
            key = re.sub(r"\W+", " ", plain).strip().casefold()
            if not key or key in said or _SAID_BELOW.match(plain):
                continue
            said.add(key)
            inside = re.match(r"(?i)inside you get:\s*(.+?)\.?$", plain)
            made = _MADE_FOR.search(plain)
            if inside:
                points += [p.strip()[:1].upper() + p.strip()[1:] for p in inside.group(1).split(";") if p.strip()]
            elif made and not who:
                who = made.group(1).strip()
            elif not plain.startswith("Every part is editable") or not facts or formats & _EDITABLE:      # nobody can edit a printed PDF
                (steps if how else kept).append(plain)
        if kept:
            lines.append(" ".join(kept))
    return {"who": who, "points": list(dict.fromkeys(points)), "steps": steps, "text": "\n\n".join(lines)}


def compatibility(archive, names, linked=False):
    exts={__import__('pathlib').Path(name).suffix.lower() for name in names}
    result=[]
    if '.xlsx' in exts:
        result.append('XLSX workbook: opens in Microsoft Excel, or import a copy into Google Sheets and check the layout and formulas after import.')
    if '.pdf' in exts:
        sizes=set()
        for name in names:
            if name.lower().endswith('.pdf'):
                for w,h in re.findall(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',archive.read(name)):
                    w,h=sorted((float(w),float(h)))
                    if abs(w-595.28)<2 and abs(h-841.89)<2:sizes.add('A4')
                    elif abs(w-612)<2 and abs(h-792)<2:sizes.add('US Letter')
                    elif abs(w-419.53)<2 and abs(h-595.28)<2:sizes.add('A5')
                    elif abs(w-396)<2 and abs(h-612)<2:sizes.add('Half Letter')
        result.append('PDF: open in a PDF reader.'+(' Print at Actual size on '+', '.join(sorted(sizes))+'.' if sizes else ' Use the page size recorded in the file.'))
        if linked:   # COA-2: only when every page has real internal links
            result.append(store_kits.LINKED_PDF_LINE+'. '+store_kits.LINKED_APPS_LINE+'.')
    for ext,line in (('.docx','DOCX: open in a compatible word processor.'),
                     ('.csv','CSV: import into a spreadsheet or compatible workspace.'),
                     ('.md','Markdown: open in a text or Markdown editor.'),
                     ('.html','HTML: open locally in a browser.'),
                     ('.ics','ICS: import into a compatible calendar app.'),
                     ('.png','PNG: open with an image viewer.')):
        if ext in exts:result.append(line)
    if not result:result.append('Open the listed files in an app that supports their file extensions.')
    return result


def make(pack, copy, description, removed=None):
    """CTC-1/2: every section is built from the real files (file_facts); the draft text keeps only the
    sentences whose claims match a file fact or store_policy.json (removed ones go to `removed`)."""
    import claim_check
    import file_facts
    facts=file_facts.read(pack)
    with zipfile.ZipFile(pack/'product.zip') as archive:
        names=sorted(n for n in archive.namelist() if not n.endswith('/'))
        if not names or archive.testzip():raise ValueError('Buyer ZIP invalid')
        linked=bool(store_kits.linked_pdf_names(pack))
        compatible=compatibility(archive,names,linked)
        licenses=[n for n in names if __import__('pathlib').Path(n).name.lower().startswith(('license','licence'))]
        if not licenses or not any(re.search(r'(?i)personal[- ]use',archive.read(n).decode('utf-8','replace')) for n in licenses):
            raise ValueError('Personal-use license evidence missing')
    reasons=draft_quality.validate(description,metadata=False)
    if UNSUPPORTED.search(description):reasons.append('unsupported promotional claim')
    if reasons:raise ValueError('; '.join(reasons))
    told=story(description,facts)
    description,dropped=claim_check.check(told['text'],facts)
    points,more=claim_check.check('\n'.join('- '+p for p in told['points']),facts)
    who_words,wrong=claim_check.check(told['who'][:1].upper()+told['who'][1:]+'.' if told['who'] else '',facts)
    own_steps,unsaid=claim_check.check(' '.join(told['steps']),facts)
    if removed is not None:removed.extend(dropped+more+wrong+unsaid)
    steps=store_kits.gumroad_how_to_use(store_kits.gumroad_pack_files(pack),linked=linked)
    if len(own_steps)<60:own_steps=''                     # "Open the workbook." says less than our own steps for these files
    use=re.sub(r'(?i)^unzip the pack and (\w)',lambda m:m.group(1).upper(),own_steps) or ' '.join(step for step in steps if not step.startswith(('Download','Unzip','Keep the original')))
    helper={'readme':'how-to steps','license':'license terms (personal use)','licence':'license terms (personal use)'}
    def line(name):
        base=__import__('pathlib').Path(name).name
        kind=next((v for k,v in helper.items() if base.lower().startswith(k)),None)
        return base+': '+kind if kind else file_facts.file_line(base,facts)
    contents='\n'.join('- '+line(n) for n in names)
    who=[who_words] if who_words else file_facts.sections(facts)['who_for'][:1]
    who+=[w for w in copy.get('who_for',[]) if not claim_check.claims(w,facts,claim_check.load_policy())]
    opening=file_facts.opening(facts)
    first=file_facts.intro(facts)                         # S1-D-1: what you get / who it helps / how it is used
    if who_words:first[1]='For '+who_words[:1].lower()+who_words[1:] if who_words[:2]!=who_words[:2].upper() else 'For '+who_words
    intro='\n'.join(first)
    if description.lstrip().startswith(opening):          # the copy may already lead with the same sentence
        description=description.lstrip()[len(opening):].lstrip()
    inside=['WHAT IS INSIDE\n'+points] if points.strip() else []
    blocks=[intro+('\n\n'+description if description.strip() else ''),*inside,'WHAT YOU GET\n'+contents,
            'WHO IT IS FOR\n'+'\n'.join('- '+line for line in dict.fromkeys(who)),
            'HOW IT WORKS\n1. Download product.zip from your receipt and unzip it.\n2. '+use+
            '\n3. Save your working copy; keep the original download as a backup.',
            'FORMAT + COMPATIBILITY\n'+'\n'.join(compatible),
            'LICENSE\nPersonal use only. Read '+', '.join(licenses)+' for the included terms.',
            'DELIVERY\nInstant download. Digital files; nothing is shipped.',
            'FAQ\nQ: What will I receive?\nA: The exact files in What you get above.\n\n'
            'Q: How do I open the files?\nA: '+ ' '.join(compatible)+'\n\n'
            'Q: May I resell or share the files?\nA: Personal use only; see the included license.']
    return '\n\n'.join(blocks)
