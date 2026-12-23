"""kdp_library2.py - eight more paperback insides (U1-K), built from the same page parts as kdp_library.

Plain words, no advice and no promises. Year numbers are not used: every book here can start on any day.
"""
from kdp_pages import (DARK, GREY, INK, LINE, P, box, checks, fields, grid, lines, numbered, picture, rows_of, scale, side,
                       stars, sub, table, tag, words)
from kdp_pdf import circle, width


# ---- 13. wedding -----------------------------------------------------------------------------------

def _round_table(label):
    """A round table seen from above with ten places to write names around it."""
    def draw(c, x0, x1, top, h):
        cx, cy, r = (x0 + x1) / 2, top - h / 2, min(h * 0.27, 62)
        c.outline(circle(cx, cy, r), DARK, 1.4)
        c.center(cx, cy + 4, label, 11, True, INK)
        c.line(cx - r * 0.6, cy - 12, cx + r * 0.6, cy - 12, LINE)
        for sidex in (-1, 1):
            for i in range(5):
                y = cy + (2 - i) * h / 6.2
                a, b = (x0 + 22, cx - r - 26) if sidex < 0 else (cx + r + 26, x1 - 2)
                number = i + 1 + (5 if sidex > 0 else 0)
                c.text(a - 20 if sidex < 0 else a, y + 2, str(number), 9, True, GREY)
                c.line(a if sidex < 0 else a + 18, y, b, y, LINE)
    return draw


