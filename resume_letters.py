"""resume_letters.py — complete cover letters and short emails (T2-C-3, T2-D-1). All people and firms are invented.

LETTERS[profile] = six letters: (kind, sender, line under the name, role, firm, greeting, paragraphs).
"""

KINDS = ["Standard", "Career change", "No experience yet", "Referral", "Internal move", "After a gap"]

LETTERS = {
    "general": [
        ("Standard", "Maya Lindholm", "Portland, Oregon", "Office Administrator", "Cedar Dental Center", "Dear Ms Alvarez,", [
            "Your notice asks for someone who can keep a full waiting room and a full calendar calm at the same time. At Northside Family Clinic I do that every day for four doctors, with about 70 calls and no lost messages.",
            "Two results I am proud of: I built a shared folder system for 3,200 files, and I moved invoice checks forward by a week, so questions reach the supplier before the due date. Colleagues tell me that my notes are the first thing they read in the morning.",
            "I like that your center opens early for working patients, and the early shift suits me well. I would be glad to show you how I plan a day. You can reach me by phone or email at any time this week."]),
        ("Career change", "Samuel Adeyemi", "Houston, Texas", "IT Support Technician", "Pinewood School District", "Dear Mr Tran,", [
            "For seven years I was the person in the warehouse people called when a scanner stopped. Last spring I made that part of my work the main part: I finished an evening certificate in IT support with practice in laptop setup, user accounts and ticket handling.",
            "The warehouse taught me what a help desk needs. I work by priority, I write down what I did, and I stay calm when ten people wait. One example: a repeating scanner fault cost us an hour each week until I found the loose dock behind it.",
            "In your schools, a broken laptop means a lost lesson. I would like to help keep those lessons running, and I am happy to start with a trial day at one of your sites."]),
        ("No experience yet", "Priya Nolan", "Leeds, England", "Retail Trainee", "Fern and Finch Books", "Dear Mrs Holt,", [
            "I have bought birthday presents in your shop since I was ten, and I would now like to stand on the other side of the counter. I finished school this summer and am looking for my first full-time role.",
            "My practice so far comes from two summers on a farm market stall. I served about 60 customers a day, gave change from a cash box and packed up by checklist. In our school shop project I counted stock with five classmates and ordered before things ran out.",
            "I learn quickly, I am on time, and I enjoy recommending books to people who say they do not read. I am free on any day next week and could also come for a trial shift."]),
        ("Referral", "Theo Marchetti", "Columbus, Ohio", "Customer Service Agent", "Maple Street Energy", "Dear Ms Boone,", [
            "Karen Wells from your billing team told me about the open place on the service desk. We worked together at Greenway Market, and she thought my way of handling difficult calls would suit your customers.",
            "At Bluebird Home Goods I answer about 55 contacts a day by phone, chat and email. I wrote 24 ready answers that my team uses, and I trained five new agents during their first shifts. When a caller is angry, I repeat the problem in their words first; most calls get easier from there.",
            "Karen also mentioned that you are changing to a new ticket system in spring. I have been through one such change and would enjoy helping with the next one. May I call you on Thursday?"]),
        ("Internal move", "Lena Fischer", "Goods In, evening shift", "Shift Planner", "Bayou Freight Center", "Dear Mr Okoye,", [
            "I would like to apply for the shift planner position in your office. I have worked in Goods In for four years, so I know the plan from the side of the people who follow it.",
            "Since March I have prepared the holiday list for our 14 colleagues. I moved it into a shared sheet, and we have not had a double booking since. I also cover for our team leader twice a month and hand over in writing at the end of the night.",
            "My supervisor, Dana Cole, knows about this application and supports it. I could start after the stock count in June and would train my successor in Goods In before I move. I would welcome a short talk about what the planning team needs first."]),
        ("After a gap", "Robert Quill", "Columbus, Ohio", "Shop Assistant", "Oakline Hardware", "Dear Ms Petersen,", [
            "After three years at home caring for my father, I am ready to return to work and your hardware shop is my first choice. Before the break I worked eight years in retail, five of them with tools and paint.",
            "I can balance a till, mix a colour and explain the difference between two screws without making anyone feel foolish. During the break I kept my hand in: I organised a repair morning at the community center every second month and finished a short course in stock software.",
            "My days are free again, including Saturdays. I would be happy to begin part-time and grow into more hours. Thank you for reading my application; I look forward to hearing from you."]),
    ],
    "professional": [
        ("Standard", "Eleanor Whitcombe", "Denver, Colorado", "Accounting Manager", "Summit Outdoor Supply", "Dear Mr Hayward,", [
            "A growing company with three warehouses usually has one question at month end: where is the number that does not fit? For seven years, finding it has been my work at Alder Creek Manufacturing.",
            "I took over a closing process of nine working days and brought it to four, with the same team. The change was simple: a written order of steps, one owner for each step and supplier questions on day one instead of day five. The last yearly audit ended with two small questions.",
            "Your notice mentions a move to a new accounting system. I have prepared the data for one such move and know which lists to clean first. I would value a conversation about your plans and can send a sample of my closing checklist."]),
        ("Career change", "Marcus Feld", "Chicago, Illinois", "Learning Specialist", "Halden Insurance Group", "Dear Ms Sorensen,", [
            "Every August I turned a thick curriculum into something 120 people could use by June. I would now like to do the same for your new claims teams.",
            "As head of department I designed a four-week start plan for new teachers, trained eleven of them and measured which parts they still used after a term. The district copied the plan. Alongside school I finished a certificate in adult learning, with a needs analysis for a local company as the final project.",
            "I know that adults at work have less time and more experience than pupils. That is why my sessions start with a real case and end with a one-page aid for the desk. I would be pleased to run a short sample session for you."]),
        ("No experience yet", "Hannah Reyes", "San Diego, California", "Junior Account Manager", "Tidewater Print Group", "Dear Mr Castellano,", [
            "During my internship at Palmetto Software I sat in on 30 client calls. The best ones had two things in common: the account manager had prepared, and the follow-up arrived within the hour. That is how I want to start my own career.",
            "I graduated in business administration this summer with a focus on marketing. As an intern I prepared offers for six account managers, cleaned 1,900 client records and wrote the notes that everyone worked from. At university I led a student club with 80 members and a small budget.",
            "Print is new to me, and I have already visited one of your open days to see the machines. I would like to learn the trade from your team and bring energy, order and quick replies in return."]),
        ("Referral", "Daniel Okafor", "Manchester, England", "Marketing Manager", "Rowan Heating Systems", "Dear Dr Lindqvist,", [
            "Your colleague Aisha Grant suggested that I write to you. We met at the trade fair in Birmingham, where we compared notes on how installers choose a brand, and she felt our ideas were close.",
            "At Pennine Lighting I speak to the same readers as you do: busy tradespeople who trust proof more than slogans. I interviewed 22 of them, rebuilt our help pages around their questions and saw the newsletter open rate climb from 19 to 31 percent within a year.",
            "Aisha mentioned that you plan a training series for partners. I have a first outline for such a series and would enjoy hearing whether it fits. I am in your area on the 14th and could visit in the afternoon."]),
        ("Internal move", "Julia Brandt", "Accounts Payable, second floor", "Financial Analyst", "Alder Creek Manufacturing", "Dear Ms Whitfield,", [
            "I am applying for the analyst position in your team. For three years I have handled supplier invoices for two locations, and more and more of my time goes into explaining why costs move. I would like to make that my main task.",
            "In spring I noticed that freight costs at the Pueblo site rose faster than orders. I compared a year of invoices, showed that small rush orders were the cause and suggested a weekly order day. The site manager introduced it in May.",
            "I have finished the advanced spreadsheet course and am halfway through a course in cost accounting. My manager supports this step, and we have agreed on a handover of four weeks. Could we talk about the first reports you need?"]),
        ("After a gap", "Catherine Moss", "Leeds, England", "Project Administrator", "Whitestone Engineering", "Dear Mr Doyle,", [
            "Two years ago I paused my career when our twins were born. Before that I administered building projects for nine years, with up to 40 subcontractors at a time. I am now returning to work and your role matches what I did best.",
            "My strength is order under pressure: permits, drawings and payments in one register that everyone trusts. On my last project we handed over 1,100 documents complete on the first try. In the past six months I refreshed my skills with a course in project software and helped a housing charity set up its files.",
            "Childcare is arranged for full working days. I would be glad to meet you and to bring two registers from earlier projects, with names removed."]),
    ],
    "builder": [
        ("Standard", "Olivia Bergstrom", "Galway, Ireland", "Front Office Supervisor", "The Linden Hotel", "Dear Mr Keane,", [
            "Guests decide in the first two minutes whether they feel welcome. At The Quay House I am responsible for those two minutes about 45 times a day.",
            "I check in guests, untangle bookings and hand over a clean desk to the night team. When double bookings kept returning, I compared a month of cases, found that one website sent them late and agreed on a check at noon. Complaints at the desk halved within the season.",
            "Your hotel is larger, and I would enjoy leading a small team there. I have trained three colleagues and planned the summer rota together with my manager. I am available from the first of next month and would be happy to visit you on a quiet morning."]),
        ("Career change", "Greta Holloway", "Bristol, England", "Office Coordinator", "Avonside Architects", "Dear Ms Laurent,", [
            "Running a restaurant is office work with noise around it. For eight years I have planned rotas for 18 people, compared suppliers, closed the books each night and answered every guest message within a day.",
            "Now I would like to do this work in an office. This year I finished a 60-hour course in office software and learned to type properly. I also know what your visitors feel when they come in, because hospitality has trained me to notice it.",
            "In your notice you describe a small team where one person holds the threads. That is the part of my job I will miss least and do best. I would be pleased to come in for a trial morning and show you."]),
        ("No experience yet", "Amara Diallo", "Toronto, Ontario", "Childcare Assistant", "Little Harbour Centre", "Dear Mrs Whitlock,", [
            "On my second placement a boy cried every morning until we made him a photo board of the day. After a week he explained the board to the others. Moments like this are why I chose this work.",
            "I completed my diploma in early childhood education this spring, with 300 hours of practice in two centres. I planned a morning circle for twelve toddlers, wrote daily notes for parents and learned how much a calm routine does. My first aid certificate for children is new.",
            "I speak French and English, which I know many of your families do too. I would be glad to spend a morning with one of your groups so that you can see how I work."]),
        ("Referral", "Rafael Domingues", "Boston, Massachusetts", "Junior Data Analyst", "Commonwealth Food Network", "Dear Ms Abbott,", [
            "Peter Lang at the Harborview food bank gave me your name. This year I built a demand forecast for him as my final project, and he said you were looking for someone to do similar work for the whole network.",
            "I joined three years of delivery lists, removed 400 repeated lines and showed which two weeks run short every year. The food bank then moved its autumn collection forward. The report is a single page, because the people who use it have no time for more.",
            "I have just graduated in economics and work with spreadsheets and database queries every day. I could show you the project in fifteen minutes, including the mistakes I made first. Would a call next week suit you?"]),
        ("Internal move", "Owen Marsh", "Kitchen team, Quay House", "Events Assistant", "The Quay House Hotel", "Dear Ms Farrell,", [
            "I have worked in our kitchen for two years and would like to apply for the events assistant role. At the last six weddings I was the person who carried messages between the kitchen and the hall, and I enjoyed that part most.",
            "In February I made a one-page timing sheet for large dinners. The chef still uses it, and the main course has left the kitchen on time since then. I also know our menus, allergies and suppliers, which saves questions when a client calls.",
            "The head chef knows about my application, and we have found a fair date for the change. I am taking an evening course in event planning until March. I would like to hear what you expect in the first season."]),
        ("After a gap", "Helen Strand", "Toronto, Ontario", "Library Assistant", "Riverside Public Library", "Dear Mr Bouchard,", [
            "After four years abroad with my family, I am back in Toronto and looking for a role close to people and books. Before we left, I worked six years at the information desk of a language school.",
            "There I helped about 80 students a day, kept 2,000 loan books in order and ran a conversation table each Friday. While we were away I did not stand still: I learned Spanish, volunteered in a school library and catalogued its 900 titles with the children.",
            "Your evening hours and weekend program would fit well, as I am flexible at both times. I would be glad to visit and hear what your readers ask for most. My references from both schools are attached."]),
    ],
    "showcase": [
        ("Standard", "Isla Moreau", "Montreal, Quebec", "Packaging Designer", "North Shore Foods", "Dear Ms Trudel,", [
            "Your new soup range stands beside eleven others on the shelf. I noticed it because of the green, and I missed the name because of the green. I would like to help with the second part.",
            "In seven years I have finished packaging, catalogues and signs for print. For a tea importer I redesigned a 48-page catalogue that was reordered after two months. For a bakery I drew one template for 14 box sizes, which saved cutting waste at the printer.",
            "Three pages of my portfolio are attached, chosen for your products, with the task, the sketch and the result on each page. I would enjoy walking you through them, together with two ideas for the soup label."]),
        ("Career change", "Nadia Rahimi", "Seattle, Washington", "Junior Product Designer", "Trailmark Bags", "Dear Mr Nakamura,", [
            "I have repaired your 2019 backpack eleven times for different customers, always at the same seam. That is how I learned to respect the rest of the bag, and why I am writing to you.",
            "After ten years as a tailor I completed an evening program in product design. My project was a day bag for cyclists: five samples, eight riders, one month of testing. The straps changed three times because the riders were right.",
            "I bring pattern making, material knowledge and about 2,500 fittings with real people. Drawing in 3D is newer to me, but three bags have already gone from file to sample. I would love to show you the seam and what I would do about it."]),
        ("No experience yet", "Lin Carver", "Glasgow, Scotland", "Studio Assistant", "Brightwater Photography", "Dear Ms Munro,", [
            "The enclosed pictures show one choir, 34 singers and a single afternoon. The light is the same on every face, because I measured it again after each group. I would like to learn how you do this at full speed.",
            "I finished my photography certificate this summer. Two days a week I help at a small studio, set up lights and pack the kit by list. My own archive holds 9,000 pictures, all dated and backed up twice, and one local paper has printed four of them.",
            "I know that an assistant carries, cleans and waits, and I like that work when the result is good. I have a driving licence and free weekends. May I bring my best twenty pictures and an extra pair of hands?"]),
        ("Referral", "Jonas Petrov", "Austin, Texas", "Front-End Developer", "Civic Forms Lab", "Dear Mrs Adler,", [
            "Miguel Santos from your research team heard my talk about forms people finish and asked why I had not written to you yet. This letter is my answer.",
            "At Lantern Health I own the booking area. We cut the steps from seven to three, and a third of the phone calls disappeared. The page can be used with the keyboard alone, and 240 checks run before each release, so I sleep well on release days.",
            "Miguel described your benefits form with its 41 fields. I took an evening to map them and believe that 15 could wait for a second page. The sketch is in my portfolio under your name. I would be glad to hear where I am wrong."]),
        ("Internal move", "Yara Haddad", "Print preparation, ground floor", "Junior Art Director", "Atelier Boreal", "Dear Mr Gagnon,", [
            "For three years I have prepared the files you design, so I have seen every one of your ideas from very close. I would like to apply for the junior art director role in your team.",
            "Last autumn, when two designers were ill, I took the Market Hall signs from sketch to print. All 60 were installed on time, and the client asked for the same person for the next floor. I have collected this and four other works in a short portfolio.",
            "My replacement in print preparation could be Emil, who already covers my holidays. I am ready to share both roles for two months. Could I show you the portfolio on Friday after the team meeting?"]),
        ("After a gap", "Paul Reinholt", "Portland, Oregon", "Furniture Designer", "Alder and Ash Workshop", "Dear Ms Quinn,", [
            "An injured hand kept me out of the workshop for eighteen months. It has healed well, and the pause gave me something I never had before: time to draw.",
            "Before the break I designed and built furniture for nine years, including the reading tables in the Lowell library, which are used by 300 people a day. During recovery I drew a chair in 22 versions and learned to make digital models. A friend built version 19, and it carries me as I write this.",
            "I am back at the bench four days a week and ready for five. My portfolio shows the tables after six years of use, scratches included. I would be honoured to have your opinion on the chair."]),
    ],
    "remote": [
        ("Standard", "Clara Jensen", "Tampa, Florida (UTC-5)", "Customer Support Lead (remote)", "Harbor Notes Software", "Dear Mr Whelan,", [
            "Your team answers customers in 14 countries without a shared office. I have worked exactly like this for four years and would like to lead one of your support groups.",
            "At Clearpath Software I solve about 45 tickets a day and guide the weekly written review for nine colleagues in four time zones. I wrote 60 help articles, and repeat questions on those topics fell by half. Handover happens by note, so nobody has to wake up for it.",
            "My home office has a door, a wired connection and a backup line. For this application I have recorded a three-minute tour of how I hand over a difficult case. I am free for a video call on most mornings between 9 and 12 your time."]),
        ("Career change", "Tobias Renner", "Graz, Austria (UTC+1)", "Operations Assistant (remote)", "Velo Parts Online", "Dear Ms Hartmann,", [
            "For seven years I have led a shop that I could not see. My two bike shops are 60 km apart, and one of them always ran without me: with a written plan in the morning and a short note at night.",
            "I now want to do this work fully online. I moved the rota, stock and orders of both shops to shared sheets, answered about 50 online orders a week and completed an 80-hour course in online operations. I know your products from the repair bench.",
            "Working from home is new to me on paper only. I plan my own day, I write before I call, and I notice early when an order goes wrong. A paid test week with your real order list would show you more than this letter."]),
        ("No experience yet", "Zoe Abernathy", "Halifax, Nova Scotia (UTC-4)", "Junior Virtual Assistant", "Bright Desk Services", "Dear Ms Kowalski,", [
            "My whole certificate in office administration took place online: 22 assignments, all on time, with classmates I have met only on a screen. I would now like to begin my working life the same way.",
            "Two local shops already trust me with their inbox. I sort messages before eight, draft replies and keep a list of 240 prices correct. For my film club I plan a monthly evening with 35 people in five cities, including the summary for those who missed it.",
            "I write short messages, ask one question at a time and report each afternoon in three lines. My desk, headset and connection are ready. I would be happy to do a small test task so that you can see how I work."]),
        ("Referral", "Viktor Hale", "Porto, Portugal (UTC+0)", "Remote Project Manager", "Atlas Learning Studio", "Dear Mr Osei,", [
            "Ingrid Vale, who edits for you, told me that your next series needs someone to hold the threads. We finished six online courses together at Meridian Learning, and she knows my Friday notes well.",
            "There I coordinate writers, designers and testers in seven countries. We replaced three status meetings a week with one shared board, and 14 of 15 courses were finished on the planned date. The late one taught me to ask for the hardest chapter first.",
            "Ingrid says your team spans ten hours of time difference. I would suggest two short overlaps a week and written decisions for the rest. I can send you a sample board and a decision log, and I am free for a call on any day after 13:00 UTC."]),
        ("Internal move", "Megan Ito", "Support team, currently hybrid", "Remote Quality Reviewer", "Clearpath Software", "Dear Ms Navarro,", [
            "I would like to apply for the quality reviewer position and to work fully remotely in it. For two years I have spent three days a week at home, and those are the days on which I solve the most tickets.",
            "Since January I have reviewed ten answers a week for new colleagues and sent each person one point to keep and one to change. My team lead tells me that their second-month results improved. I have collected the points in a short guide, which I would like to extend in the new role.",
            "I have discussed the move with my team lead and suggest a trial period of eight weeks with a written summary at the end. My calendar will show when I can be reached. May I send you the guide?"]),
        ("After a gap", "Andrea Colby", "Leeds, England (UTC+0)", "Remote Bookkeeper", "Fable and Crane Accounts", "Dear Mrs Eklund,", [
            "Two years ago we moved to the countryside, and my office was suddenly 90 minutes away. I took time to renovate our house and am now ready to return to bookkeeping, this time from my own desk.",
            "Before the break I kept the books of 16 small clients for seven years, each with its own folder, deadlines and habits. In the last months I renewed my software certificate and worked through two practice sets of accounts entirely online, including the bank matching.",
            "I have a lockable office, a separate work computer and a fast connection. Clients can reach me from 8 to 16 UTC. I would gladly work through a sample month for you, so that you can judge accuracy and speed."]),
    ],
}

