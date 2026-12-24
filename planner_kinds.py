"""planner_kinds.py — more pages and an ink-saving copy for the packs with their own builder (V1-G).

finish(pdf, path, title, kind, style) adds the sets of a kind behind the pages the builder has drawn (own contents page,
links, bookmarks), saves the PDF and writes a second copy without coloured areas. Teacher, wedding and small shop use the
pages of the year editions, so a page is written once. No medical, money or income advice; examples are invented people.
"""
import copy
import os
import re

import pdf_book
import pdf_design
import planner_ideas
from planner_pages import C, EX, G, K, L, T


def R(*parts):
    """Rows; a part without a weight counts one."""
    return ("rows", [part if isinstance(part[0], (int, float)) else (1, part) for part in parts])


WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _own(edition, skip=()):
    """The pages of a year edition without a year in their words."""
    from planner_2027_editions import EDITIONS
    from planner_2027_undated import replace
    pages = replace(replace(EDITIONS[edition]["pages"], " in 2027", ""), "2027", "the year")
    return [page for page in pages if page[1] not in skip]


FITNESS = [
    ("Plan", "EXAMPLE: a week of training", R(
        (4, T("The week", ["Day", "Plan", "Minutes", "Done"], [.8, 3, 1, .8], [["", "Legs and back at home", "35", "yes"], ["", "Walk with Nora", "40", "yes"], ["", "Rest", "", "yes"], ["", "Arms and core", "30", "moved to Friday"], ["", "Arms and core", "30", "yes"], ["", "Bike to the lake", "75", "yes"], ["", "Rest, stretch", "10", "no"]], 24, WEEK)),
        (1.2, K(L("What went well", "", "Shoes ready at the door"), L("Next week", "", "Thursday is always late: rest then")))), EX),
    ("Plan", "My week of training", R((4, T("The week", ["Day", "Plan", "Minutes", "Done"], [.8, 3, 1, .8], [], 24, WEEK)), (1.2, K(L("What went well"), L("Next week")))), "Write the plan on Sunday. A moved session still counts."),
    ("Plan", "Where I start", R((2, T("Today and later", ["What I can do", "Today", "Week 4", "Week 8", "Week 12"], [2.2, 1, 1, 1, 1], [], 24, ["Walk without a break", "Stairs in one go", "Push-ups, any kind", "Squats in a row", "Hold a plank", "Touch my toes", "", ""])), (1, K(L("How I feel today"), L("What I want to be able to do")))), "Numbers from your own body, not from a book."),
    ("Plan", "My small version", R(*[(1, K((1.2, L("On a good day I do")), (1, L("On a busy day I do")), (1, L("On a bad day I do")))) for _ in range(4)]), "Three sizes of the same habit, so a bad day is not a zero."),
    ("Plan", "What stops me, and my answer", T("", ["What stops me", "When it happens", "What I do then"], [1.6, 1, 2.2], [], 34, ["No time", "Too tired", "Bad weather", "Nobody joins me", "Travel", "", "", ""]), "Decide now, while it is easy."),
    ("Training", "Session cards", R(*[K(*[R((1, L("Session, place")), (2.6, T("", ["Exercise", "Sets", "Times"], [2.4, .8, .9], [], 20))) for _ in range(2)]) for _ in range(2)]), "Four sessions to cut out and keep in the bag."),
    ("Training", "Weights over time", T("", ["Exercise"] + [f"W{n}" for n in range(1, 13)], [3] + [1] * 12, [], 24), "Write the weight of your best set each week."),
    ("Training", "Personal bests", T("", ["What", "Best so far", "Date", "New best", "Date"], [2.2, 1.2, 1, 1.2, 1], [], 26), "Longest, heaviest, fastest, or simply the first time."),
    ("Training", "Walking and running log", T("", ["Date", "Way", "Distance", "Time", "How it felt"], [1, 2.2, 1, 1, 2], [], 22), "Steps count too."),
    ("Training", "Home circuit builder", R((2.4, T("My circuit", ["Exercise", "Seconds", "Rest", "Round 1", "Round 2", "Round 3"], [2.6, .9, .8, .9, .9, .9], [], 24)), (1, K(C("What I need", hint=""), L("Music and place")))), "Six to eight exercises are enough."),
    ("Training", "Classes and people", R((1.4, T("Classes", ["Class", "Day and time", "Place", "Cancel until"], [2, 1.4, 1.6, 1.2], [], 22)), (1, T("People I train with", ["Name", "Phone", "Good days"], [1.6, 1.4, 1.4], [], 22))), "A fixed date with a friend is hard to skip."),
    ("Days", "Sleep and rest", T("", ["Day", "To bed", "Up", "Hours", "How I woke up"], [.7, 1, 1, .8, 2.6], [], 17, [str(n) for n in range(1, 32)]), "One month. Look for the pattern, not for a perfect night."),
    ("Days", "Thirty days in a row", R((3, G("Tick each day", ["Moved", "Drank enough", "Stretched", "Slept well", "", ""], 30, "What", None, 8)), (1, K(L("I begin on"), L("When it is full, I ..."))),), "One small thing each day. After a gap, carry on."),
    ("Days", "Shoes, clothes and gear", R((1.6, T("Gear", ["What", "Bought on", "Used since", "Replace when"], [2, 1, 1, 1.8], [], 22)), (1, K(C("Bag, always packed", "Shoes", "Towel", "Water bottle", "Dry shirt"), C("To buy or repair")))), "A packed bag saves the evening."),
    ("Days", "Look back after twelve weeks", R((1, K(L("What I can do now"), L("What I kept doing"))), (1, K(L("What I stopped, and why"), L("What surprised me"))), (1, L("The next twelve weeks"))), "Compare with the page Where I start."),
]
BABY = [
    ("Days", "EXAMPLE: a day with Mila", R((4, T("The day", ["Time", "What", "Note"], [.9, 1.6, 3], [["6:10", "Milk", "left first"], ["6:50", "Asleep", "in the sling"], ["8:20", "Awake", "smiled at the lamp"], ["8:30", "Milk", "right first"], ["9:00", "Walk", "slept all the way"], ["11:15", "Diaper", "last pack is open"], ["12:00", "Milk", "Tom gave the bottle"], ["13:10", "Asleep", "two hours!"]], 24)), (1, K(L("Good today", "", "First bath without tears"), L("For tomorrow", "", "Buy diapers", "Call Grandma")))), EX),
    ("Days", "The day on one page", R((4, T("The day", ["Time", "What", "Note"], [.9, 1.6, 3], [], 24)), (1, K(L("Good today"), L("For tomorrow")))), "Every line is one thing. No need to fill it."),
    ("Days", "Night sheet", R((3, T("", ["Woke at", "What helped", "Asleep at", "Who got up"], [1, 2.4, 1, 1.2], [], 26)), (1, K(L("What we try tonight"), L("Who sleeps late tomorrow")))), "Lies next to the bed. A few words are enough."),
    ("Days", "A week of sleep", G("Colour the hours of sleep", WEEK, 24, "Day", None, 7, [str(h) for h in range(24)]), "One box is one hour, beginning at midnight. After a week you see the rhythm."),
    ("Days", "Who does what today", T("", ["What", *WEEK], [2.4] + [1] * 7, [], 30, ["Night, first half", "Night, second half", "Bath", "Laundry", "Cooking", "Shopping", "Walk", "One free hour for", "", ""]), "Write a name into every box, also for the free hour."),
    ("Handing over", "For the person who looks after the baby", R((1.2, K(L("Our phone numbers"), L("We are at, back at"))), (1.6, K(L("Eats: what, how much, when"), L("Sleeps: where, when, how"))), (1.2, K(L("When the baby cries, try"), L("Please do not"))), (1, L("In an emergency call"))), "Fill in once, print again when something changes."),
    ("Handing over", "What happened while you were away", R((3, T("", ["Time", "Ate", "Slept", "Diaper", "Note"], [.8, 1.2, 1.2, .8, 2.4], [], 26)), (1, L("What was nice"))), "For grandparents, sitters and day care."),
    ("Handing over", "Questions for the next visit", R(*[(1, K((1.6, L("Question")), (2, L("Answer, in our own words")))) for _ in range(5)]), "Write them down when they come up, not in the waiting room."),
    ("Things", "Clothes by size", T("", ["Size", "We have", "We need", "Put away in box"], [.8, 2, 2, 1.4], [], 40, ["", "", "", "", "", "", "", ""]), "Count before you buy the next size."),
    ("Things", "Diaper bag", R((2, K(C("Always inside", "Diapers", "Wipes", "Changing mat", "Two sets of clothes", "Bags for used diapers", "Cloth", "Hat"), C("For longer trips", "Milk or snacks", "Blanket", "Toy", "Papers", "Charger"))), (1, C("Fill up tonight"))), "One look before you leave."),
    ("Things", "Borrowed, lent and handed on", T("", ["What", "From or to", "Since", "Back until", "Done"], [2.2, 1.6, 1, 1.1, .7], [], 24), "Cots, carriers and clothes travel through many families."),
    ("Things", "What we still need", R((1, K(C("Before the birth"), C("In the first weeks"))), (1, K(C("Later"), C("We do not need it after all")))), "Wait with the third list. Many things turn out to be not needed."),
    ("Things", "Gifts and thank-you notes", T("", ["From", "What", "Date", "Thanked"], [1.8, 2.4, 1, .8], [], 22), "A photo of the baby with the gift says it all."),
    ("First year", "Firsts", T("", ["First ...", "Date", "Where, who was there"], [1.6, 1, 3], [], 27, ["Smile", "Laugh", "Bath", "Night without waking us", "Turned over", "Sat alone", "Tooth", "Solid food", "Crawled", "Stood up", "Word", "Steps", "Trip", "Swim", "", "", ""]), "Every child has its own order. Dates only, no comparing."),
    ("First year", "Month by month", T("", ["Month", "Loves", "Does not like", "New this month"], [.7, 1.8, 1.8, 2.4], [], 42, [str(n) for n in range(1, 13)]), "Three words are enough. You will be glad later."),
    ("First year", "The story of the first day", R((1, K(L("Date and time"), L("Weight and length"), L("Weather outside"))), (2, L("How the day began")), (1, K(L("First visitors"), L("What we ate"))), (1.4, L("What we want to remember"))), "Write it in the first weeks, before it fades."),
    ("First year", "Letter for later", ("lines", "Dear ...", "", []), "To open on a birthday far away."),
    ("First year", "Food we tried", T("", ["Food", "Date", "Liked it", "Note"], [2, 1, 1, 2.6], [], 22), "One new food at a time makes notes easy. Ask your care team when you are unsure."),
    ("For us", "How we are doing", R(*[(1, K((.8, L("Week of")), (1.4, L("Hard this week")), (1.4, L("Good this week")), (1.2, L("I ask for help with")))) for _ in range(5)]), "Parents belong into the book too."),
]
KIDS = [
    ("Jobs", "EXAMPLE: Leo's week", R((3, T("", ["Job", *WEEK], [2.4] + [1] * 7, [["", "x", "x", "x", "", "x", "x", "x"], ["", "x", "", "x", "x", "x", "", ""], ["", "", "x", "", "x", "", "x", ""], ["", "x", "x", "x", "x", "x", "", "x"]], 30, ["Feed the cat", "Clear my plate", "Water the plants", "Pack my school bag"])), (1, K(L("Proud of", "", "The cat waits for me now"), L("Our deal", "", "Friday film: Leo chooses")))), EX),
    ("Jobs", "Jobs by age", R((1, K(C("Small hands", "Put toys in the box", "Carry the spoons", "Wipe the table", "Put socks together"), C("School child", "Make the bed", "Set the table", "Feed the pet", "Water plants"))), (1, K(C("Big child", "Cook one simple meal", "Hang up the washing", "Take out the rubbish", "Vacuum one room"), C("Our own ideas")))), "You know your child: move jobs up or down."),
    ("Jobs", "Job wheel for the family", T("", ["Job", "Week 1", "Week 2", "Week 3", "Week 4"], [2, 1.2, 1.2, 1.2, 1.2], [], 30), "Everybody moves one job further every week. Parents too."),
    ("Jobs", "Job cards to cut out", R(*[K(*[R((1, L("Job")), (1.4, C("Steps"))) for _ in range(3)]) for _ in range(3)]), "Draw a picture on top for children who cannot read yet."),
    ("Rewards", "Choose a reward", R((1, K(C("Costs nothing", "Choose the film", "Stay up half an hour", "Breakfast in the tent", "One more story", "Choose dinner"), C("Time together", "Bike ride", "Bake together", "Board game night", "Swim"))), (1, K(C("My own wishes"), L("Our rules for rewards")))), "Choose together before the chart begins."),
    ("Rewards", "Jump to the goal", G("Colour one box for every success", ["Row 1", "Row 2", "Row 3", "Row 4", "Row 5", "Row 6"], 10, "", None, 6), "Sixty steps. Write the reward next to box 10, 30 and 60."),
    ("Rewards", "Pocket money", T("", ["Date", "What", "In", "Out", "Left"], [1, 2.6, .9, .9, 1], [], 24), "Children count better when it is their own."),
    ("Days", "My day in pictures", R((1, K(L("I wake up"), L("Breakfast"), L("School or play"))), (1, K(L("Lunch"), L("Afternoon"), L("Friends"))), (1, K(L("Dinner"), L("Bath and teeth"), L("Bed")))), "Draw each part of the day and hang it up at eye height."),
    ("Days", "My week", R(*[K(L(a), L(b)) for a, b in (("Monday", "Tuesday"), ("Wednesday", "Thursday"), ("Friday", "Saturday"), ("Sunday", "What I look forward to"))]), "Sport, music, visits: write it or draw it."),
    ("Days", "How I feel today", R((2, T("", ["Day", "Happy", "Calm", "Tired", "Angry", "Sad", "Because ..."], [.8, .8, .8, .8, .8, .8, 2.6], [], 34, WEEK)), (1, K(C("What helps me", "A hug", "Run outside", "Draw", "Be alone for a bit"), L("Who I can talk to")))), "There are no wrong feelings on this page."),
    ("Days", "School bag check", K(C("Every day", "Pencil case", "Books", "Lunch box", "Water", "Letter for the teacher"), C("On some days", "Sports bag", "Library book", "Instrument", "Swimming things"), C("Before bed", "Clothes ready", "Bag at the door")), "The child ticks, the parent only asks."),
    ("Learning", "Books I read", R(*[K((1, L("Title")), (1.4, L("What happened")), (1, L("My stars, my picture"))) for _ in range(5)]), "A drawing counts as an answer."),
    ("Learning", "Things I can do now", T("", ["I can ...", "Since", "Who helped me", "Next I want to"], [2.2, .8, 1.4, 2], [], 34), "Tie a bow, swim, whistle, count to one hundred."),
    ("Learning", "Holiday list", K(C("Outside", "Build a dam", "Sleep in a tent", "Find ten different leaves"), C("Inside", "Write a letter", "Make a puppet", "Cook for the family"), C("My own ideas")), "For the day when somebody says I am bored."),
    ("Learning", "Family talk", R((1, K(L("What was good this week"), L("What was not fair"))), (1, K(L("What we try next week"), L("Who does what"))), (1, L("What we do together on the weekend"))), "Fifteen minutes on Sunday. Everybody speaks once."),
]
ADHD = [
    ("Begin", "EXAMPLE: a low day", R((1.2, K(L("One thing that must happen", "", "Send the form"), L("It is enough if", "", "it is sent, not perfect"))), (2.6, T("Small steps", ["Step", "Minutes", "Done"], [3, .9, .8], [["Open the form", "2", "x"], ["Fill in page one", "10", "x"], ["Tea", "5", "x"], ["Fill in page two", "10", "x"], ["Press send", "1", "x"]], 24)), (1.2, K(L("What helped", "", "Phone in the kitchen"), L("Parked for tomorrow", "", "Sort the photos")))), EX),
    ("Begin", "One thing today", R((1.2, K(L("One thing that must happen"), L("It is enough if"))), (2.6, T("Small steps", ["Step", "Minutes", "Done"], [3, .9, .8], [], 24)), (1.2, K(L("What helped"), L("Parked for tomorrow")))), "For days when the full plan is too much."),
    ("Begin", "How to begin", R((1, L("The task I walk around")), (1.2, T("Make it smaller", ["The very first move", "Takes how long"], [3, 1], [], 26)), (1, K(L("What I need on the table"), L("Who could sit with me"))), (.8, L("I stop when"))), "A first move is so small that it feels silly."),
    ("Begin", "Empty my head", K((1.6, L("Everything that is in there")), (1, R(L("Needs me today"), L("Can wait a week"), L("Not my job")))), "Write without order, then draw arrows."),
    ("Begin", "Time guess and real time", T("", ["Task", "My guess", "Real time", "Why the difference"], [2.4, .9, .9, 2.2], [], 25), "After ten lines you know your own factor."),
    ("Days", "Blocks and breaks", T("", ["Block", "What I work on", "Began", "Break: what I do"], [.7, 2.6, .8, 2], [], 34, [str(n) for n in range(1, 13)]), "Choose your own length. The break is part of the plan."),
    ("Days", "Morning in the right order", R((2, T("", ["Step", "Until", *WEEK], [2.4, .8] + [.6] * 7, [], 28)), (1, K(L("Ready the evening before"), L("If I am late, I skip")))), "Hang it where you brush your teeth."),
    ("Days", "Evening landing", R((1.4, C("Same order every evening", "Keys and wallet to their place", "Clothes for tomorrow", "Charge the phone outside the bedroom", "Look at tomorrow")), (1, K(L("Still in my head"), L("Good today")))), "Ten minutes, always the same."),
    ("Days", "Interrupted", T("", ["I was doing", "Then came", "I go on with"], [2, 1.8, 2.4], [], 34), "One line before you stand up. It brings you back."),
    ("Home", "Where things live", T("", ["Thing", "Its place", "Looked for it"], [1.6, 2.4, 1.6], [], 26, ["Keys", "Wallet", "Glasses", "Passport", "Charger", "Headphones", "", "", "", "", "", ""]), "When you search twice, give it a new place: the first place you looked."),
    ("Home", "Room reset in small rounds", R(*[K((1, L("Room")), (2, C("Five minutes each", "Rubbish out", "Dishes out", "Clothes in the basket", "One surface free"))) for _ in range(3)]), "One round is enough. Stop when the timer rings."),
    ("Home", "Bills and dates that come back", T("", ["What", "When", "How it is paid", "Reminder set"], [2.2, 1.2, 1.6, 1], [], 26), "Write it once, then let the calendar remember."),
    ("Home", "Started, not finished", T("", ["Project", "Next small move", "Go on, give away or stop"], [1.8, 2.4, 2], [], 30), "Stopping on purpose is a result too."),
    ("People", "Before I say yes", R(*[K((1.3, L("They ask me to")), (1, L("It takes really")), (1.3, L("My answer, and when"))) for _ in range(5)]), "Standard sentence: I will tell you tomorrow."),
    ("People", "Words that help me ask", R((1, K(L("At work I need"), L("I can say it like this"))), (1, K(L("At home I need"), L("I can say it like this "))), (1, K(L("Friends can help by"), L("I say thank you with")))), "Write the sentence on a calm day."),
    ("People", "What works for me", T("", ["I tried", "It worked when", "Keep"], [2, 3, .7], [], 28), "A list of tools that belong to you."),
]
PARTY = [
    ("First steps", "EXAMPLE: Sam turns ten", R((1, K(L("What and when", "", "Birthday in the garden, Saturday 15:00"), L("Must have", "", "Treasure hunt, cake, 9 children"))), (2, T("Next steps", ["What", "Who", "Until"], [2.8, 1, 1], [["Invitations", "Sam", "three weeks before"], ["Ask Uncle Ray for the big table", "Mia", "Monday"], ["Hide the treasure", "Tom", "that morning"]], 24)), (1, K(L("Plan B for rain", "", "Hall of the club, key at Rosa's"), L("We leave out", "", "Party bags")))), EX),
    ("First steps", "The event in ten lines", T("", ["Question", "Our answer"], [1.4, 3.4], [], 44, ["What do we celebrate?", "For whom?", "Date and hours", "How many people?", "Where?", "Inside or outside?", "What must happen?", "What do we leave out?", "What may it cost?", "Who helps?"]), "Fill it in together before the first order."),
    ("First steps", "Three places side by side", T("", ["", "Place 1", "Place 2", "Place 3"], [1.4, 1.5, 1.5, 1.5], [], 36, ["Name", "Contact", "Room for", "Free on our date", "Costs", "Kitchen", "Parking, bus", "Without steps", "Noise until", "Rain plan", "Feeling"]), "Ask the same questions everywhere."),
    ("First steps", "Ideas and wishes", R((1, K(L("Colours and mood"), L("Music"))), (1, K(L("Food"), L("Seen somewhere, liked it"))), (1, K(L("Wishes of the family"), L("Not again")))), "Collect first, decide later."),
    ("First steps", "Who does what", T("", ["Job", "Who", "Until", "Done"], [2.6, 1.4, 1, .7], [], 25), "One name for each job, not two."),
    ("Guests", "Families and children", T("", ["Name", "Adults", "Children, age", "Comes", "Eats"], [2, .7, 1.4, .8, 1.6], [], 22), "The list for the kitchen and the tables."),
    ("Guests", "Addresses for the invitations", T("", ["Name", "Address or phone", "Sent", "Answer"], [1.6, 3, .8, .9], [], 25), "Write the real spelling of the names."),
    ("Guests", "Words for the invitation", R((1, K(L("What and for whom"), L("Date, begin, end"))), (1, K(L("Place and way"), L("Please bring"))), (1, L("Answer until, to")), (1.6, L("Our text"))), "Everything a guest asks stands on one card."),
    ("Guests", "Guests who stay overnight", T("", ["Name", "From, to", "Sleeps at", "Needs"], [1.6, 1.4, 1.8, 1.8], [], 30), "Hotels fill up on holiday weekends."),
    ("Guests", "Arrivals and rides", T("", ["Who", "Arrives", "Where", "Who fetches", "Phone"], [1.5, 1, 1.4, 1.3, 1.4], [], 26), "Give a copy to the driver."),
    ("Food and drinks", "Menu", R((1, K(L("Welcome"), L("Starters"))), (1.4, K(L("Main dishes"), L("Without meat"))), (1, K(L("Sweets and cake"), L("For children"))), (1, K(L("Drinks"), L("Allergies we know of")))), "Write who eats what behind the dishes."),
    ("Food and drinks", "Who brings which dish", T("", ["Dish", "Who", "For how many", "Needs oven or plug"], [2.2, 1.4, 1, 1.6], [], 26), "Two cakes are nice, seven are not."),
    ("Food and drinks", "Drinks count", T("", ["Drink", "Guests", "Glasses each", "Bottles", "Bought"], [2, .9, 1, 1, .9], [], 30, ["Water", "Juice", "Tea", "Coffee", "", "", "", ""]), "Ask the shop which bottles you can bring back."),
    ("Food and drinks", "Shopping for the event", K(C("Two weeks before"), C("Three days before"), C("Fresh, on the day")), "Heavy and dry things first."),
    ("Food and drinks", "Kitchen plan", T("", ["Time", "What", "Who", "Where"], [.9, 2.8, 1.2, 1.2], [], 26), "Count back from the hour when people sit down."),
    ("Programme", "The day hour by hour", T("", ["Time", "What happens", "Who starts it", "Needed"], [.8, 2.4, 1.4, 1.6], [], 26), "Leave air between two points."),
    ("Programme", "Games and extras", T("", ["Game", "For whom", "Needs", "Minutes"], [2, 1.2, 2.2, .8], [], 30), "Have two in reserve for the rain."),
    ("Programme", "Music list", K((1, L("Must play")), (1, L("For dancing")), (1, L("Please not"))), "Give it to the person at the speaker."),
    ("Programme", "Speeches and surprises", T("", ["Who", "What", "When", "Minutes", "Needs"], [1.4, 2.2, .8, .8, 1.6], [], 30), "One person knows all surprises, so that two do not meet."),
    ("Programme", "Photos we want", K(C("People together"), C("Moments"), C("Small things")), "One helper with this list is enough."),
    ("Room", "Tables and seats", R(*[K(*[L(f"Table {r * 3 + c + 1}") for c in range(3)]) for r in range(3)]), "Children near the door, grandparents away from the speaker."),
    ("Room", "Plan of the room", ("dots", ""), "Draw tables, buffet, power sockets and the way to the door."),
    ("Room", "Decoration", R((1.4, T("", ["Where", "What", "Have it", "Make or buy"], [1.4, 2.2, .8, 1.4], [], 24)), (1, K(C("Tools", "Tape", "Scissors", "String", "Ladder"), L("Who puts it up, when")))), "Entrance and tables first, the rest is extra."),
    ("Room", "Borrowed things", T("", ["What", "From", "How many", "Fetch", "Back"], [2, 1.6, .9, .9, .9], [], 25), "Put a name on every chair."),
    ("Costs", "What was planned, what it was", T("", ["What", "Planned", "Real", "Paid on"], [2.6, 1, 1, 1], [], 25, ["Place", "Food", "Drinks", "Decoration", "Music", "Invitations", "Clothes", "Rides", "Gifts", "", "", "", "Total"]), "In your own currency."),
    ("Costs", "Suppliers and dates", T("", ["Supplier", "What", "Agreed on", "Paid", "Rest until"], [1.6, 1.8, 1, .8, 1], [], 26), "Write down what was said on the phone."),
    ("Last days", "The last week", R(*[K(C(a), C(b)) for a, b in (("Seven days before", "Six days before"), ("Five days before", "Four days before"), ("Three days before", "Two days before"), ("The day before", "Morning of the day"))]), "Nothing new after the day before."),
    ("Last days", "Box for emergencies", K(C("Bring", "Plasters", "Safety pins", "Tape", "Candles and lighter", "Rubbish bags", "Kitchen paper", "Extension cord", "Pens", "Charger"), C("Our own list")), "Stands in the kitchen, not in the car."),
    ("Last days", "Phone list for the day", T("", ["Who", "Phone", "For what"], [1.6, 1.6, 2.6], [], 28), "The helper carries it, not the host."),
    ("Afterwards", "Tidy up", R((1.6, T("", ["What", "Who", "Until when"], [2.8, 1.4, 1.2], [], 25)), (1, K(C("Give back"), C("Lost and found")))), "Ask for help before the event, not after it."),
    ("Afterwards", "Gifts and thanks", T("", ["From", "What", "Thanked on"], [1.8, 2.8, 1], [], 24), "Write the gift down while it is opened."),
    ("Afterwards", "For the next time", R((1, K(L("Was lovely"), L("Was too much"))), (1, K(L("People asked for"), L("Next time we begin earlier with"))), (1, L("What we want to remember"))), "Fill it in on the day after."),
    ("Afterwards", "Second event, short plan", R((1, K(L("What, when"), L("Where, how many"))), (2.4, T("Steps", ["What", "Who", "Until", "Done"], [2.8, 1.2, 1, .7], [], 24)), (1, K(L("Food"), L("Programme")))), "For the small dinner before or the breakfast after."),
]
WEDDING_MORE = [
    ("First steps", "EXAMPLE: Rosa and Tim", R((1, K(L("Our day in one sentence", "", "A garden lunch that ends with dancing"), L("Three things that matter", "", "Good food", "Live music", "Everyone knows everyone"))), (2, T("Next steps", ["What", "Who", "Until"], [2.8, 1, 1], [["Ask the farm about June", "Rosa", "Friday"], ["First guest list", "both", "Sunday"], ["Listen to two bands", "Tim", "end of month"]], 24)), (1, K(L("We leave out", "", "Party gifts"), L("Open question", "", "Children: yes, with a sitter")))), EX),
    ("The day", "Phone list for the day", T("", ["Who", "Phone", "For what"], [1.6, 1.6, 2.6], [], 28), "The helper carries it, not the couple."),
    ("The day", "Tidy up and bring back", R((1.6, T("", ["What", "Who", "Until when"], [2.8, 1.4, 1.2], [], 25)), (1, K(C("Give back"), C("Lost and found")))), "Ask for help before the day."),
    ("The day", "Speeches and surprises", T("", ["Who", "What", "When", "Minutes", "Needs"], [1.4, 2.2, .8, .8, 1.6], [], 30), "One person knows all surprises, so that two do not meet."),
    ("The day", "Photos of families", T("", ["Group", "Names", "Done"], [1.4, 3.6, .6], [], 30), "One helper calls the names, so nobody waits long."),
]
TEACHER_MORE = [
    ("Classes", "EXAMPLE: a lesson plan", R((1, K(L("Class and topic", "", "4b, fractions, first lesson"), L("At the end they can", "", "show a half and a quarter"))), (2.6, T("Steps", ["Minutes", "What we do", "Material"], [.8, 3, 1.6], [["5", "Cut an apple, ask: fair?", "apple, knife"], ["15", "Fold paper in pairs", "coloured paper"], ["15", "Exercise 1 to 4", "book"], ["5", "One sentence for the door", "small cards"]], 24)), (1, K(L("For fast children", "", "Fold thirds"), L("Next time", "", "Less talking at the start")))), EX),
]
SHOP_MORE = [
    ("Orders", "EXAMPLE: a custom order", R((1, K(L("Customer and wish", "", "Mrs Lind: blue bowl, name inside"), L("Agreed", "", "Picture before the oven, pick up Friday"))), (2, T("Steps", ["What", "Until", "Done"], [3, 1, .8], [["Send a sketch", "Monday", "x"], ["Throw two bowls, one in reserve", "Tuesday", "x"], ["Send the picture", "Wednesday", "x"], ["Oven", "Thursday", ""]], 24)), (1, K(L("Pack with", "", "Straw, no plastic"), L("Learned", "", "Ask for the spelling first")))), EX),
]
CARDS = [
    ("Learning plan", "EXAMPLE: a week with cards", R((3, T("", ["Day", "Cards", "Knew at once", "Again tomorrow"], [.8, 2, 1.2, 1.6], [["", "A to F", "4", "C, F"], ["", "C, F and G to J", "5", "F"], ["", "F and K to N", "5", ""], ["", "free", "", ""], ["", "All from A to N", "12", "J, N"], ["", "Game with Dad", "", ""], ["", "free", "", ""]], 26, WEEK)), (1, K(L("Best place", "", "Kitchen table before dinner"), L("Reward", "", "Ava hides the cards tomorrow")))), EX),
    ("Learning plan", "Our week with cards", R((3, T("", ["Day", "Cards", "Knew at once", "Again tomorrow"], [.8, 2, 1.2, 1.6], [], 26, WEEK)), (1, K(L("Best place"), L("Reward")))), "Five minutes a day beat one hour on Sunday."),
    ("Learning plan", "Five boxes", R((1, K(*[L(f"Box {n}") for n in range(1, 6)])), (1.2, T("How it works", ["Box", "Repeat"], [1, 4], [["1", "every day"], ["2", "every second day"], ["3", "twice a week"], ["4", "once a week"], ["5", "once a month"]], 22)), (1.2, L("Cards that keep coming back"))), "A card you know moves one box on. A card you miss goes back to box 1."),
    ("Learning plan", "What I know already", G("Colour one box for each time you knew the card at once", [], 10, "Card", None, 26), "Write the card in front."),
    ("Learning plan", "Thirty days", G("One box for each day with cards", ["Played", "Learned something new", "Taught somebody"], 30, "What", None, 6), "Days with a gap are fine."),
    ("Games", "Ten games with the same cards", T("", ["Game", "How it goes"], [1.2, 4], [["Find the pair", "Print two sets, all face down, turn two."], ["Hide and seek", "Hide cards in the room, name each one you find."], ["Which one is gone?", "Lay five, close your eyes, one disappears."], ["Shop", "Ask for a card by its name."], ["Jump", "Lay cards on the floor and jump to the one that is called."], ["Slow turn", "Uncover the picture bit by bit."], ["Teacher", "The child asks, the adult answers, sometimes wrongly."], ["Row", "Put the cards in order as fast as you can."], ["Story", "Draw three cards and tell a story with them."], ["Around the house", "Find something that fits each card."]], 48), "Change the game, not the cards."),
    ("Games", "Score sheet", T("", ["Round", "Player 1", "Player 2", "Player 3", "Player 4"], [.8, 1.2, 1.2, 1.2, 1.2], [], 24), "For two to four players."),
    ("Games", "Our own rules", R((1, L("Name of our game")), (1, C("What we need")), (2, T("Rules", ["Step", "What happens"], [.6, 4], [], 26)), (1, L("Who wins"))), "Children learn most from games they invent."),
    ("Make your own", "Empty cards with lines", R(*[K(L(""), L("")) for _ in range(4)]), "Eight cards to fill in and cut out."),
    ("Make your own", "Empty picture cards", R(*[K(("dots", ""), ("dots", "")) for _ in range(3)]), "Six cards to draw on."),
    ("Make your own", "Question and answer strips", T("", ["Question", "Answer"], [1, 1], [], 38), "Cut along the lines, fold in the middle, glue."),
    ("Make your own", "Words that belong together", R(*[K(L("Group"), L("Group "), L("Group  ")) for _ in range(3)]), "Sort your cards: colours, animals, sounds."),
    ("Notes", "For the teacher or parent", T("", ["Child", "Knows", "Practises", "Next"], [1.4, 1.8, 1.8, 1.4], [], 26), "One line for each child."),
    ("Notes", "Label for the box", R(*[(1, L("Name of the set, how many cards")) for _ in range(5)]), "Cut out one strip for each box."),
    ("Notes", "Lost and printed again", T("", ["Card", "Set", "Page", "Printed"], [2, 1.6, .8, 1], [], 24), "Write the page number, then print only that page."),
]