def wedding(_year=None):
    pages = [
        P("facts", "Our wedding", fields([("Day", 1), ("Time", 1)], "Place of the ceremony", "Place of the party", [("Guests, about", 1), ("Colors", 1.4)], "Who marries us", [("Witness 1", 1), ("Witness 2", 1)]),
          box("Three things that matter most to us", ruled=True), box("What we do not need", ruled=True), part="Start"),
        P("ideas", "How it should feel", box("Words for the day", ruled=True, share=0.6), box("Stick or draw pictures here", share=2.4), box("Seen at other weddings and liked", ruled=True), part="Start"),
        P("helpers", "Who helps us", table(["Name", "Can help with", "Phone", "Asked"], [1.6, 2.2, 1.5, 0.7], tick=(3,)), part="Start"),
        P("budget", "The whole budget", table(["For what", "Plan", "Agreed", "Paid", "Left"], [2.4, 1, 1, 1, 1],
          first=["Place", "Food and drinks", "Clothes", "Rings", "Photos", "Music", "Flowers", "Cards", "Decoration", "Hair and make-up", "Rides", "Papers and fees", "Gifts for helpers", "Trip after", "Not planned"], rows=22, total="Total"), part="Budget"),
    ]
    for i in range(3):
        pages.append(P("due", "Payments and due days", table(["Due", "To whom", "For what", "Amount", "Paid"], [0.9, 1.8, 2, 1, 0.6], tick=(4,)), part="Budget"))
    for what in ("Place and food", "Clothes and rings", "Photos and music", "Everything else"):
        pages.append(P("spent", what, table(["Date", "To whom", "For what", "Amount"], [0.8, 1.8, 2.4, 1], total="Total"), sub="What we paid", part="Budget"))
    steps = {
        12: ["Talk about size and style", "Set the budget", "Make a first guest list", "Look at places", "Choose a day"], 11: ["Book the place", "Ask the witnesses", "Look for a photographer", "Ask about papers you need", "Tell the family"],
        10: ["Book the photographer", "Look for music", "Start with clothes", "Ask about rooms for guests", "Collect addresses"], 9: ["Send a save-the-date", "Order clothes that take long", "Meet food services", "Write a wish list", "Think about rides"],
        8: ["Choose food and drinks", "Book music", "Look at flowers", "Plan the trip after", "Compare rings"], 7: ["Design the invitations", "Book hair and make-up", "Reserve rooms", "Order rings", "Talk about the ceremony"],
        6: ["Order invitations", "Book rides", "Choose the cake", "Plan decoration", "Check passports"], 5: ["Write texts for the ceremony", "Order decoration", "Plan games or speeches", "Try hair and make-up", "Collect music wishes"],
        4: ["Send invitations", "First fitting", "Plan the rain version", "Talk with the ceremony person", "Order table cards"], 3: ["Collect replies", "Draw the seating", "Collect papers", "Buy small gifts for helpers", "Break in the shoes"],
        2: ["Finish the seating", "Give final numbers", "Write the day schedule", "Last fitting", "Pay what is due"], 1: ["Confirm every booking", "Pack the emergency bag", "Hand over the schedule", "Prepare envelopes for payments", "Sleep and breathe"]}
    for m in range(12, 0, -1):
        left = f"{m} month{'s' if m > 1 else ''} to go"
        pages.append(P("countdown", left, side([sub("Ideas for this month"), checks(steps[m], blank=5, share=1)], [box("Decided", ruled=True), box("Still open", ruled=True)], share=1.4),
                       table(["Call or visit", "When", "Result"], [2, 1, 2.4], rows=6), box("A nice moment of this month", ruled=True, share=0.7), part="Countdown"))
    for i in range(14):
        pages.append(P("guests", f"Guests {i * 18 + 1} to {i * 18 + 18}", table(["No.", "Name and address", "Invited", "Coming", "Plate wish", "Table"], [0.5, 3.4, 0.8, 0.8, 1.2, 0.7], first=list(range(i * 18 + 1, i * 18 + 19)), tick=(2, 3)), part="Guests"))
    for what in ("the place", "food and drinks", "photos", "music", "flowers", "clothes"):
        pages.append(P("compare", f"Compare: {what}", rows_of(3, fields([("Name", 1.6), ("Phone or mail", 1.6)], [("Price", 0.8), ("Free on our day", 1), ("Seen on", 0.8)]), lines("Good and not so good", n=3)), part="Vendors"))
    for i in range(20):
        pages.append(P("vendor", "Vendor page", fields([("Company", 1.6), ("For what", 1.2)], [("Contact", 1.3), ("Phone", 1.2)], "Mail or address"), table(["Agreed", "Yes", "Note"], [2.2, 0.5, 2.4],
                       first=["Price in writing", "What is included", "Arrives at", "Leaves at", "If it rains", "If we cancel"], rows=8, tick=(1,)),
                       table(["Payment", "Due", "Amount", "Paid"], [1.6, 1, 1, 0.6], first=["First part", "Rest"], rows=3, tick=(3,)), box("Our wishes, in clear words", ruled=True), part="Vendors"))
    for i in range(6):
        pages.append(P("talks", "After a visit or a call", rows_of(3, fields([("With", 1.6), ("Date", 0.8)]), lines("What was said", n=3), lines("Next step", n=1)), part="Vendors"))
    for i in range(12):
        pages.append(P("seating", "Seating", *[picture(_round_table(f"Table {i * 3 + j + 1}"), 196) for j in range(3)], part="Seating"))
    pages += [P("clothes", "Clothes and fittings", rows_of(3, fields([("For whom", 1), ("Shop", 1.4)], [("Ordered on", 1), ("Fitting", 1), ("Pick up", 1)]), lines("Changes and extras", n=2)), part="Details"),
              P("ceremony", "The ceremony", table(["Part", "Who", "Words or music"], [1.6, 1.2, 2.6], first=["Walking in", "Welcome", "Reading", "Promises", "Rings", "Signing", "Walking out"], rows=14), box("Our own words", ruled=True), part="Details"),
              P("songs", "Songs", side([lines("Please play")], [lines("Please do not play")]), fields("First dance", "Last song"), part="Details"),
              P("photos", "Photo list", table(["Who is in the picture", "Where", "Taken"], [3, 1.6, 0.6], tick=(2,)), part="Details"),
              P("room", "Decoration and things to bring", table(["What", "Who brings it", "Goes to", "Back home"], [2.2, 1.5, 1.5, 0.8], tick=(3,)), part="Details"),
              P("rain", "If it rains", box("Ceremony", ruled=True), box("Photos", ruled=True), box("Guests who wait", ruled=True), box("Who decides, and when", ruled=True), part="Details")]
    for name in ("The day before", "The morning", "The day", "The evening"):
        pages.append(P("schedule", name, table(["Time", "What", "Where", "Who takes care"], [0.8, 2.4, 1.4, 1.4]), part="Day schedule"))
    pages.append(P("bag", "Emergency bag", checks(["Needle and thread", "Safety pins", "Tissues", "Plasters", "Spare shoes", "Phone charger", "Water", "Umbrella", "Hair pins", "Stain wipes", "Tape and scissors", "Cash", "Copies of papers", "This book"], 2, blank=10, share=1), part="Day schedule"))
    for i in range(12):
        pages.append(P("gifts", "Gifts and thank-you notes", table(["From", "Gift", "Note sent"], [2, 3, 0.8], tick=(2,)), part="After"))
    pages += [P("trip", "The trip after", fields([("Where", 1.4), ("From", 0.8), ("To", 0.8)], [("Rides", 1), ("Rooms", 1)]), checks(["Passports", "Tickets", "Someone looks after the home"], 1, blank=5), box("Places we want to see", ruled=True), part="After"),
              P("names", "New name, new address", table(["Whom to tell", "Told", "Note"], [2.4, 0.6, 2.4], first=["Work", "Bank", "Insurance", "Phone", "Doctor", "Landlord", "Post"], rows=20, tick=(1,)), part="After")]
    for title in ("Our day in our words", "What guests said", "One year later"):
        pages.append(P("memories", title, lines(share=1.6), box("Stick in a picture", share=1.2), part="Memories"))
    return pages


# ---- 14. teacher planner -----------------------------------------------------------------------------

