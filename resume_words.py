"""resume_words.py — word bank for 10 job families (T2-C-2): 3 summary lines, 12 result bullets and skills each.

General, true-to-life wording. Every [bracket] is a fact only the buyer knows: nothing here claims a result for him.
No line promises a job or an interview.
"""

FAMILIES = {
    "office": {
        "title": "Office and administration",
        "summaries": [
            "Organised office assistant with [number] years of experience in filing, scheduling and front-desk work. Known for calm phone manners and tidy records.",
            "Administrator who keeps calendars, supplies and paperwork in order for a team of [number]. Comfortable with [main software] and with last-minute changes.",
            "Detail-minded office worker who turns a full inbox into a short list of next steps. Looking to support a busy team at [type of company]."],
        "bullets": [
            "Managed the calendars of [number] people and settled double bookings before they reached a client.",
            "Answered about [number] calls a day and passed each one to the right person with a short note.",
            "Built a shared folder system for [number] files, so colleagues stopped asking where documents were.",
            "Prepared agendas and minutes for [weekly or monthly] meetings and followed up on open points.",
            "Ordered supplies for [number] desks and compared [number] suppliers before each larger order.",
            "Welcomed about [number] visitors a week and prepared badges and rooms ahead of time.",
            "Checked [number] invoices a month against orders and sent questions back before the due date.",
            "Wrote a one-page guide for [task], which new colleagues now follow in their first week.",
            "Entered [number] records a day into [system] and corrected older entries on quiet afternoons.",
            "Booked travel for [number] trips a year and kept every receipt with its trip.",
            "Moved [type of paper form] to a shared online form and removed [number] steps from the process.",
            "Covered the front desk alone during [event or season] and kept waiting visitors informed."],
        "skills": ["Calendar management", "Phone and front desk", "Filing and records", "Minutes and agendas", "Data entry",
                   "Travel booking", "Supplies and orders", "Letters and email", "Spreadsheets", "Confidential papers"]},
    "service": {
        "title": "Customer service",
        "summaries": [
            "Patient customer service worker with [number] years on phone, chat and email. Listens first, explains in plain words and writes clear notes.",
            "Support agent used to [number] contacts a day who stays friendly on the last one. Good at finding the real question behind a complaint.",
            "Customer-minded team member who enjoys turning a problem into a solved ticket. Brings experience from [industry]."],
        "bullets": [
            "Handled about [number] customer contacts a day by [phone, chat, email] and logged each one in [system].",
            "Solved [share] of questions in the first contact by checking the order history before calling back.",
            "Calmed upset callers by repeating the problem in their words and naming the next step.",
            "Wrote [number] ready answers for common questions, which the whole team now uses.",
            "Reported [number] repeating product faults to the [team] with dates and examples.",
            "Trained [number] new agents on the phone system and sat beside them on their first shifts.",
            "Kept follow-up promises by working from a dated call-back list every morning.",
            "Processed returns and exchanges for [number] orders a week and explained the rules politely.",
            "Brought the average answer time from [old] down to [new] by sorting messages by topic.",
            "Helped customers with [language] when a colleague could not, about [number] times a month.",
            "Collected customer comments in a weekly note that managers read on Mondays.",
            "Worked [evening or weekend] shifts and handed open cases over in writing."],
        "skills": ["Active listening", "Phone, chat and email", "Ticket systems", "Complaint handling", "Order lookup",
                   "Clear writing", "Returns and exchanges", "Product knowledge", "Patience under pressure", "Shift handover"]},
    "retail": {
        "title": "Retail and shop floor",
        "summaries": [
            "Friendly sales assistant with [number] years on the shop floor, at the till and in the stockroom. Notices who needs help and who prefers to look around.",
            "Reliable shop worker who opens on time, closes with a balanced till and keeps displays full in between.",
            "Retail team member with a good eye for display and stock. Ready for more responsibility at [type of shop]."],
        "bullets": [
            "Served about [number] customers a shift and kept the queue moving at busy hours.",
            "Balanced the till at closing on [number] shifts a week with differences noted and explained.",
            "Restocked [number] shelves each morning before opening and rotated goods by date.",
            "Changed the window display every [number] weeks and tracked which one brought questions.",
            "Counted stock for [department] every [period] and found the reason for missing items.",
            "Explained [product type] in simple words, so customers could choose without pressure.",
            "Trained [number] seasonal helpers on the till, returns and opening tasks.",
            "Unpacked and priced deliveries of about [number] boxes a week.",
            "Handled returns fairly and kept regular customers coming back to the shop.",
            "Opened or closed the shop [number] times a week, including alarm and cash tasks.",
            "Prepared [number] click-and-collect orders a day, ready before the promised time.",
            "Kept fitting rooms and aisles clear, which made the shop easier to walk through."],
        "skills": ["Till and card payments", "Stock counts", "Visual display", "Product advice", "Opening and closing",
                   "Returns", "Price labels", "Deliveries", "Click and collect", "Team shifts"]},
    "warehouse": {
        "title": "Warehouse and delivery",
        "summaries": [
            "Safe and steady warehouse worker with [number] years of picking, packing and loading. Holds [licence or certificate].",
            "Warehouse team member used to early shifts, scanners and full lorries. Keeps the aisle clean and the count right.",
            "Hands-on worker who learns new routes and systems quickly. Looking for a [day or night] role in [area]."],
        "bullets": [
            "Picked about [number] order lines a shift with a hand scanner and checked labels twice.",
            "Packed fragile goods so that returns for damage stayed at [number] a month.",
            "Loaded [number] vehicles a day in delivery order, which saved time at each stop.",
            "Drove a [type of truck] for [number] years and did the safety check before every shift.",
            "Counted [number] storage places a week and corrected the system the same day.",
            "Unloaded incoming goods and reported missing or broken items with photos.",
            "Moved fast-selling goods closer to the packing table and cut walking on each order.",
            "Showed [number] new colleagues how to lift, stack and wrap safely.",
            "Kept walkways and exits clear and reported [number] hazards before anyone was hurt.",
            "Delivered [number] parcels a day on time slots agreed with customers.",
            "Prepared shipping papers for [region] and noticed missing details before pick-up.",
            "Worked [number] peak seasons with changing shifts and full attendance."],
        "skills": ["Picking and packing", "Hand scanner", "Stock counts", "Loading plans", "Forklift [licence class]",
                   "Safe lifting", "Goods in and out", "Shipping papers", "Route planning", "Early and late shifts"]},
    "it": {
        "title": "IT support",
        "summaries": [
            "IT support technician with [number] years of helping people who just want their computer to work. Explains without jargon and writes useful notes.",
            "Help desk worker for [number] users across [number] sites. Solves the common problems fast and passes on the rare ones with good details.",
            "Career starter in IT with a [certificate] and hands-on practice in [area]. Enjoys finding the cause, not only the quick fix."],
        "bullets": [
            "Closed about [number] tickets a week for [number] users by phone, remote session and at the desk.",
            "Set up [number] laptops a month from one checklist, ready on each new colleague's first day.",
            "Wrote [number] short how-to pages for repeated questions such as printers and passwords.",
            "Found the cause of [repeating fault] and removed it instead of restarting each week.",
            "Kept a list of [number] devices with owner, age and warranty date.",
            "Reset access for joiners and leavers on the same day, following the security checklist.",
            "Helped move [number] users to [new system] with small training groups.",
            "Checked backups every [period] and practised restoring a file, not only saving it.",
            "Passed difficult cases to the second line with steps tried, pictures and times.",
            "Replaced [number] ageing machines within the planned dates.",
            "Explained safe email habits to [number] colleagues in short talks.",
            "Answered urgent calls first by agreeing on three clear priority levels."],
        "skills": ["Ticket handling", "Remote support", "Laptop setup", "User accounts", "Printers and networks",
                   "How-to writing", "Device lists", "Backup checks", "Safe email habits", "Explaining without jargon"]},
    "marketing": {
        "title": "Marketing and content",
        "summaries": [
            "Marketing assistant who plans, writes and measures small campaigns. Has run [channel] for [type of company] for [number] years.",
            "Content writer with a calm, clear style and a habit of checking what readers really open.",
            "Organised marketing worker who keeps the calendar, the pictures and the deadlines in one place."],
        "bullets": [
            "Planned and posted [number] pieces a week for [channels] from one shared calendar.",
            "Wrote a monthly newsletter for [number] readers and tested two subject lines each time.",
            "Raised the open rate from [old] to [new] in [period] by shortening the first line.",
            "Prepared pictures and text for [number] product launches together with sales and design.",
            "Kept a simple report of visits, clicks and enquiries for the [weekly] meeting.",
            "Interviewed [number] customers and turned their words into website text.",
            "Organised a stand at [event] with [number] visitors, from booking to follow-up.",
            "Worked with [number] outside partners on time and within the agreed budget.",
            "Updated [number] old web pages so that they answered the questions people type.",
            "Built a picture library with clear names, so nobody searched twice.",
            "Checked every text for spelling, facts and permission before it went out.",
            "Compared [number] adverts in a small test and stopped the weaker ones early."],
        "skills": ["Content calendar", "Copywriting", "Newsletters", "Web page updates", "Simple reports",
                   "Event support", "Picture editing", "Customer interviews", "Proofreading", "Campaign planning"]},
    "accounting": {
        "title": "Accounting and bookkeeping",
        "summaries": [
            "Careful bookkeeper with [number] years of posting, matching and month-end work. Likes a clean ledger and a clear question.",
            "Accounts assistant used to [number] invoices a month and firm deadlines. Works in [software] and in spreadsheets.",
            "Finance team member who explains numbers in plain words to people outside the team."],
        "bullets": [
            "Posted about [number] supplier invoices a month and matched them to orders.",
            "Matched bank statements every [day or week] and cleared open items before month end.",
            "Prepared the month-end file for the accountant within [number] working days.",
            "Sent friendly payment reminders and kept the overdue list under [number] customers.",
            "Checked expense claims from [number] colleagues against the company rules.",
            "Built a spreadsheet that shows open invoices by age and updates from one list.",
            "Found and corrected [number] double entries during a yearly check.",
            "Prepared documents for the yearly audit, so every request was answered in [number] days.",
            "Set up [number] new suppliers with complete papers before the first payment.",
            "Explained cost reports to [number] team leaders each month in a short call.",
            "Wrote the steps of the monthly closing down, so a colleague could cover holidays.",
            "Kept records for [number] small clients with separate folders and deadlines."],
        "skills": ["Accounts payable", "Accounts receivable", "Bank matching", "Month-end closing", "Spreadsheets",
                   "Expense checks", "Audit files", "Supplier records", "Payment reminders", "Accuracy"]},
    "teaching": {
        "title": "Teaching and training",
        "summaries": [
            "Teacher of [subject] for [age group] with [number] years in the classroom. Plans clear lessons and notices who has gone quiet.",
            "Teaching assistant who supports small groups, prepares material and keeps routines calm.",
            "Trainer who turns complicated topics into short steps with practice after each one."],
        "bullets": [
            "Planned and taught [number] lessons a week in [subject] for groups of up to [number].",
            "Prepared three levels of each worksheet, so every learner could start alone.",
            "Met [number] parents a term with examples of their child's work, not only marks.",
            "Ran a weekly reading group for [number] learners and noted progress after each meeting.",
            "Built a bank of [number] short exercises that colleagues also use.",
            "Supported [number] learners with extra needs together with specialists and family.",
            "Organised a trip or project for [number] learners, including safety and permission forms.",
            "Marked work within [number] days with one strength and one next step on each page.",
            "Introduced a calm start routine that gave [number] more minutes of learning a lesson.",
            "Used [online tool] for homework and helped families who were new to it.",
            "Covered classes at short notice from a ready folder of lessons.",
            "Guided [number] student teachers with weekly talks and shared planning."],
        "skills": ["Lesson planning", "Small groups", "Classroom routines", "Clear feedback", "Parent meetings",
                   "Worksheets at three levels", "Online homework", "Record keeping", "Projects and trips", "Team teaching"]},
    "care": {
        "title": "Care and support work",
        "summaries": [
            "Kind and dependable care worker with [number] years in [home care, residential care]. Respects each person's own way of doing things.",
            "Support worker who writes clear daily notes and speaks up early when something changes.",
            "Caring team member with [certificate] and experience of early, late and weekend shifts."],
        "bullets": [
            "Supported [number] people a shift with washing, dressing, meals and moving around.",
            "Wrote daily notes that the next shift could read in two minutes.",
            "Noticed small changes in appetite or mood and told the nurse the same day.",
            "Planned walks and activities with [number] residents around what they enjoy.",
            "Used lifting aids safely and helped [number] new colleagues practise.",
            "Kept regular contact with families and answered questions calmly.",
            "Prepared meals that followed each person's written plan and personal taste.",
            "Went with people to appointments and brought back clear information.",
            "Kept rooms clean and safe and reported worn equipment before it failed.",
            "Covered [number] extra shifts in [season] so that familiar faces stayed.",
            "Learned [number] life stories, which made conversations and care more personal.",
            "Followed hygiene rules at every visit and refilled supplies before they ran out."],
        "skills": ["Personal care", "Daily notes", "Safe moving", "Meal support", "Activities",
                   "Family contact", "Hygiene rules", "Calm communication", "Shift handover", "First aid [level]"]},
    "hospitality": {
        "title": "Hotels, restaurants and events",
        "summaries": [
            "Cheerful hospitality worker with [number] years in [restaurant, hotel, events]. Remembers names, orders and allergies.",
            "Waiter used to [number] tables on a full evening who still notices an empty glass.",
            "Hotel team member who solves small problems before the guest has to ask."],
        "bullets": [
            "Served [number] tables a shift and passed special wishes clearly to the kitchen.",
            "Checked in about [number] guests a day and answered questions about the area.",
            "Kept the allergy list at hand and checked each dish before it left the kitchen.",
            "Set up rooms for events of up to [number] guests from one written plan.",
            "Prepared [number] covers before opening, so service started on time.",
            "Trained [number] new team members on menu, till and table order.",
            "Answered guest reviews politely and passed useful points to the team.",
            "Counted bar and kitchen stock every [period] and ordered before items ran out.",
            "Turned [number] hotel rooms a shift to the house checklist.",
            "Solved booking mix-ups on the spot with a fair choice for the guest.",
            "Closed the till and the kitchen by checklist [number] nights a week.",
            "Worked weekends and holidays and swapped shifts fairly within the team."],
        "skills": ["Table service", "Check-in and check-out", "Allergy awareness", "Event setup", "Till and closing",
                   "Menu knowledge", "Stock and orders", "Guest questions", "Food hygiene", "Busy shifts"]},
}

ACTION_WORDS = {
    "You organised": ["arranged", "booked", "coordinated", "ordered", "planned", "prepared", "scheduled", "sorted"],
    "You improved": ["corrected", "cut", "rebuilt", "renewed", "shortened", "simplified", "tidied", "updated"],
    "You helped people": ["advised", "answered", "coached", "explained", "guided", "listened", "supported", "trained"],
    "You made something": ["built", "created", "designed", "drafted", "produced", "set up", "started", "wrote"],
    "You checked": ["compared", "counted", "found", "measured", "noticed", "reviewed", "tested", "tracked"],
    "You led": ["agreed", "chose", "decided", "led", "managed", "opened", "presented", "settled"],
}


def problems():
    """[] when every family is complete (used by the tests)."""
    out = []
    for key, family in FAMILIES.items():
        if len(family["summaries"]) != 3 or len(set(family["bullets"])) != 12 or len(set(family["skills"])) < 10:
            out.append(key)
    return out
