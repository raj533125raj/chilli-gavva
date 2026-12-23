"""Small-business order and profit workbook: orders, stock, customers, expenses and a monthly profit that adds itself up.

The engine is deep_sheets; this file says what a small shop needs on top: cancelled orders never count, stock goes down
with every order, each customer shows orders, total and last order, and profit is sales minus order costs minus expenses.
"""
from __future__ import annotations

import money_sheets as ms

FORMAT = "biz_sheets"
KEYWORDS = [
    "order tracker spreadsheet",
    "inventory spreadsheet",
    "small business spreadsheet",
    "profit calculator sheet",
    "etsy shop tracker",
    "bakery order spreadsheet",
]
DEFAULT_TITLE = "Small Business Order & Profit Workbook"
CANCELLED = "Cancelled"
STATUSES = ["New", "In progress", "Ready", "Sent", "Done", CANCELLED]
EXPENSES = ["Materials", "Packaging", "Shipping", "Shop fees", "Marketing", "Tools", "Rent", "Other"]


def normalize_spec(spec):
    if spec is None:
        spec = {}
    if not isinstance(spec, dict):
        raise ValueError("spec must be a dictionary")
    title = " ".join(str(spec.get("title") or DEFAULT_TITLE).split())
    business = " ".join(str(spec.get("business") or "My Small Business").split())
    return {"title": title or DEFAULT_TITLE, "business": business or "My Small Business"}


def _draft(norm):
    def column(name, kind="text", options=()):
        return {"name": name, "type": kind, "options": list(options)}
    tabs = {
        "Orders": [column("Order Date", "date"), column("Customer"), column("Item"), column("Quantity", "number"),
                   column("Status", options=STATUSES), column("Sales", "money"), column("Cost", "money")],
        "Inventory": [column("Item"), column("Opening Stock", "number"), column("Added", "number"), column("Used", "number"),
                      column("Reorder Level", "number")],
        "Customers": [column("Customer"), column("Email"), column("Phone"), column("First Order", "date"), column("Notes")],
        "Expenses": [column("Date", "date"), column("Category", options=EXPENSES), column("Description"), column("Amount", "money")],
        "Monthly Summary": [column("Month"), column("Orders", "number"), column("Sales", "money"), column("Costs", "money"),
                            column("Profit", "money")],
    }
    return {"name": norm["title"], "short_name": FORMAT, "kind": "sheets", "niche": "Budget Sheets Agent",
            "listing": {"title": norm["title"], "buyer": "small shop owners who take orders and buy materials"},
            "instructions": ["Type the customer on Customers and the item on Inventory first; Orders then offers both in a menu.",
                             "Set a cancelled order to Cancelled. It stays in your list but leaves every total.",
                             "For a refund, add a row with the refund date and a negative amount in Sales."],
            "sheets": [{"name": n, "columns": c, "rows": []} for n, c in tabs.items()]}


