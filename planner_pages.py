"""planner_pages.py — the page library of the deep planners (T2-E): plain data, drawn by pdf_book.Book.

A page is (title, layout, line under the title). SETS maps a kind of page (day, week, goal, habit ...) to its pages;
{t} in a title is replaced by the page name of the approved draft, or by the plain name of the set.
Every filled page says EXAMPLE and shows an invented person. No medical, money or income advice.
"""
EX = "EXAMPLE of an invented person. The next page is yours."
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def L(heading, hint="", *example):
    return ("lines", heading, hint, list(example))


def C(heading, *items, hint="", done=()):
    return ("checks", heading, list(items), hint, tuple(done))


def T(heading, columns, shares=None, rows=(), h=20, first=()):
    return ("table", heading, columns, shares, [list(r) for r in rows], h, list(first))


def R(*parts):
    return ("rows", list(parts))


def K(*parts):
    return ("cols", [p if isinstance(p[0], (int, float)) else (1, p) for p in parts])


def G(heading, rows=(), columns=31, label="Habit", marks=None, count=None, headers=None):
    return ("grid", heading, list(rows), columns, label, marks, count, headers)


HOURS = [f"{h}:00" for h in range(6, 22)]
DAY = [
    ("{t}: filled example", R(
        (1.5, K(L("Three things that count", "", "Finish the report", "Call the school", "Walk after lunch"), L("Only if there is time", "", "Sort the post", "Order printer paper"))),
        (4.6, K((1.3, T("Hours", ["Time", "Plan"], [1, 4], [["", "Coffee, look at this page"], ["", "Report, phone away"], ["", "Report, last part"], ["", "Call the school"], ["", "Lunch and walk"], ["", "Answer messages"]], 20, ["7:30", "8:00", "9:00", "10:30", "12:30", "14:00", "", "", "", ""])),
                (1, R((1.4, C("Small jobs", "Water the plants", "Book the dentist", "Return the book", "Reply to Sam", done=(0, 3))), (1, L("Good to remember", "", "Rain after four", "Keys are with Lena")))))),
        (1.1, L("How it went", "", "Report done by 10. The call took longer than I thought."))), EX),
    ("{t}: with hours", R(
        (1.3, K(L("Three things that count"), L("Only if there is time"))),
        (5, K((1.3, T("Hours", ["Time", "Plan"], [1, 4], [], 20, HOURS)), (1, R((1.6, C("Small jobs")), (1, L("Good to remember")))))),
        (.9, L("How it went"))), "Write the three things first, then the hours."),
    ("{t}: without hours", R(
        (1.2, L("The one thing that makes today a good day")),
        (3, K(L("Morning"), L("Afternoon"), L("Evening"))),
        (2, K(C("To do"), L("Can wait"))), (1, K(L("Drink, eat, move"), L("Something nice today")))), "For days that do not run by the clock."),
    ("{t}: three small days", R(*[(1, K((1, L("Day and date")), (2, C("Three things")), (2, L("Notes")))) for _ in range(3)]), "One sheet for a short stretch, a trip or a weekend."),
]
WEEK = [
    ("{t}: filled example", ("week", 0, {"Monday": ["9:00 team talk", "Report, part one"], "Tuesday": ["Report, part two", "18:00 choir"], "Wednesday": ["Work from home", "Bake for Thursday"],
                                         "Thursday": ["12:00 lunch with Mira"], "Friday": ["Send the report", "Clean desk"], "Saturday": ["Market, long walk"], "Sunday": ["Nothing planned, on purpose"],
                                         "Notes": ["Main goal: the report", "Buy a card for Tom"]}), EX),
    ("{t}: Monday start", ("week", 0), "Date: ____________________     Main goal of the week: ________________________________"),
    ("{t}: Sunday start", ("week", 6), "Date: ____________________     Main goal of the week: ________________________________"),
    ("{t}: one table", R((4.6, T("", ["Day", "Morning", "Afternoon", "Evening"], [.7, 2, 2, 2], [], 18, DAYS)), (1.4, K(L("Must happen"), L("Nice to have"), L("Meals or shopping")))), "Seven days side by side."),
]
HOME_WEEK = ("week", 0, {"Monday": ["Bathroom, 10 minutes: Ida", "Bins out"], "Tuesday": ["Wash towels: Omar"], "Wednesday": ["Vacuum the hall: Ida"],
                         "Thursday": ["Kitchen floor: Omar"], "Friday": ["Fridge: use first, then shop"], "Saturday": ["Beds together", "One big job: windows"],
                         "Sunday": ["Free"], "Notes": ["Ironing can wait", "Buy light bulbs"]})
