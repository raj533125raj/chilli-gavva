"""resume_examples.py — 20 complete example resumes of invented people (T2-C-1, T2-D-1).

One tuple per person: (layout, name, headline, place, sections). Section kinds: text, list, jobs, facts, bullets.
Everything here is invented; the files carry the word EXAMPLE on every page.
"""

GENERAL = [
    ("classic", "Maya Lindholm", "Office Assistant", "Portland, Oregon", [
        ("text", "Summary", "Organised office assistant with six years in clinics and property offices. Keeps calendars, files and visitors moving without fuss, and leaves clear notes for the next person."),
        ("list", "Skills", ["Calendar management", "Front desk", "Filing and records", "Minutes", "Supplies", "Spreadsheets", "Letters and email", "Data entry"]),
        ("jobs", "Experience", [
            ("Office Assistant", "Northside Family Clinic, Portland", "2022 - 2026", [
                "Managed the calendars of four doctors and settled double bookings before patients noticed.",
                "Answered about 70 calls a day and passed each one on with a short written note.",
                "Built a shared folder system for 3,200 files, so the search for papers dropped from minutes to seconds.",
                "Checked 90 invoices a month against orders and sent questions back before the due date."]),
            ("Receptionist", "Harbor Property Office, Portland", "2019 - 2022", [
                "Welcomed about 40 visitors a week and prepared keys, badges and rooms ahead of time.",
                "Wrote a one-page guide for the phone system that new colleagues used in their first week.",
                "Moved the paper repair form to a shared online form and removed three steps."])]),
        ("facts", "Education", [("Certificate in Business Administration, Lakeview Community College", "2019", "Courses: records, business writing, spreadsheets")]),
        ("bullets", "Languages and extras", ["English (first language), Spanish (good conversation)", "First aid course, renewed in 2025"])]),
    ("modern", "Theo Marchetti", "Customer Service Agent", "Columbus, Ohio", [
        ("text", "Profile", "Patient support agent with five years on phone, chat and email. Finds the real question first, answers in plain words and keeps every promise to call back."),
        ("jobs", "Work experience", [
            ("Customer Service Agent", "Bluebird Home Goods, Columbus", "2023 - 2026", [
                "Handled about 55 contacts a day by phone, chat and email and logged each one the same hour.",
                "Wrote 24 ready answers for common delivery questions; the whole team of 12 uses them.",
                "Reported a repeating fault in a shelf kit with dates and photos; the maker changed the part.",
                "Trained five new agents and sat beside them on their first three shifts."]),
            ("Shop Assistant", "Greenway Market, Columbus", "2020 - 2023", [
                "Served about 130 customers a shift and kept the line moving at the weekend.",
                "Handled returns fairly and explained the rules without an argument.",
                "Closed the till four evenings a week with every difference explained."])]),
        ("list", "Core skills", ["Active listening", "Ticket systems", "Clear writing", "Complaint handling", "Order lookup", "Shift handover", "Returns", "Patience"]),
        ("facts", "Education", [("High School Diploma, Eastfield High School", "2020", "Member of the peer support group for two years")]),
        ("bullets", "Languages", ["English and Italian, both spoken at home"])]),
    ("first job", "Priya Nolan", "Retail Trainee", "Leeds, England", [
        ("text", "About me", "School leaver who likes talking with people and keeping things in order. Has two summers of stall work, one school project with real customers and full attendance in the last year."),
        ("facts", "Education", [
            ("Secondary school certificate, Hillcrest School, Leeds", "2026", "Best subjects: English, maths and design"),
            ("Short course: customer care basics, Leeds Youth Centre", "2025", "Two days with practice talks")]),
        ("jobs", "Projects and practice", [
            ("Stall helper", "Saturday Farm Market, Leeds", "Summers 2024 and 2025", [
                "Served about 60 customers a day and gave the right change from a cash box.",
                "Set up the stall at seven in the morning and packed it away by checklist.",
                "Suggested small recipe cards beside the vegetables; the stall still prints them."]),
            ("Team leader, school shop project", "Hillcrest School, Leeds", "2025", [
                "Planned the shop week with five classmates and shared out the tasks.",
                "Counted stock each afternoon and ordered snacks before they ran out."])]),
        ("list", "Strengths", ["Friendly first contact", "Mental arithmetic", "On time", "Learning quickly", "Tidy displays", "Working in a team"]),
        ("bullets", "Volunteering and interests", ["Reads to children at the town library twice a month", "Plays in a football team and organises the lifts to away games"])]),
    ("career change", "Samuel Adeyemi", "Warehouse Worker moving into IT Support", "Houston, Texas", [
        ("text", "Career goal", "Warehouse team member with seven years of scanners, stock systems and night shifts, now trained in IT support. Brings calm problem solving and careful records to a help desk."),
        ("bullets", "Skills that move with me", [
            "**Finding the cause:** traced a repeating scanner fault to one loose dock and ended the weekly restarts.",
            "**Explaining simply:** showed 15 colleagues a new stock system in groups of three.",
            "**Working by priority:** loaded eight vehicles a night in the right order against the clock.",
            "**Clear records:** corrected storage places in the system on the same shift."]),
        ("facts", "New training", [
            ("IT support certificate, Gulf Evening College", "2026", "Laptop setup, user accounts, networks, ticket handling"),
            ("Home practice", "2025 - 2026", "Set up a small home network and wrote six short how-to pages")]),
        ("jobs", "Work history", [
            ("Warehouse Worker", "Bayou Freight Center, Houston", "2019 - 2026", [
                "Picked about 160 order lines a shift with a hand scanner and checked labels twice.",
                "First person asked when a scanner or label printer stopped working."]),
            ("Delivery Driver", "Sunline Parcels, Houston", "2017 - 2019", [
                "Delivered 90 parcels a day on time slots agreed with customers."])]),
        ("facts", "Education", [("High School Diploma, Westbrook High School", "2016", "")])]),
]