def _rules(book):
    """What a shop needs and a general workbook cannot know."""
    import deep_sheets as deep
    import sheet_presets
    tabs = {t.name: t for t in book["tabs"]}
    orders, stock, people, costs, months = (tabs[n] for n in ("Orders", "Inventory", "Customers", "Expenses", "Monthly Summary"))
    by = lambda tab, name: next(c for c in tab.columns if c.name == name)
    span = lambda tab, name: tab.range(by(tab, name))
    valid = f'{span(orders, "Status")},"<>{CANCELLED}"'
    book["preset"] = dict(sheet_presets.PRESETS["orders"], questions=[("What is the profit this month?", "left_month"),
                                                                  ("How many items must I buy again?", "low")])
    book["preset"]["words"] = {r"^description$": ["Wax blocks", "Packing tape", "Courier pick-up", "Listing fees", "Flyer print", "Clay bags", "Cutter blades", "Stall for a day"],
                               **book["preset"]["words"]}
    book["net"] = "Profit"
    by(orders, "Status").help = f'Choose from the menu. "{CANCELLED}" leaves the row out of every total: keep that word.'
    by(orders, "Cost").help = "What this order costs you: material, packaging, postage."
    by(stock, "Used").help = "Broken, lost or used by yourself. Orders are taken off by themselves."

    def add(tab, name, kind, formula, help_line, tag="", at=None):
        column = deep.Column(name, "calc", kind, formula, help=help_line, added=True)
        tab.columns.insert(len(tab.columns) if at is None else at, column)
        tab.made[tag or name.lower()] = column
        return column

    def drop(tab):                                   # the general calculated columns make room for the shop rules
        tab.columns[:] = [c for c in tab.columns if not c.added]
        tab.made, tab.conditions = {}, [c for c in tab.conditions if c[0].startswith("A2:")]
    for tab in (orders, stock, people):
        drop(tab)
    at = lambda tab, name, r: tab.at(by(tab, name), r)
    add(orders, "Order Profit", ms.MONEY, lambda r: f'IF({at(orders, "Order Date", r)}="","",IF({at(orders, "Status", r)}="{CANCELLED}",0,'
        f'N({at(orders, "Sales", r)})-N({at(orders, "Cost", r)})))', "Sales minus cost of this order. A cancelled order counts as zero.", "net")
    orders.conditions += [("H2:H301", "AND(ISNUMBER(H2),H2<0)", 0), ("A2:I301", f'$E2="{CANCELLED}"', 1)]
    once = lambda tab, r, formula: deep._once(tab, r, formula)
    sold = lambda r: f'SUMIFS({span(orders, "Quantity")},{span(orders, "Item")},$A{r},{valid})'
    add(stock, "Stock Left", ms.WHOLE, lambda r: once(stock, r, f"N(B{r})+N(C{r})-N(D{r})-{sold(r)}"),
        "Opening stock plus added, minus used, minus everything ordered.", "stock_now")
    add(stock, "Low Stock?", ms.TEXT, lambda r: f'IF($A{r}="","",IF(AND(N(E{r})>0,N(F{r})<=N(E{r})),"BUY AGAIN",""))',
        "Says BUY AGAIN at or under your reorder level.", "low")
    stock.conditions.append(("G2:G301", 'G2="BUY AGAIN"', 0))
    whose = f'{span(orders, "Customer")},$A{{r}},{valid}'
    add(people, "Orders", ms.WHOLE, lambda r: once(people, r, f"COUNTIFS({whose.format(r=r)})"), "Counts this customer's orders, without cancelled ones.")
    add(people, "Orders Total", ms.MONEY, lambda r: once(people, r, f'SUMIFS({span(orders, "Sales")},{whose.format(r=r)})'),
        "Adds up Sales of this customer.")
    # The latest date without array formulas: Orders marks each customer's newest order, Customers reads the mark.
    newest = add(orders, "Latest?", ms.TEXT, lambda r: f'IF(OR(NOT(ISNUMBER(A{r})),B{r}="",E{r}="{CANCELLED}"),"",IF(COUNTIFS('
        f'{span(orders, "Customer")},B{r},{span(orders, "Order Date")},">"&A{r},{valid})=0,"Latest",""))', "Marks the newest order of each customer.")
    marked = lambda r: f'{span(orders, "Customer")},$A{r},{orders.range(newest)},"Latest"'
    add(people, "Last Order", ms.DATE, lambda r: f'IF($A{r}="","",IF(COUNTIFS({marked(r)})=0,"",SUMIFS({span(orders, "Order Date")},{marked(r)})'
        f'/COUNTIFS({marked(r)})))', "The newest order date of this customer.")

    import datetime as dt
    price = {"Cedar candle": 18, "Fern print": 24, "Canvas tote": 32, "Speckled mug": 28, "Linen pouch": 15, "Gift box": 45}
    by(orders, "Quantity").sample = lambda k, row, year: 1 + (k * 7) % 4
    by(orders, "Sales").sample = lambda k, row, year: row["Quantity"] * price.get(row["Item"], 20)
    by(orders, "Cost").sample = lambda k, row, year: round(row["Sales"] * (.28 + .03 * (k % 4)), 2)
    by(costs, "Amount").sample = lambda k, row, year: 6 + (k * 11) % 23
    by(stock, "Opening Stock").sample = lambda k, row, year: 30 + (k * 9) % 25
    by(stock, "Added").sample = lambda k, row, year: (k % 3) * 10
    by(stock, "Used").sample = lambda k, row, year: k % 2
    by(stock, "Reorder Level").sample = lambda k, row, year: 40 if k == 1 else 10
    by(people, "First Order").sample = lambda k, row, year: dt.date(year - 1, 9 + k % 4, 3 + 2 * k)
    by(people, "Phone").sample = lambda k, row, year: f"555-01{10 + k}"

    class Shop(deep.Measure):
        def criteria(self, *pairs):
            return super().criteria(*pairs, (span(orders, "Status"), f'"<>{CANCELLED}"'))
    date = by(orders, "Order Date")
    sales, spent = Shop(orders, by(orders, "Sales"), date, {"sale"}), Shop(orders, by(orders, "Cost"), date, {"cost"})
    out = deep.Measure(costs, by(costs, "Amount"), by(costs, "Date"), {"expens"})
    sales.label, spent.label, out.label = "Sales", "Order costs", "Expenses"
    book["measures"] = [sales, spent, out]
    month = lambda r: (f"$A{r}", f"EDATE($A{r},1)")
    count = Shop(orders, None, date, set())
    formulas = {"Orders": (ms.WHOLE, lambda r: count.between(*month(r)), "Counts the orders of the month, without cancelled ones."),
                "Sales": (ms.MONEY, lambda r: sales.between(*month(r)), "Adds up Sales of the Orders tab."),
                "Costs": (ms.MONEY, lambda r: spent.between(*month(r)) + "+" + out.between(*month(r)), "Order costs plus the Expenses tab."),
                "Profit": (ms.MONEY, lambda r: f"C{r}-D{r}", "Sales minus costs.")}
    months.columns[:] = months.columns[:5]
    for column in months.columns:
        if column.name == "Month":
            column.kind, column.formula, column.role = ms.MONTH, (lambda r: f"EDATE({deep.START},{r - 2})"), "calc"
            column.total, column.help = (lambda r: '"Whole year"'), "The twelve months of the year on the Settings tab."
            continue
        column.kind, column.formula, column.help = formulas[column.name]
        column.role, column.words, column.source = "calc", None, None
        column.total = lambda r, c=column: f"SUM({months.at(c, 2)}:{months.at(c, r - 1)})"
    months.kind, months.rows, months.conditions = "month", 13, [("E2:E14", "AND(ISNUMBER(E2),E2<0)", 0)]


