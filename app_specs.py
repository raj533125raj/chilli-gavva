"""app_specs.py: what each offline app holds and shows. app_kit.py makes one HTML file from a spec.

A field: (key, label, type, extras). Types: text long number money date time check choice ref lines total.
Example dates are "@3" = three days after the day the example is opened. Amounts are hundredths, without a currency.
"""


def F(k, label, type="text", **more):
    return dict(k=k, label=label, type=type, **more)


def _list(key, one, many, name, fields, **more):
    return dict(key=key, one=one, many=many, name=name, fields=fields, **more)


FOOT = "Works without internet and without an account. Your entries stay in this browser on this computer."

INVOICE = dict(
    key="invoice-desk", title="Invoice and Quote Desk", accent="#1f5f8b", money=True, buyer="freelancers and small shops", settings={"taxName": "Tax"},
    welcome="Write your clients once, then make a quote, turn it into an invoice with one press and print it or save it as a PDF.",
    limits={"docs": 5},
    lists=[
        _list("docs", "Quote or invoice", "Quotes and invoices", "number", sort="date", down=True, filter="status", copy=True, done=dict(k="status", **{"is": ["Paid", "Accepted", "Declined"]}), fields=[
            F("number", "Number", start="next", need=True, show=True), F("kind", "Kind", "choice", options=["Quote", "Invoice"], start="Invoice", show=True),
            F("client", "Client", "ref", list="clients", show=True), F("date", "Date", "date", start="today", need=True, show=True), F("due", "Pay by, or valid until", "date", start="today+14", due=True, show=True),
            F("status", "Status", "choice", options=["Draft", "Sent", "Accepted", "Paid", "Declined"], show=True), F("intro", "Text above the lines", "long"),
            F("lines", "Lines", "lines", items="items", need=True), F("off", "Discount in percent", "number"), F("tax", "Tax in percent", "number", help="Leave it empty if you charge no tax."),
            F("note", "Text below the lines", "long"), F("total", "Total", "total", show=True)]),
        _list("clients", "Client", "Clients", "name", [F("name", "Name", need=True, show=True), F("mail", "E-mail", show=True), F("phone", "Phone", show=True), F("address", "Address", "long"), F("note", "Note", "long")]),
        _list("items", "Thing I sell", "Things I sell", "name", [F("name", "Name", need=True, show=True, wide=True), F("price", "Price of one", "money", show=True), F("note", "Note", "long")]),
    ],
    pages=[
        dict(key="today", title="Today", kind="today", days=14, rules=[dict(list="docs", date="due", title="Open invoices and quotes", lines=["kind", "client", "status"], only=dict(k="status", v=["Sent"]))],
             facts=[dict(label="Invoices not paid yet", list="docs", only=[dict(k="status", v=["Sent"]), dict(k="kind", v=["Invoice"])], sum="total"), dict(label="Quotes waiting for a yes", list="docs", only=[dict(k="status", v=["Sent"]), dict(k="kind", v=["Quote"])], sum="total"), dict(label="Drafts", list="docs", only=dict(k="status", v=["Draft"]))], add=["docs", "clients"], calm="Nothing is late and nothing is due in the next two weeks."),
        dict(key="docs", title="Quotes and invoices", kind="table", list="docs"), dict(key="paper", title="Print", kind="paper", list="docs"),
        dict(key="clients", title="Clients", kind="table", list="clients"), dict(key="items", title="Things I sell", kind="table", list="items"),
        dict(key="months", title="Months", kind="months", list="docs", date="date", only=[dict(k="status", v=["Paid"]), dict(k="kind", v=["Invoice"])], cols=[dict(label="Paid invoices", sum="total"), dict(label="Number", sum="count")], group="client", groupTitle="By client"),
    ],
    example=dict(lists=dict(
        clients=[dict(id="c1", name="Harbour Bakery", mail="bakery@example.com", phone="", address="12 Quay Street\nOldport", note="Likes a call before a visit"), dict(id="c2", name="Mila Brandt", mail="mila@example.com", phone="", address="4 Hill Road\nOldport", note="")],
        items=[dict(name="Shop sign, painted", price=18000, note=""), dict(name="Hour of work", price=4500, note=""), dict(name="Menu card, design", price=9500, note="")],
        docs=[dict(number="2026-001", kind="Invoice", client="c1", date="@-30", due="@-16", status="Paid", lines=[dict(what="Menu card, design", qty=1, price=9500)], off="", tax="", intro="", note="Thank you!"),
              dict(number="2026-002", kind="Invoice", client="c2", date="@-20", due="@-6", status="Sent", lines=[dict(what="Hour of work", qty=3.5, price=4500)], off="", tax="", intro="", note=""),
              dict(number="Q-001", kind="Quote", client="c1", date="@-2", due="@12", status="Sent", lines=[dict(what="Shop sign, painted", qty=2, price=18000), dict(what="Hour of work", qty=2, price=4500)], off=5, tax="", intro="Two signs for the new shop window.", note="Ready three weeks after your yes.")])),
    words=["invoice maker offline", "quote template"])