PROFESSIONAL = [
    ("classic", "Eleanor Whitcombe", "Senior Bookkeeper", "Denver, Colorado", [
        ("text", "Professional summary", "Bookkeeper with eleven years in small manufacturing and service firms. Closes the month on time, keeps auditors calm and explains cost reports to people who do not like numbers."),
        ("jobs", "Professional experience", [
            ("Senior Bookkeeper", "Alder Creek Manufacturing, Denver", "2019 - 2026", [
                "Closes the month within four working days for three locations; it took nine before.",
                "Posts about 420 supplier invoices a month and matches each one to its order.",
                "Built a spreadsheet of open invoices by age that five managers open every Monday.",
                "Prepared audit papers for seven years in a row; the last audit had two small questions."]),
            ("Accounts Assistant", "Mesa Dental Group, Boulder", "2015 - 2019", [
                "Matched bank statements daily and cleared open items before month end.",
                "Sent polite payment reminders and reduced the overdue list from 60 names to 14.",
                "Checked expense claims from 35 colleagues against the company rules."])]),
        ("list", "Areas of expertise", ["Month-end closing", "Accounts payable", "Accounts receivable", "Bank matching", "Audit files", "Cost reports", "Spreadsheets", "Process notes"]),
        ("facts", "Education and certificates", [
            ("Associate Degree in Accounting, Front Range College", "2015", ""),
            ("Advanced spreadsheet course, 40 hours", "2021", "")]),
        ("bullets", "Memberships", ["Local bookkeepers' circle, treasurer since 2022"])]),
    ("modern", "Daniel Okafor", "Marketing Coordinator", "Manchester, England", [
        ("text", "Profile", "Marketing coordinator who plans, writes and measures campaigns for trade customers. Eight years between agency pace and in-house depth."),
        ("jobs", "Career history", [
            ("Marketing Coordinator", "Pennine Lighting, Manchester", "2021 - 2026", [
                "Runs a shared content calendar for four channels and two product launches a year.",
                "Writes a monthly newsletter for 6,800 readers and raised the open rate from 19 to 31 percent in a year.",
                "Interviewed 22 installers and turned their questions into the new help pages.",
                "Reports visits, clicks and enquiries to the board on one page each month."]),
            ("Marketing Assistant", "Foxglove Agency, Leeds", "2018 - 2021", [
                "Prepared texts and pictures for 14 clients with firm weekly deadlines.",
                "Organised three trade fair stands from booking to follow-up calls.",
                "Proofread every campaign and caught a wrong date before 40,000 leaflets were printed."])]),
        ("list", "Key strengths", ["Campaign planning", "Copywriting", "Newsletters", "Simple reports", "Event support", "Working with designers", "Budget tracking", "Proofreading"]),
        ("facts", "Education", [("Bachelor of Arts in Communication, Northern City University", "2018", "Final project: how small shops write about themselves")]),
        ("bullets", "Languages", ["English (first language), French (work level)"])]),
    ("first job", "Hannah Reyes", "Junior Account Manager", "San Diego, California", [
        ("text", "Professional summary", "Business graduate with one year of internships in sales support and event work. Prepares well, follows up on the same day and enjoys talking with clients."),
        ("facts", "Education", [
            ("Bachelor of Business Administration, Coastline University", "2026", "Focus on marketing and business law; grade average 3.6"),
            ("Semester abroad, Lisbon", "2025", "Courses in English, group project with a local bakery")]),
        ("jobs", "Internships", [
            ("Sales Support Intern", "Palmetto Software, San Diego", "2025 - 2026", [
                "Prepared meeting notes and offers for a team of six account managers.",
                "Cleaned 1,900 client records and marked those without contact for a year.",
                "Joined 30 client calls and wrote the follow-up mail within the hour."]),
            ("Event Assistant", "Pier 9 Conferences, San Diego", "Summer 2024", [
                "Looked after check-in for 350 guests with a team of four.",
                "Collected feedback forms and summed up the five main points for the organiser."])]),
        ("list", "Skills", ["Client communication", "Presentation slides", "Spreadsheets", "Meeting notes", "Event support", "Time planning"]),
        ("bullets", "Activities", ["President of the student business club, 80 members", "Volunteer tutor for maths, two hours a week"])]),
    ("career change", "Marcus Feld", "Teacher moving into Corporate Training", "Chicago, Illinois", [
        ("text", "Professional goal", "Teacher with nine years of planning, presenting and measuring learning. Now building training for adults at work, with the same rule: explain, practise, check."),
        ("bullets", "What I bring to training", [
            "**Program design:** wrote a full year course for 120 learners, with goals, material and tests.",
            "**Presenting:** about 5,000 hours in front of groups, from 6 to 200 people.",
            "**Measuring results:** compared test results each term and changed the weakest unit first.",
            "**Working with managers:** led a team of seven colleagues and reported to the school board."]),
        ("jobs", "Experience", [
            ("Teacher and Head of Department", "Lakeshore High School, Chicago", "2017 - 2026", [
                "Trained 11 new teachers with a four-week start plan that the district copied.",
                "Moved 60 lessons online in one month and ran evening sessions for families."]),
            ("Training volunteer", "City Library Digital Help Desk", "2023 - 2026", [
                "Runs a monthly class on email and online forms for adults; 14 people each time."])]),
        ("facts", "Education and training", [
            ("Certificate in adult learning, Prairie Institute", "2026", "Needs analysis, course design, evaluation"),
            ("Master of Education, Lakefront University", "2017", "")]),
        ("list", "Tools", ["Presentation software", "Video calls", "Online course systems", "Survey forms", "Spreadsheets"])]),
]

