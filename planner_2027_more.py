"""planner_2027_more.py — further year planner editions (endless list of V1), same shape as planner_2027_editions.py.

MORE: the pages. SHOP: the words the shop needs for each edition (planner_2027_shop reads them). Each edition has 25 or more
pages of its own, its own day page and a filled example month of an invented person. Records only: no advice about health,
animals, money or law, and no promises.
"""
from planner_pages import C, G, K, L, MONTHS, R, T

HOURS = [f"{h}:00" for h in range(7, 22)]
MORE, SHOP = {}, {}


def S(title, columns, shares, sub="", first=(), h=22):
    """A page that is one table."""
    return title, T("", list(columns), list(shares), [], h, list(first)), sub


def Q(title, *rows, sub=""):
    """A page of writing boxes; every row holds one or more headings."""
    return title, R(*[(1, K(*[L(name) for name in row]) if len(row) > 1 else L(row[0])) for row in rows]), sub


def P(group, *pages):
    return [(group, title, node, sub) for title, node, sub in pages]


def feet(pages, boxes):
    """Writing boxes under the plain lists: {page title: (heading, ...)}; a tick list is ("Heading", "item", ...)."""
    out = []
    for group, title, node, sub in pages:
        names = boxes.pop(title, None)
        if names:
            parts = [C(*name) if isinstance(name, tuple) else L(name) for name in names]
            node = R((3.1, node), (1, K(*parts) if len(parts) > 1 else parts[0]))
        out.append((group, title, node, sub))
    assert not boxes, list(boxes)
    return out


def N(count):
    return [str(n) for n in range(1, count + 1)]


def times_day(left, right, low, hours=HOURS, plan="Plan", main="Three main things"):
    return lambda day: R((1.2, L(main)), (4.6, K((1.1, T("", ["Time", plan], [1, 3.2], [], 20, hours)), (1, R((1.5, left), (1, right))))), (.9, K(*low)))


