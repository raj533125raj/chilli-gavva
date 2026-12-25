"""app_specs_more.py: seven more offline apps (endless list): shopping, home inventory, wedding seating, class register, time sheet,
subscriptions, rent. Same shape as app_specs.py; app_shop_more.py holds their words for the shop.
"""
from app_specs import F, _list

SHOPPING = dict(
    key="shopping-list", title="Shopping List", accent="#2d6a3f", buyer="families who shop once or twice a week",
    welcome="Write what you need, tick it in the shop, and take the ticked things away with one press. The app remembers every thing, so next week you only press its name.",
    limits={"things": 25},
    lists=[_list("things", "Thing", "Things", "name", sort="name", filter="aisle", fields=[
        F("name", "Thing", need=True, show=True, wide=True), F("much", "How much", show=True), F("aisle", "Where it stands", "choice", options=["Fruit and vegetables", "Bread", "Cold shelf", "Dry goods", "Drinks", "Frozen", "Bath and cleaning", "Other"], start="Other", show=True),
        F("shop", "Shop", show=True, suggest="things"), F("on", "On the list now", "check", start=True, show=True), F("got", "In the basket", "check"), F("often", "Often needed", "check", show=True, help="Then it waits as a button below the list."), F("last", "Bought last on", "date", show=True), F("note", "Note: brand, size, who wants it", "long")])],
    pages=[dict(key="list", title="List", kind="check", list="things", by="aisle", pick="shop"), dict(key="things", title="All things", kind="table", list="things"),
           dict(key="shops", title="By shop", kind="groups", list="things", by=["shop", "aisle"], cols=["name", "much", "aisle"], only=dict(k="on", v=[True]), none="Any shop")],
    example=dict(lists=dict(things=[
        dict(name="Apples", much="1 kg", aisle="Fruit and vegetables", shop="Market", on=True, got=False, often=True), dict(name="Carrots", much="1 bag", aisle="Fruit and vegetables", shop="Market", on=True, got=True), dict(name="Lettuce", much="1", aisle="Fruit and vegetables", shop="Market", on=True, got=False),
        dict(name="Bread, dark", much="1", aisle="Bread", shop="Corner shop", on=True, got=False, often=True), dict(name="Milk", much="2 l", aisle="Cold shelf", shop="Corner shop", on=True, got=True, often=True), dict(name="Butter", much="1", aisle="Cold shelf", shop="Corner shop", on=True, got=False), dict(name="Eggs", much="10", aisle="Cold shelf", shop="Market", on=True, got=False),
        dict(name="Rice", much="1 kg", aisle="Dry goods", shop="Corner shop", on=True, got=False), dict(name="Oats", much="", aisle="Dry goods", shop="Corner shop", on=False, often=True, last="@-9"), dict(name="Water", much="6", aisle="Drinks", shop="Corner shop", on=True, got=False), dict(name="Peas", much="1", aisle="Frozen", shop="Corner shop", on=True, got=False),
        dict(name="Soap", much="2", aisle="Bath and cleaning", shop="Drug store", on=True, got=False), dict(name="Paper towels", much="", aisle="Bath and cleaning", shop="Drug store", on=False, often=True, last="@-16"), dict(name="Batteries AA", much="4", aisle="Other", shop="Drug store", on=True, got=False), dict(name="Coffee", much="", aisle="Dry goods", shop="Corner shop", on=False, often=True, last="@-9"), dict(name="Bananas", much="", aisle="Fruit and vegetables", shop="Market", on=False, often=True, last="@-5")])),
    words=["shopping list app", "grocery list"])