BUILDER = [
    ("classic", "Olivia Bergstrom", "Hotel Receptionist", "Galway, Ireland", [
        ("text", "Summary", "Hotel receptionist with four years at small and mid-size houses. Remembers faces, solves booking mix-ups on the spot and hands over a clean desk."),
        ("jobs", "Experience", [
            ("Receptionist", "The Quay House Hotel, Galway", "2023 - 2026", [
                "Checks in about 45 guests a day in a house with 80 rooms.",
                "Solved double bookings with a fair choice for the guest; complaints at the desk halved in a season.",
                "Wrote a small guide to the area that guests now take from the desk."]),
            ("Breakfast Waiter", "Salthill Guest House, Galway", "2022 - 2023", [
                "Served 60 covers each morning and kept the allergy list at hand.",
                "Counted kitchen stock every Friday and ordered before the weekend."])]),
        ("facts", "Education", [("Certificate in Hotel Operations, Atlantic College", "2022", "Front office, food hygiene, guest safety")]),
        ("list", "Skills", ["Check-in and check-out", "Booking systems", "Guest questions", "Cash closing", "Allergy awareness", "Night shifts"]),
        ("bullets", "Languages", ["English and Swedish (first languages), German (basic)"])]),
    ("modern", "Rafael Domingues", "Junior Data Analyst", "Boston, Massachusetts", [
        ("text", "Profile", "Economics graduate who likes messy tables and clear answers. Two real projects with a food bank and a bike shop, both still in use."),
        ("jobs", "Projects", [
            ("Demand forecast for a food bank", "University project, Boston", "2026", [
                "Joined three years of delivery lists and removed 400 repeated lines.",
                "Showed which two weeks run short each year; the food bank moved its collection forward."]),
            ("Sales overview for a bike shop", "Course project, Boston", "2025", [
                "Built a one-page report by model and month that the owner updates alone.",
                "Explained the result to the owner in ten minutes without technical words."])]),
        ("jobs", "Work experience", [
            ("Library Assistant", "University Library, Boston", "2023 - 2026", [
                "Answered questions at the desk eight hours a week during all semesters.",
                "Tested the new search page and reported 17 problems with pictures."])]),
        ("facts", "Education", [("Bachelor of Science in Economics, Harborview University", "2026", "Courses: statistics, databases, public policy")]),
        ("list", "Tools and skills", ["Spreadsheets", "Database queries", "Charts that explain", "Data cleaning", "Short presentations", "Portuguese (first language)"])]),
    ("first job", "Amara Diallo", "Childcare Assistant", "Toronto, Ontario", [
        ("text", "Who I am", "Early childhood graduate with 300 hours of practice in two centres. Calm voice, clear routines and many songs."),
        ("facts", "Education", [
            ("Diploma in Early Childhood Education, Maple College", "2026", "Child development, inclusion, health and safety"),
            ("First aid for children", "2026", "Valid for three years")]),
        ("jobs", "Placements", [
            ("Student placement, toddler group", "Riverside Children's Centre, Toronto", "2026, 180 hours", [
                "Planned a morning circle for 12 toddlers and changed it after each week.",
                "Helped two children settle in with a photo board of the day.",
                "Wrote short daily notes that parents read at pick-up."]),
            ("Student placement, kindergarten", "Oakwood School, Toronto", "2025, 120 hours", [
                "Prepared craft tables for 20 children and cleaned them with the children.",
                "Read a story to a small group each day and noted new words."])]),
        ("list", "Strengths", ["Patience", "Routines", "Songs and stories", "Notes for parents", "Team spirit", "French and English"]),
        ("bullets", "Volunteer work", ["Summer camp helper for two years, group of ten children aged 6 to 8"])]),
    ("career change", "Greta Holloway", "Restaurant Manager moving into Office Work", "Bristol, England", [
        ("text", "New direction", "Restaurant manager with twelve years of rotas, stock, suppliers and guests. Now looking for an office role where planning and calm phone manners count."),
        ("bullets", "What carries over", [
            "**Planning:** wrote the weekly rota for 18 people and covered sick days within the hour.",
            "**Suppliers:** compared three offers for each larger order and kept the papers in order.",
            "**Numbers:** closed the books daily and explained differences to the owner each Monday.",
            "**People:** answered every guest message within a day, also the unpleasant ones."]),
        ("facts", "Recent learning", [
            ("Office software course, 60 hours, Severn Adult College", "2026", "Text, spreadsheets, shared calendars"),
            ("Touch typing", "2026", "55 words a minute")]),
        ("jobs", "Work history", [
            ("Restaurant Manager", "The Copper Pan, Bristol", "2018 - 2026", [
                "Ran a house with 70 seats and trained 25 new team members.",
                "Replaced the paper booking book with an online calendar in one weekend."]),
            ("Head Waiter", "Clifton Terrace, Bristol", "2014 - 2018", [
                "Led evening service for a team of six."])]),
        ("facts", "Education", [("Secondary school certificate, Redland School", "2013", "")])]),
]