# ---- nurse shifts -------------------------------------------------------------------------------------------------------
MORE["nurse"] = {
    "name": "2027 Nurse Shift Planner", "who": "nurses and care workers with changing shifts", "short_who": "shifts, rest and own time",
    "tag": "Early, late and night shifts next to your own life.", "theme": "ocean", "look": "calm", "week": "Shifts this week", "month": "Shifts and swaps",
    "first_step": "Write your short words for early, late and night on the page My shift words.",
    "day": lambda day: R((.8, K((1, L("Shift today")), (1, L("From, to")), (1, L("Ward or place")))), (3.4, K((1.2, L("Before and after the shift")), (1, R((1.4, C("Do not forget")), (1, L("My own time")))))), (1.1, K(L("Handed over"), L("Extra minutes"), L("Sleep from, to"))), (.8, L("One good thing today"))),
    "pages": P("Shifts",
        ("My shift words", K((1.3, T("Short words", ["Short", "Shift", "From", "To"], [.8, 1.8, .8, .8], [], 24, ["E", "L", "N", "D", "On call", "Off"])), (1, R((1, L("Who writes the plan")), (1, L("Wishes until which day")), (1, L("Rules for a swap"))))), "Use the same letters in every month."),
        ("Shifts of the year, first half", G("", MONTHS[:6], 31, "Month", None, 6), "One letter in each box. It shows at once which months are heavy."),
        ("Shifts of the year, second half", G("", MONTHS[6:], 31, "Month", None, 6), "One letter in each box."),
        S("Swaps", ["Date", "My shift", "Swapped with", "I give back on", "Agreed"], [.8, .9, 1.5, 1.2, .7], "Written down, a swap is never forgotten."),
        S("Extra hours", ["Date", "Why I stayed", "From, to", "Hours", "Given back"], [.8, 2.2, 1.1, .7, 1], "For your own records. Compare it with your pay slip."),
        S("Weekends I work", ["Weekend of", "Shift", "Free day for it"], [1.2, 1.4, 1.6], "", MONTHS, 26),
        S("Holidays and wishes", ["From", "To", "Asked on", "Agreed", "Who covers"], [.9, .9, .9, .8, 1.6], ""),
        S("On call", ["Date", "From, to", "Called at", "Back home", "Written down"], [.8, 1.1, 1, 1, .9], "")) + P("At work",
        Q("Handover notes: my own way", ("What I always say first",), ("What I ask", "What I forget easily"), ("My order from bed to bed",), sub="Your method only. Never write names or details of patients into this book."),
        ("Start of the shift", R((2, K(C("When I arrive", "Phone away", "Badge and pen", "Plan of the day", "Who is on today"), C("My first hour"))), (1.2, L("Good to know about this ward"))), "Make your own list and tick it in your head."),
        ("Bag and locker", K(C("Bag", "Water bottle", "Something to eat", "Badge", "Hand cream", "Charger", "Spare socks"), C("Locker", "Second shoes", "Spare shirt", "Pens", "Hair ties", "Coins"), C("My own")), ""),
        S("Phone numbers at work", ["Who", "Number", "When to call"], [2, 1.4, 2], "Only numbers of the house.", ["Ward", "Night desk", "Technician", "Kitchen", "Laundry", "Planner"], 24),
        S("Machines I was shown", ["Machine", "Shown on", "By whom", "Again on"], [2, .9, 1.4, .9], ""),
        S("Courses and points", ["Course", "Date", "Hours or points", "Paper is in"], [2.2, .9, 1.1, 1.3], ""),
        S("Papers with an end date", ["Paper", "Valid until", "New one asked", "Done"], [2, 1, 1.2, .6], "", ["Work badge", "Licence card", "First aid course", "Contract", "Parking permit"], 26),
        S("Words I looked up", ["Word", "What it means", "Where I read it"], [1.2, 2.8, 1.4], "", (), 20),
        ("New on this ward", R((1, K(L("Names and faces"), L("Where things are"))), (1.4, T("Week by week", ["Week", "I can do this alone", "I ask about this"], [.6, 2.2, 2.2], [], 26, N(4))), (.8, L("The person I can always ask"))), "For the first month in a new place."),
        S("Team list", ["Name", "Birthday", "Likes to swap", "Coffee or tea"], [1.8, .9, 1.5, 1.2], "Ask before you write down a phone number.", (), 20)) + P("Rest and own time",
        ("Three nights in a row", T("", ["Day", "Sleep from, to", "Meal", "Own thing", "Quiet from"], [1, 1.3, 1.3, 1.6, 1], [], 40, ["Day before", "Night 1", "Night 2", "Night 3", "Day after", "Second day"]), "Plan the days around the nights first."),
        ("Sleep and shifts", G("", ["Early shift", "Late shift", "Night shift", "Slept 7 hours", "Nap", "Walk", "No screen in bed"], 31, "Mark the day", None, 10), "A record for yourself, nothing more."),
        ("Free days worth keeping", R(*[(1, K((1, L("Free from, to")), (2, L("What we do")))) for _ in range(5)]), "A free block without a plan fills itself with errands."),
        S("Food for odd hours", ["Shift", "Before", "In the break", "When I am home"], [.9, 1.6, 1.6, 1.6], "", ["Early", "Early", "Late", "Late", "Night", "Night", "Free"], 38),
        S("Family and my shifts", ["Date", "What is on", "My shift", "Who can go"], [.8, 2.2, .9, 1.6], "School plays, birthdays, visits."),
        ("People I miss", T("", ["Who", "Last seen", "Free at the same time", "Idea"], [1.4, .9, 1.4, 1.8], [], 24), "Friends with normal hours need a date."),
        Q("After a hard shift", ("What happened, in my own words",), ("Who I can talk to", "What helps me"), ("What I leave at the door",), sub="No names. Close the book when you are done."),
        ("Pay slip check", T("", ["Month", "Hours", "Nights", "Sundays", "Slip is right"], [1.2, .9, .9, .9, 1], [], 26, MONTHS), "Compare the slip with your own shift page every month."),
        Q("Looking back at my year of shifts", ("Best team days", "Hardest weeks"), ("What I learned", "What I want to ask for"), ("Next year I would like",))),
    "example": {"who": "EXAMPLE of Tess, an invented nurse.",
        "marks": {1: "E", 2: "E", 3: "Off", 5: "N", 6: "N", 7: "N", 9: "Off: sauna", 12: "L", 13: "L", 16: "Course 9:00", 20: "Wedding of Ana", 24: "Wishes for next month", 28: "N"},
        "plan": {"goal": ["Two free days together"], "dates": ["16 course", "20 wedding"], "todo": ["Swap the 20th", "Hand in wishes", "New shoes"], "done": (0,),
                 "box": ["20th swapped with Jo", "Give back on 27th"], "habits": ["Walk", "Slept 7 h", "Cooked"], "marks": [{0, 2, 3, 8, 9, 10}, {2, 3, 8, 9, 10, 13}, {2, 8, 9, 13}], "good": ["Quiet after the nights"], "change": ["No dentist after a night"]},
        "week": {"Main": ["Sleep after the nights", "Hand in wishes", "Gift for Ana"], "Box": ["Mon, Tue: night", "Fri, Sat: late"], "Monday": ["N 20:45"], "Tuesday": ["Sleep until 14:00", "N 20:45"], "Wednesday": ["Off, long walk"],
                 "Thursday": ["Course 9:00"], "Friday": ["L 13:00"], "Saturday": ["L 13:00"], "Sunday": ["Off, brunch"], "Notes": ["Ask: free on day 27?"]}},
}
SHOP["nurse"] = dict(name="Nurse Shift", made_for="nurses", keys=("nurse", "nurses", "shift", "shifts"), tags=["nurse planner", "2027 planner", "shift planner", "shift work", "printable planner"],
    problem="Changing shifts make every week different, and own time is planned last or not at all.",
    more="You see the shifts of the whole year in one look, swaps and extra hours in writing, and a page for three nights in a row. Courses, papers with an end date and wishes for free days have their own lists, and there is room for friends with normal hours.")