INVENTORY = dict(
    key="home-inventory", title="Home Inventory", accent="#41557f", money=True, buyer="homeowners and renters",
    welcome="Go through one room at a time and write what stands there. At the end you have a list with prices, serial numbers and warranty dates that you can print.",
    limits={"things": 20},
    lists=[_list("things", "Thing", "Things", "name", sort="room", filter="room", copy=True, done=dict(k="state", **{"is": ["Sold or given away"]}), fields=[
        F("name", "Thing", need=True, show=True, wide=True), F("room", "Room", "ref", list="rooms", show=True), F("kind", "Kind", "choice", options=["Furniture", "Kitchen", "Electronics", "Tools", "Clothes, jewellery", "Sport", "Art, books, music", "Other"], start="Other"),
        F("price", "Price then", "money", show=True, sum=True), F("bought", "Bought on", "date", show=True), F("until", "Warranty until", "date", show=True), F("maker", "Maker and model"), F("serial", "Serial number"), F("shop", "Bought at", suggest="things"),
        F("receipt", "Receipt is in", suggest="things"), F("state", "Now", "choice", options=["In use", "Stored", "Lent", "Sold or given away"], start="In use"), F("note", "Note: photo number, who has it", "long")]),
        _list("rooms", "Room", "Rooms", "name", [F("name", "Room", need=True, show=True), F("note", "Note", "long", show=True)])],
    pages=[dict(key="groups", title="By room", kind="groups", list="things", by=["room", "kind"], cols=["name", "maker", "serial", "bought", "price"], only=dict(k="state", v=["In use", "Stored", "Lent", ""]), none="No room yet"),
           dict(key="things", title="All things", kind="table", list="things"),
           dict(key="today", title="Warranty", kind="today", days=90, rules=[dict(list="things", date="until", title="Warranty ends", soon=True, lines=["room", "shop", "receipt"], only=dict(k="state", v=["In use", "Stored", "Lent"]))],
                facts=[dict(label="Things at home", list="things", only=dict(k="state", v=["In use", "Stored", "Lent"])), dict(label="What they cost then", list="things", only=dict(k="state", v=["In use", "Stored", "Lent"]), sum="price"), dict(label="Lent to somebody", list="things", only=dict(k="state", v=["Lent"]))],
                add=["things"], calm="No warranty ends in the next 90 days."),
           dict(key="rooms", title="Rooms", kind="table", list="rooms")],
    example=dict(lists=dict(rooms=[dict(id="r1", name="Kitchen", note=""), dict(id="r2", name="Living room", note=""), dict(id="r3", name="Cellar", note="Key hangs by the door")],
        things=[dict(name="Fridge", room="r1", kind="Kitchen", price=64900, bought="@-900", until="@-170", maker="Nordlys 300", serial="NL300-48812", shop="House of Kitchens", receipt="Blue folder", state="In use"),
                dict(name="Coffee machine", room="r1", kind="Kitchen", price=21900, bought="@-700", until="@30", maker="Barista Duo", serial="BD-20417", shop="House of Kitchens", receipt="Blue folder", state="In use"),
                dict(name="Table with six chairs", room="r1", kind="Furniture", price=89000, bought="@-1500", maker="Oak, by a carpenter", shop="Lund Joinery", receipt="Blue folder", state="In use"),
                dict(name="Television", room="r2", kind="Electronics", price=54900, bought="@-400", until="@330", maker="Vista 50", serial="V50-7781-C", shop="Sound and Picture", receipt="E-mail", state="In use"),
                dict(name="Sofa", room="r2", kind="Furniture", price=119000, bought="@-1100", shop="Sofa Barn", receipt="Blue folder", state="In use"), dict(name="Guitar", room="r2", kind="Art, books, music", price=38000, bought="@-2100", maker="Luthier Marsh, no. 214", serial="214", receipt="", state="In use", note="Photo 12"),
                dict(name="Drill", room="r3", kind="Tools", price=12900, bought="@-650", until="@80", maker="Hammerfest 18", serial="H18-3390", shop="Tool Corner", receipt="Blue folder", state="Lent", note="With Ben since spring"), dict(name="Bicycle, green", room="r3", kind="Sport", price=69000, bought="@-820", maker="Fjord City", serial="FC-55120", shop="Bike Yard", receipt="Blue folder", state="Stored")])),
    words=["home inventory list", "warranty tracker"])

