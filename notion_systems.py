"""notion_systems.py — four small systems for the workspace pack (T2-F): each has 4 tables that belong together.

Column: "Name:Type" or "Name:Select=a,b,c" or "Name>Table" (holds a name from that table). Rows: cells separated by "|".
All people, firms and dates are invented examples.
"""


def _t(name, use, columns, views, rows):
    return {"name": name, "use": use, "columns": columns, "views": views, "rows": [[c.strip() for c in row.split("|")] for row in rows.strip().splitlines()]}


CLIENT = {
    "words": r"\bclients?\b|\bcrm\b|\bfreelanc\w+|\bcustomers?\b|\bagency\b|\bconsult\w+",
    "intro": "Four tables follow a job from the first talk to the thank-you note. A client has projects, a project has tasks, and every talk is written down once.",
    "routine": ["Read Tasks, sorted by date, and choose three for today.", "After every call, add a line to Talks and one next step to Tasks.", "On Friday, look at Clients with a follow-up date in the next seven days.",
                "Move the status of each project. A project without a next task is stuck or finished."],
    "questions": ["Which client have I not written to for a month?", "Which project waits for an answer, and from whom?", "What did I promise this week?", "Which kind of job do I want more of?"],
    "tables": [
        _t("Clients", "One line for each firm or person you work for, or would like to work for.",
           ["Name:Title", "Status:Select=Lead,Active,Paused,Past", "Contact:Text", "Found through:Select=Recommendation,Website,Event,Old contact", "Follow up:Date", "Notes:Text"],
           [("Follow-up list", "Table", "Follow up is within the next week", "Follow up, earliest first"), ("By status", "Board", "", "grouped by Status"), ("Past clients", "List", "Status is Past", "Name")],
           """Alder Bakery | Active | Mira Alder | Recommendation | 2027-01-12 | Likes short calls before 9
Birch Yoga Studio | Active | Jonas Reed | Website | 2027-01-14 | Wants two versions of everything
Cedar Bikes | Lead | Ola Finn | Event | 2027-01-08 | Asked for an offer for spring
Dune Architects | Active | Pia Dunne | Old contact | 2027-01-20 | Decides as a team, plan extra time
Elm Bookshop | Past | Sam Elmer | Recommendation | 2027-02-01 | Send a note before the book week
Fjord Coffee | Paused | Lena Fjell | Website | 2027-02-15 | Starts again after moving
Grove Garden Care | Lead | Tom Grove | Recommendation | 2027-01-09 | Has photos, needs text
Harbor Dance | Active | Ines Port | Event | 2027-01-18 | New season starts in March
Iris Flowers | Past | Nora Iris | Old contact | 2027-01-28 | Was happy with the cards
Juniper Kitchen | Lead | Max Juna | Website | 2027-01-11 | Compare with two others
Kite Kindergarten | Active | Ruth Kay | Recommendation | 2027-01-15 | Parents read on phones
Lark Music School | Paused | Ben Lark | Event | 2027-03-01 | Waits for a new room"""),
        _t("Projects", "One line for each job with a beginning and an end.",
           ["Name:Title", "Client>Clients", "Status:Select=Idea,Offer sent,In work,Waiting,Done", "Start:Date", "Due:Date", "Next step:Text"],
           [("Time line", "Timeline", "Status is not Done", "Start to Due"), ("By status", "Board", "", "grouped by Status"), ("Waiting", "Table", "Status is Waiting", "Due, earliest first")],
           """Winter menu cards | Alder Bakery | In work | 2027-01-04 | 2027-01-22 | Send the second draft
Course plan poster | Birch Yoga Studio | Waiting | 2027-01-05 | 2027-01-25 | Photos from Jonas
Spring leaflet | Cedar Bikes | Offer sent | 2027-02-01 | 2027-02-26 | Call on Friday
New website text | Dune Architects | In work | 2027-01-07 | 2027-02-12 | Interview with Pia
Book week window | Elm Bookshop | Done | 2026-10-01 | 2026-10-20 | Thank-you note
Moving announcement | Fjord Coffee | Idea | 2027-02-15 | 2027-03-05 | Ask for the new address
Garden price list | Grove Garden Care | Offer sent | 2027-01-20 | 2027-02-05 | Wait for the answer
Season programme | Harbor Dance | In work | 2027-01-10 | 2027-02-20 | Collect course dates
Thank-you cards | Iris Flowers | Done | 2026-11-02 | 2026-11-16 | Ask for a short review
Opening invitation | Juniper Kitchen | Idea | 2027-02-01 | 2027-02-18 | First talk on Monday
Parent handbook | Kite Kindergarten | In work | 2027-01-06 | 2027-01-29 | Shorten chapter two
Concert flyer | Lark Music School | Waiting | 2027-03-01 | 2027-03-19 | Date of the concert"""),
        _t("Tasks", "Small steps that fit into one sitting.",
           ["Name:Title", "Project>Projects", "Due:Date", "Status:Select=To do,Doing,Done", "Minutes:Number", "Waits for:Text"],
           [("Today and tomorrow", "Table", "Due is within two days and Status is not Done", "Due, earliest first"), ("By project", "Table", "Status is not Done", "grouped by Project"), ("Month", "Calendar", "", "shown by Due")],
           """Second draft of the menu | Winter menu cards | 2027-01-11 | Doing | 90 |
Proofread the allergen list | Winter menu cards | 2027-01-13 | To do | 30 | Mira
Remind Jonas of the photos | Course plan poster | 2027-01-08 | To do | 5 | Jonas
Call about the offer | Spring leaflet | 2027-01-08 | To do | 15 |
Write interview questions | New website text | 2027-01-12 | Doing | 45 |
Send a thank-you note | Book week window | 2026-10-22 | Done | 10 |
List all course dates | Season programme | 2027-01-15 | To do | 40 | Ines
Cut chapter two | Parent handbook | 2027-01-14 | To do | 60 |
Choose paper for the cards | Winter menu cards | 2027-01-15 | To do | 20 |
Prepare the first talk | Opening invitation | 2027-01-29 | To do | 25 |
Ask for the concert date | Concert flyer | 2027-03-01 | To do | 5 | Ben
Check the price table twice | Garden price list | 2027-01-19 | Done | 30 |"""),
        _t("Talks", "Calls, meetings and important messages, in three lines each.",
           ["Name:Title", "Client>Clients", "Date:Date", "Way:Select=Call,Meeting,Message", "What we agreed:Text", "Next step:Text"],
           [("Newest first", "Table", "", "Date, latest first"), ("One client", "Table", "Client is the name you look for", "Date"), ("Month", "Calendar", "", "shown by Date")],
           """Menu, first round | Alder Bakery | 2027-01-04 | Meeting | Four pages, matt paper | Draft by the 11th
Poster size | Birch Yoga Studio | 2027-01-05 | Call | Large for the door, small for the desk | Jonas sends photos
Spring ideas | Cedar Bikes | 2026-12-18 | Meeting | Leaflet with a map of tours | Offer in January
Tone of the texts | Dune Architects | 2027-01-07 | Meeting | Fewer adjectives, more buildings | Interview Pia
Looking back | Elm Bookshop | 2026-10-21 | Call | Window worked well | Write again in February
Pause | Fjord Coffee | 2026-12-10 | Message | Stops until the move is over | Ask in February
First contact | Grove Garden Care | 2026-12-15 | Call | Price list for three services | Send the offer
Season dates | Harbor Dance | 2027-01-10 | Meeting | Two pages for each style | Ines sends dates
Cards arrived | Iris Flowers | 2026-11-16 | Message | All good, no changes | Ask for a review
Opening day | Juniper Kitchen | 2026-12-20 | Call | Invitation by post and mail | Meet on the first
Chapters | Kite Kindergarten | 2027-01-06 | Meeting | Shorter, with pictures | Cut chapter two
New room | Lark Music School | 2026-12-05 | Call | Flyer waits for the room | Ask in March""")]}