# ---- teacher grade book ----------------------------------------------------------------------------------------------------
GRADES = ("", T("", ["Name"] + [""] * 10, [2.4] + [.75] * 10, [], 16, [""] * 26))
MORE["gradebook"] = {
    "name": "2027 Teacher Grade Book Planner", "who": "teachers who keep marks, homework and reading records on paper", "short_who": "marks and records",
    "tag": "Marks, homework and records for six groups.", "theme": "calm_sage", "look": "calm", "week": "To mark this week", "month": "Tests to give back",
    "first_step": "Write the names of your first group once, in pencil, and count the lines you need.",
    "day": lambda day: R((3, T("", ["Group", "Taught today", "Homework given", "Not here"], [.8, 2, 1.8, 1.2], [], 28, N(6))), (1.5, K(C("To mark"), L("Marks to write in"))), (1, K(L("Extra help given"), L("Say this at home time")))),
    "pages": P("Marks",
        ("How I give marks", R((1.6, T("", ["Kind of work", "How much it counts", "How many in a term"], [2, 1.4, 1.4], [], 26, ["Written test", "Short test", "Homework", "Talk", "Project", "Taking part"])), (1, L("My scale: points and marks")), (.8, L("Work handed in late"))), "Write it once, tell it in the first lesson, and stay with it."),
        *[(f"Marks: group {n}", GRADES[1], "Write the date and the kind of work at the top of each column.") for n in range(1, 7)],
        ("Points into marks", K(T("Test 1", ["Points", "Mark", "How many"], [1, 1, 1], [], 24), T("Test 2", ["Points", "Mark", "How many"], [1, 1, 1], [], 24), T("Test 3", ["Points", "Mark", "How many"], [1, 1, 1], [], 24)), "How many in each line shows if a test was too hard."),
        S("Term marks", ["Name", "Written", "Oral", "Homework", "Term", "Talked about"], [2.2, .8, .8, .9, .7, 1.1], "", (), 17)) + P("Homework and tests",
        *[(f"Homework check: group {n}", G("", [], 24, "Name", None, 26, [""] * 24), "A tick for done, a dot for late, empty for missing.") for n in (1, 2, 3)],
        S("Tests I plan", ["Group", "Topic", "Date", "Told them on", "Copies"], [.7, 2, .8, 1, .7], "Two tests in one week are hard for every class."),
        S("Tests to give back", ["Group", "Test", "Written on", "Marked", "Given back"], [.7, 2, .9, .8, .9], ""),
        S("Who writes later", ["Name", "Group", "Missed test", "New date", "Done"], [1.6, .7, 1.6, .9, .6], ""),
        S("Mistakes that many made", ["Test", "Mistake", "How many", "I explain it again on"], [1.1, 2.4, .8, 1.4], "The best plan for the next lesson."),
        ("Marking plan", T("", ["Pile", "Sheets", "Minutes for one", "Days", "Done"], [2, .7, 1.1, 1.4, .6], [], 26), "Thirty sheets at six minutes are three hours. Spread them.")) + P("Records",
        ("Reading record", T("", ["Name", "Book or text", "Date", "Read aloud", "Next step"], [1.5, 1.8, .7, .8, 1.6], [], 20), ""),
        ("Talks and presentations", T("", ["Name", "Topic", "Date", "Voice", "Content", "Mark"], [1.5, 1.9, .7, .6, .7, .6], [], 20), ""),
        ("Projects", T("", ["Group of", "Topic", "First look", "Hand in", "Mark"], [2, 1.8, .9, .8, .6], [], 26), ""),
        S("Taking part in lessons", ["Name", "Week 1", "Week 2", "Week 3", "Week 4", "Word for the report"], [1.6, .6, .6, .6, .6, 1.8], "A quick sign each Friday is fairer than a memory in June.", (), 18),
        S("Can do this", ["Name", "Goal 1", "Goal 2", "Goal 3", "Goal 4", "Goal 5"], [2.2, .8, .8, .8, .8, .8], "Write the five goals of the unit at the top of the columns.", (), 18),
        S("Help and extra tasks", ["Name", "Needs", "What we tried", "Since", "Better"], [1.4, 1.8, 1.8, .7, .6], "Private page."),
        ("Report words", K(L("Good words for strengths"), L("Kind words for next steps")), "Collect them during the year, not on the last evening."),
        S("Reports", ["Name", "Draft", "Read again", "Signed", "Given out"], [2.4, .7, .9, .7, .9], "", (), 17)) + P("Groups",
        ("Six groups in one look", T("", ["Group", "Room and time", "How many", "Book", "We are at page"], [.9, 1.8, .8, 1.6, 1.2], [], 40, N(6)), "Look here when a plan changes at eight in the morning."),
        S("Talks about marks", ["Date", "Name, with whom", "Question", "We agreed"], [.7, 1.6, 1.8, 2], "Private page."),
        ("End of term", R((2, K(C("Marks", "All tests given back", "Late tests written", "Term marks added", "Counted twice"), C("Papers", "Lists handed in", "Reports signed", "Folders sorted"))), (1, L("What I change in my marking next term"))), "")),
    "example": {"who": "EXAMPLE of Mr Okoro, an invented teacher.",
        "marks": {3: "Test 7a, forces", 8: "Give back 7a", 10: "Talks 8c start", 15: "Homework check", 17: "Test 9b", 22: "Give back 9b", 24: "Late tests 14:00", 29: "Term marks ready"},
        "plan": {"goal": ["Every test back in five days"], "dates": ["17 test 9b", "29 term marks"], "todo": ["Copy test 9b", "Mark 7a", "Reading record"], "done": (0, 1),
                 "box": ["7a on the 8th", "9b on the 22nd"], "habits": ["Mark 10 sheets", "Home by five", "No marking on Sunday"], "marks": [{0, 1, 2, 5, 6, 7}, {1, 2, 7, 8}, {4, 11}], "good": ["Talks in 8c"], "change": ["Shorter tests"]},
        "week": {"Main": ["Mark test 9b", "Two talks in 8c", "Write marks in"], "Box": ["9b, 28 sheets", "8c talks"], "Monday": ["Talks 8c, 1 and 2"], "Tuesday": ["10 sheets"], "Wednesday": ["10 sheets", "Test 9b back tomorrow"],
                 "Thursday": ["Give back 9b"], "Friday": ["Late tests 14:00"], "Saturday": ["Free"], "Sunday": ["Free"], "Notes": ["Mia writes on the 24th"]}},
}
SHOP["gradebook"] = dict(name="Teacher Grade Book", made_for="teachers", keys=("grade", "gradebook", "marks", "homework"), tags=["grade book", "teacher planner", "2027 planner", "teacher records", "homework tracker"],
    problem="Marks on loose sheets are hard to add up at the end of a term, and somebody always asks about one of them.",
    more="Six groups have their own mark sheets with 26 lines, and three have a homework check with 24 columns. Tests are planned, marked and given back on lists, late tests have their own page, and there are records for reading, talks, projects and reports.")

