"""app_shop_more.py: shop words, guide steps and free pages of the seven apps in app_specs_more.py (V1-M). Data only."""
from planner_pages import C, K, L, R, T

PACKS = {
    "shopping-list": dict(
        lead="Family", job="Household Shopping Planner", who="families who shop once or twice a week",
        problem="The paper list is on the kitchen table when you stand in the shop, and the milk is forgotten again.",
        does="Type a thing and press Enter; it goes to the right shelf group. Tick what is in the basket and take the ticked things away with one press. "
             "Things you need often wait ready below the list, so next week you press instead of type. Before you go, print the list for one shop or for all of them.",
        tags=["shopping list", "grocery list", "family organizer", "offline list app", "errand planner"], keys=("shopping", "grocery", "list", "errand"),
        shots=[("Your list, sorted by shelf", ["Type it and press Enter", "Tick what is in the basket", "Take ticked things away"]),
               ("Every thing you ever bought", ["How much and in which shop", "Often needed or only once", "When you bought it last"]),
               ("One page for each shop", ["Market, corner shop, drug store", "Print it before you go", "With how much of each"])],
        paper=["shop", "cupboard"], theme="calm_sage"),
    "home-inventory": dict(
        lead="Homeowner", job="Home Inventory Tracker", who="homeowners and renters who want one list of what they own",
        problem="After a leak or a break-in somebody asks for a list with prices and serial numbers, and nobody has one.",
        does="Go through one room at a time and write what stands there, with price, maker, serial number and where the receipt is. "
             "The app adds up every room, shows which warranty ends in the next ninety days, and remembers what you lent to whom. Print the list or save it as a PDF and keep one copy outside the home.",
        tags=["home inventory", "household list", "warranty tracker", "moving inventory", "home binder"], keys=("home", "inventory", "warranty", "belongings"),
        shots=[("Room by room, with a sum", ["Maker, serial number, price", "Put together by room or kind", "Print it or save a PDF"]),
               ("Everything you own in one list", ["What it cost and when", "Where the receipt is", "Search and sort"]),
               ("Which warranty ends soon", ["The next ninety days", "Things at home, counted", "What you lent to somebody"])],
        paper=["room", "lent"], theme="ocean"),
    "seating-plan": dict(
        lead="Wedding Couple", job="Seating Planner", who="couples who plan their wedding tables",
        problem="Paper notes on the floor work until the third answer changes.",
        does="Write your guests and your tables, then drag every guest to a table or choose the table on the card. The app counts the seats, tells you when a table is too full, "
             "and shows who has not answered. At the end you print one list by table for the room, one by food wishes for the kitchen and one by family.",
        tags=["wedding seating", "seating chart", "guest list tracker", "wedding planner", "table plan"], keys=("wedding", "seating", "guest", "table"),
        shots=[("Drag every guest to a table", ["Seats are counted for you", "Too full is shown in red", "Guests without a seat stay left"]),
               ("Every guest in one list", ["Yes, no or still open", "Family, table, food wishes", "Search and sort"]),
               ("Lists to print for the day", ["By table for the room", "By food wishes for the kitchen", "By family for you"])],
        paper=["tables", "guests"], theme="terracotta"),
    "class-register": dict(
        lead="Teacher", job="Class Attendance Tracker", who="teachers and course leaders with one or more groups",
        problem="Who was away on Tuesday? The paper list knows it, but it never counts the days.",
        does="Write your groups and the names. Each morning press All are here and change only the ones who are missing: away, late or excused. "
             "The app counts every month and the whole year. Short notes have a date for asking again, so the missing form is not forgotten.",
        tags=["attendance register", "class attendance", "teacher organizer", "attendance tracker", "homeroom tracker"], keys=("class", "attendance", "teacher", "register"),
        shots=[("One box for every day", ["Here, away, late, excused", "One press for a full class", "Counted by month and year"]),
               ("Ask again on the right day", ["Notes with a date", "Today and the next two weeks", "Each with its name"]),
               ("Your names with contacts", ["Whom to call", "Several groups", "Search and sort"])],
        paper=["present", "notes"], theme="ocean"),
    "time-sheet": dict(
        lead="Freelancer", job="Time Sheet", who="freelancers and employees who write down their hours",
        problem="On Friday nobody remembers what happened on Monday between nine and eleven.",
        does="Press Start when you begin and Stop when you are done, or write earlier work by hand. The clock goes on when you close the page. "
             "The week shows your hours, breaks are taken off, and every client has a price for one hour. The page For a bill puts all open hours together, ready to print.",
        tags=["time sheet", "time tracker", "freelance hours", "work hours log", "project time log"], keys=("time", "hours", "timesheet", "freelancer"),
        shots=[("A clock and your week", ["Start, stop, done", "Breaks are taken off", "Hours for every day"]),
               ("Every piece of work in one list", ["Client, from, to, hours", "On a bill or still open", "Search and sort"]),
               ("Open hours for each client", ["Hours and amount together", "Print it or save a PDF", "Tick what is on a bill"])],
        paper=["hours", "client"], theme="ocean"),
    "subscription-list": dict(
        lead="Family", job="Subscription Tracker", who="families who pay for many small things",
        problem="Every single one is cheap. Together they are a holiday, and one of them nobody has used since spring.",
        does="Write every subscription, insurance and club once, with its price and how often it comes. The app shows what each one costs in a whole year, "
             "what is paid in the next thirty days and until when you must decide. One press sets the next date when something is paid.",
        tags=["subscription tracker", "bill tracker", "household bills", "monthly expenses", "renewal tracker"], keys=("subscription", "bills", "renewal", "family"),
        shots=[("What comes in the next 30 days", ["Decide before it renews", "The next payments", "All of it in one year"]),
               ("Every subscription in one list", ["Weekly, monthly or yearly", "What it costs in a year", "Keep it or think about it"]),
               ("Where the money goes", ["Film, phone, insurance, clubs", "A sum for every group", "Print it for the family table"])],
        paper=["contracts", "cancel"], theme="terracotta"),
    "rent-register": dict(
        lead="Small Landlord", job="Rent Payment Tracker", who="small landlords with a few homes",
        problem="The rent arrives on three different days, and in March nobody knows if January was complete.",
        does="Write each home with its rent and the day it is due. The year page has one box for every month: paid, part, late or open. Press a box to write the payment; the rest that is missing is filled in. "
             "A new rent can begin in any month, repairs have their own list with date and cost, and the months page adds everything up.",
        tags=["rent tracker", "landlord ledger", "rental property log", "tenant tracker", "property manager"], keys=("rent", "landlord", "tenant", "property"),
        shots=[("One box for every month", ["Paid, part, late or open", "Press a box to write it", "What is still missing"]),
               ("Every payment in one list", ["Rent, extra costs, deposit", "Which month it was for", "Search and sort"]),
               ("Repairs with date and cost", ["What is planned next", "Who does the work", "What it cost so far"])],
        paper=["handover", "repair"], theme="calm_sage"),
}

