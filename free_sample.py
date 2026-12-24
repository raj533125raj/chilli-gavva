"""Private free-sample upload kits, generated only from selected real products."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
import listing_lint
import selltest
import sample_pdf

FILES=('product.zip','cover.png','thumbnail.png','preview-1.png','preview-2.png','preview-3.png','listing.txt')


def pages(path):
    """sample_pdf.pdf_pages of a finished sample: the ONE picture free_sample put on the last page is set aside first.
    Every other picture, filter or font is still refused by the unchanged reader."""
    import pack_upgrade
    data=Path(path).read_bytes()
    if data.count(PHOTO)!=1:return sample_pdf.pdf_pages(path)
    number=int(re.search(rb'/Shot (\d+) 0 R',data)[1])
    body=next(b for n,b in pack_upgrade._OBJ.findall(data) if int(n)==number)
    doc=pack_upgrade.read_pdf(data.replace(body,b'null'))
    for kid in doc['kids']:
        doc['objs'][kid]=doc['objs'][kid].replace(b'/XObject << /Shot %d 0 R >> '%number,b'')
    with tempfile.TemporaryDirectory() as temp:
        plain=Path(temp)/'plain.pdf';plain.write_bytes(pack_upgrade.write_pdf(doc))
        return sample_pdf.pdf_pages(plain)


PHOTO=b'/Subtype /Image'


def full_pack_picture(pack):
    """One real picture of the paid pack: a preview of its pages, else its cover."""
    return next((Path(pack)/n for n in ('preview-1.png','preview-2.png','cover.png') if (Path(pack)/n).is_file() and not (Path(pack)/n).is_symlink()),None)


def add_photo(pdf,picture):
    """Put the paid pack's picture under the words of the last page. False when there is no room."""
    from PIL import Image
    import pack_upgrade
    import pdf_design
    import sheet_guide
    path=Path(pdf);doc=pack_upgrade.read_pdf(path.read_bytes())
    (wide,high),ops=sample_pdf.pdf_pages(path)[-1]
    low=[float(m[1]) for m in (re.search(r' Tf [\d.-]+ ([\d.-]+) Td ',op) for op in ops) if m and float(m[1])>60]
    room=min(low or [high])-24-64
    if room<110:return False
    with Image.open(picture) as image:shot=image.convert('RGB')
    shot.thumbnail((1000,1000));width=min(wide-84,room*shot.width/shot.height,460);height=width*shot.height/shot.width
    x,y=(wide-width)/2,min(low or [high])-24-height
    kid=doc['kids'][-1];cid=pack_upgrade._contents_id(doc['objs'][kid]);old=pack_upgrade._stream(doc['objs'][cid])
    old=old if isinstance(old,bytes) else old.encode('latin-1')
    drawn=old+('\nq %.1f 0 0 %.1f %.1f %.1f cm /Shot Do Q'%(width,height,x,y)).encode()
    doc['objs'][cid]=b'<< /Length %d >>\nstream\n'%len(drawn)+drawn+b'\nendstream'
    path.write_bytes(pack_upgrade.write_pdf(doc))
    sheet_guide.add_images(path,{'Shot':shot})
    return True