# ---- garden year --------------------------------------------------------------------------------------------------------------
MORE["garden"] = {
    "name": "2027 Garden Year Planner", "who": "homeowners and gardeners with beds, pots or a small plot", "short_who": "beds, seeds and harvest",
    "tag": "Sowing, planting and harvest on real dates.", "theme": "calm_sage", "look": "calm", "week": "In the garden", "month": "Sow, plant, pick",
    "first_step": "Draw your beds on the page Plan of my garden, even if it is only one bed.",
    "day": lambda day: R((.9, K(L("Weather"), L("Rain or watering"), L("Coldest, warmest"))), (3, K((1.2, C("To do outside")), (1, R((1, L("Sown or planted")), (1, L("Picked")))))), (1.6, L("What I saw: leaves, flowers, animals")), (.8, L("For tomorrow"))),
    "pages": P("Plan",
        ("Plan of my garden", R((4, ("dots", "One dot is one step or one foot")), (.7, L("North is, sun from, shade from"))), "Draw it in pencil. Fences and trees first."),
        ("Beds this year", T("", ["Bed", "Early", "Main crop", "Late", "Next year"], [.7, 1.3, 1.6, 1.3, 1.3], [], 34, N(12)), "A different family in each bed every year."),
        ("Pots and balcony", T("", ["Pot", "Size", "Plant", "Sun", "Fed on"], [.6, .8, 2, .8, 1.2], [], 24, N(10)), ""),
        S("Wish list of plants", ["Plant", "Why", "Where it could stand", "Bought"], [1.6, 1.8, 1.6, .7], "Look at the free places before you buy."),
        ("Garden year at one look", T("", ["Month", "Sow", "Plant out", "Look after", "Pick"], [1, 1.4, 1.4, 1.4, 1.4], [], 36, MONTHS), "Fill it in for your own place. Dates differ from garden to garden."),
        ("First and last frost", R((1.4, T("My own record", ["Year", "Last frost in spring", "First frost in autumn"], [.7, 1.6, 1.6], [], 26, ["2024", "2025", "2026", "2027"])), (1, L("What the neighbours say")), (1, L("What I cover, and with what"))), "Two or three years of your own notes help more than any table.")) + P("Seeds and plants",
        S("Seed box", ["Sort", "Bought", "Good until", "How much is left"], [2.2, .9, .9, 1.4], "Go through the box in January.", (), 18),
        S("Sowing diary", ["Date", "Sort", "Where", "Came up", "How many"], [.8, 1.8, 1.2, .9, .8], "", (), 18),
        S("Sowing diary, second page", ["Date", "Sort", "Where", "Came up", "How many"], [.8, 1.8, 1.2, .9, .8], "", (), 18),
        S("Young plants", ["Sort", "Moved to pots", "Outside by day", "Planted out", "Alive"], [1.7, 1.1, 1.1, 1.1, .7], ""),
        S("Bulbs", ["Sort", "Where", "Planted", "Flowered from", "Again next year"], [1.6, 1.4, .8, 1.1, 1.1], "Write down the place, or you will dig them up."),
        ("Plant card", R(*[(1, K((1.2, L("Name, sort, bought on")), (1, L("Likes")), (1.2, L("How it did here")))) for _ in range(5)]), "Copy this page for the plants you want to know better."),
        S("Trees and bushes", ["Name", "Planted", "Cut on", "Flowers", "Fruit"], [1.8, .8, .9, .9, 1], "")) + P("Work",
        ("Watering plan", G("", ["Beds", "Pots", "Greenhouse", "Lawn", "New plants"], 31, "Mark the day", None, 9), "Copy it for the dry months."),
        ("Weekly walk", K(C("Look at", "New leaves", "Holes in leaves", "Dry pots", "Ripe things", "Open gates"), C("Do at once", "Pull ten weeds", "Tie up one plant", "Empty one bucket"), C("My own")), "Ten minutes with a cup of tea."),
        S("Animals on the plants", ["Date", "Plant", "What I saw", "What I did", "Helped"], [.7, 1.1, 1.6, 1.6, .7], ""),
        S("Compost and soil", ["Date", "Where", "What I added", "How much"], [.8, 1.4, 2, 1], ""),
        ("Tools and shed", R((1.4, T("", ["Tool", "Clean", "Sharp", "Repair"], [2, .7, .7, 1.4], [], 22, ["Spade", "Fork", "Shears", "Knife", "Hose", "Mower"])), (1, K(C("Before winter", "Water off", "Hose empty", "Pots inside", "Shed closed"), L("To buy or borrow")))), ""),
        S("Jobs for a dry weekend", ["Job", "Helpers", "Hours", "Done"], [2.6, 1.2, .7, .6], ""),
        S("What the garden costs me", ["Date", "What", "Where", "Paid"], [.8, 2.2, 1.4, .8], "")) + P("Harvest and joy",
        S("Harvest", ["Date", "What", "How much", "From which bed"], [.8, 1.8, 1.1, 1.2], "", (), 18),
        S("Harvest, second page", ["Date", "What", "How much", "From which bed"], [.8, 1.8, 1.1, 1.2], "", (), 18),
        S("Stored for winter", ["What", "Jars or bags", "Made on", "Eat until", "Left"], [1.8, 1, .9, .9, .7], ""),
        S("Seeds I saved", ["From which plant", "Taken on", "Dry on", "Put into"], [2, .9, .9, 1.4], ""),
        S("Swapped and given away", ["With whom", "I gave", "I got", "Date"], [1.4, 1.7, 1.7, .8], ""),
        S("Birds, bees and visitors", ["Date", "Who came", "Where", "What it did"], [.8, 1.6, 1.4, 1.8], ""),
        Q("Gardens I visited", ("Where and when", "What I liked"), ("Idea for my garden",), ("Where and when", "What I liked"), ("Idea for my garden",)),
        Q("The garden year, looking back", ("Grew well", "Did not grow"), ("Best day outside", "Too much work"), ("Next year in bed 1", "Never again"))),
    "example": {"who": "EXAMPLE of Henk, an invented gardener.",
        "marks": {2: "Sow tomatoes inside", 6: "Clean the shed", 9: "Prune roses", 13: "Seed swap 11:00", 17: "Peas outside", 20: "Compost on bed 2", 24: "Pots for tomatoes", 28: "First salad", 31: "Potatoes"},
        "plan": {"goal": ["Two beds ready by the 20th"], "dates": ["13 seed swap", "31 potatoes"], "todo": ["Seed box", "Sticks for peas", "Repair the hose"], "done": (0, 1),
                 "box": ["Sow: tomatoes, peas", "Pick: last leeks"], "habits": ["Walk round", "Water pots", "Ten weeds"], "marks": [{0, 1, 2, 4, 5, 6, 8}, {1, 4, 7, 10}, {2, 5, 8}], "good": ["Peas came up in ten days"], "change": ["Label every pot"]},
        "week": {"Main": ["Compost on bed 2", "Label the pots", "Peas outside"], "Box": ["Sow salad", "Pick leeks"], "Monday": ["Look at the seedlings"], "Tuesday": ["Rain, sort seeds"], "Wednesday": ["Peas in bed 3"],
                 "Thursday": ["Water the pots"], "Friday": ["Buy sticks"], "Saturday": ["Compost, two hours"], "Sunday": ["Garden visit"], "Notes": ["Blackbird builds a nest"]}},
}
SHOP["garden"] = dict(name="Homeowner Garden", made_for="home gardeners", keys=("garden", "gardeners", "homeowner", "homeowners", "seeds", "harvest"), tags=["garden planner", "2027 planner", "garden journal", "seed tracker", "printable planner"],
    problem="Where the tulips are and which tomato was the good one is forgotten by the next spring.",
    more="Draw your beds, plan early, main and late crops, and keep a sowing diary. Seed box, bulbs, pots and trees have their own lists, and later in the year there are pages for watering, harvest, stored jars and saved seeds.")