SHOWCASE = [
    ("classic", "Isla Moreau", "Graphic Designer", "Montreal, Quebec", [
        ("text", "Profile", "Graphic designer for print and packaging with seven years of finished work. The proof is below: each skill is followed by where it was used."),
        ("bullets", "Skill matrix", [
            "**Layout and type** | advanced, daily for 7 years | 48-page catalogue for a tea importer",
            "**Packaging** | advanced, 5 years | box line with 14 sizes from one template",
            "**Photo editing** | solid, weekly | 300 product pictures in one consistent light",
            "**Print preparation** | solid, 6 years | no reprint in the last 40 jobs"]),
        ("bullets", "Portfolio highlights", [
            "**Juniper Tea catalogue (2025):** full redesign; the client reordered the print run after two months.",
            "**Market Hall signs (2024):** 60 signs that visitors can read from 15 metres.",
            "**Bakery box line (2023):** one drawing for all sizes, less cutting waste at the printer."]),
        ("jobs", "Timeline", [
            ("Graphic Designer", "Atelier Boreal, Montreal", "2021 - 2026", ["Leads print work for nine regular clients from first sketch to delivery."]),
            ("Junior Designer", "Papier Nord, Montreal", "2019 - 2021", ["Prepared 200 files for print and learned what printers need."])]),
        ("bullets", "Awards", ["Regional packaging prize, second place, 2024", "Student poster prize, 2018"]),
        ("facts", "Education", [("Diploma in Graphic Design, College of the Arts, Montreal", "2019", "")])]),
    ("modern", "Jonas Petrov", "Front-End Developer", "Austin, Texas", [
        ("text", "Profile", "Developer who builds fast, readable pages and shows the work. Four years, three products in daily use."),
        ("bullets", "Skill matrix", [
            "**Page structure and style** | advanced, daily | design system with 32 parts",
            "**Programming for the browser** | advanced, 4 years | booking form used 900 times a week",
            "**Testing** | solid, 3 years | 240 checks run before each release",
            "**Accessibility** | solid, 2 years | full keyboard use on every page"]),
        ("bullets", "Selected work", [
            "**Clinic booking page:** cut the steps from seven to three; phone calls for bookings fell by a third.",
            "**Museum guide:** works without a connection in the cellar rooms.",
            "**Open parts library:** 32 documented parts, used by two other teams."]),
        ("jobs", "Timeline", [
            ("Front-End Developer", "Lantern Health, Austin", "2023 - 2026", ["Owns the booking area and reviews code for a team of five."]),
            ("Web Developer", "Studio Mesquite, Austin", "2022 - 2023", ["Delivered eleven small company sites on fixed dates."])]),
        ("facts", "Education and talks", [
            ("Web development program, 600 hours, Hill Country Academy", "2022", ""),
            ("Talk: forms people finish, Austin web meetup", "2025", "")]),
        ("bullets", "Recognition", ["Team award for the booking page, 2024"])]),
    ("first job", "Lin Carver", "Photography Assistant", "Glasgow, Scotland", [
        ("text", "Who I am", "New photographer with a steady hand and a tidy archive. Forty finished jobs for friends, clubs and one newspaper."),
        ("bullets", "What I can show", [
            "**Event photos** | 16 events | club concerts, two weddings as second camera",
            "**Portraits** | 12 sittings | natural light, delivered within three days",
            "**Editing** | weekly for 3 years | one colour style per job",
            "**Archive** | 9,000 pictures | dated, named and backed up twice"]),
        ("bullets", "Best three projects", [
            "**Harbour at six:** series of 20 pictures, shown in the school hall for a month.",
            "**Choir portraits:** 34 people in one afternoon with the same light.",
            "**Local paper:** four pictures printed with name in 2026."]),
        ("facts", "Education", [
            ("Certificate in Photography, Clyde College", "2026", "Light, studio practice, picture rights"),
            ("Studio safety training", "2026", "")]),
        ("jobs", "Practice", [
            ("Helper", "Kelvin Photo Studio, Glasgow", "2025 - 2026", [
                "Sets up lights and backgrounds two days a week.",
                "Packs the kit by list; nothing was left behind in 30 jobs."])]),
        ("bullets", "Awards", ["Young photographers' city prize, shortlist 2025"])]),
    ("career change", "Nadia Rahimi", "Tailor moving into Product Design", "Seattle, Washington", [
        ("text", "New direction", "Tailor with ten years of measuring, fitting and fixing, now designing bags and travel goods. Knows how a thing is made before drawing it."),
        ("bullets", "Skill matrix: from workshop to design", [
            "**Pattern making** | expert, 10 years | becomes: technical drawings and size tables",
            "**Fittings with clients** | expert, about 2,500 | becomes: user tests with honest questions",
            "**Material knowledge** | advanced | becomes: choosing cloth, zips and thread that last",
            "**3D drawing** | solid, 18 months | three bags from file to sample"]),
        ("bullets", "Portfolio", [
            "**Day bag for cyclists (2026):** five samples, tested by eight riders for a month.",
            "**Repair kit roll (2025):** sold out a first run of 60 at a craft fair.",
            "**Folding garment case (2024):** drawn for own use, now in its third version."]),
        ("jobs", "Timeline", [
            ("Owner and Tailor", "Rahimi Alterations, Seattle", "2018 - 2026", ["Finished about 25 pieces a week and trained two helpers."]),
            ("Tailor", "Pine Street Theatre, Seattle", "2016 - 2018", ["Made and mended costumes for 14 productions."])]),
        ("facts", "Education", [("Product design evening program, Sound Design School", "2026", "Drawing, materials, user tests")]),
        ("bullets", "Recognition", ["Craft fair visitors' prize, 2025"])]),
]