FIRST = {
    "shopping-list": ["Type the first thing on the page List and press the Enter key. Write a comma and then how much: milk, 2 l.", "Press the three dots next to it and choose where it stands and in which shop you buy it. The app keeps that.",
                      "Tick Often needed for things you buy nearly every week.", "Open By shop and print the page before you go.", "Back home, tick what you bought and press the button that takes ticked things away."],
    "home-inventory": ["Open Rooms and write your rooms.", "Stand in one room and press + Thing for everything that cost real money.", "Write maker and serial number from the label; it is often on the back or below.",
                       "Take one photo of every room and write its number into the note.", "Open By room, press Print or save as PDF, and keep the paper outside the home."],
    "seating-plan": ["Open All tables and write your tables with their seats.", "Open Guests and write the names. A couple that sits together can be one line with two people.", "Open Tables and drag the first family to a table, or choose the table on the card.",
                     "Look at the red lines: this table is too full.", "Open Lists to print and print one page by table and one by food wishes."],
    "class-register": ["Open Groups and write your classes or courses.", "Open Names and write the names with their group.", "Open Register, choose the group and press All are here.", "Press the box of a name that is missing until it shows A, L or E.",
                       "Press + Note when you must ask again, and write the day."],
    "time-sheet": ["Open Clients and write the first one with your price for one hour.", "On the page Clock and week write what you do, choose the client and press Start.", "Press Stop when you are done and write your break in minutes.",
                   "Forgotten to start? Press + Earlier work and write the times by hand.", "Open For a bill at the end of the month, print it, and tick On a bill for every line."],
    "subscription-list": ["Take your bank list of the last two months and write everything that comes again.", "Choose how often it comes; the app counts the price of one year.", "Read the contract and write the last day to cancel into Cancel before.",
                          "Set Decision to Think about it for everything you did not use this month.", "Look at Coming up once a week, and press the button below a payment when it is paid."],
    "rent-register": ["Open Homes and write the first home with its rent and the day it is due.", "Write into Write rent from the first month this app should watch.", "Open Year. Press the box of a month when the rent is there, and save the payment.",
                      "When the rent changes, write the new rent and its first month; the old months stay as they were.", "Open All repairs and write what somebody told you, with the day."],
}