# ---- pet care ------------------------------------------------------------------------------------------------------------------
MORE["pet"] = {
    "name": "2027 Pet Care Planner", "who": "pet owners who share the care of dogs, cats or small animals", "short_who": "animals at home",
    "tag": "Food, walks, visits and notes for up to four animals.", "theme": "terracotta", "look": "calm", "week": "For the animals", "month": "Visits and food",
    "first_step": "Fill in one page called Who lives here for the animal that needs the most care.",
    "day": lambda day: R((2.6, T("", ["Animal", "Food", "Water", "Out or play", "Who did it"], [1.2, 1, .7, 1.4, 1.1], [], 34, N(4))), (1.8, K(C("To do for them"), L("What I noticed"))), (1.4, K(L("My own three things"), L("Funny moment")))),
    "pages": P("Our animals",
        *[(f"Who lives here: animal {n}", R((1, K((2, L("Name, kind, colour")), (1, L("Born, came to us")))), (1.4, T("Good to know", ["What", "Our animal"], [1.2, 3], [], 22, ["Chip or ring number", "Weight when it came", "Food", "Eats at", "Afraid of", "Loves", "Sleeps"])), (1, K(L("Words it knows"), L("What it must not do")))), "") for n in (1, 2, 3)],
        ("Weight in 2027", T("", ["Month", "Animal 1", "Animal 2", "Animal 3", "Animal 4"], [1.2, 1, 1, 1, 1], [], 30, MONTHS), "Same scales, same time of day."),
        S("Papers of the animals", ["Paper", "Animal", "Number", "Valid until", "Is in"], [1.6, 1, 1.4, 1, 1], "", ["Chip register", "Travel paper", "Insurance", "Tax or licence", "Vet card"], 28),
        ("Family tree and first days", R((1, K(L("Mother"), L("Father"))), (1, L("Where it came from and who gave it to us")), (1.6, L("The first week at home"))), "")) + P("Every day",
        ("Who does what", T("", ["Job"] + ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], [1.8] + [.8] * 7, [], 34, ["Morning food", "Evening food", "Fresh water", "Clean place", "Long walk", "Brush", "Play"]), "Hang a copy next to the food."),
        ("Walks", G("", [], 31, "Who went", None, 12), "One box for each long walk."),
        S("Good walks near us", ["Way", "Minutes", "Off the lead", "Water", "Best time"], [2, .8, .9, .7, 1.1], ""),
        S("Food: what and how much", ["Animal", "Food", "How much", "Morning", "Evening"], [1, 1.8, .9, .8, .8], "Ask your vet before you change the food."),
        S("Food shopping", ["What", "Bought", "Opened", "Lasts until", "Buy again"], [1.8, .8, .8, 1, .9], "Two weeks before it is empty."),
        ("Clean places", T("", ["Place", "Every day", "Every week", "Every month"], [1.4, 1.4, 1.4, 1.4], [], 34, ["Bowls", "Bed", "Box or tray", "Cage or tank", "Brushes", "Car blanket", "Toys"]), ""),
        S("Training diary", ["Date", "What we practised", "Minutes", "How it went"], [.8, 2, .8, 2], "Five minutes, then stop while it is fun."),
        S("New things, met slowly", ["What is new", "First time", "How it was", "Again on"], [1.8, .9, 2, .9], "Bus, vacuum cleaner, other dogs, visitors.")) + P("Visits and notes",
        S("Vet visits", ["Date", "Animal", "Why", "What was said", "Next visit"], [.7, .9, 1.3, 2, .9], "Write down what the vet says. This book gives no advice."),
        S("Vaccinations and worm dates", ["Animal", "What", "Given on", "Again on", "In the pass"], [1, 1.6, .9, .9, .8], "Dates come from your vet."),
        S("Medicine from the vet", ["Animal", "What", "How often", "From", "Until", "Given"], [1, 1.4, 1, .7, .7, .8], "Copy it exactly from the label."),
        Q("Questions for the next visit", ("What I noticed, since when",), ("What I want to ask", "What I was told"), ("What we do now",)),
        S("What I noticed", ["Date", "Animal", "Eating, drinking, walking, sleeping", "Told the vet"], [.7, .9, 3, .9], "Small things are easier to explain when they are written down."),
        ("Coat, claws, teeth", G("", ["Brushed", "Claws looked at", "Teeth", "Ears looked at", "Bath"], 31, "Mark the day", None, 9), "")) + P("When we are away",
        ("Sheet for the pet sitter", R((1, K(L("Names of the animals"), L("Our phone, and where we are"))), (1.8, T("A normal day", ["Time", "What", "How much"], [.8, 2.6, 1], [], 22)), (1, K(L("Vet: name, phone, address"), L("Never do this"))), (.7, L("Keys, lamps, post"))), "Copy it and leave it on the kitchen table."),
        ("Travel with an animal", K(C("Papers", "Travel paper", "Vet card", "Collar number"), C("Bag", "Food for all days", "Bowl", "Own blanket", "Lead", "Bags", "Towel"), C("My own")), ""),
        S("Sitters and helpers", ["Name", "Phone", "Knows which animal", "Free when"], [1.4, 1.2, 1.4, 1.4], ""),
        S("What they cost me", ["Date", "What for", "Animal", "Paid"], [.8, 2.2, 1, .8], "", (), 18),
        ("If one of them runs away", R((1, L("What it looks like, chip number")), (1.6, T("Whom to call", ["Who", "Phone"], [2, 1.6], [], 24, ["Neighbours", "Vet", "Animal shelter", "Police or town office", "Chip register"])), (1, L("Where it likes to go"))), "Fill it in today, hope you never need it."),
        ("Birthdays and small stories", T("", ["Date", "Who", "What happened"], [.8, 1, 3.4], [], 26), "The page your family will read again."),
        Q("Our year with them", ("Best walk", "Best sleeping place"), ("Learned this year", "Still wild"), ("Next year we want to",))),
    "example": {"who": "EXAMPLE of the Lund family, invented, with dog Pip and cat Miso.",
        "marks": {1: "Weigh both", 4: "Food: buy", 8: "Vet, Pip 16:30", 12: "Dog class 10:00", 15: "Clean the bed", 19: "Sitter comes to look", 23: "Trip, Pip with us", 26: "Miso with Ella", 30: "Claws"},
        "plan": {"goal": ["Pip waits at the door"], "dates": ["8 vet", "23 to 26 trip"], "todo": ["Sheet for Ella", "Travel paper", "New lead"], "done": (0,),
                 "box": ["Vet on the 8th", "Food lasts until 5 April"], "habits": ["Long walk", "Brush Miso", "Training"], "marks": [{0, 1, 2, 3, 5, 6, 7, 9}, {2, 5, 9, 12}, {0, 1, 3, 4, 8}], "good": ["Pip stayed calm in the bus"], "change": ["Brush every third day"]},
        "week": {"Main": ["Sheet for the sitter", "Pack for Pip", "Brush Miso"], "Box": ["Food, two bags", "Ask about the pill"], "Monday": ["Vet 16:30"], "Tuesday": ["Training 5 min"], "Wednesday": ["Wash the bed"],
                 "Thursday": ["Ella comes 18:00"], "Friday": ["Pack"], "Saturday": ["Trip, train 9:05"], "Sunday": ["Long walk by the lake"], "Notes": ["Miso hides from the box"]}},
}
SHOP["pet"] = dict(name="Pet Owner Care", made_for="pet owners", keys=("pet", "pets", "dog", "cat"), tags=["pet care planner", "2027 planner", "dog planner", "pet sitter sheet", "printable planner"],
    problem="When several people feed one dog, it eats twice or not at all, and the vet card is never where it should be.",
    more="Three animals have a page of their own, and four fit on the day page. There are lists for vet visits and dates, a plan of who does what, walks, training and food shopping, and a sheet for the pet sitter that you copy and leave on the table.")