STUDENT = {
    "words": r"\bstud(?:ent|ents|y|ies)\b|\bsemesters?\b|\bcourses?\b|\bcollege\b|\bschool\b|\bexams?\b",
    "intro": "Four tables hold a whole term. A course has assignments, exams and notes, and each line says which course it belongs to.",
    "routine": ["On Sunday, read Assignments sorted by date and plan the three largest.", "After each class, add one line to Notes with the main idea.", "On Wednesday, repeat two old notes with the lowest confidence.",
                "On Friday, tick what is done and write the next step for what is not."],
    "questions": ["Which date comes first in the next two weeks?", "Which course gets too little time?", "What can I explain without looking?", "Whom can I ask about the hardest topic?"],
    "tables": [
        _t("Courses", "One line for each subject of the term.", ["Name:Title", "Teacher:Text", "Day and room:Text", "Status:Select=Running,Finished,Dropped", "Hours a week:Number", "Goal:Text"],
           [("This term", "Table", "Status is Running", "Name"), ("Cards", "Gallery", "", "Name"), ("Finished", "List", "Status is Finished", "Name")],
           """Biology 1 | Dr. Marsh | Mon 9:00, room 12 | Running | 5 | Understand cells, not only words
Statistics | Ms. Oduya | Tue 10:00, room 4 | Running | 6 | Do every exercise sheet
World History | Mr. Lind | Wed 11:00, hall B | Running | 4 | Read before class
Academic Writing | Ms. Reyes | Thu 14:00, room 7 | Running | 3 | One page a week
Spanish 2 | Mr. Soler | Fri 9:00, room 21 | Running | 4 | Speak in every lesson
Psychology | Dr. Hahn | Mon 13:00, hall A | Running | 4 | Link theory to one example
Chemistry Lab | Ms. Berg | Tue 14:00, lab 2 | Running | 5 | Write reports on the same day
Art and Media | Mr. Dale | Wed 15:00, studio | Running | 3 | Finish the small film
Economics | Dr. Pham | Thu 9:00, room 5 | Running | 4 | Explain graphs in my own words
Sports | Ms. Ivers | Fri 16:00, gym | Running | 2 | Go every week
Computer Basics | Mr. Noor | online | Finished | 2 | Passed in autumn
Music | Ms. Vale | Sat 10:00, room 1 | Dropped | 2 | Next year again"""),
        _t("Assignments", "Everything you hand in, large or small.", ["Name:Title", "Course>Courses", "Due:Date", "Status:Select=To do,Started,Handed in", "Size:Select=Small,Middle,Large", "Next step:Text"],
           [("Next two weeks", "Table", "Due is within two weeks and Status is not Handed in", "Due, earliest first"), ("By status", "Board", "", "grouped by Status"), ("Month", "Calendar", "", "shown by Due")],
           """Cell drawing | Biology 1 | 2027-01-18 | Started | Small | Add the labels
Exercise sheet 3 | Statistics | 2027-01-19 | To do | Middle | Tasks 1 and 2 today
Source comparison | World History | 2027-01-27 | To do | Large | Choose two letters
Essay, first version | Academic Writing | 2027-01-28 | Started | Large | Write the middle part
Dialogue at the market | Spanish 2 | 2027-01-22 | To do | Small | Meet Ana on Thursday
Observation report | Psychology | 2027-02-01 | To do | Middle | Ask for a place to observe
Lab report 2 | Chemistry Lab | 2027-01-20 | Started | Middle | Draw the curve
Film script | Art and Media | 2027-02-10 | To do | Large | Five pictures as a story
Graph of the week | Economics | 2027-01-21 | Handed in | Small | Finished
Training log | Sports | 2027-01-30 | Started | Small | Two more entries
Final quiz | Computer Basics | 2026-12-10 | Handed in | Small | Finished
Exercise sheet 4 | Statistics | 2027-01-26 | To do | Middle | Wait for sheet 3"""),
        _t("Exams", "Tests, talks and practical exams.", ["Name:Title", "Course>Courses", "Date:Date", "Kind:Select=Written,Oral,Practical", "Topics:Text", "Ready:Select=Not yet,Half,Ready"],
           [("Coming up", "Table", "Date is in the future", "Date, earliest first"), ("Month", "Calendar", "", "shown by Date"), ("How ready", "Board", "", "grouped by Ready")],
           """Cells and tissue | Biology 1 | 2027-02-15 | Written | Chapters 1 to 4 | Half
Averages and spread | Statistics | 2027-02-16 | Written | Sheets 1 to 5 | Not yet
Letters as sources | World History | 2027-02-17 | Oral | Two letters, ten minutes | Not yet
Essay talk | Academic Writing | 2027-02-18 | Oral | My own essay | Not yet
Everyday situations | Spanish 2 | 2027-02-19 | Oral | Units 1 to 3 | Half
Learning and memory | Psychology | 2027-02-22 | Written | Chapters 2, 3 and 5 | Not yet
Safe work in the lab | Chemistry Lab | 2027-01-26 | Practical | Rules and two tests | Ready
Film evening | Art and Media | 2027-03-02 | Practical | Show and explain the film | Not yet
Supply and demand | Economics | 2027-02-23 | Written | Chapters 1 to 3 | Half
Endurance run | Sports | 2027-02-26 | Practical | Twenty minutes | Half
Vocabulary test | Spanish 2 | 2027-01-29 | Written | Units 1 and 2 | Half
Short test | Statistics | 2027-01-26 | Written | Sheets 1 and 2 | Ready"""),
        _t("Notes", "One line for each class: the idea, not the whole script.", ["Name:Title", "Course>Courses", "Date:Date", "Main idea:Text", "Confidence:Select=Low,Middle,High", "Repeat on:Date"],
           [("Repeat now", "Table", "Repeat on is today or earlier", "Repeat on, earliest first"), ("One course", "Table", "Course is the name you look for", "Date"), ("Weak spots", "List", "Confidence is Low", "Date")],
           """Parts of a cell | Biology 1 | 2027-01-04 | Each part has one job, like rooms in a house | High | 2027-01-18
Mean and median | Statistics | 2027-01-05 | One very large value moves the mean, not the median | Middle | 2027-01-12
Reading old letters | World History | 2027-01-06 | Ask who writes, to whom and why | Middle | 2027-01-13
A good first sentence | Academic Writing | 2027-01-07 | Say what the text will answer | High | 2027-01-21
Ordering food | Spanish 2 | 2027-01-08 | Polite forms sound softer | Middle | 2027-01-11
Short-term memory | Psychology | 2027-01-04 | Grouping helps to keep more | High | 2027-01-18
Reading a scale | Chemistry Lab | 2027-01-05 | Eyes level with the line | High | 2027-01-19
Camera distance | Art and Media | 2027-01-06 | Close pictures show feeling, wide ones show place | Middle | 2027-01-13
Why prices move | Economics | 2027-01-07 | Two curves meet, then one of them shifts | Low | 2027-01-09
Warming up | Sports | 2027-01-08 | Slow first, then short sprints | High | 2027-01-22
Spread of values | Statistics | 2027-01-12 | The same mean can hide very different groups | Low | 2027-01-14
Tissue types | Biology 1 | 2027-01-11 | Similar cells that work together | Middle | 2027-01-18""")]}