SHEETS = {
    "shop": ("Shopping list for the door", R((3, K(C("Fruit, vegetables, bread"), C("Cold and frozen"))), (2, K(C("Dry goods and drinks"), C("Bath and cleaning"))))),
    "cupboard": ("What is in the cupboard", R((3.2, T("Look before you shop", ["What", "Here", "Buy at", "Use before"], [3, 1, 1.4, 1.4])), (.8, L("Things nobody ate last month")))),
    "room": ("One room, one page", R((.6, K(L("Room"), L("Date and photo numbers"))), (3.2, T("What stands here", ["What", "Maker and serial number", "Price then", "Bought on"], [2.4, 2.4, 1.2, 1.3])))),
    "lent": ("Lent and borrowed", R((2, T("What I lent", ["What", "To whom", "On", "Back"], [2.4, 1.8, 1, 1])), (2, T("What I borrowed", ["What", "From whom", "On", "Back"], [2.4, 1.8, 1, 1])))),
    "tables": ("Six tables on one page", R((1, K(L("Table"), L("Table"))), (1, K(L("Table"), L("Table"))), (1, K(L("Table"), L("Table"))), (.7, L("No seat yet")))),
    "guests": ("Guests and answers", R((3.4, T("Who comes", ["Name", "People", "Answer", "Food wishes"], [3, 1, 1.2, 2.2])), (.7, L("Who should not sit next to whom")))),
    "present": ("Register for one month", R((3, ("grid", "One box for each day", [], 31, "Name", None, 16, None)), (.5, L("Mark: here, A away, L late, E excused")))),
    "notes": ("Notes of the week", R((3, T("What I want to remember", ["Date", "Name", "What", "Ask again"], [1, 1.6, 3.2, 1.2])), (.9, L("For the talk with the family")))),
    "hours": ("My hours this week", R((3, T("Type it into the app later", ["Date", "From", "To", "Break", "Client", "What"], [1.1, .9, .9, .9, 1.6, 2.6])), (.8, L("What took longer than I thought")))),
    "client": ("One client, one project", R((1, K(L("Client and contact"), L("What we agreed"))), (2.2, T("Work and hours", ["Date", "What", "Hours", "On a bill"], [1.1, 3.4, 1, 1])), (.8, L("Next talk: what I want to ask")))),
    "contracts": ("All contracts on paper", R((3.2, T("What comes again", ["Name", "Price", "How often", "Cancel before"], [2.8, 1.2, 1.4, 1.5])), (.8, L("Nobody used this in the last two months")))),
    "cancel": ("Letters I must send", R((2.4, T("Cancelled", ["What", "Sent on", "Answer came", "Ends on"], [2.6, 1.2, 1.4, 1.2])), (1.6, K(C("Before I send it", "Customer number is in the letter", "End date is in the letter", "I asked for an answer", "I kept a copy"), L("What I do with the money"))))),
    "handover": ("Moving in or moving out", R((.8, K(L("Home, date, who is there"), L("Keys: how many, which"))), (2.4, T("Room by room", ["Room", "What I see", "To do", "Photo"], [1.4, 3, 1.8, .9])), (1, K(L("Meters: number and reading"), L("Names and signatures"))))),
    "repair": ("Repairs of the year", R((3.2, T("Told and done", ["Told on", "Home", "What", "Who", "Done"], [1, 1.5, 2.6, 1.4, 1])), (.8, L("Look at this again before winter")))),
}