# ---- fitness year -----------------------------------------------------------------------------------------------------------
MORE["fitness"] = {
    "name": "2027 Fitness Planner", "who": "beginners who train at home, outside or in a gym", "short_who": "training and rest days",
    "tag": "Training, rest and small steps on real dates.", "theme": "ocean", "look": "calm", "week": "Training this week", "month": "Training and rest",
    "first_step": "Choose two training days that are free in most weeks, not five.",
    "day": lambda day: R((.9, K(L("Training or rest"), L("When and where"), L("Slept"))), (3, T("", ["Exercise or way", "Sets", "Times or minutes", "Weight or distance", "How it felt"], [2, .6, 1.1, 1.2, 1.2], [], 24, [""] * 8)), (1.3, K(L("Other things today"), L("Food and water, a short note"))), (.7, L("For next time"))),
    "pages": P("Where I start",
        Q("Why I train", ("What I want to be able to do",), ("What stopped me last time", "What I do differently"), ("Who trains with me", "Who asks me how it goes"), sub="Ask a doctor first if you are not sure what is right for you."),
        ("My normal week", T("", ["", "Work and family", "Possible time", "Plan"], [1, 2, 1.2, 1.4], [], 38, ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]), "Look for time that is really there."),
        ("Four goals, four quarters", R(*[(1, K((.7, L(f"Quarter {n}")), (1.6, L("Goal, small and clear")), (1, L("Reached on")))) for n in (1, 2, 3, 4)]), ""),
        ("Where I am today", T("", ["Test", "January", "April", "July", "October"], [2, 1, 1, 1, 1], [], 28, ["Walk 20 minutes: distance", "Stand on one leg: seconds", "Push-ups, any kind", "Squats in one minute", "Reach to the toes", "Stairs without a break"]), "Only compare with yourself. Stop when something hurts."),
        S("Measures, if I want to", ["Date", "What", "Number", "Note"], [.8, 1.6, .9, 2.2], "This page may stay empty. How you feel counts too.")) + P("Training plans",
        *[(f"Plan {letter}", R((.6, K((2, L("Name of the plan")), (1, L("Days")))), (4, T("", ["Exercise", "Sets", "Times", "Weight", "Rest"], [2.6, .7, .8, .9, .7], [], 26))), "Write the plan once and copy it into your days.") for letter in "ABC"],
        ("Warming up and slowing down", K(C("Before", "Walk fast 3 minutes", "Turn arms and hips", "Two easy rounds"), C("After", "Walk slowly", "Long breaths", "Stretch legs", "Stretch back"), C("My own")), ""),
        S("My exercises", ["Exercise", "For which part", "How I do it well", "Page or video"], [1.5, 1.2, 2.4, 1.1], "", (), 24),
        ("Ten minutes are enough", R(*[(1, K((1, L("Small training for")), (2.4, L("What, how many, how long")))) for _ in range(5)]), "For days when the big plan does not fit."),
        S("Training without a gym", ["Place", "What is there", "Good for", "Open"], [1.5, 1.8, 1.6, .9], "Park, stairs, playground, living room.")) + P("Diary",
        S("Strength diary", ["Date", "Exercise", "Weight", "Sets and times", "Next time"], [.7, 1.8, .8, 1.3, 1], "", (), 18),
        S("Strength diary, second page", ["Date", "Exercise", "Weight", "Sets and times", "Next time"], [.7, 1.8, .8, 1.3, 1], "", (), 18),
        S("Running and walking", ["Date", "Way", "Distance", "Time", "Weather, shoes"], [.7, 1.8, .9, .8, 1.6], "", (), 18),
        S("Cycling and swimming", ["Date", "Where", "Distance", "Time", "How it felt"], [.7, 1.8, .9, .8, 1.6], "", (), 18),
        S("Classes and courses", ["Day", "Class", "Teacher", "Place", "Paid until"], [.8, 1.6, 1.2, 1.2, .9], ""),
        S("Team and matches", ["Date", "Against", "Where", "Result", "My part"], [.7, 1.6, 1.4, .8, 1.6], ""),
        ("Training days of the year", G("", MONTHS, 31, "Month", None, 12), "Colour every training day. Rest days belong to the plan.")) + P("Rest, food, things",
        ("Rest and sleep", G("", ["Rest day", "Slept well", "Stretched", "Outside", "Early to bed"], 31, "Mark the day", None, 9), "A record for yourself, nothing more."),
        S("Something hurts", ["Date", "Where", "When it began", "What I left out", "Better on"], [.7, 1.1, 1.5, 1.8, .9], "A list to show to a doctor or a trainer. This book gives no advice."),
        S("Meals that suit training days", ["Meal", "Before or after", "Quick to make", "Liked it"], [2.4, 1.1, 1, .8], ""),
        ("Bag and clothes", K(C("Bag", "Bottle", "Towel", "Shoes", "Lock", "Gym card"), C("Outside in winter", "Lamp", "Gloves", "Bright jacket"), C("To buy or repair")), ""),
        S("Shoes and gear", ["What", "Bought", "Used since", "Next check"], [2.2, .9, 1.2, 1], ""),
        S("Events I would like to join", ["Date", "Event", "Sign up until", "How far, how long", "Done"], [.7, 1.9, 1, 1.4, .6], ""),
        ("Twelve weeks to one event", T("", ["Week", "Three trainings", "Longest one", "How it was"], [.6, 2.4, 1.2, 1.6], [], 30, N(12)), "Easy weeks in 4 and 8, and a short one before the day."),
        Q("Days when I did not want to", ("What I told myself",), ("What helped", "What did not"), ("The smallest thing I can still do",)),
        Q("My training year, looking back", ("I can do this now", "I still find this hard"), ("Best training", "Best company"), ("Next year",))),
    "example": {"who": "EXAMPLE of Rui, an invented person.",
        "marks": {2: "Plan A", 4: "Walk 40 min", 6: "Plan B", 9: "Plan A", 11: "Swim", 13: "Rest", 16: "Plan A", 18: "Class 18:30", 20: "Hike with Lea", 23: "Plan B", 27: "Test: stairs", 30: "Plan A"},
        "plan": {"goal": ["Eight trainings this month"], "dates": ["20 hike", "27 test"], "todo": ["New laces", "Ask about the class", "Write plan B"], "done": (1, 2),
                 "box": ["Tuesday and Friday", "Rest on 13th and 14th"], "habits": ["Stretch", "Outside", "Bed by 11"], "marks": [{0, 1, 3, 5, 8, 9}, {0, 1, 2, 4, 5, 6, 9}, {0, 3, 4, 7}], "good": ["The hike with Lea"], "change": ["Pack the bag in the evening"]},
        "week": {"Main": ["Two trainings", "Bag packed the evening before", "Hike on Saturday"], "Box": ["Tue: plan A", "Thu: class"], "Monday": ["Rest"], "Tuesday": ["Plan A, 40 min"], "Wednesday": ["Walk at lunch"],
                 "Thursday": ["Class 18:30"], "Friday": ["Rest, stretch"], "Saturday": ["Hike with Lea"], "Sunday": ["Rest"], "Notes": ["Knee fine after the hike"]}},
}
SHOP["fitness"] = dict(name="Beginner Fitness", made_for="beginners", keys=("fitness", "training", "workout", "exercise"), tags=["fitness planner", "2027 planner", "workout planner", "training log", "printable planner"],
    problem="Most training plans end in February, because they were made for a week that nobody has.",
    more="Write three plans and copy them into your days. There are diaries for strength, running, cycling and classes, a page with small trainings for full days, twelve weeks to one event, and a year page that shows training and rest.")