CONTENT = {
    "words": r"\bcontent\b|\bsocial media\b|\bblog\w*|\bnewsletters?\b|\bcreators?\b|\bvideos?\b|\bposts?\b",
    "intro": "Four tables lead from a rough idea to a finished post and to what you learned from it. Topics hold everything together.",
    "routine": ["Collect ideas all week, one line each.", "On Monday, turn three ideas into posts and give them a date.", "Prepare texts and pictures in one sitting.", "Seven days after posting, write one line in Learnings."],
    "questions": ["Which topic do people ask about?", "Which idea is ready but has no date?", "What took too long for what it gave?", "What will I repeat in another form?"],
    "tables": [
        _t("Topics", "The few subjects you want to be known for.", ["Name:Title", "For whom:Text", "Why it helps:Text", "Status:Select=Main topic,Now and then,Resting", "Posts a month:Number", "Notes:Text"],
           [("Main topics", "Table", "Status is Main topic", "Name"), ("By status", "Board", "", "grouped by Status"), ("All", "List", "", "Name")],
           """Baking basics | Beginners | Fewer failed loaves | Main topic | 4 | Show hands, not only results
Sourdough | Curious bakers | Clear steps for a slow dough | Main topic | 3 | Answer one question each time
Our bakery | Neighbours | They know who bakes | Main topic | 3 | Ask people before showing them
Season | Everyone | Ideas with what is ripe | Main topic | 2 | Check the market first
Tools | Beginners | Buy less, buy better | Now and then | 1 | No paid links without a note
Mistakes | Beginners | Comfort and quick help | Now and then | 2 | Use my own mistakes
Recipes | Home cooks | Something for tonight | Main topic | 4 | Test each one twice
Orders | Customers | Know when to order | Now and then | 1 | Plain words, dates first
History of bread | Curious bakers | A story for the table | Resting | 0 | Good for winter
Children bake | Families | A safe first task | Now and then | 1 | Adults do the oven
Leftovers | Home cooks | Less in the bin | Now and then | 1 | Old bread first
Behind the counter | Neighbours | See the early shift | Resting | 0 | Ask Omar"""),
        _t("Ideas", "Rough thoughts, caught before they fly away.", ["Name:Title", "Topic>Topics", "Came from:Select=Question,Own work,Season,Conversation", "Date:Date", "Strength:Select=Weak,Good,Very good", "First line:Text"],
           [("Best first", "Table", "Strength is Very good", "Date"), ("By topic", "Board", "", "grouped by Topic"), ("This month", "Table", "Date is this month", "Date, latest first")],
           """Why dough rests | Baking basics | Question | 2027-01-04 | Very good | Do nothing. That is a step too.
First starter | Sourdough | Question | 2027-01-04 | Very good | Flour, water and five patient days
The 4 am kitchen | Our bakery | Own work | 2027-01-05 | Good | The town sleeps, the oven does not
Winter apples | Season | Season | 2027-01-05 | Good | Soft apples are perfect for this
One good knife | Tools | Conversation | 2027-01-06 | Good | You need fewer tools than you think
My flat loaf | Mistakes | Own work | 2027-01-07 | Very good | I was in a hurry. You can see it.
Soup bread | Recipes | Season | 2027-01-08 | Good | Ready before the soup is
Order dates | Orders | Question | 2027-01-08 | Good | Three days ahead is enough
Bread and salt | History of bread | Conversation | 2027-01-09 | Weak | Why we bring bread to a new home
Tiny rolls | Children bake | Conversation | 2027-01-10 | Good | Every child gets one piece of dough
Bread pudding | Leftovers | Own work | 2027-01-11 | Very good | Dry bread is the best start
Warm water test | Baking basics | Question | 2027-01-12 | Good | Use your wrist, not a guess"""),
        _t("Posts", "What gets a date and will be published.", ["Name:Title", "Idea>Ideas", "Topic>Topics", "Date:Date", "Form:Select=Photo,Picture row,Short video,Text", "Status:Select=Draft,Ready,Posted"],
           [("Month", "Calendar", "", "shown by Date"), ("By status", "Board", "", "grouped by Status"), ("Next five", "Table", "Status is not Posted", "Date, earliest first")],
           """Rest your dough | Why dough rests | Baking basics | 2027-01-11 | Picture row | Posted
Starter, day one | First starter | Sourdough | 2027-01-12 | Short video | Posted
Early shift | The 4 am kitchen | Our bakery | 2027-01-13 | Short video | Ready
Apple cake for soft apples | Winter apples | Season | 2027-01-15 | Photo | Ready
What I cut with | One good knife | Tools | 2027-01-18 | Photo | Draft
My flat loaf and the fix | My flat loaf | Mistakes | 2027-01-19 | Picture row | Draft
Bread for soup night | Soup bread | Recipes | 2027-01-20 | Picture row | Draft
When to order | Order dates | Orders | 2027-01-21 | Text | Ready
Starter, day five | First starter | Sourdough | 2027-01-16 | Short video | Ready
Rolls with children | Tiny rolls | Children bake | 2027-01-23 | Photo | Draft
Pudding from old bread | Bread pudding | Leftovers | 2027-01-25 | Picture row | Draft
The wrist test | Warm water test | Baking basics | 2027-01-27 | Short video | Draft"""),
        _t("Learnings", "One honest line after seven days.", ["Name:Title", "Post>Posts", "Date:Date", "Seen:Number", "Answers:Number", "Next time:Text"],
           [("Best answers", "Table", "", "Answers, highest first"), ("Newest first", "Table", "", "Date, latest first"), ("Month", "Calendar", "", "shown by Date")],
           """Questions work | Rest your dough | 2027-01-18 | 310 | 22 | End with one question
People like day one | Starter, day one | 2027-01-19 | 540 | 41 | Show the whole week
Morning light is enough | Early shift | 2027-01-20 | 280 | 12 | Film near the window
Season wins | Apple cake for soft apples | 2027-01-22 | 450 | 30 | Plan one season post a week
Tools need a story | What I cut with | 2027-01-25 | 150 | 4 | Tell where the knife comes from
Mistakes bring comments | My flat loaf and the fix | 2027-01-26 | 620 | 58 | One mistake a month
Recipe needs amounts first | Bread for soup night | 2027-01-27 | 390 | 19 | Put grams in picture one
Text only is fine | When to order | 2027-01-28 | 210 | 9 | Repeat before holidays
Series keep people | Starter, day five | 2027-01-23 | 510 | 37 | Next series in March
Ask parents first | Rolls with children | 2027-01-30 | 330 | 21 | Written permission
Old bread is a hit | Pudding from old bread | 2027-02-01 | 580 | 44 | More about leftovers
Short is better | The wrist test | 2027-02-03 | 470 | 26 | Stay under twenty seconds""")]}