EMAILS = {
    "Apply": ("Application: [role title], [your name]", "Dear [name],\nplease find attached my resume and a short letter for the [role title] position, which I saw on [place].\nThe two points that fit best are [skill with proof] and [skill with proof]. I am available from [date].\nIf anything is missing, a short reply is enough and I will send it the same day.\nKind regards,\n[your name], [phone]"),
    "Follow up": ("Question about my application for [role title]", "Dear [name],\non [date] I sent you my application for the [role title] position. I am still very interested and would like to ask how the process continues.\nSince then I have [new certificate, finished project or other news], which may also be useful for [task in the notice].\nThank you for a short update when it suits you.\nKind regards,\n[your name]"),
    "Thank you": ("Thank you for our talk on [day]", "Dear [name],\nthank you for the open conversation today. I understood that the first months are mostly about [main task], and I liked how your team handles [detail from the talk].\nYou asked about [question]. A good example came to my mind later: [two sentences].\nI look forward to hearing from you.\nKind regards,\n[your name]"),
    "Accept": ("[Role title]: yes, with pleasure", "Dear [name],\nthank you for your offer. I accept the position of [role title] and will start on [date], as agreed.\nPlease send the contract to this address. I will bring [papers they asked for] on the first day.\nIs there anything I should read or prepare before then?\nKind regards,\n[your name]"),
    "Decline": ("[Role title]: my decision", "Dear [name],\nthank you for your offer and for the time your team has given me. After careful thought I have decided on another path, because [one honest, friendly reason].\nI enjoyed learning about [detail] and hope that our ways cross again.\nI wish you and the team all the best.\nKind regards,\n[your name]"),
    "Ask for a date": ("[Role title]: a time for our talk", "Dear [name],\nthank you for the invitation. I would be happy to come.\nThese times suit me well: [day, time], [day, time] or [day, time]. If another day is easier for you, please tell me and I will try to arrange it.\nCould you also tell me who will be there and about how long we should plan?\nKind regards,\n[your name]"),
    "Networking": ("A short question about [field]", "Hello [name],\nI found you through [person, article or event]. I am [your situation in half a sentence] and would like to understand how [topic] works in practice.\nWould you have 15 minutes for a call in the next two weeks? I have three questions ready and will keep to the time.\nIf it does not suit you, I fully understand.\nKind regards,\n[your name]"),
    "Reference": ("May I name you as a reference?", "Dear [name],\nI am applying for a position as [role title] and would like to name you as a reference, because we worked together on [project].\nThe firm may ask about [two topics]. I have attached my resume and the notice, so you know the background.\nIs that all right for you, and which phone number should I give?\nThank you and kind regards,\n[your name]"),
}