def sets(kind):
    """[(group, title, layout, line under the title)] for a builder's kind."""
    if kind == "wedding":
        return WEDDING_MORE[:1] + _own("wedding") + WEDDING_MORE[1:]
    if kind == "teacher_planner":
        return TEACHER_MORE + _own("teacher")
    if kind == "small_business_log":
        return SHOP_MORE + _own("shop")
    return {"fitness_planner": FITNESS, "baby_tracker": BABY, "kids_chore_reward": KIDS, "adhd_planner": ADHD, "flashcards": CARDS, "event": PARTY}[kind]


def accent_style(accent):
    """A look for the extra pages in the one colour of a pack."""
    red, green, blue = (int(accent[i:i + 2], 16) for i in (1, 3, 5))
    soft = "#%02x%02x%02x" % tuple(round(255 - (255 - c) * .13) for c in (red, green, blue))
    name = "accent" + accent[1:]
    pdf_design.STYLES.setdefault(name, dict(pdf_design.STYLES["A"], name=name, accent=accent, bar=soft))
    return name


GUIDE = [("Begin with one page", "Choose the page you need this week and print only that one."),
         ("Look at the example", "The page called EXAMPLE shows how a filled page can look."),
         ("Print at 100 %", "Choose actual size. Use the file for your paper: A4 or US Letter."),
         ("Save ink", "The file with ink saving in its name has the same pages without coloured areas."),
         ("Print again", "Print a page as often as you like for yourself, your home or your class.")]


