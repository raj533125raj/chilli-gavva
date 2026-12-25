"""planner_2027_skills.py — year planner editions for things you keep up or learn: cleaning, music practice, languages, exams.

Same shape as planner_2027_life.py. Records and plans only: no promises about results, no brand names.
"""
from planner_2027_life import F
from planner_2027_more import N, P, Q, S, times_day
from planner_pages import C, G, K, L, MONTHS, R, T

SKILLS, SKILLS_SHOP = {}, {}
SEVEN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ---- cleaning year ----------------------------------------------------------------------------------------------------------
def room(name, *jobs):
    return name, R((2.4, T("", ["Job", "How often", "Who", "Last done"], [2.4, 1, 1, 1], [], 24, list(jobs))), (1, K(L("What stands around here"), L("Needs a place")))), ""


SKILLS["cleaning"] = {
    "name": "2027 Cleaning Year Planner", "who": "families who share the housework", "short_who": "rooms, turns and tidy corners",
    "tag": "A little every day instead of a whole Saturday.", "theme": "calm_sage", "look": "calm", "week": "Room of the week", "month": "Big jobs and turns",
    "first_step": "Write on the page Our clean enough what clean means in your home.",
    "day": lambda day: R((1.2, L("Three main things today")), (3.2, K((1, C("Fifteen minutes", "Dishes", "Kitchen table", "Washing", "Floor, one room")), (1, R((1, L("Appointments")), (1, L("Room of the week: today's corner")))))), (1.2, K(L("Who did what"), L("To buy"))), (.8, L("Nice: this looks good now"))),
    "pages": P("Begin",
        Q("Our clean enough", ("Every day it must be like this",), ("Can wait a week", "Nobody needs it"), ("What annoys each of us most",), ("What we stop doing",), sub="Talk about it once. It saves many small arguments."),
        ("Turns: who does what", T("", ["Job", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], [1.8] + [.8] * 7, [], 30, ["Dishes", "Kitchen", "Bathroom", "Washing", "Bins", "Floors", "Beds"]), "Write names, change them every month."),
        ("Jobs by age", R(*[(1, K((.8, L(name)), (2.4, L("Can do this alone")))) for name in ("Small children", "School children", "Teenagers", "Adults")]), "Showing it once properly takes ten minutes."),
        ("Year of the big jobs", T("", ["Month", "Big job", "Who", "Done"], [1, 3, 1.2, .6], [], 32, MONTHS), "One big job a month is enough."),
        ("Room of the week", T("", ["Week of", "Room", "One corner more", "Done"], [1, 1.4, 2.4, .6], [], 24), "After the last room the first one is due again."),
        ("Fifteen minutes a day", K(C("Morning", "Open windows", "Make the bed", "Empty the washer"), C("Evening", "Dishes", "Wipe the table", "Shoes in a row", "Pack the bag"), C("My own")), "Set a clock and stop when it rings.")) + P("Rooms",
        room("Kitchen, properly", "Fridge, inside", "Oven", "Hood and filter", "Cupboard doors", "Bin, inside", "Sink and tap", "Under the machines"),
        room("Bathroom, properly", "Shower, wall and drain", "Toilet, all around", "Basin", "Mirror", "Towels", "Washing machine drum"),
        room("Bedrooms", "Sheets", "Under the bed", "Mattress turned", "Window sill", "Lamp", "Old clothes out"),
        room("Children's room", "Toys sorted", "Desk", "Too small clothes", "Books", "Under the bed", "Paintings: keep five"),
        room("Living room", "Sofa, under the cushions", "Shelves", "Screens", "Rug", "Plants", "Curtains"),
        room("Hall and stairs", "Shoes", "Coats", "Door and handles", "Post and papers", "Lamp", "Doormat"),
        room("Cellar, attic, balcony", "Boxes with a name", "Broken things", "Bikes", "Chairs and pots", "Drain", "Spider webs")) + P("Order",
        ("Clear out a cupboard", R((1, K(L("Which cupboard"), L("Date, helpers"))), (2.4, K(C("Stays"), C("Goes to somebody"), C("Goes away"))), (.8, L("What I will never buy again"))), "One cupboard, one hour. Copy the page."),
        F(S("Give away and sell", ["What", "To whom, where", "Until", "Gone"], [2.2, 2, .8, .6], ""), "Places that take things"),
        F(S("Where things live", ["Thing", "Its place", "Second place"], [2, 2, 1.4], "", ["Scissors", "Batteries", "Tape", "Candles", "Spare keys", "Papers", "Bulbs"], 24), "We always look for"),
        ("Ten things a day", G("", [], 31, "Name", None, 12), "Everybody puts ten things back. One tick each."),
        S("Boxes and what is in them", ["No.", "Where", "What is in it", "Looked at"], [.5, 1.2, 3.2, .8], "Write the number on the box.", N(16), 24)) + P("Washing and shopping",
        ("Washing plan", T("", ["Day", "What", "How warm", "Who hangs it", "Who folds"], [1, 1.6, .8, 1.1, 1.1], [], 34, SEVEN), ""),
        F(S("Stains", ["What", "On what", "What helped", "What did not"], [1.4, 1.2, 2, 1.6], "Test it on a hidden spot and read the label first."), "Washing labels I always look up"),
        F(S("Cleaner and tools", ["What", "For", "Have", "Buy"], [1.8, 1.8, .7, .7], "Never mix cleaners. Keep them away from children.", ["All-purpose cleaner", "Bathroom cleaner", "Dish soap", "Cloths", "Brush", "Bin bags"], 26), "We tried it, no need for"),
        F(S("Repairs we saw while cleaning", ["Room", "What", "Who", "Done"], [1.2, 2.6, 1.2, .6], ""), "Call somebody for")) + P("Special days",
        ("Guests in one hour", R((1, C("First twenty minutes", "Bathroom", "Kitchen table", "Hall")), (1, C("Next twenty", "Living room", "Floor you can see", "Bins")), (1, C("Last twenty", "Fresh air", "Glasses out", "Sit down")), (.7, L("Close this door"))), "In this order, whatever happens."),
        ("Spring clean", T("", ["Room", "Windows", "Curtains", "Behind and under", "Done by"], [1.4, .9, .9, 1.3, 1], [], 34, ["Kitchen", "Bathroom", "Bedroom", "Children", "Living room", "Hall"]), "Two weekends, music on."),
        ("Before the holidays", K(C("A week before", "Fridge half empty", "Washing done", "Bins planned"), C("Last morning", "Windows shut", "Plugs out", "Dishes", "Bins out"), C("My own")), "Coming home to a tidy kitchen is a present."),
        ("Reward list", K(L("Small: after a room"), L("Big: after a big job")), "Children write here too."),
        Q("Cleaning year, looking back", ("Easier than last year", "Still too much"), ("Jobs that changed hands",), ("We bought help for this, or will",))),
    "example": {"who": "EXAMPLE of the Novak family, invented.",
        "marks": {1: "New turns", 6: "Windows, two hours", 9: "Bins", 13: "Clear the hall", 16: "Sheets", 20: "Guests 18:00", 23: "Bins", 27: "Balcony ready", 30: "Sheets"},
        "plan": {"goal": ["Hall cupboard empty and sorted"], "dates": ["6 windows", "20 guests"], "todo": ["New turns on the wall", "Boxes for the cellar", "Buy cloths"], "done": (0, 2),
                 "box": ["Windows: Ben and Mia", "Balcony: all"], "habits": ["15 minutes", "Ten things", "Dishes at night"], "marks": [{0, 1, 2, 4, 5, 7, 8, 9}, {0, 2, 4, 7, 9}, {0, 1, 2, 3, 5, 6, 8, 9, 10}], "good": ["Nobody cleaned on Sunday"], "change": ["Children choose their job"]},
        "week": {"Main": ["Hall cupboard", "Sheets on Tuesday", "Guests on Saturday"], "Box": ["Hall: shoes, coats", "Corner: shelf"], "Monday": ["15 minutes, kitchen"], "Tuesday": ["Bins", "Sheets"], "Wednesday": ["15 minutes, bath"],
                 "Thursday": ["Shoes sorted"], "Friday": ["Boxes to the cellar"], "Saturday": ["One hour, all of us", "Guests 18:00"], "Sunday": ["Nothing"], "Notes": ["Give Tim's coat to Ella"]}},
}
SKILLS_SHOP["cleaning"] = dict(name="Busy Family Cleaning", made_for="families", keys=("cleaning", "housework", "chores", "family", "families"), tags=["cleaning planner", "2027 planner", "cleaning schedule", "family chores", "printable planner"],
    problem="Housework grows quietly when nobody knows who does what, and then it takes the whole Saturday.",
    more="Share the jobs by day and by age, take one room a week and one big job a month. Seven rooms have their own list with the last date, and there are pages for clearing out a cupboard, boxes with numbers, washing, stains, and guests who come in one hour.")