# One more email per pack, for the situation its buyer meets most.
EXTRA_EMAIL = {
    "professional": ("Raise the subject of pay", "[Role title]: one point before I sign", "Dear [name],\nthank you for the offer; the role and the team convince me. Before I sign, I would like to talk about the salary.\nBased on [years or result] and the range I see for this work in [region], I had expected [amount or range]. Is there room to come closer to that, or to agree on a review after [number] months?\nI am free for a short call on [day].\nKind regards,\n[your name]"),
    "builder": ("Ask for a trial day", "[Role title]: could I come for a trial day?", "Dear [name],\nmy resume shows a [new start or first job], so I would like to offer you something better than words: a trial day in your team.\nI could come on [day] or [day] and would like to try [task]. Afterwards you will know how I work, and I will know if I can help.\nWhat do you think?\nKind regards,\n[your name]"),
    "showcase": ("Send a portfolio", "Three works that fit [firm or project]", "Dear [name],\nI have chosen three works that are close to what you do: [work one] for the [reason], [work two] for the [reason] and [work three] for the [reason].\nEach page shows the task, my part and the result. The file is [size] and opens on any device.\nI would be glad to explain the choices in a short talk.\nKind regards,\n[your name]"),
    "remote": ("Explain a time difference", "Working hours for the [role title] position", "Dear [name],\nI live in [city], which is [number] hours [ahead of or behind] your office. I would like to say early how I would handle this.\nMy fixed hours would be [time] to [time] your time, so we share [number] hours each day. Outside them I answer [how], and I hand open points over in writing.\nIs there a fixed meeting I should plan for?\nKind regards,\n[your name]"),
    "general": ("Say that a date must move", "New time for our talk on [day]", "Dear [name],\nI am sorry, but I cannot come on [day] at [time] because of [short reason].\nI remain very interested in the position. Would [day, time] or [day, time] be possible instead? A phone call would also work for me.\nThank you for your understanding.\nKind regards,\n[your name]"),
}