FEET = {
    "nurse": {
        "Swaps": ("I still owe a day to", "Somebody owes me"), "Extra hours": ("Hours of last year", "Talked about it on"), "Weekends I work": ("Two weekends I want to keep free",),
        "Holidays and wishes": ("Days I have left", "School holidays near me"), "On call": (("Ready before I sleep", "Phone is loud", "Clothes on the chair", "Keys and badge"), "Quick way to work"),
        "Machines I was shown": ("I am not sure yet about",), "Courses and points": ("Points I need this year", "Courses I would like"), "Team list": ("Next evening out together",),
        "Family and my shifts": ("Dates I cannot move",), "People I miss": ("One call this week", "One visit this month")},
    "gradebook": {
        "Term marks": ("Marks I want to look at again",), "Tests I plan": ("Weeks without a test", "Rooms and helpers"), "Tests to give back": ("What I say when I give it back",),
        "Who writes later": ("Where and with whom",), "Mistakes that many made": ("A better way to explain it",), "Marking plan": (("Before I begin", "Answer sheet ready", "Points for each task", "First five read twice"), "Reward after the pile"),
        "Projects": ("How I give the marks", "Material I lend"), "Help and extra tasks": ("Who can help",), "Reports": ("Last day to hand in",), "Reading record": ("Books that worked",)},
    "garden": {
        "Pots and balcony": ("Mix of soil and feeding",), "Wish list of plants": ("Free places in the garden",), "Seed box": ("To buy this spring", "Too old, sow them thick"),
        "Sowing diary, second page": ("Sorts I would sow again", "Too early or too late"), "Young plants": (("Every morning in spring", "Lid open", "Not too wet", "Turn the trays"), "Cold nights: who is inside"),
        "Bulbs": ("Colours I miss in April",), "Trees and bushes": ("Ask somebody who knows",), "Animals on the plants": ("Plants that stayed healthy",), "Compost and soil": ("Never put on it", "Ready to use from"),
        "Jobs for a dry weekend": (("Weather is dry", "Tools ready", "Helpers told", "Cake for later"), "Must be done before winter"), "What the garden costs me": ("Free this year: found, swapped, saved",),
        "Harvest, second page": ("Best of the year", "Too much of it, plant less"), "Stored for winter": ("How we liked it",), "Seeds I saved": ("Do not mix up",), "Birds, bees and visitors": ("Flowers they came to", "Water and quiet places")},
    "pet": {
        "Papers of the animals": ("Where the folder is",), "Good walks near us": ("Places we avoid", "Dogs and people we like to meet"), "Food: what and how much": ("Treats of the day count too",),
        "Food shopping": ("Where it is cheapest", "It did not like"), "Clean places": ("Cleaner that is safe for animals",), "Training diary": ("Our words and hand signs", "Next small step"),
        "New things, met slowly": ("Signs that it is too much",), "Vet visits": ("Phone and opening times", "Phone at night"), "Vaccinations and worm dates": ("The vet reminds us by",),
        "Medicine from the vet": ("Trick to give it", "Ask the vet if"), "What I noticed": ("Tell the vet at once when",), "Sitters and helpers": ("Small thank-you for them",), "What they cost me": ("Bigger things next year",),
        "Birthdays and small stories": ("Photo to print",)},
    "fitness": {
        "Where I am today": ("How I felt in January", "How I felt in October"), "Measures, if I want to": ("What I am glad about",), "My exercises": ("I want to learn these",), "Training without a gym": ("In the rain",),
        "Strength diary, second page": ("Heavier from next week", "Stay here for now"), "Running and walking": ("My favourite way", "Next longer way"), "Cycling and swimming": ("Check the bike on", "Pool opening times"),
        "Classes and courses": ("Try once this year",), "Team and matches": ("Lifts and shirts",), "Something hurts": ("Questions for the doctor or trainer",), "Meals that suit training days": ("Always at home", "Quick after training"),
        "Shoes and gear": ("Borrow before I buy",), "Events I would like to join": ("Who comes along",)},
}
for _name, _boxes in FEET.items():
    MORE[_name]["pages"] = feet(MORE[_name]["pages"], dict(_boxes))