MONTH = [
    ("{t}: Monday start", R((5, ("month", 0)), (1.2, K(L("Important dates"), L("Main goal"), L("Notes")))), "Write the numbers into the small boxes. Print it for any month."),
    ("{t}: Sunday start", R((5, ("month", 6)), (1.2, K(L("Important dates"), L("Main goal"), L("Notes")))), "The same month sheet for weeks that begin on Sunday."),
    ("{t}: list of dates", K(T("", ["Day", "What"], [.5, 3], [], 18, [str(i) for i in range(1, 17)]), T("", ["Day", "What"], [.5, 3], [], 18, [str(i) for i in range(17, 32)] + [""])), "Birthdays, appointments and last days in one look."),
    ("{t}: before it begins", R((2, K(C("Look back", "Unfinished tasks moved or dropped", "Receipts and papers filed", "Calendar compared with the family"), C("Look ahead", "Birthdays and gifts", "Appointments with travel time", "One free weekend kept free"))),
                                (1.4, K(L("I want more of"), L("I want less of"))), (1.6, T("Four weeks, four main points", ["Week", "Main point", "Who helps"], [.6, 3, 1.4], [], 20, ["1", "2", "3", "4"]))), "Twenty minutes at the end of the old month."),
]
GOAL = [
    ("{t}: ideas for the year", R((3, K(L("Work and learning"), L("Home and family"))), (3, K(L("Body and rest", "What feels good and is possible for you"), L("Friends, fun and hobbies"))), (1.4, L("The three I choose", "Fewer goals, more finished goals"))), "Write everything down first. Choose at the end."),
    ("{t}: steps, filled example", R(
        (1, L("My goal in one sentence", "", "I play three songs on the guitar for my family on 20 December.")),
        (1, K(L("Why it matters", "", "Music was my thing before work took over"), L("How I will know it is done", "", "Three songs without stopping"))),
        (3, T("Steps", ["Step", "Small enough for one week", "By", "Done"], [.5, 4, 1.2, .7], [["", "Tune the guitar, buy new strings", "5 Sep", "x"], ["", "Learn four chords, ten minutes a day", "30 Sep", "x"], ["", "First song slowly from start to end", "20 Oct", "x"], ["", "Second song", "10 Nov", ""], ["", "Third song", "30 Nov", ""], ["", "Play for one friend", "10 Dec", ""]], 22, ["1", "2", "3", "4", "5", "6"])),
        (1.3, K(L("What could stop me", "", "Late evenings at work"), L("Then I will", "", "Play five minutes before breakfast")))), EX),
    ("{t}: from goal to steps", R((1, L("My goal in one sentence")), (1, K(L("Why it matters"), L("How I will know it is done"))),
                                  (3, T("Steps", ["Step", "Small enough for one week", "By", "Done"], [.5, 4, 1.2, .7], [], 22, [str(i) for i in range(1, 9)])), (1.3, K(L("What could stop me"), L("Then I will")))), "Print one page for each goal."),
    ("{t}: this week", R((2.6, T("", ["Goal", "One step this week", "Day and time", "Done"], [1.5, 3, 1.5, .7], [], 30, ["", "", ""])), (2.4, G("", [], 7, "Small daily step", None, 6, DAYS)), (1.4, K(L("Who or what helps me"), L("If the week goes wrong, I still do")))), "Goals live in weeks, not in years."),
    ("{t}: progress in ten steps", R(*[(1, R((1, L("Goal")), (1, G("", [], 10, "Colour a box for each tenth", None, 1)))) for _ in range(3)]), "Colour one box whenever a tenth of the way is done."),
    ("{t}: review", R((1.6, T("", ["Goal", "Where I am", "Next step"], [1.4, 2.4, 2.4], [], 26)), (1.6, K(L("What worked"), L("What did not"))), (1, ("scale", "How much do I still want this goal?", ("Not at all", "Very much"))), (1.2, K(C("Decide", "Go on as planned", "Make it smaller", "Move the date", "Let it go with a good feeling"), L("New date and first step")))), "Once a month, with a cup of something."),
    ("{t}: the year on one page", T("", ["Month", "Main step", "Done or learned"], [1, 3, 3], [], 18, MONTHS), "One line a month is enough to see the way."),
]
HABIT = [
    ("{t}: choose well", R((2.6, T("", ["Habit", "Why I want it", "Smallest version"], [1.5, 2.4, 2], [["Read", "Calm evenings", "One page"], ["Tidy the kitchen", "Good start in the morning", "Only the sink"]], 26)), (1.4, K(C("A good first habit", "Takes less than five minutes", "Has a fixed place in the day", "I can do it on a bad day", "Nobody else must agree"), L("Not now, maybe later")))), "The coloured lines are examples. Begin with one or two habits."),
    ("{t}: my cue cards", R(*[(1, K(L("After I do this"), L("I will do that"), L("Then I enjoy"))) for _ in range(5)]), "Example: After I pour my coffee, I will write three lines. Then I enjoy the first sip."),
    ("{t}: 31 days, filled example", R((3.4, G("", ["Read ten pages", "Walk", "Kitchen before bed", "No phone at the table"], 31, "Habit", [set(range(0, 18)) - {5, 11}, {0, 2, 3, 6, 7, 9, 10, 13, 14, 16}, set(range(4, 18)) - {12}, set(range(0, 18, 2))], 10)), (1, K(L("What I notice", "", "Walks happen when shoes stand ready"), L("Next month", "", "Keep three, drop the phone rule")))), EX),
    ("{t}: 31 days", R((4, G("", [], 31, "Habit", None, 14)), (1, K(L("What I notice"), L("Next month")))), "Fill one box a day. A gap is information, not a failure."),
    ("{t}: week by week", R(*[(1, G(f"Week {n}", [], 7, "Habit", None, 5, DAYS)) for n in (1, 2, 3, 4)]), "Four weeks with large boxes, good for the fridge door."),
    ("{t}: one habit for 100 days", R((5, G("", [], 10, "Days", None, 10, [str(i) for i in range(1, 11)])), (1, K(L("My habit"), L("My small party on day 100")))), "Each row is ten days. Write the first date beside it."),
    ("{t}: evening and morning", R((1, K(C("Evening", "Clothes ready", "Bag packed", "Kitchen clear", "Alarm set"), C("Morning", "Window open", "Glass of water", "Bed made", "Look at the plan"))), (1, T("Bedtime and wake-up", ["Night", "To bed", "Up", "I felt"], [1, 1, 1, 2.4], [], 18, DAYS))), "Two short lists that carry the rest of the day."),
    ("{t}: start again plan", R((1.2, L("What happened, without blame")), (1.4, K(L("The smallest version for three days"), L("Who may ask me about it"))), (1.6, T("Three days back", ["Day", "I did", "It felt"], [.7, 3, 2], [], 26, ["1", "2", "3"])), (1.2, L("What I change so that it is easier"))), "Everyone stops now and then. This page is the way back."),
    ("{t}: review", R((2.4, T("", ["Habit", "Days done", "Keep, change or drop", "Why"], [1.6, 1, 1.4, 2.4], [], 24)), (1.4, K(L("The easiest habit and why"), L("The hardest habit and why"))), (1, L("My two habits for the next month"))), "At the end of each month."),
    ("{t}: the year at a glance", G("", [], 12, "Habit", None, 18, [m[:3] for m in MONTHS]), "Write the number of days for each month."),
]
STUDY = [
    ("{t}: subjects and people", T("", ["Subject", "Teacher and contact", "Room and time", "What counts for the grade"], [1.3, 1.8, 1.4, 2.2], [], 34), "Fill it in during the first week."),
    ("{t}: timetable", T("", ["Time"] + DAYS[:5], [.8, 1.3, 1.3, 1.3, 1.3, 1.3], [], 30, ["8:00", "9:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00"]), "Classes in one colour, study blocks in another."),
    ("{t}: assignments", T("", ["Subject", "Task", "Given", "Due", "Done"], [1.2, 3, .9, .9, .6], [["Biology", "Drawing of a leaf, one page", "3 Oct", "10 Oct", ""]], 24), "The coloured line is an example. Write tasks down on the day you get them."),
    ("{t}: project steps, filled example", R((1, K(L("Project", "", "Poster about bridges"), L("Hand-in date", "", "Friday 24 November"))), (4, T("Backwards from the date", ["Step", "Who", "By", "Done"], [3.4, 1.2, 1, .6], [["Print and hand in", "Ana", "24 Nov", ""], ["Everybody reads the text once", "all", "22 Nov", ""], ["Text and pictures on one sheet", "Ben", "20 Nov", ""], ["Texts written", "Ana", "15 Nov", ""], ["Pictures chosen, sources noted", "Ben", "10 Nov", "x"], ["Topic and roles agreed", "all", "3 Nov", "x"]], 26)), (1, L("What could go wrong", "", "Printer is full in the last week, so print on Wednesday"))), "EXAMPLE of an invented class. Begin at the end and go back."),
    ("{t}: project steps", R((1, K(L("Project"), L("Hand-in date"))), (4, T("Backwards from the date", ["Step", "Who", "By", "Done"], [3.4, 1.2, 1, .6], [], 26)), (1, L("What could go wrong"))), "One page for each project."),
    ("{t}: group work", R((2, T("", ["Name", "Contact", "Takes care of"], [1.4, 1.8, 2.4], [], 24)), (1.6, T("Meetings", ["Date", "What we decided", "Until then"], [.8, 2.6, 2.2], [], 24)), (1, K(C("Agreed together", "Where we share files", "How fast we answer", "What we do if someone is ill"), L("Open questions")))), "Clear roles save friendships."),
    ("{t}: notes from class", R((.8, K((2, L("Subject and topic")), (1, L("Date")))), (5, K((1, L("Key words and questions")), (2.4, L("Notes")))), (1.2, L("In three sentences, from memory"))), "Fill in the bottom box on the same evening."),
    ("{t}: reading log", T("", ["Title and pages", "Main idea", "Quote or page to keep", "Done"], [2, 2.6, 1.8, .6], [], 34), "Short notes now save a second reading later."),
    ("{t}: repeat plan", T("", ["Topic", "Learned on", "Next day", "3 days", "7 days", "14 days", "30 days"], [2.4, 1.1, .9, .9, .9, .9, .9], [["Parts of a cell", "4 Oct", "x", "x", "", "", ""]], 22), "Repeat shortly before you would forget. Tick each round."),
    ("{t}: exam countdown", R((.8, K((2, L("Exam and room")), (1, L("Date and time")))), (5, K(T("", ["Days left", "Topic", "Done"], [.9, 3, .7], [], 22, [str(i) for i in range(14, 7, -1)]), T("", ["Days left", "Topic", "Done"], [.9, 3, .7], [], 22, [str(i) for i in range(7, 0, -1)]))), (1.4, K(C("The evening before", "Pens, card, water", "Way and time checked", "Early to bed"), L("Hard topics to ask about")))), "Two weeks, one topic a day, the last day only for repeating."),
    ("{t}: mistakes that help", T("", ["Task", "What I wrote", "What was right", "Why I will remember"], [1.4, 1.6, 1.6, 2.2], [], 34), "The most useful page before an exam."),
    ("{t}: results", R((4, T("", ["Subject", "Test or paper", "Date", "Result", "Next time"], [1.2, 2, .8, .8, 2.2], [], 22)), (1.2, K(L("I am proud of"), L("I will ask for help with")))), "Numbers are only half of it; the last column counts."),
    ("{t}: one study session", R((1, K((2, L("Topic")), (1, L("From and to")))), (2.4, T("Rounds", ["Round", "What exactly", "Done"], [.7, 4, .7], [], 26, ["1", "2", "3", "4"])), (1.6, L("Explain it as if to a child")), (1, K(L("Still unclear"), L("Next step")))), "Short rounds with real breaks."),
    ("{t}: term at a glance", T("", ["Week", "Date", "Classes and topics", "Tests and hand-ins"], [.6, 1, 3, 2.6], [], 18, [str(i) for i in range(1, 19)]), "Write all fixed dates here on the first day."),
]
HOME = [
    ("{t}: my home, room by room", T("", ["Room", "Every week", "Every month", "Who"], [1.2, 2.6, 2.6, .9], [["", "Surfaces, sink, floor", "Fridge, oven", ""], ["", "Toilet, mirror, towels", "Drain, tiles", ""]], 34, ["Kitchen", "Bathroom", "Living room", "Bedroom", "Hall", "", "", ""]), "The coloured words are examples. Change them to fit your home."),
    ("{t}: week, filled example", R((4, T("", ["Day", "One small job", "Minutes", "Who", "Done"], [.8, 3.4, .8, 1, .6], [["", "Bathroom sink and mirror", "10", "Ida", "x"], ["", "Vacuum hall and living room", "15", "Omar", "x"], ["", "Wash towels", "5", "Ida", ""], ["", "Kitchen floor", "10", "Omar", ""], ["", "Fridge: what must be used", "5", "Ida", ""], ["", "Beds together", "15", "both", ""], ["", "Free", "0", "", ""]], 20, DAYS)), (1.2, K(L("Extra this week", "", "Clean the window over the sink"), L("Skipped, and that is fine", "", "Ironing")))), "EXAMPLE of an invented household of two."),
    ("{t}: week", R((4, T("", ["Day", "One small job", "Minutes", "Who", "Done"], [.8, 3.4, .8, 1, .6], [], 20, DAYS)), (1.2, K(L("Extra this week"), L("Skipped, and that is fine")))), "One small job a day keeps the big day away."),
    ("{t}: ten minutes in the evening", R((3, K(C("Kitchen", "Dishes away", "Counter wiped", "Bin checked", "Coffee ready"), C("Rooms", "Things back in place", "Cushions and blankets", "Shoes in a row", "Bags for tomorrow"))), (2.4, G("Done this month", [], 31, "Who", None, 6)), (1, L("What we change"))), "Set a timer. When it rings, stop."),
    ("{t}: month", R(*[(1, K(*[T(f"Week {n}", ["Bigger job", "Done"], [3, .8], [], 24) for n in pair])) for pair in ((1, 2), (3, 4))]), "One or two bigger jobs a week are plenty."),
    ("{t}: once in a season", R((1, K(C("Spring", "Windows", "Winter coats washed", "Balcony or garden table", "Mattress turned"), C("Summer", "Fridge and freezer", "Curtains", "Fans and filters", "Sort toys and books"))), (1, K(C("Autumn", "Gutters or drains", "Heating checked by a professional", "Lamps and batteries", "Warm blankets aired"), C("Winter", "Cupboards inside", "Papers sorted", "Oven", "Calendar for the new year")))), "Jobs you forget because they are rare."),
    ("{t}: who does what", R((4, T("", ["Job", "Who", "How often", "Swap with"], [2.4, 1.2, 1.2, 1.2], [], 24)), (1.2, K(L("What we agreed"), L("We talk about it again on")))), "Fair does not always mean equal. Write down what you agreed."),
    ("{t}: washing", R((2, T("Our washing days", ["Day", "What", "Who hangs, who folds"], [.8, 2, 2.4], [], 22, DAYS)), (1.6, K(L("Wash separately"), L("Never in the dryer"))), (1, L("Stain notes: what helped"))), "Baskets with names save the most time."),
    ("{t}: supplies", K(C("Kitchen", "Dish soap", "Sponges", "Bin bags", "Paper towels"), C("Bathroom", "Toilet paper", "Hand soap", "Bathroom cleaner", "Toothpaste"), C("Other", "Light bulbs", "Batteries", "Washing powder", "Vacuum bags")), "Tick what is running out, then take a photo to the shop."),
    ("{t}: guests are coming", R((2, K(C("The day before", "Bathroom", "Clean towels", "Drinks cold", "Hall free"), C("One hour before", "Fresh air", "Bin out", "Table set", "Music on"))), (1.4, K(L("Food and drinks"), L("Who sleeps where"))), (1, L("Remember for next time"))), "Clean what guests see. Close the other doors."),
    ("{t}: repairs and helpers", T("", ["What", "Seen on", "Who repairs it", "Phone", "Done"], [2.2, .9, 1.6, 1.4, .6], [], 26), "For your own list of things and people."),
    ("{t}: let it go", R((3, K(C("One bag from each room", "Kitchen", "Bathroom", "Wardrobe", "Children's room", "Hall", "Desk"), T("Where it goes", ["Thing", "Give, sell, repair"], [2, 1.6], [], 24))), (1, L("The room feels better because"))), "Fifteen minutes, one drawer, no plan for the whole house."),
]
MEETING = [
    ("{t}: filled example", R((1, K((2, L("Topic", "", "New opening hours")), (1, L("Date", "", "12 March, 9:30")))), (1, K(L("Who was there", "", "Ria, Tom, Jules"), L("We want to leave with", "", "One decision about Saturdays"))), (2.4, L("Notes", "", "Ria: most calls come on Friday afternoon", "Tom: two people are enough before noon", "Trial for eight weeks, then look at the numbers")), (1, L("Decided", "", "Open on Saturday 9 to 13 from 1 April, as a trial")), (1.8, T("Next steps", ["What", "Who", "By"], [3.4, 1, 1], [["Change the sign and the website", "Jules", "25 Mar"], ["Write the rota for April", "Tom", "20 Mar"]], 22))), "EXAMPLE of an invented shop team."),
    ("{t}: notes", R((1, K((2, L("Topic")), (1, L("Date")))), (1, K(L("Who was there"), L("We want to leave with"))), (2.6, L("Notes")), (1, L("Decided")), (1.6, T("Next steps", ["What", "Who", "By"], [3.4, 1, 1], [], 22))), "Read the last box aloud before everybody leaves."),
    ("{t}: agenda", R((1, K((2, L("Purpose in one sentence")), (1, L("Date, time, place")))), (3.4, T("", ["Minutes", "Point", "Who leads", "Talk, decide or inform"], [.8, 3, 1.2, 1.6], [], 26)), (1.4, K(C("Before the meeting", "Papers sent", "Room and screen checked", "Is this meeting needed?"), L("Points for next time")))), "Send it a day before."),
    ("{t}: one-to-one talk", R((1, K((2, L("With")), (1, L("Date")))), (2, K(L("Their points first"), L("My points"))), (1.6, K(L("What goes well"), L("What is in the way"))), (1.6, T("We agreed", ["What", "Who", "By"], [3.4, 1, 1], [], 22))), "Listen first. Write less than you hear."),
    ("{t}: decision list", T("", ["Date", "Decision", "Reason", "Who decided"], [.8, 3, 2.4, 1.1], [["1 Apr", "Saturday trial", "Calls on Friday", "team"]], 28), "The coloured line is an example. This page ends many old discussions."),
    ("{t}: open points", T("", ["Since", "Point", "Who", "By", "Done"], [.8, 3.6, 1, .8, .6], [], 22), "One list for all meetings."),
    ("{t}: phone call", R(*[(1, R((.8, K((2, L("With and number")), (1, L("Date and time")))), (1.6, K((2, L("What was said")), (1, L("I promised"))))) ) for _ in range(3)]), "Three calls on one sheet."),
    ("{t}: project on one page", R((1, K((2, L("Project and goal")), (1, L("Start and end")))), (1.4, K(L("Belongs to it"), L("Does not belong to it"))), (2, T("Milestones", ["Milestone", "Date", "How we see that it is done"], [2, 1, 2.6], [], 24)), (1.4, K(L("People and roles"), L("Risks and what we do then")))), "If it does not fit on one page, it is two projects."),
    ("{t}: project tasks", T("", ["Task", "Who", "Begin", "End", "Waits for", "Done"], [3, 1, .8, .8, 1.4, .6], [], 22), "Break every task down until it fits into a week."),
    ("{t}: project weeks", G("", [], 12, "Task", None, 20, [str(i) for i in range(1, 13)]), "Colour the weeks of each task. The numbers are weeks."),
    ("{t}: status for four weeks", R(*[(1, K((1, L("Week")), (3, L("Done, next, help needed")), (1, C("Mood", "On plan", "Careful", "Stuck")))) for _ in range(4)]), "Short enough to read in a minute."),
    ("{t}: lessons", R((2, K(L("Keep"), L("Change"))), (1.4, L("What surprised us")), (1.4, T("For the next project", ["Lesson", "Where we write it down"], [3, 2], [], 24))), "Half an hour when the project is over."),
]
REVIEW = [
    ("{t}: week", R((1.6, K(L("Done and good"), L("Not done"))), (1.2, K(("scale", "Energy", ("Low", "High")), ("scale", "Calm", ("Low", "High")))), (1.4, K(L("People I was glad to see"), L("One thing I learned"))), (1.4, K(C("Clean up", "Tasks moved or crossed out", "Calendar for next week read", "Bag, desk or table cleared"), L("First step on Monday")))), "Fifteen minutes on Friday or Sunday."),
    ("{t}: month", R((1.5, K(L("Three good moments"), L("What was hard"))), (1.6, T("", ["Part of life", "How it was", "One small change"], [1.4, 2.4, 2.4], [], 20, ["Work", "Home", "People", "Me"])), (1.2, K(L("Finished"), L("Still open"))), (1, L("One sentence for this month"))), "Look through your weeks first."),
    ("{t}: three months", R((1.4, K(L("I am proud of"), L("I would do differently"))), (1.8, T("", ["Goal", "Where I am", "Go on, change or stop"], [2, 2, 2], [], 24)), (1.2, K(L("More of"), L("Less of"), L("New"))), (1, L("The next three months in one sentence"))), "Print it four times a year."),
]
YEAR = [
    ("{t}: twelve boxes", R(*[(1, K(*[L(m) for m in MONTHS[i:i + 3]])) for i in (0, 3, 6, 9)]), "Holidays, birthdays and big dates of the year."),
]
NOTES = [
    ("{t}: empty your head", R((3, L("Everything that is on my mind")), (2, K(L("This week"), L("Later"), L("Not my job")))), "Write without order. Sort below."),
    ("{t}: lines", ("lines", ""), ""),
    ("{t}: dots", ("dots", ""), "For lists, drawings and small tables."),
    ("{t}: waiting for", T("", ["What", "From whom", "Asked on", "Ask again on", "Here"], [2.8, 1.4, .9, 1, .6], [], 22), "Things that others owe you: answers, parcels, papers."),
    ("{t}: lists to keep", K(C("To buy"), C("To read or watch"), C("To visit")), ""),
]
KITCHEN = [
    ("{t}: week menu, filled example", R((4, T("", ["Day", "Breakfast", "Lunch", "Dinner"], [.6, 1.8, 2, 2.4], [["", "Oats and apple", "Bread, soup", "Pasta with peas"], ["", "Toast, egg", "Pasta from yesterday", "Rice and beans"], ["", "Yogurt, nuts", "Salad with beans", "Baked potatoes"], ["", "Oats and pear", "Potato soup", "Omelette, salad"], ["", "Toast, cheese", "Bread, leftovers", "Pizza night"], ["", "Pancakes", "Soup", "Vegetable curry"], ["", "Late breakfast", "", "Curry, second day"]], 20, DAYS)), (1.2, K(L("Cook double", "", "Potatoes on Wednesday"), L("Use first", "", "Open yogurt, soft pears")))), "EXAMPLE of an invented family. Two dinners feed four lunches."),
    ("{t}: week menu", R((4, T("", ["Day", "Breakfast", "Lunch", "Dinner"], [.6, 1.8, 2, 2.4], [], 20, DAYS)), (1.2, K(L("Cook double"), L("Use first")))), "Look into the fridge before you write."),
    ("{t}: shopping by shelf", R((1, K(C("Fruit and vegetables"), C("Bread and bakery"), C("Cold shelf"))), (1, K(C("Dry goods"), C("Frozen"), C("Household")))), "In the order of the shop, so you walk once."),
    ("{t}: what is at home", K(C("Cupboard", "Rice", "Pasta", "Flour", "Beans", "Oil", "Salt", "Tomatoes in a can"), C("Fridge", "Milk", "Eggs", "Butter", "Cheese", "Mustard"), C("Freezer", "Peas", "Bread", "Berries", "Stock")), "Tick what is there. Buy what is not."),
    ("{t}: freezer list", T("", ["What", "Portions", "Frozen on", "Use by", "Gone"], [2.8, .9, 1.1, 1.1, .6], [], 22), "Follow the storage times printed on the packaging."),
    ("{t}: blank recipe, full page", R((.7, K((3, L("Name of the dish")), (1, L("Serves")), (1, L("Time")))), (4, K((1, L("Ingredients")), (1.6, L("Steps")))), (1, K(L("Tips and changes"), L("From whom")))), "For the recipes only your family knows."),
    ("{t}: two blank recipes", R(*[(1, R((.6, K((3, L("Name")), (1, L("Serves and time")))), (2, K((1, L("Ingredients")), (1.6, L("Steps")))))) for _ in range(2)]), "Cut along the middle for a card box."),
    ("{t}: four recipe cards", R(*[(1, K(R((.8, L("Name")), (2.6, L("Ingredients and steps"))), R((.8, L("Name")), (2.6, L("Ingredients and steps"))))) for _ in range(2)]), "Short recipes for the fridge door."),
    ("{t}: measures", R((2, K(T("Spoons and cups", ["Measure", "About"], None, [["", "5 ml"], ["", "15 ml"], ["", "60 ml"], ["", "120 ml"], ["", "240 ml"]], 20, ["1 teaspoon", "1 tablespoon", "1/4 cup", "1/2 cup", "1 cup"]), T("Oven", ["Celsius", "Fahrenheit, about"], None, [["", "300"], ["", "325"], ["", "350"], ["", "400"], ["", "425"]], 20, ["150", "160", "180", "200", "220"]))), (1, K(L("My cup of flour weighs"), L("My oven runs hot or cold"))), (1, L("Swaps that worked"))), "Rounded kitchen values, US cup."),
    ("{t}: dishes we tried", T("", ["Dish", "Date", "Who liked it", "Again?", "Change next time"], [2, .8, 1.3, .8, 2.2], [], 24), "After a year you own a list of real favourites."),
    ("{t}: menu for guests", R((1, K((2, L("Occasion")), (1, L("People")))), (1.6, K(L("Food"), L("Drinks"), L("Who cannot eat what", "Ask your guests"))), (2.4, T("Back from the hour we eat", ["When", "What", "Who"], [1, 3.4, 1], [["2 days", "Shopping", ""], ["1 day", "Dessert, table", ""], ["2 hours", "Oven on, main dish", ""]], 24))), "The coloured lines are examples."),
    ("{t}: one cooking day", R((2, T("", ["Order", "Dish", "Pot or oven", "Portions"], [.7, 2.6, 1.4, .9], [], 24)), (1.4, K(C("Before", "Boxes and lids counted", "Fridge has room", "Knife sharp", "Music on"), L("Labels to write"))), (1, L("Next time I would"))), "Three dishes at once are enough."),
    ("{t}: season list", R((1, K(L("Spring"), L("Summer"))), (1, K(L("Autumn"), L("Winter")))), "Write down what your market sells and what you cook with it."),
    ("{t}: lunch boxes", R((3, T("", ["Day", "Main part", "Fruit or vegetable", "Snack"], [.6, 2, 2, 1.6], [], 20, DAYS[:5])), (2, K(C("Always works", "Wrap with cheese", "Rice salad", "Cold pasta"), C("Quick to add", "Apple", "Carrot sticks", "Nuts, if allowed"), L("Did not work")))), "Plan five boxes, shop once."),
    ("{t}: baking notes", R(*[(1, R((.6, K((2, L("What I baked")), (1, L("Date")))), (1.4, K(L("Oven and time"), L("Result and what I change"))))) for _ in range(3)]), "Ovens differ. Your own notes are the best recipe."),
    ("{t}: my recipe index", K(T("", ["Dish", "Page"], [3.4, .8], [], 20), T("", ["Dish", "Page"], [3.4, .8], [], 20)), "Number your pages and find every dish again."),
]

SETS = {"day": DAY, "week": WEEK, "month": MONTH, "goal": GOAL, "habit": HABIT, "study": STUDY, "home": HOME, "meeting": MEETING,
        "review": REVIEW, "year": YEAR, "notes": NOTES, "kitchen": KITCHEN}
NAMES = {"day": "Day plan", "week": "Week plan", "month": "Month plan", "goal": "Goals", "habit": "Habit tracker", "study": "Study", "home": "Home routine",
         "meeting": "Meeting", "review": "Review", "year": "Year", "notes": "Notes", "kitchen": "Kitchen"}