# ---- music practice -------------------------------------------------------------------------------------------------------------
PIECE = R((.8, K((2, L("Piece, who wrote it")), (1, L("Begun, ready by")))), (1.6, T("Hard places", ["Bar", "What is hard", "Slow", "Better", "Sits"], [.6, 2.6, .6, .7, .6], [], 22)), (1, K(L("Fingers, breath, bow"), L("Loud, soft, slower"))), (.8, L("What it tells, in my words")))
SKILLS["music"] = {
    "name": "2027 Music Practice Planner", "who": "musicians and music students of every age", "short_who": "pieces, lessons and practice",
    "tag": "Short practice with a plan, all year.", "theme": "terracotta", "look": "calm", "week": "Practise this week", "month": "Lessons and concerts",
    "first_step": "Write the piece you love most and the one you must learn on the page My pieces.",
    "day": lambda day: R((.8, K((2, L("Today I practise from, to")), (1, L("Where")))), (2.8, T("", ["Part", "Minutes", "What exactly", "Better"], [1.3, .7, 3, .6], [], 30, ["Warm up", "Scales, sounds", "Hard place", "Piece 1", "Piece 2", "Just for fun"])), (1.2, K(L("What was good"), L("First thing tomorrow"))), (1.2, K(L("Three other things today"), C("To do")))),
    "pages": P("Plan",
        Q("Where I am, where I want to go", ("I can play this today",), ("By summer", "By December"), ("What I love about playing",), ("What stops me from practising",)),
        ("My practice week", T("", ["", "When", "Minutes", "Main thing"], [1.1, 1.4, .8, 2.6], [], 38, SEVEN), "Twenty minutes on five days beat two hours on Sunday."),
        F(S("My pieces", ["Piece", "From", "Learning", "Can play", "By heart"], [2.4, 1.4, .8, .8, .8], "", (), 20), "Next ones I would like"),
        ("Minutes by month", T("", ["Month", "Days", "Minutes", "New piece", "Proud of"], [1.1, .6, .8, 1.8, 1.8], [], 32, MONTHS), ""),
        ("Practice days of the year", G("", MONTHS, 31, "Month", None, 12), "Colour the days on which you played.")) + P("Pieces",
        *[(f"Piece page {n}", PIECE, "Copy it for every new piece." if n == 1 else "") for n in (1, 2, 3)],
        ("From slow to right speed", T("", ["Place in the piece", "Speed 1", "Speed 2", "Speed 3", "Speed 4", "Goal"], [2, .7, .7, .7, .7, .7], [], 22), "Write the number of your beat counter. Go up only after three clean times."),
        ("By heart, part by part", T("", ["Part", "First bars", "With music", "Without", "Next day still"], [1, 1.6, .9, .8, 1.1], [], 26), "Know four places from which you can start again."),
        ("Listen to yourself", R(*[(1, K((.8, L("Recorded on")), (1.4, L("I like")), (1.4, L("I change")))) for _ in range(4)]), "Record it, wait a day, then listen."),
        F(S("How others play it", ["Piece", "Who plays", "What is different", "I take over"], [1.5, 1.3, 1.8, 1.5], ""), "Concerts I want to hear")) + P("Craft",
        ("Scales and keys", T("", ["Key", "Slow", "Even", "Fast", "Broken chords", "Date"], [1.2, .7, .7, .7, 1.2, .8], [], 26, ["C", "G", "D", "A", "E", "F", "B flat", "E flat", "A minor", "E minor", "D minor", "G minor"]), "One key a week."),
        ("Chords I can play", T("", ["Chord", "How I hold it", "Changes well to", "Sure"], [.8, 2, 1.8, .6], [], 30), ""),
        F(S("Rhythms", ["Rhythm in words", "In which piece", "Clapped", "Played"], [2.4, 1.6, .8, .8], ""), "Counting aloud helps here"),
        F(S("Words in the music", ["Word or sign", "What it means", "Seen in"], [1.4, 2.6, 1.4], "", ["p", "f", "cresc.", "ritardando", "legato", "staccato", "da capo"], 26), "Ask my teacher"),
        ("Ideas and own melodies", R((.6, L("Name, date, instrument")), (3, ("lines", "Notes, letters or numbers")), (1, L("It should feel like"))), "Write it down before it is gone."),
        ("Warm up without the instrument", K(C("Body", "Shoulders", "Hands", "Long breath", "Stand well"), C("Ear", "Sing the first tone", "Clap the beat", "Hear it in the head"), C("My own")), "Stop when something hurts and tell your teacher.")) + P("Lessons and stage",
        ("Lesson notes", R(*[(1, K((.7, L("Date")), (2, L("What we did, what to practise")), (1.2, L("My question")))) for _ in range(4)]), "One page is a month of lessons."),
        F(S("Lessons of the year", ["Date", "Time", "Place", "Paid", "Moved to"], [.9, .8, 1.4, .7, 1], "", (), 20), "My teacher: phone, holidays"),
        F(S("Playing together", ["With whom", "Day", "Place", "Pieces"], [1.6, .8, 1.2, 2.2], ""), "Who brings what", "Our next goal"),
        ("Concert plan", R((.8, K((2, L("Where, when, for whom")), (1, L("Be there at")))), (1.6, T("Order of pieces", ["No.", "Piece", "Minutes", "Note"], [.4, 2.8, .7, 1.4], [], 22)), (1.4, K(C("Bag", "Music, two copies", "Strings, reeds", "Stand", "Water", "Clothes"), L("Who comes to listen")))), ""),
        ("After the concert", Q("", ("How it felt", "What the others said"), ("What I do the same way again",), ("One thing I practise for next time",))[1], "Write it on the same evening."),
        ("Nervous? My plan", R((1, L("The day before")), (1, L("The last hour")), (1, L("The first bar: I think of")), (1, L("When something goes wrong, I go on from"))), "Everybody on a stage has one.")) + P("Things",
        F(S("Instrument care", ["What", "Last", "Next", "Who"], [2.2, .9, .9, 1.2], "", ["Cleaned", "New strings or reeds", "Tuned", "Looked at by a workshop", "Case and stand"], 30), "Number, bought on, insured"),
        F(S("Music books and sheets", ["Title", "For", "Own", "Borrowed from"], [2.6, 1, .6, 1.4], ""), "On my wish list"),
        Q("My year of music, looking back", ("Piece of the year", "Best moment"), ("I can hear that this is better",), ("People I played with", "Next year I want to play")))
        ,
    "example": {"who": "EXAMPLE of Lio, an invented music student.",
        "marks": {2: "Lesson 17:00", 6: "Play with Ada", 9: "Lesson 17:00", 12: "New strings", 16: "Lesson 17:00", 19: "Record piece 1", 23: "Lesson 17:00", 27: "House concert 16:00", 30: "Lesson 17:00"},
        "plan": {"goal": ["Piece 1 by heart on the 24th"], "dates": ["27 house concert", "12 strings"], "todo": ["Copy the music", "Ask Ada for the 6th", "Tune before the 27th"], "done": (0, 1),
                 "box": ["Tuesday 17:00, always", "27th: be there at 15:00"], "habits": ["20 minutes", "Slow first", "Recorded"], "marks": [{0, 1, 2, 3, 5, 6, 7, 9, 10}, {0, 1, 3, 5, 7, 9}, {4, 11}], "good": ["Bar 12 sits"], "change": ["Hard place first"]},
        "week": {"Main": ["Bars 12 to 20, slow", "First half by heart", "Play it to Mum"], "Box": ["Mon to Fri: 20 min", "Scale of the week: D"], "Monday": ["Bars 12 to 16"], "Tuesday": ["Lesson 17:00"], "Wednesday": ["By heart, part 1"],
                 "Thursday": ["Slow, with the beat"], "Friday": ["Record it"], "Saturday": ["Play with Ada"], "Sunday": ["Only for fun"], "Notes": ["Breathe before bar 20"]}},
}
SKILLS_SHOP["music"] = dict(name="Musician Practice", made_for="musicians", keys=("music", "musician", "musicians", "instrument"), tags=["music practice", "2027 planner", "practice planner", "music student", "printable planner"],
    problem="Many people play a piece from the beginning again and again, and the hard bar in the middle stays hard.",
    more="The day page splits your time into warm up, scales, the hard place and the piece. Piece pages collect the difficult bars, a speed table goes up step by step, and there are pages for lessons, playing together, a concert and the hour before it.")

