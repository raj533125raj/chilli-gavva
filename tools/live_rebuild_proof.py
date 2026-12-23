"""tools/live_rebuild_proof.py - T1-I: 14 simulated days of rebuilding the 12 live spreadsheet packs and their bundles.

    python -m tools.live_rebuild_proof [pack numbers ...]

Every pack starts as the simple workbook buyers have today (its real tab names of 16 Dec 2026, from tests/p2_live25.py;
the column names are ours, because the real drafts are not in the repo). A fake store in memory takes the files.
Nothing real is opened, written or listed.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
LIVE = (12, 13, 15, 16, 17, 31, 32, 35, 36, 37, 39, 110)
BUNDLES = {165: ('budget', 'Budget', (12, 17, 31, 37)), 167: ('student', 'Student', (16, 39))}   # 22 is a planner PDF
COLUMNS = {
    'Debts': 'Debt Name, Starting Balance, Interest Rate, Minimum Payment', 'Payments': 'Date, Debt Name, Amount Paid, Notes',
    'Payoff Summary': 'Debt Name, Total Paid, Balance Left', 'Invoices': 'Invoice Number, Client, Issue Date, Due Date, Amount, Status',
    'Overdue Invoices': 'Invoice Number, Client, Due Date, Amount', 'Client Summary': 'Client, Total Billed, Total Paid',
    'Inventory': 'Item, Quantity, Unit Cost, Reorder Level', 'Orders': 'Order Date, Customer, Item, Quantity, Order Total, Status',
    'Semester Planner': 'Course, Start Date, End Date, Notes', 'Textbook List': 'Textbook, Course, Store, Price, Rental Status',
    'Budget Tracker': 'Date, Item, Category, Amount', 'Seasonal Maintenance': 'Task, Season, Due Date, Estimated Cost, Status',
    'Expense Tracker': 'Date, Item, Category, Amount, Notes', 'Scheduled Calendar': 'Date, Task, Notes',
    'Supplies Tracker': 'Date, Item, Store, Cost, Notes', 'Subscriptions': 'Subscription, Renewal Date, Monthly Cost, Status',
    'Calendar': 'Date, Subscription, Amount', 'Vendor List': 'Vendor, Service, Deposit Paid, Balance Due, Due Date',
    'Equipment': 'Item, Category, Purchase Date, Price', 'Categories': 'Category, Budget, Notes', 'Summary': 'Category, Total Spent',
    'Rent': 'Month, Rent Due, Amount Paid, Status', 'Income Log': 'Date, Client, Project, Amount, Notes'}


def draft(row):
    _aid, _folder, name, buyer, files, _title, _text, _shown = row
    tabs = [t for t in next(iter(files.values())) if t in COLUMNS]
    inside = ' '.join(f'Tab {n} {tab} (Columns: {COLUMNS[tab]}).' for n, tab in enumerate(tabs, 1))
    return (f'PRODUCT NAME: {name}\nPRODUCT TITLE: {name}\nBUYER: {buyer}\nPROBLEM: Records are spread over many places.\n'
            f"WHAT'S INSIDE: {inside}\nDESCRIPTION: {name}. A workbook to keep these records in one place.\n")


class Shop:
    """The store in memory: products keep one file; every write is counted."""
    def __init__(self):
        self.products, self.writes = {}, []

    def get_product(self, pid):
        return json.loads(json.dumps(self.products[pid]))

    def replace_files(self, pid, path, name):
        self.writes.append(pid)
        self.products[pid]['files'] = [{'id': f'f{len(self.writes)}', 'name': name, 'size': Path(path).stat().st_size}]
        return self.get_product(pid)


def setup(root, wanted=LIVE):
    """The robot's database, product folders and store as they are before the rebuild."""
    import guardrails
    import gumroad_autolist as auto
    import gumroad_bundles
    import p2_live25
    import product_builder as pb
    import product_pipeline as pipeline
    import tg_listed
    db, products, shop = str(root / 'robot.db'), root / 'products', Shop()
    products.mkdir()
    guardrails.connect(db).close()
    for row in p2_live25.ROWS:
        aid, folder, name = row[:3]
        if aid not in wanted:
            continue
        title, text = '[Budget Sheets Agent] ' + name.lower(), draft(row)
        with guardrails.connect(db) as conn:
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'public_draft',?,?,'approved')", (aid, title, text))
        spec, why = pb.fallback_spec(pb.niche_for_draft(title, text), text)
        if spec is None:
            raise ValueError(f'#{aid}: {why}')
        named = [pb._norm_sheet(sheet) for sheet in pb._draft_sheets(text)]
        with mock.patch.object(pb, '_deeper', return_value=None):          # the simple workbook of 2026
            pb.build_product(dict(spec, kind='sheets', sheets=named), aid, str(products), folder_name=folder)
            pb._record(db, aid, 'built', folder)
            pack = pipeline.prepare_upload(folder, str(products))
        pid, link = f'p{aid}', f'https://example.gumroad.com/l/pack-{aid}'
        shop.products[pid] = dict(id=pid, name=name, description='<p>Live text</p>', price=100, currency='usd', published=True,
                                  short_url=link, files=[dict(id='f0', name='product.zip', size=(pack / 'product.zip').stat().st_size)])
        with auto.connect(db) as conn:
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-12-10','listed',?,?,'paid',?)", (aid, pid, link, name))
        (pack / 'listing-profile.private.json').write_text(json.dumps({'price_cents': 100 + aid, 'currency': 'usd'}))
        tg_listed.set_listed(aid, link, db)
    for aid, (slug, _label, members) in BUNDLES.items():
        if not set(members) <= set(wanted):
            continue
        pid, link = f'p{aid}', f'https://example.gumroad.com/l/pack-{aid}'
        with auto.connect(db) as conn:
            gumroad_bundles.schema(conn)
            conn.execute("INSERT INTO approvals(id,kind,title,payload,status) VALUES(?,'bundle','Bundle','{}','approved')", (aid,))
            conn.execute('INSERT INTO gumroad_bundles(buyer,aid,members,parts_cents,advice_cents,url) VALUES(?,?,?,2,1,?)',
                         (slug, aid, json.dumps(members), link))
            conn.execute("INSERT INTO gumroad_attempts VALUES(?,1,'2026-12-10','listed',?,?,'paid','Bundle')", (aid, pid, link))
        shop.products[pid] = dict(id=pid, name='Bundle', description='<p>Live text</p>', price=100, currency='usd', published=True,
                                  short_url=link, files=[dict(id='f0', name='product.zip', size=10)])
    return db, products, shop