SEATING = dict(
    key="seating-plan", title="Wedding Seating Plan", accent="#8a3f5c", buyer="couples who plan their wedding tables",
    welcome="Write your guests and your tables. Then drag every guest to a table, or choose the table from the list on the card. The page counts the seats and says when a table is too full.",
    limits={"guests": 20},
    lists=[_list("guests", "Guest", "Guests", "name", sort="name", filter="answer", copy=True, fields=[
        F("name", "Name", need=True, show=True), F("people", "How many people", "number", start=1, show=True, help="2 for a couple that sits together"), F("answer", "Answer", "choice", options=["Yes", "Open", "No"], start="Open", show=True), F("group", "Belongs to", show=True, suggest="guests", help="Family of Ana, friends from school"),
        F("table", "Table", "ref", list="tables", show=True), F("eats", "Food wishes", show=True, suggest="guests"), F("child", "Needs a child seat", "check"), F("contact", "Phone or e-mail"), F("note", "Sits well next to, better not next to", "long")]),
        _list("tables", "Table", "Tables", "name", [F("name", "Table", start="next", need=True, show=True), F("seats", "Seats", "number", start=8, need=True, show=True), F("note", "Place in the room", show=True, wide=True)])],
    pages=[dict(key="seats", title="Tables", kind="seats"), dict(key="guests", title="Guests", kind="table", list="guests"),
           dict(key="door", title="Lists to print", kind="groups", list="guests", by=["table", "eats", "group"], cols=["name", "people", "eats", "answer"], only=dict(k="answer", v=["Yes", "Open"]), none="No seat yet"), dict(key="tables", title="All tables", kind="table", list="tables")],
    example=dict(lists=dict(tables=[dict(id="t1", name="Table 1", seats=8, note="Next to the couple"), dict(id="t2", name="Table 2", seats=8, note="By the window"), dict(id="t3", name="Table 3", seats=6, note="Near the door, good for families")],
        guests=[dict(name="Rosa and Karl Lind", people=2, answer="Yes", group="Family of Ana", table="t1", eats=""), dict(name="Grandma Ilse", people=1, answer="Yes", group="Family of Ana", table="t1", eats="Soft food"), dict(name="Per Holm", people=1, answer="Yes", group="Family of Jon", table="t1", eats=""), dict(name="Siri and Olav Holm", people=2, answer="Yes", group="Family of Jon", table="t1", eats="No fish"),
                dict(name="Mia Brandt", people=1, answer="Yes", group="Friends from school", table="t2", eats="Vegetarian"), dict(name="Tom and Lea", people=2, answer="Yes", group="Friends from school", table="t2", eats=""), dict(name="Ben Okafor", people=1, answer="Open", group="Friends from school", table="t2", eats=""),
                dict(name="The Haas family", people=5, answer="Yes", group="Neighbours", table="t3", eats="One nut allergy", child=True), dict(name="Nora and Finn", people=2, answer="Yes", group="Work", table="t3", eats=""), dict(name="Uncle Ravi", people=1, answer="Open", group="Family of Jon", table="", eats="Vegetarian"), dict(name="Eva Moreau", people=1, answer="Yes", group="Work", table="", eats=""), dict(name="Lars Dahl", people=1, answer="No", group="Work", table="", eats="")])),
    words=["wedding seating chart", "guest list tracker"])