def _guide(kind=""):
    steps = [row if row[0] != "Save ink" or kind != "flashcards" else ("Save ink", "Print the pages without cards in black and white; only the cards need colour.") for row in GUIDE]
    return R((1, T("Five steps", ["Step", "How"], [1.2, 3.4], steps, 46)), (1, K(L("Pages I print this week"), L("Pages for later"))))


def darker(colour, limit=186):
    """A line colour a home printer still shows."""
    parts = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    factor = min(1, limit / (sum(parts) / 3))
    return "#%02x%02x%02x" % tuple(int(part * factor) for part in parts)


def settle_notes(pdf):
    """The builder's own pages get their Notes area now; the pages that follow are full and must stay as drawn."""
    if pdf.auto_notes:
        pdf._add_notes()
        pdf.auto_notes = False


def extend(pdf, title, kind, style):
    """Draw the sets behind the builder's pages. Returns bookmarks and links for pdf.save."""
    book = pdf_book.Book(pdf.size, title, style, footer=pdf.footer)
    for role in ("line", "cell"):
        book.st[role] = darker(book.st[role])
    there = {str(words).strip().lower() for words, _page in pdf.headings()}
    book.layout("How to use these pages", _guide(kind), "Read this once, then the pages explain themselves.", "Guide", group="Guide")
    for group, name, node, sub in sets(kind) + planner_ideas.pages(kind):
        if name.lower() not in there:
            book.page(name, sub, group, group=group)
            planner_ideas.draw(book, node)
    settle_notes(pdf)
    before = pdf.headings()
    more, links = book.append_to(pdf)
    return before + more, links