def days(db, products, shop, count=14, start=dt.datetime(2027, 1, 4, 9, tzinfo=dt.timezone.utc), log=print):
    import file_upgrade
    import gumroad_autolist as auto
    import listing_repairs
    import live_rebuild
    import product_pipeline as pipeline
    auto.put(file_upgrade.SWITCH, True, db)
    out = []
    with mock.patch.object(pipeline, '_allowed', return_value=True), mock.patch.object(listing_repairs, 'allowed', return_value=True), \
            mock.patch.dict(os.environ, {'CHILLI_PRODUCTS_DIR': str(products), 'CHILLI_TEST': '1'}):
        for number in range(count):
            now = start + dt.timedelta(days=number)
            began = time.monotonic()
            built = live_rebuild.run_daily(db, products, now)
            sent = file_upgrade.run(db, products, now, shop)
            out.append((number + 1, built, sent))
            if built or sent:
                log(f"day {number + 1}: built {[(r['id'], r['state'], r['reason']) for r in built]} sent {sent} "
                    f'{time.monotonic() - began:.0f}s', flush=True)
    return out


def main(argv=None):
    wanted = tuple(int(a) for a in (sys.argv[1:] if argv is None else argv)) or LIVE
    from tools import depth_report
    with tempfile.TemporaryDirectory() as temp:
        db, products, shop = setup(Path(temp), wanted)
        import depth_gate
        zips = {aid: next((products / 'upload').glob(f'{aid}-*')) / 'product.zip' for aid in wanted}
        before = {aid: depth_report.measure(z) for aid, z in zips.items()}
        old = {aid: before[aid]['tabs'] for aid in wanted}
        days(db, products, shop)
        for aid, archive in zips.items():
            now, was = depth_report.measure(archive), before[aid]
            print(f"#{aid}: tabs {was['tab_count']} -> {now['tab_count']}, formulas {was['formulas']} -> {now['formulas']}, "
                  f"{archive.stat().st_size // 1024} KB, uploads {shop.writes.count(f'p{aid}')}, "
                  f"missing tabs {[t for t in old[aid] if t not in now['tabs']]}, gate {depth_gate.reasons(now) or 'ok'}")
        for aid in BUNDLES:
            made = list((products / 'bundles').glob(f'{aid}-*/product.zip'))
            print(f"bundle #{aid}: uploads {shop.writes.count(f'p{aid}')}, size matches "
                  f"{bool(made) and shop.products.get(f'p{aid}', {}).get('files', [{}])[0].get('size') == made[0].stat().st_size}")
        import file_upgrade
        print('bundles that could not be made again:', file_upgrade.auto.get(file_upgrade.STUCK, {}, db))
        print('open or held:', [(r['aid'], r['state'], r['reason']) for r in file_upgrade.receipts(db) if r['state'] != 'done'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