GENERAL = {
    "words": r"",
    "intro": "Four tables keep daily life in one place. An area of life has projects, a project has tasks, and notes belong to an area.",
    "routine": ["Every morning, open Tasks and choose three.", "Every evening, drop new thoughts into Notes, one line each.", "On Sunday, check that each running project has a next task.", "Once a month, look at Areas and ask what got too little time."],
    "questions": ["What is really due this week?", "Which project has no next step?", "Which area of life did I forget?", "What can I stop?"],
    "tables": [
        _t("Areas", "The parts of life that never end.", ["Name:Title", "What good looks like:Text", "Status:Select=Fine,Needs time,Resting", "Look again on:Date", "Hours a week:Number", "Notes:Text"],
           [("Needs time", "Table", "Status is Needs time", "Name"), ("By status", "Board", "", "grouped by Status"), ("Cards", "Gallery", "", "Name")],
           """Home | Calm rooms, no piles | Needs time | 2027-02-01 | 5 | Hall first
Family | One free evening together | Fine | 2027-02-01 | 10 | Games on Friday
Work | Finished by five | Needs time | 2027-01-25 | 38 | Fewer meetings
Health | Walks and enough sleep | Fine | 2027-02-01 | 5 | Shoes at the door
Friends | One real talk a week | Needs time | 2027-01-20 | 3 | Call Mira
Learning | Fifteen minutes a day | Fine | 2027-02-01 | 2 | Spanish
Papers | Every letter has a place | Needs time | 2027-01-18 | 1 | Folder by year
Garden | Something grows all year | Resting | 2027-03-01 | 1 | Starts in March
Travel | Two small trips | Fine | 2027-02-10 | 1 | By train
Hobby | Play guitar without a goal | Fine | 2027-02-01 | 3 | New strings
Neighbours | We know each other | Fine | 2027-02-15 | 1 | Summer table
Pets | Fed, brushed, happy | Fine | 2027-02-01 | 6 | New brush"""),
        _t("Projects", "Things with an end.", ["Name:Title", "Area>Areas", "Status:Select=Idea,Running,Waiting,Done", "Start:Date", "Due:Date", "Next step:Text"],
           [("Running", "Table", "Status is Running", "Due, earliest first"), ("By status", "Board", "", "grouped by Status"), ("Time line", "Timeline", "Status is not Done", "Start to Due")],
           """Clear the hall | Home | Running | 2027-01-04 | 2027-01-31 | Hooks at child height
Birthday for Tom | Family | Running | 2027-01-10 | 2027-02-14 | Ask what he wishes for
Shorter weekly report | Work | Waiting | 2027-01-05 | 2027-01-29 | Answer from Ruth
Ten walks in January | Health | Running | 2027-01-01 | 2027-01-31 | Walk number four
Dinner with old friends | Friends | Idea | 2027-02-01 | 2027-02-27 | Find a date
First Spanish book | Learning | Running | 2027-01-02 | 2027-03-31 | Chapter two
Papers of last year | Papers | Running | 2027-01-08 | 2027-02-28 | Sort by month
Balcony herbs | Garden | Idea | 2027-03-01 | 2027-04-15 | Choose three herbs
Weekend by the lake | Travel | Waiting | 2027-02-01 | 2027-04-20 | Train times
Three songs by heart | Hobby | Running | 2027-01-03 | 2027-03-15 | Second verse
Summer table | Neighbours | Idea | 2027-05-01 | 2027-06-20 | Ask two neighbours
Photo wall | Home | Done | 2026-11-01 | 2026-12-05 | Finished"""),
        _t("Tasks", "Steps for one sitting.", ["Name:Title", "Project>Projects", "Due:Date", "Status:Select=To do,Doing,Done", "Minutes:Number", "Place:Select=Home,Town,Computer,Phone"],
           [("Today", "Table", "Due is today or earlier and Status is not Done", "Due, earliest first"), ("By place", "Board", "Status is not Done", "grouped by Place"), ("Month", "Calendar", "", "shown by Due")],
           """Measure the wall | Clear the hall | 2027-01-09 | Done | 10 | Home
Buy six hooks | Clear the hall | 2027-01-12 | To do | 30 | Town
Ask Tom about his wishes | Birthday for Tom | 2027-01-17 | To do | 10 | Home
Send Ruth the short version | Shorter weekly report | 2027-01-11 | Done | 40 | Computer
Walk by the river | Ten walks in January | 2027-01-13 | To do | 45 | Town
Message to the group | Dinner with old friends | 2027-02-01 | To do | 5 | Phone
Read chapter two | First Spanish book | 2027-01-16 | Doing | 30 | Home
Sort January to March | Papers of last year | 2027-01-23 | To do | 60 | Home
Look up train times | Weekend by the lake | 2027-02-05 | To do | 15 | Computer
Practise the second verse | Three songs by heart | 2027-01-14 | Doing | 20 | Home
Choose herbs | Balcony herbs | 2027-03-06 | To do | 20 | Town
Book a table for six | Dinner with old friends | 2027-02-10 | To do | 5 | Phone"""),
        _t("Notes", "Thoughts, quotes, sizes, names: one line each.", ["Name:Title", "Area>Areas", "Date:Date", "Kind:Select=Idea,Fact,Quote,List", "Text:Text", "Keep:Select=Yes,Until used"],
           [("Newest first", "Table", "", "Date, latest first"), ("By area", "Table", "", "grouped by Area"), ("Ideas only", "List", "Kind is Idea", "Date")],
           """Size of the hall wall | Home | 2027-01-09 | Fact | 142 cm wide, 210 cm high | Yes
Gift ideas for Tom | Family | 2027-01-10 | List | Book about ships, climbing day | Until used
Fewer slides | Work | 2027-01-05 | Idea | One page, three numbers | Yes
Good route | Health | 2027-01-06 | Fact | River and back takes 45 minutes | Yes
Food nobody eats | Friends | 2027-01-08 | List | Sara: nuts, Paul: mushrooms | Yes
Word of the week | Learning | 2027-01-04 | Fact | Sobremesa: talking after a meal | Yes
Where the folder stands | Papers | 2027-01-08 | Fact | Second shelf, blue | Yes
Herbs for shade | Garden | 2027-01-07 | List | Mint, parsley, chives | Until used
Packing for two days | Travel | 2027-01-09 | List | Rain jacket, book, small towel | Yes
Slow is smooth | Hobby | 2027-01-03 | Quote | My teacher says it every week | Yes
Names on floor two | Neighbours | 2027-01-02 | Fact | Ana and Per, cat Momo | Yes
Brush that works | Pets | 2027-01-05 | Fact | The one with short teeth | Yes""")]}

SYSTEMS = {"client": CLIENT, "student": STUDENT, "content": CONTENT, "general": GENERAL}


def problems():
    """Every table has 12 different rows, every cell a column, every link a real name, every choice a listed option."""
    out = []
    for key, system in SYSTEMS.items():
        first = {t["name"]: {row[0] for row in t["rows"]} for t in system["tables"]}
        for t in system["tables"]:
            if len(first[t["name"]]) != 12 or len(t["rows"]) != 12:
                out.append(f"{key} {t['name']}: 12 different rows")
            for row in t["rows"]:
                if len(row) != len(t["columns"]):
                    out.append(f"{key} {t['name']}: {row[0]} has {len(row)} cells")
                    continue
                for column, value in zip(t["columns"], row):
                    if ">" in column and value not in first[column.split(">")[1]]:
                        out.append(f"{key} {t['name']}: {value} is not in {column.split('>')[1]}")
                    if "Select=" in column and value not in column.split("=")[1].split(","):
                        out.append(f"{key} {t['name']}: {value} is not an option of {column}")
    return out