REGISTER = dict(
    key="class-register", title="Class Register", accent="#1f6470", buyer="teachers and course leaders",
    welcome="Write your groups and the names. Each morning press All are here, then change only the ones who are missing. The page counts the days of the month and of the year.",
    limits={"pupils": 12},
    lists=[_list("pupils", "Name", "Names", "name", sort="name", filter="group", copy=True, fields=[F("name", "Name", need=True, show=True), F("group", "Group", "ref", list="groups", show=True), F("birthday", "Birthday", "date", show=True), F("contact", "Who to call", show=True), F("needs", "Good to know", "long")]),
           _list("groups", "Group", "Groups", "name", [F("name", "Group", need=True, show=True), F("room", "Room", show=True), F("days", "Days and times", show=True)]),
           _list("notes", "Note", "Notes", "what", sort="date", down=True, filter="pupil", done=dict(k="done"), fields=[F("date", "Date", "date", start="today", need=True, show=True), F("pupil", "Name", "ref", list="pupils", show=True), F("what", "What", need=True, show=True, wide=True), F("next", "Ask again on", "date", show=True, due=True), F("done", "Done", "check", show=True)])],
    pages=[dict(key="days", title="Register", kind="grid", list="pupils", marks=["✓", "A", "L", "E"], pick="group", year=True, all="All are here", legend="Press a box: ✓ here, A away, L late, E excused, then empty again.", empty="Add the first name, or look at the example."),
           dict(key="today", title="Ask again", kind="today", days=14, rules=[dict(list="notes", date="next", title="Notes", lines=["pupil"])], facts=[dict(label="Names", list="pupils"), dict(label="Open notes", list="notes", only=dict(k="done", v=[False, ""]))], add=["notes"], calm="No note is waiting."),
           dict(key="notes", title="Notes", kind="table", list="notes"), dict(key="pupils", title="Names", kind="table", list="pupils"), dict(key="groups", title="Groups", kind="table", list="groups")],
    example=dict(workdays=True, lists=dict(groups=[dict(id="k1", name="Class 4b", room="12", days="Monday to Friday"), dict(id="k2", name="Choir", room="Hall", days="Wednesday 14:00")],
        pupils=[dict(id=f"p{n}", name=name, group=group, contact=contact) for n, (name, group, contact) in enumerate((("Ada Berg", "k1", "Mother, at work until 15:00"), ("Bilal Aziz", "k1", ""), ("Clara Voss", "k1", "Grandfather"), ("David Lund", "k1", ""), ("Emma Roy", "k1", ""), ("Felix Hart", "k1", "Father"), ("Greta Moss", "k2", ""), ("Hugo Lang", "k2", "")), 1)],
        notes=[dict(date="@-3", pupil="p3", what="Forgot the form for the trip", next="@0", done=False), dict(date="@-6", pupil="p6", what="New glasses, sits in front", next="", done=True), dict(date="@-1", pupil="p2", what="Would like to read aloud", next="@4", done=False)]),
        ticks=dict(pupils={f"p{n}": [([-d, mark] if mark else -d) for d in range(0, 12) for mark in [away.get(d, "")]] for n, away in enumerate(({}, {2: "L"}, {4: "A", 5: "A"}, {}, {1: "E"}, {7: "L"}, {}, {3: "A"}), 1)})),
    words=["attendance register", "class attendance"])

TIMES = dict(
    key="time-sheet", title="Time Sheet with Clock", accent="#4a4f8a", money=True, buyer="freelancers and employees who write down their hours",
    welcome="Press Start when you begin and Stop when you are done. Or write earlier work by hand. The week shows your hours, and the lists show them for each client.",
    limits={"work": 20},
    lists=[_list("work", "Piece of work", "Pieces of work", "what", sort="date", down=True, filter="client", copy=True, fields=[
        F("what", "What", show=True, suggest="work", wide=True), F("date", "Date", "date", start="today", need=True, show=True), F("client", "Client", "ref", list="clients", show=True), F("from", "From", "time", need=True, show=True), F("to", "To", "time", show=True, help="Leave it empty while you work."),
        F("pause", "Break in minutes", "number"), F("hours", "Hours", "hours", show=True, sum=True), F("earned", "Earned", "earned", show=True, sum=True), F("billed", "On a bill", "check", show=True), F("note", "Note", "long")]),
        _list("clients", "Client", "Clients", "name", [F("name", "Client or project", need=True, show=True), F("rate", "Price of one hour", "money", show=True), F("note", "Note", "long")])],
    pages=[dict(key="week", title="Clock and week", kind="clock"), dict(key="work", title="All hours", kind="table", list="work"), dict(key="open", title="For a bill", kind="groups", list="work", by=["client"], cols=["what", "date", "from", "to", "hours", "earned"], only=dict(k="billed", v=[False, ""]), none="No client"),
           dict(key="months", title="Months", kind="months", list="work", date="date", cols=[dict(label="Hours", sum="hours"), dict(label="Earned", sum="earned")], group="client", groupTitle="Hours for each client"), dict(key="clients", title="Clients", kind="table", list="clients")],
    example=dict(lists=dict(clients=[dict(id="c1", name="Harbour Bakery", rate=4500), dict(id="c2", name="Mila Brandt", rate=5200), dict(id="c3", name="My own office", rate="")],
        work=[dict(**{"from": a}, to=b, pause=p, date=d, client=c, what=w, billed=x) for a, b, p, d, c, w, x in (
            ("08:30", "12:00", 15, "@0", "c1", "Menu card, second draft", False), ("13:00", "14:30", "", "@0", "c2", "Call and notes", False), ("09:00", "12:30", 20, "@-1", "c1", "Menu card, first draft", False), ("14:00", "17:15", 15, "@-1", "c2", "Website texts", False),
            ("08:45", "11:00", "", "@-2", "c3", "Bills and post", False), ("12:00", "16:30", 30, "@-2", "c2", "Website texts", False), ("09:00", "13:00", 15, "@-3", "c1", "Visit and photos", False), ("09:15", "12:00", "", "@-8", "c2", "Plan of the pages", True), ("13:00", "17:00", 20, "@-33", "c1", "First talk, sketches", True))])),
    words=["time tracker offline", "timesheet template"])