BUDGET = dict(
    key="year-budget", title="Year Budget with Bank File", accent="#2b6a4a", money=True, buyer="households that want to see where the money went",
    welcome="Write your groups with a plan for one month. Then open the CSV file of your bank, or write lines by hand, and see plan and reality side by side.",
    limits={"moves": 60},
    lists=[
        _list("moves", "Line", "Lines", "text", sort="date", down=True, filter="group", fields=[F("date", "Date", "date", start="today", need=True, show=True), F("text", "What", need=True, show=True, suggest="moves"),
              F("amount", "Amount", "money", need=True, show=True, sum=True, help="Money that goes out has a minus: -12.50"), F("group", "Group", "ref", list="groups", show=True), F("note", "Note")]),
        _list("groups", "Group", "Groups", "name", sort="kind", fields=[F("name", "Name", need=True, show=True), F("kind", "Kind", "choice", options=["Income", "Fixed bills", "Changing costs", "Saving"], start="Changing costs", show=True), F("plan", "Plan for one month", "money", show=True)]),
    ],
    pages=[dict(key="month", title="Month", kind="budget"), dict(key="moves", title="All lines", kind="table", list="moves"), dict(key="year", title="Year", kind="year"), dict(key="groups", title="Groups", kind="table", list="groups")],
    example=dict(lists=dict(
        groups=[dict(id="g1", name="Pay", kind="Income", plan=240000), dict(id="g2", name="Rent", kind="Fixed bills", plan=82000), dict(id="g3", name="Phone and internet", kind="Fixed bills", plan=4500), dict(id="g4", name="Groceries", kind="Changing costs", plan=38000),
                dict(id="g5", name="Going out", kind="Changing costs", plan=9000), dict(id="g6", name="Holiday fund", kind="Saving", plan=15000)],
        moves=[dict(date="@0", text="Corner shop", amount=-2380, group="g4"), dict(date="@0", text="Holiday account", amount=-15000, group="g6"), dict(date="@0", text="Pay", amount=240000, group="g1"), dict(date="@0", text="Rent", amount=-82000, group="g2"),
               dict(date="@0", text="Pizza with Ben", amount=-3140, group="g5"), dict(date="@0", text="City library", amount=-600, group=""), dict(date="@-32", text="Corner shop", amount=-4120, group="g4"), dict(date="@-32", text="Pay", amount=240000, group="g1"), dict(date="@-33", text="Rent", amount=-82000, group="g2")])),
    words=["budget app offline", "bank csv import"])

WEEK = dict(
    key="week-board", title="Week and Habit Board", accent="#6a4a8c", buyer="people who plan a week in one look",
    welcome="Write a task under a day, move it when life happens, and tick your habits. Everything you see is one week or one month.",
    limits={"tasks": 25, "habits": 3},
    lists=[
        _list("tasks", "Task", "Tasks", "text", sort="day", filter="area", done=dict(k="done"), copy=True, fields=[F("text", "Task", need=True, show=True, wide=True), F("day", "Day", "date", show=True, due=True), F("time", "Time", "time", show=True),
              F("area", "Area", "choice", options=["Home", "Work", "Family", "Me"], empty=True, show=True), F("done", "Done", "check", show=True), F("note", "Note", "long")]),
        _list("habits", "Habit", "Habits", "name", [F("name", "Habit", need=True, show=True), F("goal", "Days in a week", "number", start=5, show=True), F("small", "Small version for a bad day", show=True, wide=True)]),
    ],
    pages=[dict(key="week", title="Week", kind="week", list="tasks", date="day", lines=["time", "area"]), dict(key="habits", title="Habits", kind="grid", list="habits", streak=True, empty="Add one habit to begin. One is enough."),
           dict(key="today", title="Today", kind="today", days=7, rules=[dict(list="tasks", date="day", title="Tasks", lines=["time", "area"])], add=["tasks", "habits"], calm="Nothing is planned. That is allowed."), dict(key="tasks", title="All tasks", kind="table", list="tasks")],
    example=dict(lists=dict(tasks=[dict(text="Book the dentist", day="@0", time="", area="Me", done=False), dict(text="Send the report", day="@0", time="14:00", area="Work", done=True), dict(text="Parents' evening", day="@1", time="19:00", area="Family", done=False), dict(text="Buy paint for the shelf", day="", time="", area="Home", done=False), dict(text="Swim with Nora", day="@2", time="10:00", area="Family", done=False), dict(text="Pay the club", day="@-1", time="", area="Home", done=False)],
                           habits=[dict(id="h1", name="Walk", goal=5, small="Once around the block"), dict(id="h2", name="Read ten pages", goal=7, small="One page")]), ticks=dict(habits=dict(h1=[0, -1, -2, -4, -5, -7], h2=[-1, -2, -3, -4, -5, -6]))),
    words=["habit tracker app", "weekly planner app"])