REMOTE = [
    ("classic", "Clara Jensen", "Remote Customer Support Specialist", "Works from Tampa, Florida (UTC-5)", [
        ("text", "Summary", "Support specialist with five years of fully remote work across four time zones. Writes answers that need no second mail and keeps the team informed without extra meetings."),
        ("bullets", "Remote working skills", [
            "Written updates: a three-line summary at the end of every day.",
            "Self-planning: fixed focus hours and a visible calendar.",
            "Time zones: hands over open cases to colleagues in Manila by note, not by call.",
            "Quiet home office with wired internet and a backup connection."]),
        ("jobs", "Experience", [
            ("Customer Support Specialist (remote)", "Clearpath Software", "2022 - 2026", [
                "Solves about 45 tickets a day by chat and email for users in 30 countries.",
                "Wrote 60 help articles; repeat questions on those topics fell by half.",
                "Leads the weekly written review of difficult cases for a team of nine."]),
            ("Support Agent (hybrid)", "Gulf Coast Travel, Tampa", "2020 - 2022", [
                "Moved from the office to home in one week without missing a shift."])]),
        ("list", "Tools", ["Ticket systems", "Shared documents", "Video calls", "Screen recording", "Team chat", "Password manager"]),
        ("facts", "Education", [("Associate Degree in Communication, Bayside College", "2020", "")])]),
    ("modern", "Viktor Hale", "Remote Project Coordinator", "Works from Porto, Portugal (UTC+0)", [
        ("text", "Profile", "Coordinator who keeps distributed teams on one page. Six years, 21 finished projects, most of them without a single shared office day."),
        ("jobs", "Remote experience", [
            ("Project Coordinator (remote)", "Meridian Learning", "2021 - 2026", [
                "Coordinates course production between writers, designers and testers in seven countries.",
                "Replaced three status meetings a week with one shared board and a Friday note.",
                "Finished 14 of 15 courses on the planned date; the last one was four days late.",
                "Keeps a decision log, so nobody asks the same question twice."]),
            ("Office Coordinator", "Douro Events, Porto", "2018 - 2021", [
                "Planned rooms, suppliers and guests for 40 events a year.",
                "Set up the first online event in ten days with 600 viewers."])]),
        ("bullets", "How I work at a distance", [
            "Core hours 9 to 15 UTC, answers to messages within four hours.",
            "Every task has one owner, one date and one place.",
            "Meetings have an agenda and end with written next steps."]),
        ("list", "Skills", ["Planning boards", "Risk lists", "Written updates", "Meeting notes", "Supplier contact", "English, Portuguese, Spanish"]),
        ("facts", "Education", [("Bachelor of Arts in Languages, Minho City University", "2018", "")])]),
    ("first job", "Zoe Abernathy", "Junior Virtual Assistant", "Works from Halifax, Nova Scotia (UTC-4)", [
        ("text", "About me", "Organised beginner who has already worked at a distance: online classes, a club with members in five cities and two small clients."),
        ("bullets", "Remote-ready from day one", [
            "Own desk, headset, quiet room and tested video setup.",
            "Used to written instructions and to asking one clear question at a time.",
            "Shares progress every afternoon in three lines."]),
        ("jobs", "First projects", [
            ("Virtual helper", "Two local shops, Halifax", "2025 - 2026", [
                "Sorts the shared inbox each morning and drafts replies for the owner.",
                "Keeps a price list of 240 items correct in an online sheet.",
                "Books deliveries and sends the time to the customer."]),
            ("Online club organiser", "Student Film Club", "2024 - 2026", [
                "Plans a monthly video evening for 35 members in five cities.",
                "Writes the summary for those who could not join."])]),
        ("facts", "Education", [
            ("Certificate in Office Administration (online), Seaboard College", "2026", "Completed fully at a distance, all tasks on time")]),
        ("list", "Skills", ["Inbox sorting", "Online calendars", "Data entry", "Short clear messages", "Research", "Typing 60 words a minute"])]),
    ("career change", "Tobias Renner", "Shop Manager moving into Remote Operations", "Works from Graz, Austria (UTC+1)", [
        ("text", "Next step", "Shop manager with nine years of stock, staff and suppliers, now moving to remote operations work. Has run two shops 60 km apart, so leading from a distance is not new."),
        ("bullets", "Proof of remote skills", [
            "**Leading without being there:** daily written plan and evening note for the second shop.",
            "**Online tools:** moved rota, stock list and orders of both shops to shared sheets.",
            "**Independent work:** opened the second shop alone in six weeks.",
            "**Clear writing:** task cards that a new colleague can follow without a call."]),
        ("jobs", "Career so far", [
            ("Manager of two shops", "Alpenrad Bikes, Graz", "2019 - 2026", [
                "Led 11 people in two places and kept both stock counts within one percent.",
                "Answered online orders for the whole country, about 50 a week."]),
            ("Sales Assistant", "Alpenrad Bikes, Graz", "2017 - 2019", [
                "Advised customers and repaired small faults at the counter."])]),
        ("facts", "Education and training", [
            ("Online operations course, 80 hours", "2026", "Process maps, order systems, simple reports"),
            ("Apprenticeship in retail, Graz", "2017", "")]),
        ("list", "Languages and tools", ["German", "English", "Shared sheets", "Order systems", "Video calls", "Planning boards"])]),
]