# ---- language learning ---------------------------------------------------------------------------------------------------------
WORDS = K(T("", ["Word", "Meaning", "1", "2", "3"], [1.4, 1.4, .3, .3, .3], [], 19), T("", ["Word", "Meaning", "1", "2", "3"], [1.4, 1.4, .3, .3, .3], [], 19))
SKILLS["language"] = {
    "name": "2027 Language Learning Planner", "who": "students and adults who learn a new language", "short_who": "words, talks and small goals",
    "tag": "A new language in small daily steps.", "theme": "ocean", "look": "calm", "week": "Speak and listen", "month": "Tests and talks",
    "first_step": "Decide on one time of the day for ten minutes and write it on every weekday.",
    "day": lambda day: R((.7, K((1, L("Minutes today")), (2, L("What I did: read, hear, speak, write")))), (2.2, K((1.2, T("Five new words", ["Word", "Meaning"], [1.2, 1.6], [], 26, [""] * 5)), (1, L("One sentence with each")))), (1.6, L("My day in three sentences, in the new language")), (1.2, K(L("Heard or read today"), L("My three main things")))),
    "pages": P("Plan",
        Q("Why this language", ("People, places, work: my reason",), ("In March I can", "In June I can"), ("In September I can", "In December I can"), ("When I want to give up, I read this",)),
        ("What I can do now", T("", ["", "January", "April", "July", "October"], [2.6, .9, .9, .9, .9], [], 28, ["Say who I am", "Order in a cafe", "Ask for the way", "Talk about my day", "Understand slow talk", "Understand a song", "Read a short text", "Write a message", "Make a phone call"]), "1 not yet, 2 a little, 3 yes."),
        ("Ten minutes, every day", T("", ["", "When and where", "What", "With whom"], [1.1, 1.6, 1.8, 1], [], 38, SEVEN), "Hang it on something you do anyway: coffee, bus, brushing teeth."),
        ("Learning days of the year", G("", MONTHS, 31, "Month", None, 12), "Colour every day with ten minutes."),
        F(S("Books, courses, sites", ["What", "Good for", "At page, lesson", "Until"], [2, 1.5, 1.3, .8], "Two are enough at the same time."), "Not for me")) + P("Words",
        *[(f"Words {n}", WORDS, "Three small boxes: ask yourself on day 1, day 3 and day 10." if n == 1 else "") for n in (1, 2, 3, 4)],
        ("Words by topic", R(*[(1, K(L(a), L(b), L(c))) for a, b, c in (("At home", "On the way", "At work"), ("Shopping", "Weather", "Body"), ("Feelings", "Time", "Free time"))]), "Ten words for each are a good start."),
        S("Words that look alike", ["Word", "Is not", "It means"], [1.6, 1.6, 2.4], "False friends make the best stories."),
        F(S("Little words that hold it together", ["Word", "Meaning", "Example"], [1.1, 1.2, 3], "", ["and", "but", "because", "then", "maybe", "always", "already"], 26), "Three I use this week")) + P("Grammar",
        ("Verbs", T("", ["Verb", "I", "you", "we", "they", "past"], [1.3, 1, 1, 1, 1, 1], [], 22), "The twenty most used verbs carry you far."),
        ("One rule on one page", R((.7, L("The rule in my own words")), (1.6, T("Examples", ["Right", "Wrong"], [1, 1], [], 24)), (1, K(L("Exceptions"), L("My trick")))), "Copy it for every rule."),
        S("My favourite mistakes", ["I said", "Right is", "Why"], [2, 2, 1.8], "A mistake you wrote down comes back less often.")) + P("Hear, speak, read, write",
        F(S("Songs, films, radio", ["What", "Minutes", "Understood", "New word"], [2.2, .8, 1, 1.8], "Hear it three times: first for the music, then for words, then with the text."), "Watch again without help"),
        ("Talk with somebody", R(*[(1, K((.8, L("With whom, date")), (1.4, L("We talked about")), (1.2, L("Words I missed")))) for _ in range(4)]), "Ten minutes of bad grammar are a real talk."),
        F(S("People to talk to", ["Name", "Speaks", "Learns", "Day and time"], [1.6, 1.2, 1.2, 1.6], ""), "What we do when it gets quiet"),
        ("Sentences for real life", T("", ["I want to say", "In the new language"], [1, 1.5], [], 28, ["Please speak slowly", "What does this mean?", "Can you write it down?", "I am learning", "How do you say", "Again, please", "I would like", "Where can I find"]), "Learn these first and by heart."),
        F(S("Read this year", ["Title", "Easy, right, hard", "Finished", "One sentence about it"], [1.8, 1.1, .8, 2.2], "Children's books and signs count."), "Next, a little harder"),
        ("A letter to a friend", R((3, L("Write without looking up words")), (1, L("Words I looked up afterwards")), (1, L("Corrected by, on"))), "One each month shows how far you came."),
        ("Speak alone for a minute", T("", ["Topic", "Date", "Seconds", "Words I missed"], [1.8, .7, .8, 2.2], [], 28, ["My room", "My family", "Yesterday", "My work", "A film", "My town", "My plans"]), "Record it and hear it again in spring.")) + P("Goals",
        ("Test or trip: twelve weeks", T("", ["Week", "Words", "Grammar", "Hear and speak", "Done"], [.6, 1.6, 1.6, 1.6, .6], [], 26, N(12)), "Last week: only repeat."),
        F(S("Prices, dates, numbers", ["Number", "In words", "Date or time", "In words"], [.8, 1.8, 1, 1.8], "Numbers are the first thing you need and the last you learn."), "Phone number, said aloud"),
        F(S("Culture and good manners", ["Situation", "How they do it there", "How we do it"], [1.4, 2.2, 2], ""), "Holidays and what people say"),
        Q("Language year, looking back", ("First talk that worked", "Funniest mistake"), ("I understand this without thinking now",), ("Next year: which goal, with whom",))),
    "example": {"who": "EXAMPLE of Pia, an invented person who learns Spanish.",
        "marks": {1: "Course begins", 4: "Talk with Luz", 8: "Test, lesson 3", 11: "Talk with Luz", 15: "Film night", 18: "Talk with Luz", 22: "Lesson 5", 25: "Letter to Ines", 29: "One minute, record"},
        "plan": {"goal": ["Talk ten minutes with Luz"], "dates": ["8 test", "15 film night"], "todo": ["Words by topic: home", "Ask Luz for Thursdays", "Library: easy book"], "done": (1,),
                 "box": ["Thursday 18:00 Luz", "Test: lessons 1 to 3"], "habits": ["10 minutes", "Five words", "Spoke aloud"], "marks": [{0, 1, 2, 3, 4, 6, 7, 8, 9, 10}, {0, 1, 3, 4, 7, 8}, {3, 10}], "good": ["Ordered coffee in Spanish"], "change": ["Repeat on day three"]},
        "week": {"Main": ["Lesson 3 again", "Ten verbs", "Talk with Luz"], "Box": ["Mon, Wed: listen", "Thu: speak"], "Monday": ["Test, lesson 3"], "Tuesday": ["Five words, bus"], "Wednesday": ["Song, three times"],
                 "Thursday": ["Luz 18:00"], "Friday": ["Three sentences"], "Saturday": ["Easy book, 5 pages"], "Sunday": ["Repeat words"], "Notes": ["Ask: ser or estar"]}},
}
SKILLS_SHOP["language"] = dict(name="Language Student", made_for="language students", keys=("language", "languages", "vocabulary", "student", "students"), tags=["language planner", "2027 planner", "language learning", "vocabulary book", "printable planner"],
    problem="Learning a language stops in the third week, when the first book is boring and nobody asks.",
    more="Every day page has room for five new words and three sentences about your day. Word pages remind you on day 1, 3 and 10, and there are pages for verbs, your own mistakes, talks with somebody, a letter to a friend, and twelve weeks to a test or a trip.")

