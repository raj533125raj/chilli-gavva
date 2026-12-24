"""ebook_words.py - hand-written shop texts of the how-to books (V3-D). Only what is really inside.

about: who it is for. points: what is inside (the first four also stand on the back of the paperback). honest: what the book
is not. line: the sentence beside the cover on shop pictures. keywords: seven phrases a buyer may type, not a repeat of the title.
sample: number of the chapter that is free on our site. proof: words that must stand in the book, or the shop text is stopped.
free: names of our free sheets and tools that fit. page: title and description of its page on our site, about the free chapter.
topic: the topic of our site it belongs to.
"""

BOOKS = {
    "small-budgets": {
        "about": "You tried a budget, it lasted eleven days, and the file is still on your computer. This book starts there. It goes through one year with Ruth, who lives alone, and with Priya and Colm, who share a home, and it uses only a few pages each month.",
        "points": ["A month on one page, with the plan beside what really happened", "What to do when the bill comes two days before the money", "Yearly costs cut into twelve parts, with a filled table to copy", "A month that broke, and the page that helped to close it", "Two pages at the end that hold the whole year"],
        "honest": "It has no investment tips and gives no financial advice. If debts frighten you, a debt charity or adviser is the better first step.",
        "line": "One evening a month, one page, and a plan for the month that breaks.",
        "keywords": ["how to budget with irregular pay", "money management for beginners", "paycheck planning step by step", "household spending plan for couples", "stop living paycheck to paycheck", "yearly bills sinking funds", "simple personal finance for adults"],
        "categories": ["Budgeting and personal money", "Home organization"], "tags": ["budget book", "monthly budget", "budget beginner", "paycheck plan", "yearly costs", "couples money"],
        "sample": 3, "proof": ["priya", "cushion", "thin-month plan"], "free": ("monthly-budget", "sinking-fund-calculator"), "topic": "budget",
        "page": ("A Month's Budget on One Page: Free Book Chapter", "How to fill in one budget page for one month, with a filled example. A whole chapter to read, and the page to print.")},
    "calm-job-search": {
        "about": "Looking for work can eat every evening and still leave you with nothing to show. This book gives the search four fixed appointments a week and an end each night. Three invented people go through it with you, letter by letter.",
        "points": ["How to read an advertisement with a pencil and find the real job", "Resume lines before and after, and a cover letter from three sentences", "A list that tells you on which day to follow up, and with which words", "Six stories that answer most interview questions", "Two offers compared on one sheet, and a calm way to talk about a gap"],
        "honest": "It keeps your search in order. It cannot promise a job, and it is not legal advice about contracts.",
        "line": "Four appointments a week. The rest of the evening is yours.",
        "keywords": ["resume and cover letter examples", "how to prepare for an interview", "follow up email after application", "explain employment gap in interview", "finding work after a layoff", "career change over forty", "job hunting plan and tracker"],
        "categories": ["Job hunting", "Interviewing"], "tags": ["job search", "resume help", "cover letter", "interview prep", "follow up email", "career change"],
        "sample": 7, "proof": ["advertisement", "follow-up", "resume"], "free": ("job-application-list", "resume-keyword-match"), "topic": "job-search",
        "page": ("How to Follow Up on a Job Application: Free Chapter", "When to write again, what to say after two weeks or after an interview, and when to stop. A whole book chapter with example e-mails.")},
    "freelance-records": {
        "about": "You are good at your work, and the papers live in a shoebox. This book builds one file with five tabs and one folder for people who work alone: from the first call of a client to the box for the bookkeeper.",
        "points": ["A client sheet with the questions to ask before you say a price", "Offers before and after, with the sentence that prevents arguments", "An invoice line by line, and three letters for late payments", "Half an hour that closes a month", "The three sums behind the price of one hour"],
        "honest": "It is about keeping records. For tax and contract questions, ask a professional where you live.",
        "line": "One file, five tabs, one folder. Half an hour to close a month.",
        "keywords": ["bookkeeping for self employed people", "how to write an invoice", "late payment letter examples", "how much to charge per hour", "small business paperwork organization", "time tracking for contractors", "solo business client management"],
        "categories": ["Bookkeeping", "Home-based business"], "tags": ["freelance", "invoice help", "client records", "late payment", "hourly rate", "receipts"],
        "sample": 7, "proof": ["gordon", "bookkeeper", "client sheet"], "free": ("invoice-due-date", "invoice-late-fee"), "topic": "small-business",
        "page": ("Three Letters for a Late Payment: Free Chapter", "A friendly, a clear and a last letter for an unpaid invoice, with the right day for each. A whole book chapter for freelancers.")},
    "study-plans": {
        "about": "Most study plans work until the first bad week. This book plans the bad week in. Tomas studies full time, Renata studies beside a job, and both show their real sheets, also the ones that failed.",
        "points": ["Every date of the term on one page, in one hour", "An honest count of the hours you really have", "A long assignment cut into six dates", "Seven steps to repair a lost week", "Four weeks before an exam, and the last three days hour by hour"],
        "honest": "It plans your time. It does not teach a subject and cannot promise a mark.",
        "line": "A plan with one empty evening, because bad weeks happen.",
        "keywords": ["time management for college students", "exam preparation schedule", "how to study while working", "assignment planning and deadlines", "catch up after falling behind", "adult learner study skills", "semester planning for university"],
        "categories": ["Study skills", "Time management"], "tags": ["study plan", "exam plan", "student planner", "time management", "adult learner", "assignments"],
        "sample": 9, "proof": ["tomas", "renata", "empty evening"], "free": ("study-timetable", "study-hours-planner"), "topic": "students",
        "page": ("Repair a Lost Study Week in Seven Steps: Free Chapter", "You lost a whole week of study? Seven steps, a filled example and what not to do. A whole book chapter to read.")},
    "shop-spreadsheets": {
        "about": "Tilda sells notebooks from a small workshop and has never liked spreadsheets. In forty small steps she builds one file that knows what is on the shelf, which orders are late and what the month brought. You build the same file beside her.",
        "points": ["Every step says what to type and what you should then see", "Drop-down lists, dates and sorting without the usual accidents", "A stock list that says ORDER by itself", "An order list that fetches the price, with an older formula for older programs", "Ten faults with their causes, and five checks that must be zero"],
        "honest": "It uses simple formulas and no macros. It is a tool for your own overview and does not replace a bookkeeper.",
        "line": "Forty small steps. One file for stock, orders and the month.",
        "keywords": ["inventory tracking for beginners", "formulas for small business owners", "spreadsheet lessons step by step", "craft business stock control", "order tracking for online sellers", "product pricing for handmade", "learn spreadsheets from scratch"],
        "categories": ["Small business", "Spreadsheets"], "tags": ["spreadsheet help", "stock list", "order tracker", "small shop", "handmade business", "beginner formulas"],
        "sample": 7, "proof": ["tilda", "order", "step 40"], "free": ("invoice-number-helper",), "topic": "small-business",
        "page": ("A Stock List That Says When to Reorder: Free Chapter", "Build a stock sheet that shows ORDER by itself, step by step, with every formula. A whole book chapter for small shops.")},
    "small-markets": {
        "about": "You make something with your hands and wonder whether a table at a market would pay. Ines sells block-printed linen, Jonah sells wooden spoons, and this book follows both through a year of small markets: good ones, wet ones and one that nobody visited.",
        "points": ["An hour as a visitor that shows whether a market suits you", "One page that gets you a table, and what to do with a refusal", "How many pieces to take, and prices you can read with full hands", "Six boxes and a tin, packed the evening before in seventy minutes", "A whole market day by the clock, and the count at the kitchen table"],
        "honest": "It cannot promise sales. Rules for permits, food, tax and insurance differ from place to place, so ask your own town.",
        "line": "From the first application to the count at night.",
        "keywords": ["how to start a craft booth", "selling handmade crafts in person", "vendor table display ideas", "farmers market vendor guide", "pricing handmade products", "craft show checklist for beginners", "side business for makers"],
        "categories": ["Crafts and hobbies as a business", "Small business"], "tags": ["craft fair", "market stall", "vendor checklist", "booth display", "handmade seller", "price signs"],
        "sample": 5, "proof": ["ines", "jonah", "six boxes"], "free": ("packing-list",), "topic": "small-business",
        "page": ("Price Signs for a Market Stall: Free Book Chapter", "How large the numbers must be, which prices make change easy and what to say to a bargain hunter. A whole book chapter.")},
    "wedding-list": {
        "about": "A wedding is a hundred small facts in four phones. This book puts them on a few plain pages. It follows Dara and Wen with 88 guests, and Rosa and Emil with a small party, from the first talk to the last thank-you card.",
        "points": ["Seven questions for both of you before anyone else has a say", "Guests in three rounds, and what to say to those who are not invited", "Ten questions for everyone you pay, and three offers side by side", "A payment table that shows the tight month early", "The day in quarter hours, and the week after with its last bills"],
        "honest": "It is about order, not about style: no dress tips and no decoration ideas. Prices in it are invented examples.",
        "line": "Guests, vendors, money and the day itself. A few plain pages.",
        "keywords": ["how to organize your own wedding", "guest list and seating help", "questions to ask wedding vendors", "small wedding on a budget", "wedding day timeline example", "bride and groom checklist", "newly engaged what to do first"],
        "categories": ["Weddings", "Event planning"], "tags": ["wedding planning", "guest list", "seating plan", "wedding budget", "vendor questions", "day timeline"],
        "sample": 6, "proof": ["dara", "rosa", "forgotten line"], "free": ("packing-list", "sinking-fund-calculator"), "topic": "budget",
        "page": ("Ten Questions for Wedding Vendors: Free Book Chapter", "What to ask before you pay anyone for your wedding, and three offers side by side. A whole chapter to read and copy.")},
    "bills-renewals": {
        "about": "Somewhere at home is a drawer with a letter that begins with the word Final. Give it one evening. This book helps you to find everything that takes money from you again and again, write it down once and see the next date in time.",
        "points": ["Where bills hide, and what a strange name on the bank line can mean", "One list with six columns, on paper or in a spreadsheet", "Ten subscriptions on trial, with the questions for your own", "How to leave politely in writing and keep the proof", "Trials, yearly bills and price rises, each with its own small routine"],
        "honest": "It is about order at home and gives no legal or financial advice. Rules for cancelling differ from country to country.",
        "line": "Find every one, write it down once, see the next date in time.",
        "keywords": ["how to cancel subscriptions", "organize household paperwork", "bill payment tracker system", "stop forgetting due dates", "lower monthly expenses at home", "help aging parents with bills", "simple home finance organization"],
        "categories": ["Home organization", "Budgeting and personal money"], "tags": ["bill tracker", "subscriptions", "due dates", "home paperwork", "cancel letter", "yearly bills"],
        "sample": 5, "proof": ["gwen", "drawer", "proof"], "free": ("bill-list", "bill-calendar-maker"), "topic": "budget",
        "page": ("How to Cancel a Subscription in Writing: Free Chapter", "A polite e-mail that ends a subscription, what to do when they ask back, and how to keep the proof. A whole book chapter.")},
    "yes-or-no-habits": {
        "about": "A habit needs a question that you can answer in the evening with yes or no. This book is about that one small box: how to word it, where to hang it and what to do on the evening after an empty day.",
        "points": ["Sixty everyday wishes rewritten so that they can be ticked", "How to choose two and leave the rest without a bad conscience", "Seven days with Viggo, including the ones that went wrong", "Ten real cases: does this count?", "How to read a month, also when it is full of holes"],
        "honest": "It is about small daily actions. It is not medical or psychological help and promises no number of days until a habit sits.",
        "line": "Tick it, miss it, start again tomorrow evening.",
        "keywords": ["how to build a daily routine", "small steps self improvement", "stop breaking new year resolutions", "simple habit tracking method", "getting back on track after a break", "evening routine ideas for adults", "consistency without willpower"],
        "categories": ["Self-management", "Time management"], "tags": ["habit help", "daily routine", "habit tracker", "small steps", "start again", "monthly review"],
        "sample": 6, "proof": ["viggo", "hedda", "evening after"], "free": ("habit-grid", "goal-page"), "topic": "planners-2027",
        "page": ("Missed a Habit Day? Ten Real Cases: Free Chapter", "Does a half-done habit count? Ten real cases, one rule for the evening after, and a card to write. A whole book chapter.")},
    "family-home": {
        "about": "Most of the work in a home is seen by nobody but the person who does it. This book counts it first and then shares it out. Three invented homes try everything: a couple with three children, a father whose twins come every second week, and Ruth, who shares a small house with Caleb and June.",
        "points": ["Seven days with a pencil that show who does what", "A chore chart that is still alive in week five", "Five dinners and one list for the shop", "Ten papers from one school bag, and what happens to each", "Repairs, sick days, guests and pets, each on one page"],
        "honest": "It is about everyday order. It is not a book about raising children and gives no medical advice.",
        "line": "Chores, dinners, school notes and repairs, shared by everyone.",
        "keywords": ["chore chart ideas for the family", "sharing housework fairly", "weekly meal planning for families", "organize school papers at home", "home management for working parents", "mental load of motherhood help", "household routines that stick"],
        "categories": ["Home organization", "Family activities"], "tags": ["chore chart", "family planner", "meal plan", "school papers", "home routine", "working parents"],
        "sample": 4, "proof": ["samir", "greta", "week five"], "free": ("cleaning-list", "meal-plan-maker"), "topic": "planners-2027",
        "page": ("Five Dinners and One Shopping List: Free Chapter", "Plan five weekday dinners and one list for the shop, with a filled example for a family. A whole book chapter to read.")},
}