# ---- the copy without coloured areas -------------------------------------------------------------------------------
_COLOUR = re.compile(r"([\d.]+) ([\d.]+) ([\d.]+) (rg|RG)\b")


def _paper(op):
    """One drawing order for white paper: big areas become outlines, words dark, lines grey."""
    is_text = op.startswith("BT ")
    if is_text:
        return op
    path = re.search(r"\b(re f|h f|h B|re B)\b", op)
    if path:
        numbers = [float(n) for n in re.findall(r"-?\d+\.\d+", op.split(" rg ", 1)[-1])]
        if " re " in op:
            wide, high = abs(numbers[2]), abs(numbers[3])
        else:
            xs, ys = numbers[0::2], numbers[1::2]
            wide, high = max(xs) - min(xs), max(ys) - min(ys)
        if min(wide, high) > 4 and max(wide, high) > 26:                   # a coloured area, not a tick, dot or thin rule
            shape = op.split(" rg ", 1)[-1]
            shape = re.sub(r"\b(re|h) [fB]\b.*$", r"\1 S 0 g 0 G", shape)
            shape = re.sub(r"[\d.]+ [\d.]+ [\d.]+ RG [\d.]+ w ", "", shape)
            return f"0.620 0.640 0.660 RG 0.6 w {shape}" if high > 9 else ""

    def grey(match):
        value = .299 * float(match[1]) + .587 * float(match[2]) + .114 * float(match[3])
        value = min(value, .62) if match[4] == "RG" or path else (.13 if value > .55 else min(value, .33))
        return f"{value:.3f} {value:.3f} {value:.3f} {match[4]}"
    return _COLOUR.sub(grey, op)