def _week_plan(days, extra=False):
    """Lesson boxes: subjects on the left, days on top."""
    def make(k, room):
        def draw(c, x0, x1, top, h):
            left, head, rows = 34, 24, 8
            col, high = (x1 - x0 - left) / len(days), (h - head - 6) / rows
            c.fill(x0, top - head, x1 - x0, head, DARK)
            for i, d in enumerate(days):
                c.text(x0 + left + i * col + 6, top - 16, d, 11, True, "#ffffff")
                c.right(x0 + left + (i + 1) * col - 6, top - 16, "Date ______", 8, False, "#ffffff")
            for r in range(rows + 1):
                y = top - head - r * high
                c.line(x0, y, x1, y, GREY, 1)
                if r < rows:
                    c.text(x0 + 6, y - 16, str(r + 1), 12, True, INK)
                    for i in range(1, int(high / 21)):
                        c.line(x0 + left + 4, y - i * high / int(high / 21), x1 - 4, y - i * high / int(high / 21), "#bdbdbd", 0.5)
            for i in range(len(days) + 1):
                c.line(x0 + left + i * col, top - head, x0 + left + i * col, top - head - rows * high, GREY, 1)
            c.line(x0, top - head, x0, top - head - rows * high, GREY, 1)
        return 460, 5, draw
    return make