PAGES = {
    "shopping-list": dict(
        slug="shopping-list", topic="planners-2027", title="Free Shopping List App, Sorted by Shelf, Offline",
        desc="Type what you need, tick it in the shop and print a page for each store. Free, without an account, and it remembers what you buy often.",
        line="A list sorted by shelf that remembers what you buy often.", free="25 things",
        words=("Most shopping lists are written in the order in which people think of things. That is why you walk back to the bread after you were already at the frozen food. "
               "This list puts every thing under its shelf group: fruit and vegetables, cold shelf, dry goods, bath and cleaning. You type a word, press Enter, and choose the group once.",
               "The app never throws a thing away. When you take the ticked things off the list, they stay in the background with the day you bought them last. "
               "Mark the ones you need nearly every week, and they wait as buttons below the list. Next Friday most of the list is made with a few presses.",
               "Before you leave, open By shop. It makes one block for the market, one for the drug store and so on, and prints them on one sheet. A sheet in the pocket still works when the battery is empty."),
        ask=(("Can two people share the list?", "Not at the same time. One person can save a backup file and send it, or you print the sheet and both read it."),
             ("Can I change the shelf groups?", "The groups are fixed, but there is one called Other, and each thing can carry a note."))),
    "home-inventory": dict(
        slug="home-inventory-list", topic="planners-2027", title="Free Home Inventory List With Warranty Dates",
        desc="Write what stands in each room with price and serial number, see which warranty ends soon and print the list. Free, offline, private.",
        line="What stands in each room, with prices and warranty dates.", free="20 things in as many rooms as you like",
        words=("Try to name everything in your living room from memory, with the year you bought it. Nobody can. Yet that is the question people are asked after a fire, a leak or a break-in. "
               "An hour with this page gives you the answer in advance. Start with one room and write only what cost real money.",
               "Each thing has a price, a day, a maker, a serial number and the place where its receipt lies. The page called By room adds up the prices. "
               "The page called Warranty shows what ends in the next ninety days, which is the right moment to report the strange noise of the coffee machine.",
               "Lent tools have a habit of staying away. Set a thing to Lent and write the name into the note. When the list is ready, print it and leave the paper with a relative, because a list that burns with the house helps nobody."),
        ask=(("Can I add photos?", "The app holds words and numbers only, which keeps it small. Take a photo of each room and write its number into the note."),
             ("Is this enough for my insurance?", "It is your own list. What your insurance asks for stands in your contract, so read it once and keep the receipts too."))),
    "seating-plan": dict(
        slug="wedding-seating-planner", topic="planners-2027", title="Free Wedding Seating Planner, Drag and Drop",
        desc="Write guests and tables, drag each guest to a seat and see at once when a table is too full. Free, no account, works offline.",
        line="Drag guests to tables; the seats are counted for you.", free="20 guest lines and as many tables as you like",
        words=("A seating plan is easy until the answers change. An aunt brings a friend, two colleagues cancel, and the plan on paper is wrong again. "
               "Here every guest is a card. You drag the card to a table, or choose the table from the small list on the card if you work without a mouse.",
               "Above each table stands how many seats are taken. One guest too many, and the line turns red. Cards without a table wait on the left side, so nobody is forgotten. "
               "A couple or a family can be one card with a number of people, which saves a lot of typing.",
               "Begin with the people who need a certain place: grandparents away from the music, families near the door. Then seat groups that know each other, and leave the easy guests for the end. "
               "Afterwards print three lists: tables for the room, food wishes for the kitchen, and families for yourself."),
        ask=(("Can I draw the room?", "No. The app plans who sits together. Each table has a line for its place in the room, for example by the window."),
             ("Does it work for other parties?", "Yes. Any event with guests and tables fits, such as a birthday or a company dinner."))),
    "class-register": dict(
        slug="class-attendance-register", topic="students", title="Free Class Attendance Register, Works Offline",
        desc="One box for each name and day: here, away, late, excused. Counted by month and year. Free, without an account, nothing is sent.",
        line="One box for each name and day, counted by month and year.", free="twelve names and as many groups as you like",
        words=("Taking attendance should cost ten seconds, not five minutes. On most days nearly everybody is there, so the page begins with the button All are here. "
               "After that you press only the boxes of those who are missing. One press changes the mark from here to away, then late, then excused.",
               "Each line counts itself. You see the month and the whole year next to the name, so you can answer a question from the office without counting boxes on paper. "
               "Several groups fit side by side, for example a class in the morning and a choir on Wednesday.",
               "There is also a small list for notes with a date for asking again. The form for the trip, the new glasses, the wish to read aloud: they appear on the page Ask again when their day comes. "
               "Names of children are private. They stay in the browser of your computer, and you decide where the backup file goes."),
        ask=(("May I use it at my school?", "Ask your school which tools are allowed for names and attendance. The app itself sends nothing, but the rule is made by your school."),
             ("Can I print the month?", "Yes. Choose the month and press Print. If your browser does not turn the sheet by itself, choose landscape in the print window."))),
    "time-sheet": dict(
        slug="time-sheet-with-clock", topic="small-business", title="Free Time Sheet With a Start and Stop Clock",
        desc="Press Start, press Stop, and see your hours by week and by client. Free, without an account, and it works without internet.",
        line="Start, stop, and your hours by week and client.", free="20 pieces of work, and as many clients as you like",
        words=("Hours that are written down on Friday are guesses. Hours that are written down when they happen are facts. This page has one large button for the beginning and one for the end. "
               "You can close the browser in between, because the app keeps the starting time and not a running clock.",
               "Forgetting is allowed. Earlier work is typed in by hand with two times and a break. Work past midnight is counted correctly. "
               "The week page adds up each day and, if you like, compares the week with a goal that you set yourself.",
               "Give a client a price for one hour and the amounts are worked out as well. At the end of the month open For a bill: every client has a block with the open hours and a sum. "
               "Print it, put it next to your invoice, and tick the lines so that they are not billed twice."),
        ask=(("Does it round the hours?", "No. It counts minutes. If you agreed to round up to a quarter of an hour, change the time yourself before you save."),
             ("Is it an official time record?", "It is your own list. If a law or an employer asks for a certain form, use that form and keep this list for yourself."))),
    "subscription-list": dict(
        slug="subscription-tracker", topic="budget", title="Free Subscription Tracker: the Price of a Year",
        desc="Write what you pay again and again, see the price of a whole year and the last day to cancel. Free, offline and without an account.",
        line="What your subscriptions cost in a year, and what is due next.", free="eight subscriptions",
        words=("A small price each month does not hurt, and that is the trick. Multiply it by twelve, add the sports club, the cloud storage and the magazine, and the picture changes. "
               "This page does that sum for every line, whether you pay weekly, monthly, every quarter or once in two years.",
               "Two dates matter for each contract: the next payment and the last day to cancel. The first page shows both for the coming thirty days, with the decisions on top. "
               "When something has been paid, one press moves the date to the next month or year, and the 31st stays the 31st wherever a month allows it.",
               "Do the first round with your bank statement in hand. Mark everything nobody used this month with Think about it. You will see the sum of these lines for a year, "
               "and at the next family dinner there is something real to talk about."),
        ask=(("Can the app cancel something for me?", "No. It reminds you and keeps the customer number. The letter or the click is yours."),
             ("Will it remind me when it is closed?", "No. It sends nothing. Open it once a week, for example when you look at your bank."))),
    "rent-register": dict(
        slug="rent-tracker-for-landlords", topic="small-business", title="Free Rent Tracker for Landlords With Few Homes",
        desc="One box for each home and month: paid, part, late or open. With repairs and yearly sums. Free, private and without an account.",
        line="One box for each home and month: paid, part, late or open.", free="two homes with 24 payments",
        words=("Big programs for landlords are made for a hundred flats. With two or three homes you need something else: one page that shows the year. "
               "Each home is a line, each month is a box. Green means the rent is complete, red means the due day has passed and something is missing.",
               "Press a box when money arrives. The app fills in the home, the month and the sum that is still open, and you change it when only a part came. "
               "If the rent goes up in May, write the new amount and the first month, and the months before keep the old one.",
               "Repairs have a list of their own with the day somebody told you, the day it is planned, who comes and what it cost. In a quarrel about a dripping tap, those dates are worth more than memory. "
               "Contact, keys, meters and deposit are kept with each home, so the page for moving out is half written already."),
        ask=(("Does it write reminders or contracts?", "No. It keeps the numbers and dates. Letters and contracts depend on the law where you live, so get them from a source you trust there."),
             ("Where are the names of my tenants?", "In your browser and in your backup file, nowhere else. Keep that file in a safe place."))),
}