# ---- exam year -------------------------------------------------------------------------------------------------------------------
SUBJECT = R((.7, K((2, L("Subject, teacher")), (1, L("Exam on")), (1, L("Counts")))), (2.6, T("", ["Topic", "Read", "Understood", "Practised", "Sure"], [2.6, .6, .9, .8, .6], [], 20)), (.9, K(L("Weak spots"), L("Allowed in the exam"))))
SKILLS["exam"] = {
    "name": "2027 Exam Year Planner", "who": "students in the last school year or before a big final exam", "short_who": "subjects, revision and exam days",
    "tag": "From the first list of topics to the last exam day.", "theme": "ocean", "look": "calm", "week": "Topics this week", "month": "Exams and mock tests",
    "first_step": "Write all exam dates on the page Exam dates in one look, also the ones that are not fixed yet.",
    "day": lambda day: R((.6, K((1, L("Days to the next exam")), (2, L("The one topic of today")))), (3.4, K((1.3, T("", ["Block", "Subject, topic", "Done"], [.8, 2.6, .6], [], 30, ["Block 1", "Break", "Block 2", "Break", "Block 3", "Break", "Block 4"])), (1, R((1, C("Also today")), (1, L("I can explain this now")))))), (1, L("Test myself: three questions, three answers")), (.8, K(L("Break, food, fresh air"), L("Stop at, bed at")))),
    "pages": P("Overview",
        ("Exam dates in one look", T("", ["Subject", "Date, time", "Room", "Length", "Weeks left"], [1.8, 1.2, .8, .8, .9], [], 30), "Check it again when the final list comes out."),
        ("Topics in one look", T("", ["Subject", "Topics", "Hours", "Sure about", "Still open"], [1.5, .8, .7, 1.6, 1.6], [], 34), "Count the topics first, then the weeks."),
        ("Weeks until the exams", T("", ["Week of", "Subject A", "Subject B", "Subject C", "Free day"], [1, 1.4, 1.4, 1.4, .9], [], 24), "Leave the last two weeks for repeating."),
        ("A normal learning day", T("", ["Time", "School day", "Free day", "Exam week"], [.8, 1.6, 1.6, 1.6], [], 28), "Three good blocks are more than six tired ones."),
        Q("What I want to do afterwards", ("Places, courses, jobs",), ("Marks they ask for", "Last date to apply"), ("Plan B, and why it is fine too",))) + P("Subjects",
        *[(f"Subject {n}", SUBJECT, "Copy it when you have more subjects." if n == 1 else "") for n in (1, 2, 3, 4, 5)]) + P("Revision",
        ("Repeat after 1, 3, 7 and 21 days", T("", ["Topic", "Learned on", "1 day", "3 days", "7 days", "21 days"], [2.2, .9, .6, .6, .6, .7], [], 21), "Write the four dates at once, then tick."),
        ("Summary on one page", R((.6, L("Topic")), (2, K(L("The most important five points"), ("dots", "Drawing or table"))), (1, L("Likely questions")), (.6, L("In one sentence"))), "If it does not fit here, you do not know it yet."),
        ("Formulas and dates", K(T("", ["Name", "Formula or date"], [1, 1.6], [], 21), T("", ["Name", "Formula or date"], [1, 1.6], [], 21)), "Cover one side with a card."),
        ("Ask me", T("", ["Question", "Answer", "Right"], [2.2, 2.4, .5], [], 30), "Write questions the way your teacher does."),
        S("Mistakes I do not repeat", ["Subject", "Mistake", "Right way", "Seen again"], [.9, 1.8, 2, .8], "From every old test, three lines."),
        F(S("Old exams", ["Year, subject", "Date", "Time used", "Points", "Weak at"], [1.4, .7, .8, .7, 1.8], "Do them with a clock and without the phone."), "Better next time"),
        ("Learning group", R((.7, K((2, L("Who, where")), (1, L("Day")))), (2, T("", ["Topic", "Who explains", "Questions"], [1.8, 1, 2], [], 26)), (.8, L("Rules: phone, breaks, end"))), "Explaining it is the best test."),
        F(S("Ask the teacher", ["Subject", "Question", "Asked", "Answer"], [.9, 2.2, .6, 2], ""), "Times when they are free"),
        ("Oral exam", R((.7, L("Topic and first sentence")), (1.4, K(L("What I say, in five points"), L("What they may ask"))), (1, L("When I do not know: I say")), (.7, K(L("Practised with"), L("Minutes")))), "Practise aloud, standing."),
        ("Essay plan", R((.6, L("Question in my own words")), (2, T("", ["Part", "Point", "Proof, example"], [.8, 2, 2], [], 34, ["Start", "Point 1", "Point 2", "Point 3", "End"])), (.8, C("Read again", "Question answered", "Names right", "One idea a part"))), "Five minutes of plan save twenty of writing.")) + P("Exam days",
        ("The day before and the day", R((1, K(C("The day before", "Bag packed", "Way clear", "Only read summaries", "Two alarms"), C("In the bag", "Pens, two", "Ruler", "ID card", "Water", "Watch"))), (1, K(L("Breakfast and way"), L("My first five minutes in the room"))), (.7, L("Afterwards I do something nice: what"))), ""),
        S("Exam diary", ["Date", "Exam", "Went well", "Next time", "Result"], [.7, 1.3, 1.6, 1.6, .7], "Do not count points in the evening.", (), 34),
        ("Results", T("", ["Subject", "Class mark", "Exam", "Final"], [2.2, 1, 1, 1], [], 30), "Look at your school's rules for how it is counted.")) + P("Me",
        ("Sleep, food, fresh air", G("", ["Slept enough", "Outside", "Real meal", "Phone away", "Friends"], 31, "Mark the day", None, 9), "A record for yourself, nothing more."),
        Q("When it gets too much", ("How I notice it",), ("Who I talk to", "What I leave out this week"), ("What went well in the last seven days",), sub="Talk to somebody you trust. Nobody has to do this alone."),
        F(S("Forms and offices", ["What", "Where", "Until", "Sent"], [2, 1.6, .8, .6], ""), "Copies of certificates are in"),
        Q("After the last exam", ("I celebrate with", "I sleep until"), ("Things I give back or pass on",), ("What I am proud of, whatever the marks say",))),
    "example": {"who": "EXAMPLE of Yusuf, an invented student.",
        "marks": {1: "Topics counted", 4: "Mock test maths", 8: "Group 16:00", 12: "Essay plan", 15: "Oral practice", 18: "Mock test biology", 21: "Free day", 24: "Ask Ms Reed", 29: "Repeat week"},
        "plan": {"goal": ["Biology: 8 of 12 topics sure"], "dates": ["4 maths", "18 biology"], "todo": ["Old exams from the library", "Cards for formulas", "Bag for the 18th"], "done": (0, 1),
                 "box": ["4 maths, 9:00", "18 biology, 9:00"], "habits": ["Three blocks", "Outside", "Bed by 23:00"], "marks": [{0, 1, 2, 4, 5, 7, 8, 9}, {1, 3, 5, 6, 8}, {0, 1, 2, 3, 4, 7, 8}], "good": ["Cells sit now"], "change": ["Hard topic in block 1"]},
        "week": {"Main": ["Cells, repeat", "Two old maths tests", "Essay plan, one"], "Box": ["Biology 5 and 6", "Maths: functions"], "Monday": ["Biology 5", "Maths, 10 tasks"], "Tuesday": ["Group 16:00"], "Wednesday": ["Old test, 90 minutes"],
                 "Thursday": ["Biology 6"], "Friday": ["Mistakes, both tests"], "Saturday": ["Morning only"], "Sunday": ["Free day"], "Notes": ["Ask about graphs"]}},
}
SKILLS_SHOP["exam"] = dict(name="Final Exam Student", made_for="exam students", keys=("exam", "exams", "final", "revision", "student", "students"), tags=["exam planner", "2027 planner", "revision planner", "study schedule", "printable planner"],
    problem="Before big exams there are more topics than evenings, and the easy ones are learned twice.",
    more="Count the topics of five subjects, spread them over the weeks and repeat them after 1, 3, 7 and 21 days. There are pages for old exams, your own mistakes, an oral exam and an essay plan, and a checklist for the day before and the day itself.")