ORDERS = dict(
    key="order-desk", title="Order Desk for Makers", accent="#8a4b22", money=True, buyer="makers who sell handmade things",
    welcome="Write every order once. The board shows what is new, what is on the table and what must go out, and the list of material tells you what runs low.",
    limits={"orders": 5},
    lists=[
        _list("orders", "Order", "Orders", "what", sort="due", filter="status", copy=True, done=dict(k="status", **{"is": ["Sent", "Done"]}), fields=[
            F("what", "What", need=True, show=True, wide=True, suggest="orders"), F("customer", "Customer", show=True, suggest="orders"), F("status", "Status", "choice", options=["New", "Making", "Packed", "Sent", "Done"], show=True), F("due", "Must go out on", "date", show=True, due=True),
            F("price", "Price", "money", show=True, sum=True), F("cost", "Material and postage", "money"), F("where", "Came from", "choice", options=["Online shop", "Market", "Message", "Friend", "Other"], empty=True), F("paid", "Is paid", "check", show=True),
            F("sent", "Sent on", "date"), F("track", "Parcel number"), F("wish", "Wishes: colour, size, name", "long"), F("address", "Address", "long")]),
        _list("material", "Material", "Material", "name", [F("name", "Material", need=True, show=True), F("have", "How much is here", "number", show=True), F("low", "Buy again below", "number", show=True), F("from", "Where I buy it", show=True), F("price", "Price", "money"), F("note", "Note", "long")]),
    ],
    pages=[dict(key="board", title="Board", kind="board", list="orders", by="status", date="due", lines=["customer", "wish"], stamp={"Sent": "sent"}), dict(key="today", title="Going out", kind="today", days=7, rules=[dict(list="orders", date="due", title="Orders", lines=["customer", "status"])],
           facts=[dict(label="Open orders", list="orders", only=dict(k="status", v=["New", "Making", "Packed"])), dict(label="Value of open orders", list="orders", only=dict(k="status", v=["New", "Making", "Packed"]), sum="price")], add=["orders"], calm="No order has to go out in the next days."),
           dict(key="orders", title="All orders", kind="table", list="orders"), dict(key="material", title="Material", kind="table", list="material"),
           dict(key="months", title="Months", kind="months", list="orders", date="sent", cols=[dict(label="Left after material", sum="price", less="cost"), dict(label="Sales", sum="price"), dict(label="Orders", sum="count")], group="where", groupTitle="Where orders came from")],
    example=dict(lists=dict(orders=[dict(what="Mug, blue glaze", customer="Ines", status="New", due="@6", price=2800, cost=600, where="Online shop", paid=True, wish="Name on the foot: INES"), dict(what="Two bowls", customer="Tom", status="Making", due="@2", price=5200, cost=1300, where="Market", paid=False, wish="Same green as last time"),
                    dict(what="Plate set, four", customer="Café Lina", status="Packed", due="@-1", price=9600, cost=2900, where="Message", paid=True, wish=""), dict(what="Small vase", customer="Rosa", status="Sent", due="@-8", sent="@-9", price=2200, cost=500, where="Online shop", paid=True, wish="Gift, no bill in the box")],
                           material=[dict(name="White clay", have=6, low=10, **{"from": "Clay house"}, price=1800), dict(name="Boxes, small", have=22, low=15, **{"from": "Packing shop"}, price=90)])),
    words=["order tracker", "handmade business"])