# The empty letters: the same six situations with a hint in every bracket.
BLANKS = {
    "Standard": ["[Start with their need: name the task from the notice that matters most and say in one line that you do this today.]",
                 "[Two results with numbers or names. Example: I moved invoice checks forward by a week.]",
                 "[Why this firm, in one honest detail. Then offer a talk and say when you can be reached.]"],
    "Career change": ["[What you did until now, in one sentence that already shows a skill they need. Then name the course or practice that prepared your change.]",
                      "[Two situations from the old work that prove the new skills. Name the skill, then the short story.]",
                      "[Why the change is well thought through, and a small first step you offer, such as a trial day.]"],
    "No experience yet": ["[How you know the firm or why this work interests you. Say openly that it is your first position.]",
                          "[Practice from school, clubs, family or side work: how many people, how often, what you were trusted with.]",
                          "[Two habits that make a beginner easy to work with, and the days on which you are free.]"],
    "Referral": ["[Name of the person, how you know each other and why they thought of you. Ask them first.]",
                 "[One result that supports what the person said about you.]",
                 "[Pick up a detail the person told you about the team and offer a date for a call.]"],
    "Internal move": ["[Your present team, how long you have been there and the position you apply for.]",
                      "[Something you already improved here, with the date and the effect. People can check it, so be exact.]",
                      "[That your manager knows, how the handover could work and when you could start.]"],
    "After a gap": ["[Name the break in one calm sentence, without details nobody needs. Then say what you did before it.]",
                    "[Skills from before the break, and what you kept up or learned during it.]",
                    "[That the reason for the break is settled and which hours you can work.]"],
}


def body_words(letter):
    return sum(len(p.split()) for p in letter[6])


def problems():
    out = []
    for profile, letters in LETTERS.items():
        if [letter[0] for letter in letters] != KINDS:
            out.append(f"{profile}: letter kinds")
        out += [f"{profile}: {letter[0]} is short" for letter in letters if body_words(letter) < 90]
    return out