def _preview(pdf,page,target,title,photo=None):
    from PIL import Image, ImageDraw
    import mockups
    raster=Path(target).with_name('render-'+str(page)+'.png')
    renderer=shutil.which('pdftoppm')
    if renderer:
        result=subprocess.run([renderer,'-f',str(page),'-l',str(page),'-scale-to','620','-singlefile','-png',str(pdf),str(raster.with_suffix(''))],
                              stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)
        if result.returncode:raise ValueError('Sample page could not be rendered')
        with Image.open(raster) as im:picture=im.convert('RGB')
        raster.unlink()
    else:
        # Draw actual PDF page text, rules and boxes when Poppler is absent (Pillow-only CI).
        size,ops=pages(pdf)[page-1];w,h=size;scale=620/h
        picture=Image.new('RGB',(int(w*scale),620),'white');draw=ImageDraw.Draw(picture)
        for op in ops:
            text=re.search(r'BT /(F[12]) ([\d.]+) Tf ([\d.-]+) ([\d.-]+) Td \((.*)\) Tj ET',op)
            if text:
                raw=text[5].replace('\\(','(').replace('\\)',')').replace('\\\\','\\')
                raw=raw.encode('latin-1').decode('cp1252','replace')
                font=mockups.font('bold' if text[1]=='F2' else 'regular',max(6,int(float(text[2])*scale)))
                draw.text((float(text[3])*scale,(h-float(text[4])-float(text[2]))*scale),raw,fill='#243e3d',font=font)
            line=re.search(r'([\d.-]+) ([\d.-]+) m ([\d.-]+) ([\d.-]+) l S',op)
            if line:
                x,y,xx,yy=map(float,line.groups());draw.line((x*scale,(h-y)*scale,xx*scale,(h-yy)*scale),fill='#bccdcb')
            box=re.search(r'([\d.-]+) ([\d.-]+) ([\d.-]+) ([\d.-]+) re [SfB]',op)
            shot=re.search(r'q ([\d.]+) 0 0 ([\d.]+) ([\d.]+) ([\d.]+) cm /Shot Do Q',op)
            if shot and photo:
                ww,hh,x,y=map(float,shot.groups())
                with Image.open(photo) as im:picture.paste(im.convert('RGB').resize((int(ww*scale),int(hh*scale))),(int(x*scale),int((h-y-hh)*scale)))
            if box:
                x,y,ww,hh=map(float,box.groups());draw.rectangle((x*scale,(h-y-hh)*scale,(x+ww)*scale,(h-y)*scale),outline='#bccdcb')
    canvas=Image.new('RGB',(1280,720),'#edf4f2');draw=ImageDraw.Draw(canvas)
    draw.text((40,30),'FREE SAMPLE - PAGE '+str(page),fill='#264b49',font=mockups.font('bold',27))
    picture.thumbnail((1180,610));canvas.paste(picture,((1280-picture.width)//2,90))
    canvas.save(target,'PNG')


def validate(folder):
    from PIL import Image
    folder=Path(folder)
    if folder.is_symlink() or any((folder/n).is_symlink() for n in FILES):raise ValueError('Sample symlink refused')
    quality=listing_lint.quality_report(folder)
    if not quality['ok']:raise ValueError('Sample listing gate: '+'; '.join(quality['top_fixes']))
    with zipfile.ZipFile(folder/'product.zip') as archive:
        names=set(archive.namelist())-{'sample.xlsx','sample-letter.pdf'}   # CUE-1: the optional one-tab workbook; U6-E-1: the kit's Letter file
        if names!={'sample.pdf','README.txt','LICENSE.txt'} or archive.testzip():raise ValueError('Sample ZIP refused')
    for name in FILES:
        if not (folder/name).is_file() or (folder/name).stat().st_size>45*1024*1024:raise ValueError('Sample file missing or too large')
    for name in FILES[1:-1]:
        with Image.open(folder/name) as image:
            image.load()
            if image.size!=((600,600) if name=='thumbnail.png' else (1280,720)):raise ValueError('Sample image size refused')
    return folder


def short_name(name,limit):
    """S1-B-2: whole words only, never ending in a joining word ("... Spreadsheet for F" was live)."""
    name=' '.join(str(name).split())
    if len(name)<=limit:return name
    words=name[:limit+1].rsplit(' ',1)[0].split()
    while len(words)>1 and words[-1].lower() in ('for','and','with','of','in','to','the','a','an','by','on','or','-','&'):words.pop()
    return ' '.join(words).rstrip(' ,:-')[:limit]


def sample_title(paid):
    """The sample's own title, never longer than the shop's 70 characters (the old limit made 80 and the gate held the sample)."""
    import listing_truth
    front,end='Free sample: ',' - Preview PDF'
    return front+short_name(paid,listing_truth.TITLE_MAX-len(front)-len(end))+end


def build(aid,products_dir=None,db_path=None,*,member_spec=None,paid_url=None,compact=False,kit=False):
    import sell_ready
    import tg_listed
    from PIL import Image, ImageOps, ImageDraw
    import mockups
    products=selltest.products_root(products_dir)
    run=selltest.active(db_path)
    pack=member_spec or next((p for p in (run or {}).get('packs',[]) if p['id']==aid),None)
    if pack is None:raise ValueError('Pack active Sell test lo ledu')
    name=pack['folder']
    if Path(name).name!=name:raise ValueError('Invalid Pack folder')
    source=products/name;upload=products/'upload'/name
    if source.is_symlink() or upload.is_symlink() or not source.is_dir():raise ValueError('Real source Pack missing')
    evaluation=sell_ready.evaluate_pack(upload,products/'marketing')
    if evaluation['status'] not in ('SELLABLE','ALMOST'):raise ValueError('Full Pack is not READY')
    listed=tg_listed.get_listed(aid,db_path);link=paid_url if paid_url is not None else listed['url'] if listed else ''
    if link and not tg_listed.validate_url(link)[0]:raise ValueError('Sample paid link refused')
    import selltest_listings
    full_copy=selltest_listings.make(upload,pack['format'],db_path)
    full_title=full_copy[selltest.title_variant(aid,db_path)]
    import sample_tab   # CUE-1: one real tab from the paid workbook (Cowork J-1 spec parents only)
    tab=sample_tab.tab_for(link) if compact and not kit else ''
    fingerprint=hashlib.sha256(('sample-copy-v6-photo'+('kit' if kit else '')+str(compact)+full_title+link+('|tab-v1:'+tab if tab else '')).encode())
    for path in sorted(source.iterdir()):
        if path.is_file() and not path.is_symlink() and path.suffix.lower() in ('.pdf','.xlsx','.docx','.html'):
            fingerprint.update(path.name.encode());fingerprint.update(path.read_bytes())
    photo=full_pack_picture(upload)
    if photo:fingerprint.update(photo.read_bytes())
    digest=fingerprint.hexdigest();destination=products/('lead-samples' if compact else 'samples')/name
    if destination.is_symlink():raise ValueError('Sample destination symlink refused')
    meta=destination/'sample.json'
    try:
        cached=json.loads(meta.read_text()) if meta.is_file() else {}
    except (OSError,ValueError):
        cached={}
    if cached.get('source_digest')==digest:
        validate(destination)
        import selltest_emails
        if member_spec is None:selltest_emails.write(aid,destination,db_path)
        return destination
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.free-sample-',dir=destination.parent) as temp:
        stage=Path(temp)/'kit';stage.mkdir()
        import january_kit_shop as january_kit
        if kit:
            provenance=january_kit.make(stage/'sample.pdf','A4',full_title,link);january_kit.make(stage/january_kit.LETTER,'Letter',full_title,link)
        else:provenance=sample_pdf.make(source,stage/'sample.pdf',full_title,link,content_count=2 if compact else 3)
        count=5 if kit else 2 if compact else 3
        extra=(january_kit.LETTER,) if kit else ()
        if photo:
            for made in ('sample.pdf',)+extra:add_photo(stage/made,photo)      # U6-E-1: one real picture of the full pack
        (stage/'README.txt').write_text('FREE SAMPLE\n'+pack['title']+'\n'+str(count)+' real content previews and a full-version page.\nOriginal PDF page numbering is preserved where present.\nFull version: '+full_title+'\n'+link+'\nPersonal use only.\n\n## Start here\n## How to use\n1. Download and unzip product.zip.\n2. Open sample.pdf and review the real preview pages.\n3. Use the Full version page link to inspect the complete pack before choosing.\n')
        (stage/'LICENSE.txt').write_text('Personal use only. Do not resell or redistribute.\n')
        tab_file=sample_tab.build(source,tab,stage/sample_tab.FILE,full_title,link) if tab else None
        if tab_file:
            with open(stage/'README.txt','a') as readme:
                readme.write(sample_tab.FILE+': the real '+tab+' tab from the full version, with blank Example rows.\n')
        with zipfile.ZipFile(stage/'product.zip','w',zipfile.ZIP_DEFLATED) as archive:
            for filename in ('sample.pdf',)+extra+('README.txt','LICENSE.txt')+((sample_tab.FILE,) if tab_file else ()):
                archive.write(stage/filename,filename)
        for i in range(1,4):_preview(stage/'sample.pdf',i,stage/f'preview-{i}.png',pack['title'],photo)
        with Image.open(stage/'preview-1.png') as image:
            cover=image.convert('RGB');draw=ImageDraw.Draw(cover)
            draw.rectangle((0,0,1280,90),fill='#264b49')
            draw.text((40,22),'FREE JANUARY 2027 KIT - 5 PAGES TO PRINT' if kit else 'FREE SAMPLE - '+short_name(pack['title'],52),fill='white',font=mockups.font('bold',26))
            cover.save(stage/'cover.png','PNG');ImageOps.fit(cover,(600,600)).save(stage/'thumbnail.png','PNG')
        title=sample_title(pack['title'])
        description=('Not sure whether this layout fits your needs? Try three real content pages from '+pack['title']+'. This free sample contains a four-page PDF: '
                     'three product content previews followed by a page naming the full version. Download and unzip the files, '
                     'open sample.pdf in a PDF reader, and read the included guide. Workbook and HTML products are shown as rendered '
                     'previews of their actual content. The full product is separate. Personal use only; do not resell or share. '
                     'PDF page count: 4. Download size '+str(max(1,(stage/'product.zip').stat().st_size//1024))+' KB.')
        if compact:
            description=description.replace('three real content pages','two real content pages').replace('four-page PDF','three-page PDF').replace('three product content previews','two product content previews').replace('PDF page count: 4','PDF page count: 3')
        if tab_file:
            description+=' It also has '+sample_tab.FILE+': the real '+tab+' tab from the full version with blank Example rows to fill in.'
        description+=' Get the full pack, '+full_title+', from the same shop for the complete files.'
        description+=(' Open the Full version page in sample.pdf for the full-pack link.' if link else
                      ' Look for that full-pack title in this shop; this sample contains previews only.')
        if kit:title,description=january_kit.title(),january_kit.description()+' The last page names '+full_title+', from the same shop.'
        listing='Title: '+title+'\n\nDescription:\n'+description+'\n\nWhat you get:\n- sample.pdf\n'+''.join('- '+n+'\n' for n in extra)+('- '+sample_tab.FILE+'\n' if tab_file else '')+'- README.txt\n- LICENSE.txt\n\nHow to use:\nDownload, unzip and open the PDF.\n\nLicense:\nPersonal use only.\n\nTags: '+('january 2027 kit, free printable, 2027 calendar, habit grid' if kit else 'free sample, pdf preview, sample pages, digital download')+'\n'
        (stage/'listing.txt').write_text(listing)
        (stage/'sample.json').write_text(json.dumps({'free_sample':True,'kit':bool(kit),'full_pack_id':aid,'full_pack_title':full_title,'source_digest':digest,'source_pages':provenance},indent=2))
        validate(stage)
        backup=Path(temp)/'previous'
        if destination.exists():os.replace(destination,backup)
        try:os.replace(stage,destination)
        except OSError:
            if backup.exists():os.replace(backup,destination)
            raise
    import selltest_emails
    if member_spec is None:selltest_emails.write(aid,destination,db_path)
    return destination


def ensure_all(products_dir=None,db_path=None):
    run=selltest.active(db_path);result={}
    for p in (run or {}).get('packs',[]):
        try:build(p['id'],products_dir,db_path);result[p['id']]=True
        except (ValueError,OSError,RuntimeError,ImportError,zipfile.BadZipFile):result[p['id']]=False
    return result


def set_link(aid,url,db_path=None):
    import tg_listed
    clean,reason=tg_listed.validate_url(url)
    if not clean:raise ValueError(reason)
    run=selltest.active(db_path)
    if aid not in {p['id'] for p in (run or {}).get('packs',[])}:raise ValueError('Pack Sell test lo ledu')
    with selltest._connect(db_path) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS sell_test_sample_links (approval_id INTEGER PRIMARY KEY, url TEXT NOT NULL)')
        conn.execute('INSERT INTO sell_test_sample_links VALUES(?,?) ON CONFLICT(approval_id) DO UPDATE SET url=excluded.url',(aid,clean))
    return clean


def links(db_path=None):
    import sqlite3
    from contextlib import closing
    path=Path(selltest._db(db_path))
    if not path.is_file():return {}
    with closing(sqlite3.connect(path)) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='sell_test_sample_links'").fetchone():return {}
        return dict(conn.execute('SELECT approval_id,url FROM sell_test_sample_links'))