JOBS = dict(
    key="job-board", title="Job Search Board", accent="#2f5d62", buyer="people who look for a new job",
    welcome="Put every advert you like on the board, move it when something happens, and write the next step with a date. Nothing is forgotten.",
    limits={"jobs": 5},
    lists=[_list("jobs", "Job", "Jobs", "role", sort="next", filter="status", done=dict(k="status", **{"is": ["Offer", "Closed"]}), fields=[
        F("role", "Job", need=True, show=True), F("firm", "Company", show=True, suggest="jobs"), F("status", "Status", "choice", options=["Interesting", "Applied", "Interview", "Offer", "Closed"], show=True), F("next", "Date of the next step", "date", show=True, due=True), F("step", "Next step", show=True, wide=True),
        F("applied", "Applied on", "date"), F("place", "Place or remote"), F("link", "Address of the advert", wide=True), F("who", "Contact"), F("pay", "Pay, as it is written"), F("why", "Why I fit: three words from the advert", "long"), F("note", "Notes from talks", "long")]),
        _list("answers", "Answer", "Answers", "q", [F("q", "Question", need=True, show=True, wide=True), F("a", "My answer in four sentences", "long", show=True)])],
    pages=[dict(key="board", title="Board", kind="board", list="jobs", by="status", date="next", lines=["firm", "step"], stamp={"Applied": "applied"}), dict(key="today", title="Next steps", kind="today", days=10, rules=[dict(list="jobs", date="next", title="Next steps", lines=["firm", "step"])],
           facts=[dict(label="Applied", list="jobs", only=dict(k="status", v=["Applied"])), dict(label="Interviews", list="jobs", only=dict(k="status", v=["Interview"])), dict(label="Sent this month", list="jobs", month="applied")], add=["jobs"], calm="No step is planned. Choose one job and write its next step."),
           dict(key="jobs", title="All jobs", kind="table", list="jobs"), dict(key="answers", title="My answers", kind="table", list="answers"), dict(key="months", title="Months", kind="months", list="jobs", date="applied", cols=[dict(label="Applications", sum="count")], group="status", groupTitle="What became of them")],
    example=dict(lists=dict(jobs=[dict(role="Office assistant", firm="River Clinic", status="Applied", next="@3", step="Call Ms Hale if there is no answer", applied="@-9", place="Oldport"), dict(role="Stock planner", firm="Green Cart", status="Interview", next="@1", step="Talk at 10:00, bring two references", applied="@-20", place="Remote"),
                    dict(role="Team support", firm="Lamp & Co", status="Interesting", next="@0", step="Write the letter", place="Oldport"), dict(role="Front desk", firm="Hotel Anker", status="Closed", applied="@-35", note="Friendly no. Ask again in spring.")],
                           answers=[dict(q="Why do you want this job?", a="I like days with many small tasks. In my last job I kept the list for eight people. Nothing got lost for a year. Your advert asks for exactly that.")])),
    words=["job search tracker", "application tracker"])

STUDY = dict(
    key="study-plan", title="Study Plan to the Exam", accent="#7a3b5e", buyer="students with more than one exam",
    welcome="Write your exams and the topics with their minutes. The plan spreads them over the days before each exam and changes by itself when a day goes wrong.",
    limits={"exams": 1, "topics": 12}, settings={"minutes": [0, 45, 45, 45, 45, 45, 60]},
    lists=[_list("topics", "Topic", "Topics", "name", sort="exam", filter="exam", done=dict(k="done"), copy=True, fields=[F("name", "Topic", need=True, show=True, wide=True), F("exam", "Exam", "ref", list="exams", need=True, show=True), F("minutes", "Minutes", "number", start=45, show=True), F("hard", "How hard, 1 to 3", "number", start=2, show=True), F("done", "Done", "check", show=True), F("doneOn", "Done on", "date"), F("note", "Pages, links, questions", "long")]),
           _list("exams", "Exam", "Exams", "name", [F("name", "Exam", need=True, show=True), F("date", "Date", "date", need=True, show=True), F("room", "Room and time", show=True), F("bring", "Bring along", "long")])],
    pages=[dict(key="plan", title="Plan", kind="study"), dict(key="topics", title="Topics", kind="table", list="topics"), dict(key="exams", title="Exams", kind="table", list="exams")],
    example=dict(lists=dict(exams=[dict(id="x1", name="Biology", date="@12", room="Hall 2, 9:00", bring="Pencil, student card"), dict(id="x2", name="History", date="@19", room="", bring="")],
                           topics=[dict(name="Cells: parts and jobs", exam="x1", minutes=45, hard=1, done=True, doneOn="@-1"), dict(name="How plants make sugar", exam="x1", minutes=60, hard=3, done=False), dict(name="Genes and their pairs", exam="x1", minutes=90, hard=3, done=False), dict(name="Old exam from last year", exam="x1", minutes=60, hard=2, done=False),
                                   dict(name="Dates 1789 to 1815", exam="x2", minutes=45, hard=2, done=False), dict(name="Reading a source", exam="x2", minutes=60, hard=2, done=False)])),
    words=["study planner app", "exam countdown"])

APPS = {spec["key"]: spec for spec in (INVOICE, BUDGET, WEEK, ORDERS, JOBS, STUDY)}
import app_specs_more  # noqa: E402  (it uses F and _list from above)

APPS.update(app_specs_more.MORE)
for _spec in APPS.values():
    _spec.setdefault("foot", FOOT)