SUBS = dict(
    key="subscription-list", title="Subscription List", accent="#7d4a1e", money=True, buyer="families who pay for many small things",
    welcome="Write every subscription, insurance and club once, with its price and the next date. The app shows what they cost in a year and what is due next.",
    limits={"subs": 8},
    lists=[_list("subs", "Subscription", "Subscriptions", "name", sort="next", filter="state", done=dict(k="state", **{"is": ["Cancelled"]}), fields=[
        F("name", "Name", need=True, show=True, wide=True), F("price", "Price each time", "money", need=True, show=True), F("every", "How often", "choice", options=["Every month", "Every week", "Every 3 months", "Every 6 months", "Every year", "Every 2 years"], show=True), F("yearly", "In one year", "yearly", show=True, sum=True),
        F("next", "Next payment", "date", start="today", need=True, show=True, due=True), F("until", "Cancel before", "date", show=True, help="Read the contract; it says how many weeks before the end."), F("group", "Group", "choice", options=["Film and music", "Phone and internet", "Insurance", "Clubs and sport", "Papers and learning", "Software", "Home", "Other"], start="Other"),
        F("state", "Decision", "choice", options=["Keep", "Think about it", "Cancelled"], show=True), F("who", "Who uses it", suggest="subs"), F("how", "Paid from", suggest="subs"), F("note", "Customer number, address for the letter", "long")])],
    pages=[dict(key="today", title="Coming up", kind="today", days=30, rules=[dict(list="subs", date="until", title="Decide before", lines=["yearly", "who"]), dict(list="subs", date="next", title="Payments", lines=["price", "every", "how"], roll="Paid, set the next date")],
                facts=[dict(label="All in one year", list="subs", only=dict(k="state", v=["Keep", "Think about it"]), sum="yearly"), dict(label="In one month", list="subs", only=dict(k="state", v=["Keep", "Think about it"]), sum="yearly", per=12), dict(label="Think about it, in a year", list="subs", only=dict(k="state", v=["Think about it"]), sum="yearly"), dict(label="Cancelled, saved in a year", list="subs", only=dict(k="state", v=["Cancelled"]), sum="yearly")],
                add=["subs"], calm="Nothing is due in the next 30 days."),
           dict(key="subs", title="All subscriptions", kind="table", list="subs"), dict(key="groups", title="By group", kind="groups", list="subs", by=["group", "state", "every"], cols=["name", "price", "every", "yearly", "who"], only=dict(k="state", v=["Keep", "Think about it"]))],
    example=dict(lists=dict(subs=[dict(name="Film evening", price=1299, every="Every month", next="@4", group="Film and music", state="Keep", who="All", how="Card"), dict(name="Music for two", price=1499, every="Every month", next="@11", group="Film and music", state="Think about it", who="Ben", how="Card"), dict(name="Internet at home", price=3490, every="Every month", next="@1", until="@25", group="Phone and internet", state="Keep", who="All", how="Bank"),
        dict(name="House insurance", price=21800, every="Every year", next="@52", until="@21", group="Insurance", state="Think about it", who="All", how="Bank"), dict(name="Sports club", price=8400, every="Every 3 months", next="@17", group="Clubs and sport", state="Keep", who="Mia", how="Bank"), dict(name="Newspaper on Saturday", price=690, every="Every week", next="@2", group="Papers and learning", state="Think about it", who="Ana", how="Bank"),
        dict(name="Photo storage", price=2990, every="Every year", next="@140", group="Software", state="Keep", who="Ana", how="Card"), dict(name="Language course", price=1190, every="Every month", next="@20", group="Papers and learning", state="Cancelled", who="Ben", how="Card")])),
    words=["subscription tracker", "bill tracker"])