def lesson_plans(_year=None):
    pages = [
        P("facts", "My school year", fields([("School", 1.6), ("Room", 0.7)], [("First day", 1), ("Last day", 1)], [("Office phone", 1), ("Helpdesk", 1)]), table(["Break or day off", "From", "To"], [2.4, 1, 1], rows=9),
          box("What I want for my classes this year", ruled=True), part="Set up"),
        P("timetable", "Timetable", table(["Lesson", "Time", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], [0.6, 0.9, 1.4, 1.4, 1.4, 1.4, 1.4], first=list(range(1, 9)), step=60, rows=8), box("Duties and meetings", ruled=True), part="Set up"),
        P("map", "The year on one page", table(["Month", "Unit 1", "Unit 2", "Unit 3", "Checks"], [0.9, 1.6, 1.6, 1.6, 1.1], first=["Month 1", "Month 2", "Month 3", "Month 4", "Month 5", "Month 6", "Month 7", "Month 8", "Month 9", "Month 10"], rows=10, step=52), part="Set up"),
        P("room", "Seating plan", grid("Draw the desks from above", cell=20, share=3), box("Who works well together", ruled=True), part="Set up"),
        P("logins", "Things a class needs", checks(["Name list printed", "Books counted", "Shelves labeled", "First-day plan", "Wall space free", "Rules agreed with the class", "Emergency exits checked", "Parents informed"], 1, blank=5), box("Materials to order", ruled=True), part="Set up"),
    ]
    for i in range(6):
        pages.append(P("class list", f"Class list {i + 1}", table(["Name"] + [""] * 9, [3] + [0.7] * 9), part="Class lists"))
    for w in range(1, 41):
        part = f"Weeks {(w - 1) // 10 * 10 + 1}-{(w - 1) // 10 * 10 + 10}"
        pages += [
            P("week left", f"Week {w}", _week_plan(["Monday", "Tuesday", "Wednesday"]), part=part, foot=f"Week {w}", left=True),
            P("week right", "", _week_plan(["Thursday", "Friday"]), side([sub("Copy and prepare"), checks([], blank=3)], [sub("Talk to"), checks([], blank=3)], share=0), part=part, foot=f"Week {w}")]
        if w % 10 == 0:
            pages += [P("term", "Ten weeks later", box("What the classes can do now", ruled=True), box("Who needs a second look", ruled=True), box("A lesson to keep", ruled=True), box("A lesson to change", ruled=True), sub=f"Weeks {w - 9} to {w}", part="Reviews"),
                      P("checks", "Tests and projects", table(["Class", "What", "Given back", "Average", "Next step"], [0.9, 2, 1, 0.8, 2]), part="Reviews")]
    for i in range(4):
        pages.append(P("substitute", "For a substitute teacher", fields([("Class", 1), ("Room", 0.7), ("Date", 0.8)]), table(["Time", "What to do", "Where it is"], [0.8, 3, 1.6], rows=8), box("Routines the class knows", ruled=True), box("Names that help", ruled=True, share=0.5), box("How did it go?", ruled=True), part="Substitute"))
    for i in range(4):
        pages.append(P("parents", "Talks with parents", rows_of(5, fields([("Child", 1.4), ("Date", 0.7), ("With", 1.2)]), lines("What we agreed", n=2)), part="Parents"))
    pages += [P("trip", "Class trip", fields([("Where", 1.6), ("Day", 0.8)], [("Leaves", 0.8), ("Back", 0.8), ("Bus", 1)]), checks(["Permission slips", "Phone list", "First-aid kit", "Adults who come along", "Plan for rain"], 1, blank=4), box("What the class should see or do", ruled=True), part="Extras"),
              P("birthdays", "Birthdays in my classes", table(["Month", "Names and days"], [0.8, 3.6], first=["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], rows=12, step=46), part="Extras"),
              P("spend", "What I paid myself", table(["Date", "What", "Receipt", "Amount"], [0.8, 3, 0.8, 1], tick=(2,), total="Total"), part="Extras"),
              P("keep", "Notes for next year", box("Start with this", ruled=True), box("Leave this out", ruled=True), box("Ask a colleague about", ruled=True), part="Extras")]
    return pages


# ---- 15. cleaning clients ------------------------------------------------------------------------------------

def cleaning_clients(_year=None):
    pages = [
        P("services", "My services and prices", table(["Service", "Usual time", "Price"], [2.4, 1, 1], first=["Weekly clean", "Every two weeks", "Deep clean", "Moving out", "Windows", "Oven", "Ironing"], rows=18), part="My business"),
        P("rules", "How I work", box("Days and hours", ruled=True), box("How clients pay", ruled=True), box("If someone cancels", ruled=True), box("What I do not do", ruled=True), part="My business"),
    ]
    for i in range(2):
        pages.append(P("index", "All clients", table(["No.", "Name", "Area", "Day"], [0.5, 2.2, 1.4, 1], first=list(range(i * 18 + 1, i * 18 + 19)), rows=18), part="All clients"))
    for i in range(14):
        pages.append(P("round", "Week round", table(["Day", "Morning", "Midday", "Afternoon"], [0.8, 1.6, 1.6, 1.6], first=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], rows=6, step=46), checks([], blank=4), fields([("Hours", 1), ("Miles or km", 1)]), sub="From ____________", part="Week rounds"))
    for i in range(1, 37):
        part = f"Clients {(i - 1) // 12 * 12 + 1}-{(i - 1) // 12 * 12 + 12}"
        pages += [
            P("client", f"Client {i}", fields([("Name", 1.6), ("Phone", 1.2)], "Address", [("Rooms", 1), ("Size", 1), ("Since", 1)], [("Price", 1), ("How often", 1.4)]),
              box("Rooms and wishes", ruled=True, share=1.4), box("Pets, plants, things that break easily", ruled=True), box("Please do not", ruled=True, share=0.6), part=part, foot=f"Client {i}", left=True),
            P("visits", f"Client {i}: visits", table(["Date", "Time", "Done, extra work", "Amount", "Paid"], [0.9, 0.8, 2.4, 0.9, 0.6], tick=(4,)), part=part, foot=f"Client {i}")]
    for i in range(4):
        pages.append(P("supplies", "Supplies", table(["What", "Have", "Buy", "Price"], [2.4, 0.7, 0.7, 1], first=[] if i else ["All-purpose cleaner", "Glass cleaner", "Bathroom cleaner", "Floor soap", "Cloths", "Sponges", "Gloves", "Trash bags", "Vacuum bags", "Mop heads"], rows=19), part="Supplies"))
    for i in range(8):
        pages.append(P("first visit", "First visit and quote", fields([("Name", 1.4), ("Phone", 1.2)], [("Address", 1.6), ("Date", 0.8)]), table(["Room", "What is needed", "Time"], [1.2, 2.4, 0.8], rows=7), fields([("My price", 1), ("Answer until", 1)]), scale("Answer", ["yes", "no", "thinks"]), part="Quotes"))
    for i in range(3):
        pages.append(P("months", "Money by month", table(["Month", "Clients", "Came in", "Supplies", "Rides"], [1, 0.9, 1, 1, 1], first=[f"Month {i * 4 + j + 1}" for j in range(4)], rows=4, step=30), box("Who still has to pay", ruled=True), box("What I notice", ruled=True), part="Months"))
    pages += [P("damage", "If something breaks", rows_of(3, fields([("Client", 1.4), ("Date", 0.8)]), lines("What happened, and what we agreed", n=3)), part="Extras"),
              P("words", "What clients said", lines(), part="Extras")]
    return pages


# ---- 16. 3D prints -------------------------------------------------------------------------------------------------

def print_3d(_year=None):
    pages = [
        P("printer", "My printers", rows_of(2, fields([("Name", 1.4), ("Bought on", 1)], [("Bed size", 1), ("Nozzle", 1), ("Firmware", 1)]), lines("Changes and upgrades", n=6)), part="Set up"),
        P("start", "Settings to start with", table(["Material", "Nozzle temp.", "Bed temp.", "Speed", "Cooling", "Dry before"], [1.4, 1, 1, 1, 1, 1]), part="Set up"),
        P("worked", "Settings that worked", table(["No. of print", "Material", "Layer", "Temp.", "Speed", "Why it was good"], [0.9, 1.2, 0.7, 0.7, 0.8, 2.2]), part="Set up"),
    ]
    for i in range(3):
        pages.append(P("index", "Print index", table(["No.", "What", "Date", "Good"], [0.6, 4, 1, 0.7], first=[str(n) for n in range(i * 48 + 1, i * 48 + 25)], rows=24, tick=(3,)), sub=f"Numbers {i * 48 + 1} to {i * 48 + 24}", part="Index"))
        pages.append(P("index", "Print index", table(["No.", "What", "Date", "Good"], [0.6, 4, 1, 0.7], first=[str(n) for n in range(i * 48 + 25, i * 48 + 49)], rows=24, tick=(3,)), sub=f"Numbers {i * 48 + 25} to {i * 48 + 48}", part="Index"))
    for i in range(72):
        a = i * 2 + 1
        part = f"Prints {i // 12 * 24 + 1}-{i // 12 * 24 + 24}"
        pages.append(P("print", "", rows_of(2, numbered(lambda j, a=a: tag(f"Print {a + j}", "Date __________   Printer __________")), fields([("What", 2), ("File", 1.6)]),
                       side([table(["Setting", "Value"], [1, 1], first=["Material", "Layer height", "Nozzle / bed", "Speed", "Infill", "Supports", "Time", "Weight"], rows=8, step=20.5)],
                            [box("How it came out", ruled=True, share=1.3), box("Next time", ruled=True)], ratio=0.46),
                       scale("Result", ["good", "usable", "failed"])), part=part))
        if i % 12 == 11:
            pages.append(P("block", "24 prints later", table(["What went wrong", "How often", "What helped"], [2, 0.9, 2.6], first=["First layer", "Strings", "Warping", "Layer shift", "Supports", "Clog"], rows=10), box("The best print of this part", ruled=True), box("What I want to try", ruled=True), part=part))
    for i in range(8):
        pages.append(P("spool", "", rows_of(4, tag("Spool"), fields([("Brand and color", 1.6), ("Material", 1)], [("Opened on", 1), ("Price", 0.8), ("Left over", 1)]), lines("Good settings", n=1)), part="Spools"))
    for i in range(4):
        pages.append(P("care", "Printer care", table(["Date", "Bed leveled", "Nozzle", "Belts", "Oiled", "Note"], [0.9, 0.8, 0.7, 0.7, 0.7, 2.2], tick=(1, 2, 3, 4)), part="Care"))
    for i in range(6):
        pages.append(P("design", "Design sketch", fields([("Part", 1.6), ("For", 1.4), ("Scale", 0.6)]), grid("Measure twice", cell=18, dots=False, share=3), box("Sizes and gaps", ruled=True), part="Sketches"))
    for i in range(3):
        pages.append(P("wishes", "Print queue", table(["What", "For whom", "Until", "Material", "Done"], [2.4, 1.3, 0.8, 1.1, 0.6], tick=(4,)), part="Queue"))
    pages += [P("costs", "What it cost", table(["Date", "What", "Shop", "Price"], [0.8, 2.8, 1.5, 0.9], total="Total"), part="Costs"), P("links", "Good sources", table(["Where", "What for", "Tried"], [2.4, 2.4, 0.6], tick=(2,)), part="Costs")]
    return pages


# ---- 17. pottery ------------------------------------------------------------------------------------------------------

def pottery(_year=None):
    pages = [
        P("me", "My studio", fields([("Studio or class", 1.6), ("Teacher", 1)], [("Kiln", 1), ("Days open", 1)]), box("What I want to learn", ruled=True), box("Forms I want to try", ruled=True), box("Pieces I admire", share=1), part="Start"),
        P("clay", "Clay I use", rows_of(4, fields([("Clay", 1.4), ("Supplier", 1.2)], [("Fires to", 1), ("Shrinks by", 1)]), lines("How it feels", n=1)), part="Start"),
        P("steps", "Before a piece goes into the kiln", checks(["Walls dry all the way", "Foot clean", "My mark is on it", "No glaze on the bottom", "Lid tried", "Sharp edges smoothed", "Page number noted"], 1, blank=4, share=1), part="Start"),
    ]
    for i in range(3):
        pages.append(P("index", "All pieces", table(["No.", "Piece", "Clay", "Finished"], [0.5, 2.4, 1.2, 0.8], first=list(range(i * 20 + 1, i * 20 + 21)), rows=20, tick=(3,)), part="All pieces"))
    for i in range(1, 61):
        part = f"Pieces {(i - 1) // 20 * 20 + 1}-{(i - 1) // 20 * 20 + 20}"
        pages.append(P("piece", f"Piece {i}", fields([("What", 1.6), ("Clay", 1), ("Weight", 0.8)]), side([box("Sketch and sizes", share=1)], [table(["Step", "Date"], [1.3, 1], first=["Formed", "Trimmed", "Bisque", "Glazed", "Fired"], rows=5, step=22, share=2), scale("By", ["wheel", "hand"])], ratio=0.52, share=1.6),
                       box("Slip and glaze, how many coats", ruled=True), box("What the kiln made of it", ruled=True), scale("I would", ["do it again", "change it", "let it go"]), part=part))
        if i % 20 == 0:
            pages.append(P("look back", "Twenty pieces later", box("The piece I am proud of", ruled=True), box("What cracked, and why", ruled=True), box("My hands learned", ruled=True), part=part))
    for i in range(14):
        pages.append(P("tiles", "Test tiles", table(["Tile", "Glaze", "Over", "Coats", "Result"], [0.6, 1.5, 1.2, 0.7, 1.6], step=44), part="Test tiles"))
    for i in range(10):
        pages.append(P("firing", "Firing log", fields([("Date", 1), ("Kiln", 1), ("Cone", 0.7)]), table(["Time", "Temp.", "What I did"], [0.8, 0.9, 2.6], rows=12), box("Which piece stood where", share=1), part="Firings"))
    for i in range(8):
        pages.append(P("glaze", "Glaze card", rows_of(2, fields([("Glaze", 1.4), ("Fires to", 0.8)], [("From", 1), ("Food safe, says maker", 1.3)]), lines("Looks like, on which clay", n=3)), part="Glazes"))
    for i in range(4):
        pages.append(P("sketch", "Forms", grid(cell=16), part="Sketches"))
    pages += [P("tools", "Tools and materials", table(["What", "Have", "Buy"], [3, 0.7, 0.7], first=["Sponge", "Wire", "Ribs", "Needle", "Trimming tools", "Brushes", "Bats"], rows=20, tick=(1, 2)), part="Extras"),
              P("given", "Given away or sold", table(["Piece no.", "To whom", "Date"], [0.9, 2.2, 1]), part="Extras"), P("costs", "What it cost", table(["Date", "What", "Price"], [0.8, 2.8, 0.9], total="Total"), part="Extras")]
    return pages


# ---- 18. camping -----------------------------------------------------------------------------------------------------------

def camping(_year=None):
    pages = [
        P("us", "Our crew and our rig", fields("Who travels", [("Tent, van or RV", 1.4), ("Length", 0.8)], [("Height", 1), ("Weight", 1)], [("Club or pass no.", 1)]), box("What we like at a site", ruled=True), box("What we avoid", ruled=True), part="Start"),
        P("dream", "Places we dream of", table(["Place", "Best month", "Told by"], [2.4, 1, 1.4]), part="Start"),
        P("pack 1", "Packing: sleeping and living", checks(["Tent and pegs", "Hammer", "Sleeping bags", "Mats and pump", "Pillows", "Chairs and table", "Lamps", "Rope and clips", "Broom", "Tarp"], 1, blank=4, share=1), part="Packing"),
        P("pack 2", "Packing: kitchen and tools", checks(["Stove and gas", "Lighter", "Pots and pan", "Plates and cups", "Knife", "Cooler", "Water cans", "Dish soap", "Trash bags", "Tape and tools"], 1, blank=4, share=1), part="Packing"),
        P("pack 3", "Packing: people and pets", checks(["Rain jackets", "Warm layer", "Swimwear", "First-aid kit", "Sun cream", "Bug spray", "Towels", "Leash and bowl", "Games", "This book"], 1, blank=4, share=1), part="Packing"),
        P("leave", "Before we drive off", checks(["Tires and lights", "Gas closed", "Windows and roof shut", "Steps in", "Cable and hose in", "Mirrors set", "Site clean", "Key given back"], 1, blank=5, share=1), part="Packing"),
    ]
    for i in range(2):
        pages.append(P("index", "All stops", table(["No.", "Place", "Date", "Again"], [0.5, 2.6, 1, 0.6], first=list(range(i * 20 + 1, i * 20 + 21)), rows=20, tick=(3,)), part="All stops"))
    for i in range(1, 41):
        part = f"Stops {(i - 1) // 10 * 10 + 1}-{(i - 1) // 10 * 10 + 10}"
        pages += [
            P("stop", f"Stop {i}", fields("Campground", [("Place", 1.4), ("Phone", 1.1)], [("From", 0.8), ("To", 0.8), ("Site no.", 0.8)], [("Price", 0.8), ("Hookups", 1.4)]),
              side([sub("There is"), checks(["Shade", "Quiet", "Clean showers", "Signal", "Shop near", "Good for kids"], share=1)], [grid("Our site from above", cell=14, share=1, least=130)]),
              box("Best site numbers for next time", ruled=True, least=50, share=0.5), stars("Our stars"), part=part, foot=f"Stop {i}", left=True),
            P("days", "What we did", lines(share=1.5), box("Draw, stick or stamp", share=1.3), fields([("Weather", 1), ("Met", 1.4)]), sub=f"Stop {i}", part=part, foot=f"Stop {i}")]
        if i % 10 == 0:
            pages += [P("trip money", "What the trips cost", table(["Date", "For what", "Amount"], [0.8, 2.8, 1], total="Total"), part="Money"),
                      P("ten later", "Ten stops later", box("The place we talk about most", ruled=True), box("What we forgot to pack", ruled=True), box("The funniest moment", ruled=True), part=part)]
    for i in range(3):
        pages.append(P("animals", "Animals and plants we saw", table(["What", "Where", "Seen by"], [2, 1.6, 1.2]), part="Seen"))
    for i in range(3):
        pages.append(P("route", "Route plan", fields([("Trip", 1.6), ("Dates", 1)]), table(["From", "To", "Miles or km", "Stop on the way"], [1.3, 1.3, 1, 1.8], rows=10), box("Closed roads, low bridges, fuel", ruled=True), part="Routes"))
    for i in range(3):
        pages.append(P("repairs", "Repairs and gear", table(["Date", "What", "Who or where", "Cost"], [0.8, 2, 1.4, 0.8]), part="Gear"))
    pages += [P("games", "Rainy-day ideas", checks(["Tell a story, one sentence each", "Draw the campsite from memory", "Card game evening", "Guess the sound", "Write a postcard", "Plan the next trip"], 1, blank=7, share=1), part="Seen"),
              P("people", "People we met", table(["Name", "From", "Phone or mail"], [1.4, 1.2, 1.8]), part="Seen")]
    return pages


# ---- 19. family history ------------------------------------------------------------------------------------------------------

def _tree(generations=4):
    """An empty chart: one person on the left, parents to the right, and so on."""
    names = ["Person", "Parents", "Grandparents", "Great-grandparents"]

    def draw(c, x0, x1, top, h):
        col = (x1 - x0) / generations
        spots = []
        for g in range(generations):
            n = 2 ** g
            c.text(x0 + g * col + 2, top - 10, names[g], kdp_size(names[g], col - 8), True, GREY)
            for i in range(n):
                y = top - 18 - (h - 18) * (i + 0.5) / n
                spots.append((g, i, y))
                x, wide = x0 + g * col, col - 14
                c.line(x, y, x + wide, y, INK, 1)
                c.text(x, y - 11, "Born", 7.5, False, GREY)
                if g < 3:
                    c.text(x, y - 32, "Died", 7.5, False, GREY)
                if g:
                    parent = top - 18 - (h - 18) * (i // 2 + 0.5) / (n // 2)
                    c.line(x - 7, y, x, y, GREY)
                    c.line(x - 7, y, x - 7, parent, GREY)
                    c.line(x - 14, parent, x - 7, parent, GREY)
    return draw


def kdp_size(text, room):
    size = 9.5
    while width(text, size, True) > room:
        size -= 0.25
    return size


def family_history(_year=None):
    pages = [
        P("aim", "What I want to find out", box("My three main questions", ruled=True), box("What the family already knows", ruled=True), box("Stories I want to check", ruled=True), part="Start"),
        P("short", "How I write names and dates", words("Agree with yourself once, then every page is easy to read."), table(["What", "I write it like this"], [1.6, 3], first=["A date", "About this year", "Before or after", "Maiden name", "Same name twice", "Not proven yet", "A place that changed its name"], rows=10, step=40), box("Short forms I use", ruled=True), part="Start"),
    ]
    for i in range(3):
        pages.append(P("tree", "Family tree chart", picture(_tree(), 590), sub="Chart no. ______", part="Charts"))
    for i in range(2):
        pages.append(P("index", "Index of people", side([table(["Name", "Page"], [3, 0.7])], [table(["Name", "Page"], [3, 0.7])]), part="Index"))
    for i in range(44):
        pages.append(P("person", "Person", fields([("Name", 2), ("Born as", 1.3)], [("Born on", 1), ("in", 1.4)], [("Married on", 1), ("in", 1.4)], [("Died on", 1), ("in", 1.4)], [("Father", 1), ("Mother", 1)], "Married to"),
                       table(["Year", "What happened", "Source no."], [0.7, 3.4, 0.9], rows=8), box("Work, home, character", ruled=True), box("Still open", ruled=True, share=0.6), sub="Page of the tree ______", part="People"))
    for i in range(16):
        pages.append(P("family", "One family", fields([("Husband or partner 1", 1), ("Wife or partner 2", 1)], [("Married on", 1), ("in", 1.4)]), table(["Child", "Born", "Married to", "Died"], [2, 1, 1.8, 1], rows=12), box("Where they lived", ruled=True), box("What I do not know yet", ruled=True), part="Families"))
    for i in range(14):
        pages.append(P("search", "Search log", table(["Date", "Looked for", "Where", "Found", "Next"], [0.8, 1.7, 1.7, 1.5, 1.3], step=34), part="Search log"))
    for i in range(6):
        pages.append(P("sources", "Sources", table(["No.", "Record, book or person", "Where it is", "Copy"], [0.5, 3, 1.8, 0.6], first=list(range(i * 22 + 1, i * 22 + 23)), rows=22, tick=(3,)), part="Sources"))
    ask = [["Where did you live as a child?", "What did your parents do?", "Who came to visit on Sundays?"], ["How did you meet?", "What was the wedding day like?", "Where was your first home?"],
           ["What was your first job?", "What did a normal day look like?", "What was hard?"], ["Who had the same name in the family?", "Where did the family come from?", "Who moved away, and why?"],
           ["Which object has a story?", "Who is in this photo?", "What song did they sing?"], ["What should never be forgotten?", "Who knows more?", "May I write this down?"]]
    for i, three in enumerate(ask):
        pages.append(P("interview", "Family interview", fields([("With", 1.6), ("Date", 0.8)]), *[box(q, ruled=True) for q in three], sub=f"Talk {i + 1}", part="Interviews"))
    for i in range(5):
        pages.append(P("photos", "Photos and papers", table(["What", "Who is on it", "Year", "Kept where"], [1.7, 2, 0.7, 1.5], step=30), part="Photos"))
    for i in range(4):
        pages.append(P("places", "Places", rows_of(4, fields([("Place", 1.4), ("Today called", 1.2)], [("Archive or office", 1.6), ("Open", 0.8)]), lines("Who lived there, and when", n=1)), part="Places"))
    for i in range(3):
        pages.append(P("time", "Time line", table(["Year", "In the family", "In the world"], [0.6, 2.6, 2]), part="Time line"))
    for i in range(3):
        pages.append(P("letters", "Letters and requests", table(["Sent", "To whom", "Question", "Answer on", "Paid"], [0.7, 1.7, 2.2, 0.9, 0.7]), part="Letters"))
    pages += [P("visit", "A day in the archive", fields([("Where", 1.6), ("Date", 0.8)]), checks(["Asked for opening hours", "Ordered the records", "ID", "Pencils", "Phone charged for photos", "List of questions"], 1, blank=3), box("What to look for first", ruled=True), box("What I found", ruled=True), part="Places"),
              P("share", "Who gets a copy", table(["Name", "What", "Given on"], [1.8, 2.4, 1]), part="Letters"), P("next", "What I found out", lines("The best find", share=1), lines("Who should go on with this book", share=0.6), part="Look back")]
    return pages


# ---- 20. meeting minutes ------------------------------------------------------------------------------------------------------

def minutes_book(_year=None):
    pages = [
        P("group", "Our group", fields("Name of the group", [("Founded", 1), ("Members", 1)], [("Usual day", 1), ("Usual place", 1.4)]), table(["Office", "Name", "Phone or mail", "Until"], [1.3, 1.6, 2, 0.8], first=["Chair", "Vice chair", "Secretary", "Treasurer"], rows=10), box("How we vote", ruled=True), part="Our group"),
        P("rules", "Our house rules", box("How many must be present", ruled=True), box("Who sends the invitation, and when", ruled=True), box("Who gets the minutes", ruled=True), part="Our group"),
        P("year", "Meetings of the year", table(["No.", "Date", "Place", "Main topic", "Page"], [0.5, 1, 1.3, 2.6, 0.6], first=list(range(1, 25)), rows=24), part="Our group"),
    ]
    for i in range(2):
        pages.append(P("members", "Members", table(["Name", "Phone", "Mail", "Since"], [1.8, 1.3, 2.2, 0.7]), part="Our group"))
    for i in range(3):
        pages.append(P("here", "Who was there", table(["Name"] + [str(n) for n in range(i * 16 + 1, i * 16 + 17)], [2.8] + [0.42] * 16), sub=f"Meetings {i * 16 + 1} to {i * 16 + 16}", part="Attendance"))
    for i in range(3):
        pages.append(P("decisions", "Decision index", table(["Meeting", "What we decided", "Votes", "Page"], [0.8, 3.8, 0.9, 0.6]), part="Decisions"))
    for i in range(1, 49):
        part = f"Meetings {(i - 1) // 12 * 12 + 1}-{(i - 1) // 12 * 12 + 12}"
        pages += [
            P("meeting", f"Meeting {i}", fields([("Date", 1), ("Starts", 0.7), ("Ends", 0.7)], [("Place", 1.4), ("Led by", 1), ("Written by", 1)]), side([box("Present", ruled=True)], [box("Excused and guests", ruled=True)], share=0.7),
              table(["Topic", "What was said"], [1.3, 3.6], share=2.6, step=30), part=part, foot=f"Meeting {i}", left=True),
            P("outcome", f"Meeting {i}: decisions and tasks", table(["Decision", "Yes", "No", "Abstain"], [4, 0.6, 0.6, 0.8], rows=6), table(["Task", "Who", "Until", "Done"], [3, 1.3, 0.9, 0.6], rows=8, tick=(3,)), box("Money: in, out, balance", ruled=True, share=0.5),
              box("For the next meeting", ruled=True, share=0.6), fields([("Next date", 1), ("Signed", 1.4), ("Signed", 1.4)]), part=part, foot=f"Meeting {i}")]
        if i % 12 == 0:
            pages += [P("open tasks", "Tasks that are still open", table(["From meeting", "Task", "Who", "New date"], [0.9, 3, 1.2, 1]), part="Reviews"),
                      P("review", "Twelve meetings later", box("What we finished", ruled=True), box("What we keep moving", ruled=True), box("Could a meeting be shorter?", ruled=True), part="Reviews")]
    pages += [P("event", "Planning an event", fields([("Event", 1.6), ("Day", 0.8)]), table(["Task", "Who", "Until", "Done"], [3, 1.3, 0.9, 0.6], rows=14, tick=(3,)), box("Budget", ruled=True), part="Extras"),
              P("handover", "For the next secretary", checks(["This book", "Member list", "Keys", "Mail address and list", "Folder with papers", "Dates of next year"], 1, blank=4), box("Good to know", ruled=True), part="Extras")]
    return pages