def ink_copy(pdf):
    out = copy.copy(pdf)
    out.style = dict(pdf_book.INK_SAVER)
    out.pages = [[new for op in page for new in [_paper(op)] if new] for page in pdf.pages]
    out._fills = [[] for _ in pdf.pages]
    out._authored_pages = {id(new): new for old, new in zip(pdf.pages, out.pages) if id(old) in pdf._authored_pages}
    return out


def ink_name(name, base=""):
    """teacher_planner_a4.pdf -> teacher-planner-ink-saving-A4.pdf, or <short name of the pack>-ink-saving-A4.pdf.

    Always a finished shop name: product_builder.standard_pdf_names leaves it alone, so the coloured file keeps the
    main name, and with the pack's own short name it is sorted (and so read and pictured) behind the coloured file."""
    parts = re.fullmatch(r"(.+)[-_]([^-_]+)\.pdf", str(name))
    if not parts:                                        # a file name without a paper size
        return f"{base or os.path.splitext(str(name))[0]}-ink-saving.pdf"
    lead, size = parts.groups()
    lead = re.sub(r"[^a-z0-9]+", "-", str(base or lead).lower()).strip("-")
    return f"{lead}-ink-saving-{'A4' if size.lower() == 'a4' else 'Letter'}.pdf"


def finish(pdf, path, title, kind, style, meta=None, base=""):
    """Add the sets, save both copies. Returns the file names, the coloured copy first."""
    return save_both(pdf, path, title, *extend(pdf, title, kind, style), meta, base)


def save_both(pdf, path, title, outlines, links, meta=None, base=""):
    ink = ink_copy(pdf)
    pdf.save(str(path), title=title, meta=meta, outlines=outlines, page_links=links)
    folder, name = os.path.split(str(path))
    ink.save(os.path.join(folder, ink_name(name, base)), title=title, meta=meta, outlines=outlines, page_links=links)
    return [name, ink_name(name, base)]