RENT = dict(
    key="rent-register", title="Rent Register", accent="#5a5a2b", money=True, buyer="small landlords with a few homes",
    welcome="Write each home with its rent and the day it is due. The year page shows a box for every month: paid, a part, late or open. Press a box to write the payment.",
    limits={"homes": 2, "pays": 24},
    lists=[_list("homes", "Home", "Homes", "name", [F("name", "Home", need=True, show=True), F("who", "Who lives there", show=True), F("rent", "Rent for one month", "money", need=True, show=True, sum=True), F("rent2", "New rent, if it changes", "money"), F("from2", "New rent from", "date", help="The months before keep the old rent."), F("day", "Due on day", "number", start=1, show=True), F("start", "Write rent from", "date", start="today", show=True, help="The first month this app should watch."), F("end", "Moves out on", "date", show=True),
              F("deposit", "Deposit", "money"), F("contact", "Phone and e-mail"), F("meters", "Meters and keys", "long"), F("note", "Note", "long")]),
           _list("pays", "Payment", "Payments", "date", sort="date", down=True, filter="home", copy=True, fields=[F("date", "Paid on", "date", start="today", need=True, show=True), F("home", "Home", "ref", list="homes", need=True, show=True), F("kind", "For", "choice", options=["Rent", "Extra costs", "Deposit", "Other"], show=True), F("month", "Month", "month", show=True), F("amount", "Amount", "money", need=True, show=True, sum=True), F("note", "Note", show=True)]),
           _list("jobs", "Repair", "Repairs", "what", sort="date", down=True, filter="home", done=dict(k="done"), fields=[F("what", "What", need=True, show=True, wide=True), F("home", "Home", "ref", list="homes", show=True), F("date", "Told on", "date", start="today", show=True), F("plan", "Planned for", "date", show=True, due=True), F("who", "Who does it", suggest="jobs", show=True), F("cost", "Cost", "money", show=True, sum=True), F("done", "Done", "check", show=True), F("note", "Note", "long")])],
    pages=[dict(key="year", title="Year", kind="rent"), dict(key="pays", title="Payments", kind="table", list="pays"), dict(key="today", title="Repairs", kind="today", days=30, rules=[dict(list="jobs", date="plan", title="Repairs", lines=["home", "who"])], facts=[dict(label="Open repairs", list="jobs", only=dict(k="done", v=[False, ""])), dict(label="Cost of all repairs", list="jobs", sum="cost")], add=["jobs"], calm="No repair is planned for the next 30 days."),
           dict(key="jobs", title="All repairs", kind="table", list="jobs"), dict(key="homes", title="Homes", kind="table", list="homes"), dict(key="months", title="Months", kind="months", list="pays", date="date", cols=[dict(label="All payments", sum="amount"), dict(label="How many", sum="count")], group="home", groupTitle="Payments for each home")],
    example=dict(lists=dict(homes=[dict(id="h1", name="Mill Lane 4, ground floor", who="Family Okafor", rent=78000, day=3, start="@m-5:1", deposit=156000), dict(id="h2", name="Mill Lane 4, first floor", who="Nora Dahl", rent=64000, day=1, start="@m-5:1", deposit=128000), dict(id="h3", name="Garage 2", who="Tom Reed", rent=6500, day=5, start="@m-3:1")],
        pays=[dict(date="@0" if n == 0 else f"@m{n}:{day}", home=home, kind="Rent", month=f"@m{n}:1", amount=40000 if (home, n) == ("h2", -1) else amount)
              for home, day, first, amount in (("h1", 3, -5, 78000), ("h2", 1, -5, 64000), ("h3", 5, -3, 6500)) for n in range(first, 1) if (home, n) != ("h2", 0)],
        jobs=[dict(what="Tap in the bathroom drips", home="h2", date="@-4", plan="@3", who="Lund Plumbing", cost="", done=False), dict(what="New lock, front door", home="h1", date="@-40", plan="@-35", who="Key Corner", cost=9800, done=True), dict(what="Gutter to clean", home="h1", date="@-12", plan="@19", who="Per", cost="", done=False)])),
    words=["rent tracker", "landlord ledger"])

MORE = {spec["key"]: spec for spec in (SHOPPING, INVENTORY, SEATING, REGISTER, TIMES, SUBS, RENT)}