def design(spec=None, today=None):
    """(plan, engine design) of the workbook."""
    import deep_sheets
    norm = normalize_spec(spec)
    book, made = deep_sheets.design(dict(_draft(norm), **{k: spec[k] for k in ('theme', 'niche') if (spec or {}).get(k)}), today, _rules)
    made.update(
        format=FORMAT, base=FORMAT, files_only=False, printable=False, title=norm["title"], band="SMALL BUSINESS WORKBOOK",
        tagline="Orders, stock, customers, expenses and monthly profit in one workbook",
        previews=[{"tab": "Orders", "caption": "Orders with status and profit"},
                  {"tab": "Inventory", "caption": "Stock left and what to buy again"},
                  {"tab": "Monthly Summary", "caption": "Sales, costs and profit by month"}],
        features=["Stock goes down with every order; BUY AGAIN shows at your reorder level",
                  "Each customer shows number of orders, total and last order date",
                  "Profit by month: sales minus order costs minus expenses",
                  "Cancelled orders stay in the list and leave every total",
                  "Dashboard with month choice, two charts and your top 5"])
    made["shots"] = lambda path: _shots(path, book)
    return book, made


def _shots(path, book):
    import sheet_picture
    filled = sheet_picture.filled(path, book)
    return {name: sheet_picture.render(filled, name, rows=rows, scale=1.5)
            for name, rows in (("Dashboard", 31), ("Orders", 26), ("Inventory", 16), ("Monthly Summary", 15))}


def build(spec, out_dir):
    if not ms.HAS_PILLOW:
        raise RuntimeError("Pillow is required for biz_sheets previews")
    return ms.build(design(spec)[1], out_dir, spec=spec)
