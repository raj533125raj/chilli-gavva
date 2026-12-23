"""Gumroad buyer copy whose file list and compatibility come from the actual ZIP."""
import re
import zipfile
import draft_quality
import store_kits

UNSUPPORTED = re.compile(r'(?i)\b(?:testimonials?|five[- ]star|5[- ]star|best[- ]seller|proven|guaranteed|limited[- ]time|act now)\b|\bonly \d+ (?:left|remaining)\b')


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
    description,dropped=claim_check.check(description,facts)
    if removed is not None:removed.extend(dropped)
    steps=store_kits.gumroad_how_to_use(store_kits.gumroad_pack_files(pack),linked=linked)
    use=' '.join(step for step in steps if not step.startswith(('Download','Unzip','Keep the original')))
    helper={'readme':'how-to steps','license':'license terms (personal use)','licence':'license terms (personal use)'}
    def line(name):
        base=__import__('pathlib').Path(name).name
        kind=next((v for k,v in helper.items() if base.lower().startswith(k)),None)
        return base+': '+kind if kind else file_facts.file_line(base,facts)
    contents='\n'.join('- '+line(n) for n in names)
    who=file_facts.sections(facts)['who_for'][:1]
    who+=[w for w in copy.get('who_for',[]) if not claim_check.claims(w,facts,claim_check.load_policy())]
    opening=file_facts.opening(facts)
    intro='\n'.join(file_facts.intro(facts))              # S1-D-1: what you get / who it helps / how it is used
    if description.lstrip().startswith(opening):          # the copy may already lead with the same sentence
        description=description.lstrip()[len(opening):].lstrip()
    blocks=[intro+('\n\n'+description if description.strip() else ''), 'WHAT YOU GET\n'+contents,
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
