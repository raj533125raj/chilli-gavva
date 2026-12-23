"""T1-C-1: what each spreadsheet topic needs - categories, status words, believable example rows, two questions.

pick(spec) finds the topic from the title, tab and column names; an unknown topic gets the general preset.
All names are invented and neutral. Example numbers live only in the Example tab and in pictures, never in working tabs.
"""
from __future__ import annotations

import re

# Words for a menu when the draft gives none. (pattern on the column name, words)
COMMON_LISTS = [
    (r'billing cycle|\bcycle\b|frequency|how often|repeat', ['Monthly', 'Quarterly', 'Yearly', 'Weekly', 'One time']),
    (r'priority|urgency', ['High', 'Medium', 'Low']),
    (r'decision', ['Keep', 'Cancel', 'Decide later']),
    (r'method|contacted by|channel', ['Email', 'Phone', 'Message', 'In person']),
    (r'^(?:paid|pay) from', ['First pay day', 'Second pay day', 'Savings', 'Card']),
    (r'paid with|payment method|account', ['Bank account', 'Card', 'Cash', 'Transfer']),
    (r'paid by|partner|who|owner|person|assigned|member', ['Me', 'Partner', 'Shared']),
    (r'condition', ['New', 'Good', 'Fair', 'Needs repair']),
    (r'season', ['Spring', 'Summer', 'Autumn', 'Winter']),
]
GENERAL_STATUS = (['Not started', 'In progress', 'Waiting', 'Done'], 'Done')
NOTES = ['Checked twice', 'Ask about this next week', '', 'Saved the email', '', 'Looks right', 'Follow up on Friday', '',
         'Paper copy in folder', '', 'Moved from last month', '', 'Better than planned', '']

PEOPLE = ['Asha Vale', 'Noel Hart', 'Mira Stone', 'Theo Lane', 'Ines Park', 'Ravi Moss', 'Lena Frost', 'Omar Field', 'Tara Wells',
          'Jonas Reed', 'Nina Brook', 'Sam Ford', 'Elif Dale', 'Marco Hill']
CLIENTS = ['Maple Studio', 'Harbor Lane Co', 'Bright Fern', 'Oak and Ivory', 'Lantern Works', 'Quiet River', 'Copper Field',
           'North Meadow', 'Paper Crane Co', 'Sunny Row', 'Blue Door Group', 'Willow Bay', 'Stone Arch', 'Green Harbor']
SHOPS = ['Corner Market', 'Hill Street Store', 'City Hardware', 'Green Basket', 'Paper Corner', 'Lakeside Shop', 'Main Road Stall']

# Topic: words that find it, categories, statuses + the word that means finished, example words, number ranges, questions.
PRESETS = {
    'debt': dict(keys='debt debts payoff snowball avalanche loan loans creditor', categories=['Card', 'Car loan', 'Student loan', 'Family loan', 'Store credit'],
                 status=(['Open', 'Paused', 'Paid off'], 'Paid off'),
                 words={r'^card$|credit card': ['Blue card', 'Store card', 'Travel card', 'Green card', 'Family card', 'Fuel card', 'Shop card', 'Red card', 'Bank card'], r'debt|loan|creditor|account': ['Blue card', 'Car loan', 'Student loan', 'Store card', 'Family loan', 'Sofa plan', 'Laptop plan', 'Dentist bill', 'Phone plan'],
                        r'note': ['Paid from salary', 'Extra from side job', '', 'Autopay is on', '', 'Called the lender']},
                 ranges=[(r'minimum', 25, 120), (r'payment|paid', 40, 320), (r'balance|owed|amount', 450, 6200), (r'rate|apr|interest', 4, 24)],
                 questions=[('How much is still left to pay?', 'left'), ('Which debt got the most payments?', 'top')]),
    'books': dict(keys='bookkeeping books ledger bookkeeper trader traders supplier result', categories=['Product sales', 'Services', 'Materials', 'Packaging', 'Shipping', 'Tools', 'Rent', 'Marketing', 'Phone and internet', 'Bank fees'],
                  status=(['Draft', 'Sent', 'Part paid', 'Paid', 'Cancelled'], 'Paid'),
                  words={r'invoice': [f'INV-{n}' for n in range(101, 115)], r'supplier|vendor': ['Lakeside Shop', 'Paper Corner', 'City Hardware', 'Parcel desk', 'Old Town Print']},
                  ranges=[(r'income|sale', 120, 900), (r'amount|total|cost|expense', 12, 240)],
                  questions=[('How much is left this month?', 'left_month'), ('How much money is still open?', 'open')]),
    'invoices': dict(keys='invoice invoices overdue billing follow-up client payments receivable', categories=['Design', 'Writing', 'Consulting', 'Support', 'Training'],
                     status=(['Draft', 'Sent', 'Part paid', 'Paid', 'Cancelled'], 'Paid'),
                     words={r'invoice': [f'INV-{n}' for n in range(101, 115)], r'client|customer': CLIENTS[:7],
                            r'next step|action': ['Send a friendly reminder', 'Call the office', 'Ask for a payment date', 'Resend the invoice'],
                            r'project|service|item': ['Logo refresh', 'Monthly articles', 'Site update', 'Team workshop']},
                     ranges=[(r'amount|total|invoiced|paid', 180, 1450)],
                     questions=[('How much money are clients still holding?', 'open'), ('How many invoices are late today?', 'overdue')]),
    'orders': dict(keys='order orders inventory stock restock customer handmade supplier', categories=['Candles', 'Prints', 'Bags', 'Mugs', 'Gift sets'],
                   status=(['New', 'Packing', 'Shipped', 'Delivered', 'Returned'], 'Delivered'),
                   words={r'^order$|order (?:no|id|number)': [f'ORD-{n}' for n in range(201, 215)], r'customer|buyer|client': PEOPLE,
                          r'item|product': ['Cedar candle', 'Fern print', 'Canvas tote', 'Speckled mug', 'Linen pouch', 'Gift box'],
                          r'supplier': ['Lakeside Shop', 'Paper Corner', 'City Hardware']},
                   ranges=[(r'reorder|minimum', 6, 12), (r'stock', 8, 45), (r'quantity|qty|units', 1, 12), (r'cost|fee|shipping', 3, 28), (r'price|sale|amount|total', 14, 95)],
                   questions=[('How many items must I buy again?', 'low'), ('How many orders are still open?', 'open_count')]),
    'student': dict(keys='college textbook textbooks student students semester course tuition campus university', categories=['Textbooks', 'Course fees', 'Supplies', 'Food', 'Transport', 'Housing'],
                    status=(['To buy', 'Ordered', 'Have it', 'Sold or returned'], 'Have it'),
                    words={r'book|title': ['Intro to Statistics', 'World History', 'Basic Biology', 'Modern Essays', 'Micro Economics', 'Lab Manual'],
                           r'course|class|subject': ['STAT 101', 'HIST 120', 'BIO 110', 'ENG 105', 'ECON 101'], r'store|seller|where': SHOPS,
                           r'item|expense|description': ['Used textbook', 'Lab goggles', 'Bus pass', 'Notebooks', 'Printing', 'Lunch plan']},
                    ranges=[(r'amount|cost|price|spent|actual', 8, 140), (r'budget|planned', 60, 300)],
                    questions=[('Where does most of my money go?', 'top'), ('How much did I spend this month?', 'month')]),
    'home': dict(keys='maintenance repair repairs home house household filter appliance chores contractor', categories=['Heating', 'Plumbing', 'Garden', 'Kitchen', 'Roof', 'Cleaning', 'Safety'],
                 status=(['Planned', 'Booked', 'In progress', 'Done'], 'Done'),
                 words={r'task|job|item|repair|work': ['Change air filter', 'Clean gutters', 'Test smoke alarm', 'Service boiler', 'Seal windows', 'Fix kitchen tap', 'Trim hedge', 'Check roof tiles'],
                        r'contractor|company|provider|who|vendor': ['Hill Street Plumbing', 'North Roof Team', 'Myself', 'Green Garden Help'], r'room|area|location': ['Kitchen', 'Bathroom', 'Garden', 'Hallway', 'Roof']},
                 ranges=[(r'amount|cost|price|spent|actual|estimate|budget|planned', 15, 380)],
                 questions=[('How many jobs are late?', 'overdue'), ('Which part of the house costs the most?', 'top')]),
    'pets': dict(keys='pet pets dog cat vet animal grooming', categories=['Food', 'Vet visits', 'Grooming', 'Toys', 'Insurance', 'Boarding'],
                 status=(['Planned', 'Booked', 'Done'], 'Done'),
                 words={r'^pet|pet name|animal': ['Biscuit', 'Pepper', 'Mochi'], r'item|expense|description|service|visit': ['Dry food bag', 'Yearly check-up', 'Nail trim', 'Rope toy', 'Flea comb', 'Weekend boarding'],
                        r'store|vet|provider|where|shop': ['Lakeside Vet', 'Green Basket', 'Happy Paws Corner']},
                 ranges=[(r'amount|cost|price|spent|actual', 9, 160), (r'budget|planned', 40, 220), (r'weight', 4, 24)],
                 questions=[('What did each kind of pet cost add up to?', 'top'), ('How much did my pets cost this month?', 'month')]),
    'subscriptions': dict(keys='subscription subscriptions renewal renewals tools streaming cancel membership recurring', categories=['Work tools', 'Storage', 'Music and video', 'Learning', 'News', 'Fitness'],
                          status=(['Active', 'Trial', 'To cancel', 'Cancelled'], 'Cancelled'),
                          words={r'tool|service|subscription|app|name': ['Cloud storage', 'Design tool', 'Music plan', 'Mail tool', 'Video calls', 'Notes app', 'Online course', 'News site'],
                                 r'plan': ['Basic', 'Standard', 'Team', 'Student'], r'reason': ['Not used', 'Too costly', 'Useful every day']},
                          ranges=[(r'amount|cost|price|fee', 4, 48)],
                          questions=[('How many renewals come up soon?', 'soon'), ('What do all subscriptions cost in a year?', 'per_year')]),
    'vendors': dict(keys='event vendor vendors wedding venue catering party guest', categories=['Venue', 'Food', 'Music', 'Flowers', 'Photos', 'Transport', 'Clothes', 'Paper goods'],
                    status=(['Asked', 'Quoted', 'Booked', 'Paid', 'Declined'], 'Paid'),
                    words={r'vendor|supplier|company': ['Garden Hall', 'Silver Spoon Food', 'Four Strings', 'Wild Petal', 'North Light Photos', 'City Cars'],
                           r'service|item|task': ['Hall hire', 'Dinner', 'Evening music', 'Table flowers', 'Photo day', 'Guest bus'], r'contact': ['Ask for Lena', 'Email first', 'Call after noon'],
                           r'guest|name': PEOPLE},
                    ranges=[(r'deposit', 80, 400), (r'planned|budget|quote|amount|cost|price|paid|due', 150, 2400)],
                    questions=[('How many payments are due soon?', 'soon'), ('Which part of the event costs the most?', 'top')]),
    'software': dict(keys='revenue mrr saas churn subscriber subscribers founder founders software plans', categories=['Starter plan', 'Team plan', 'Yearly plan', 'Setup work', 'Hosting', 'Tools'],
                     status=(['Trial', 'Active', 'Past due', 'Left'], 'Left'),
                     words={r'customer|account|client|company': CLIENTS, r'plan|product': ['Starter', 'Team', 'Yearly'], r'item|expense|description|source': ['Server bill', 'Mail tool', 'Plan sales', 'Support desk']},
                     ranges=[(r'new|users|customers|count|churned', 1, 24), (r'amount|revenue|mrr|income|cost|expense|price', 20, 900)],
                     questions=[('How much came in this month?', 'month'), ('Which plan or cost group is the biggest?', 'top')]),
    'music': dict(keys='musician music gear instrument instruments band studio gig rehearsal', categories=['Guitars', 'Keys', 'Microphones', 'Cables', 'Drums', 'Cases'],
                  status=(['In use', 'Lent out', 'In repair', 'Sold'], 'Sold'),
                  words={r'item|gear|instrument|equipment': ['Acoustic guitar', 'Stage piano', 'Vocal microphone', 'Pedal board', 'Snare drum', 'Audio interface'], r'brand|maker|model': ['Home model', 'Stage model', 'Studio model'],
                         r'serial': [f'SN-{n}' for n in range(3101, 3115)], r'location|where|room': ['Studio shelf', 'Van', 'Home', 'Practice room'], r'venue|gig|event': ['Harbor Cafe', 'Town Hall', 'Open stage']},
                  ranges=[(r'value|price|cost|amount|paid|fee', 25, 940)],
                  questions=[('What is all my gear worth?', 'year'), ('Which gear group is the biggest?', 'top')]),
    'rent': dict(keys='rent utilities utility roommate roommates apartment electricity shared split tenant couples', categories=['Rent', 'Electricity', 'Water', 'Internet', 'Gas', 'Groceries', 'Cleaning'],
                 status=(['To pay', 'Part paid', 'Paid'], 'Paid'),
                 words={r'bill|item|expense|utility|description': ['Rent', 'Electricity', 'Water', 'Internet', 'Gas', 'Cleaning supplies'], r'goal': ['Summer trip', 'New sofa', 'Moving boxes'],
                        r'roommate|person|paid by|who|name|tenant': ['Person 1', 'Person 2', 'Person 3']},
                 lists={r'roommate|person|paid by|who|tenant|partner': ['Person 1', 'Person 2', 'Person 3']},
                 ranges=[(r'saved', 60, 400), (r'target', 500, 1500), (r'amount|cost|share|total|paid', 18, 640)],
                 questions=[('How much is not paid yet?', 'open'), ('Which bill is the biggest one?', 'top')]),
    'shop': dict(keys='etsy shop seller profit fees marketplace sales products material', categories=['Candles', 'Prints', 'Bags', 'Mugs', 'Gift sets'],
                 status=(['New', 'Packing', 'Shipped', 'Delivered', 'Returned'], 'Delivered'),
                 words={r'product|item': ['Cedar candle', 'Fern print', 'Canvas tote', 'Speckled mug', 'Linen pouch', 'Gift box'], r'customer|buyer': PEOPLE, r'^order$': [f'ORD-{n}' for n in range(201, 215)]},
                 ranges=[(r'fee', 1, 6), (r'shipping|material', 3, 12), (r'cost|expense', 4, 40), (r'price|sale|amount|total', 16, 90), (r'quantity|qty', 1, 4)],
                 questions=[('How much is really left after fees and costs?', 'left'), ('Which month was the best one?', 'best')]),
    'budget': dict(keys='budget monthly family household spending bills income groceries irregular savings', categories=['Groceries', 'Housing', 'Phone and internet', 'Insurance', 'Transport', 'Eating out', 'Health', 'Kids', 'Fun', 'Clothes', 'Gifts'],
                   status=(['To pay', 'Paid'], 'Paid'),
                   words={r'bill': ['Rent', 'Electricity', 'Internet', 'Phone', 'Water', 'Insurance'], r'source|client|from': ['Salary', 'Side project', 'Weekend shift', 'Maple Studio'],
                          r'item|expense|description|what': ['Weekly groceries', 'Bus card', 'School shoes', 'Birthday gift', 'Cinema', 'Lunch', 'Medicine', 'Winter coat'], r'goal|fund|jar': ['Winter holidays', 'Birthday gifts', 'New bike', 'Rainy day', 'Garden bench', 'Summer trip', 'Car repair', 'New laptop', 'School fees']},
                   ranges=[(r'income|received', 420, 1900), (r'target', 600, 2400), (r'saved|set aside|added|deposit', 40, 300), (r'planned|budget', 60, 450), (r'amount|actual|spent|cost|total', 9, 260)],
                   questions=[('How much is left this month?', 'left_month'), ('Where does most of the money go?', 'top')]),
    'expenses': dict(keys='expense expenses receipt receipts tax yearly documents records', categories=['Office supplies', 'Travel', 'Phone and internet', 'Software', 'Training', 'Postage', 'Bank fees'],
                     status=(['Missing', 'Asked for it', 'Filed'], 'Filed'),
                     words={r'item|expense|description': ['Printer paper', 'Train ticket', 'Phone bill', 'Design tool', 'Online course', 'Parcel labels', 'Desk lamp'], r'document': ['Bank statements', 'Receipts folder', 'Invoices sent', 'Rent contract', 'Phone bills'], r'store|vendor|shop': SHOPS},
                     ranges=[(r'amount|cost|total|price', 6, 210)],
                     questions=[('Which category costs the most?', 'top'), ('How much did I spend this month?', 'month')]),
    'set_aside': dict(keys='set-aside aside self-employed pot freelancer contractor payment payments', categories=['Design', 'Writing', 'Consulting', 'Teaching'],
                      status=(['Waiting', 'Received'], 'Received'),
                      words={r'client|customer|source': CLIENTS[:6], r'^payment$': [f'Payment {n}' for n in range(1, 15)]},
                      ranges=[(r'set aside|aside|moved', 40, 320), (r'amount|received|payment|income', 220, 1500)],
                      questions=[('How much have I set aside this year?', 'second_year'), ('Which month brought in the most?', 'best')]),
    'jobs': dict(keys='job jobs application applications interview interviews career company role recruiter seekers', categories=['Design', 'Marketing', 'Support', 'Data', 'Office'],
                 status=(['Applied', 'Interview', 'Offer', 'Closed'], 'Closed'),
                 words={r'company|employer': CLIENTS, r'role|position|title': ['Junior designer', 'Support specialist', 'Data assistant', 'Office coordinator', 'Content editor'], r'link|url': ['careers page', 'job board', 'referral'],
                        r'question': ['Tell us about a hard week', 'How do you plan your day?', 'Why this team?'], r'contact|recruiter': PEOPLE},
                 ranges=[(r'salary|pay|amount', 2100, 4200)],
                 questions=[('How many applications are still open?', 'open_count'), ('How many follow-ups are late?', 'overdue')]),
    'funds': dict(keys='sinking fund funds saving savings goals goal deposits withdrawals', categories=['Trips', 'Car', 'Home', 'School', 'Gifts'],
                  status=(['Saving', 'Paused', 'Reached'], 'Reached'),
                  words={r'fund|goal|jar': ['Summer trip', 'Car repairs', 'School fees', 'Winter holidays', 'New sofa', 'Birthday gifts', 'New bike', 'Rainy day', 'Garden bench'], r'reason': ['Booked tickets', 'New tyres', 'Uniforms'], r'partner|who|person': ['Partner A', 'Partner B']},
                  lists={r'partner|who|person': ['Partner A', 'Partner B']},
                  ranges=[(r'target', 600, 2600), (r'used|withdraw', 40, 220), (r'saved', 50, 420), (r'deposit|added|amount', 25, 260)],
                  questions=[('How much is still missing for all goals?', 'left'), ('Which goal got the most money?', 'top')]),
    'content': dict(keys='content calendar posts posting publish creator creators platform captions editorial blog', categories=['Tips', 'Behind the scenes', 'Stories', 'Product news', 'Questions'],
                    status=(['Idea', 'Writing', 'Ready', 'Published'], 'Published'),
                    words={r'title|idea|topic|post|content': ['Five desk tips', 'Meet the maker', 'Before and after', 'Reader question', 'Spring checklist', 'My weekly plan'], r'link|url': ['draft folder', 'photo set']},
                    lists={r'platform|channel': ['Blog', 'Newsletter', 'Short video', 'Photo post', 'Podcast'], r'format|type': ['Text', 'Photo', 'Video', 'Audio']},
                    ranges=[(r'views|likes|clicks|reach|count', 40, 900), (r'hours|time', 1, 5)],
                    questions=[('How many posts are late?', 'overdue'), ('What do I post about the most?', 'top')]),
    'time': dict(keys='time log hours timesheet billable project projects rate', categories=['Client work', 'Admin', 'Learning', 'Meetings', 'Marketing'],
                 status=(['To bill', 'Billed', 'Not billable'], 'Billed'),
                 words={r'client|customer': CLIENTS[:6], r'project': ['Site update', 'Brand guide', 'Newsletter', 'Workshop'], r'task|work|activity|description': ['First draft', 'Client call', 'Edits', 'Planning', 'Final files']},
                 ranges=[(r'hours|time|minutes', 1, 6), (r'rate|per hour', 25, 60), (r'amount|total', 60, 420)],
                 questions=[('What takes most of my time or money?', 'top'), ('How much is not billed yet?', 'open')]),
    'guests': dict(keys='guest guests wedding rsvp seating invitation table dinner', categories=['Family', 'Friends', 'Work', 'Neighbours'],
                   status=(['Invited', 'Coming', 'Not coming', 'No answer'], 'Coming'),
                   words={r'guest|name|invited': PEOPLE, r'table': [f'Table {n}' for n in (1, 2, 3, 4)], r'meal|food|diet': ['Standard', 'Vegetarian', 'No nuts'], r'gift': ['Tea set', 'Picture frame', 'Blanket'],
                          r'vendor|supplier': ['Garden Hall', 'Silver Spoon Food', 'Wild Petal']},
                   lists={r'side|group': ['Family', 'Friends', 'Work', 'Neighbours'], r'meal|diet': ['Standard', 'Vegetarian', 'Vegan', 'No nuts']},
                   ranges=[(r'seats|adults|children|people|count|guests', 1, 4), (r'amount|cost|planned|paid', 40, 900)],
                   questions=[('How many guests have not answered yet?', 'open_count'), ('Which group is the biggest?', 'top')]),
    'challenge': dict(keys='52-week challenge savings weekly week weeks', categories=['Coins jar', 'Bank transfer', 'Sold items', 'Extra work'],
                      status=(['Open', 'Done'], 'Done'),
                      words={r'week': [f'Week {n}' for n in range(1, 15)], r'goal': ['Summer trip', 'Rainy day', 'New bike']},
                      ranges=[(r'target|goal', 200, 900), (r'planned', 5, 40), (r'saved|amount|added', 5, 45)],
                      questions=[('How much is saved so far?', 'year'), ('How much did I save this month?', 'month')]),
    'habits': dict(keys='habit habits routine goals goal check-in streak', categories=['Morning', 'Learning', 'Movement', 'Home', 'Creative'],
                   status=(['Not started', 'On track', 'Behind', 'Done'], 'Done'),
                   words={r'habit': ['Morning walk', 'Read ten pages', 'Plan tomorrow', 'Drink water', 'Tidy desk', 'Practice guitar'], r'goal': ['Read twelve books', 'Walk every day', 'Learn basic guitar', 'Tidy the garage', 'Cook at home', 'Call family weekly', 'Finish the photo album', 'Run five km', 'Save for a trip'],
                          r'step|action': ['Pick the first book', 'Set out shoes', 'Book one lesson'], r'win|went well': ['Kept going on a busy day', 'Started earlier', 'Asked for help'], r'change|improve|in the way|next week': ['Start before lunch', 'Smaller steps', 'Phone in another room', 'Plan on Sunday']},
                   ranges=[(r'target|times|days|minutes|count|score', 3, 30)],
                   questions=[('How many goals are late?', 'overdue'), ('Which habit did I do most?', 'top')]),
}
GENERAL = dict(keys='', categories=['Planning', 'Daily work', 'People', 'Supplies', 'Other'], status=GENERAL_STATUS, words={},
               ranges=[(r'.', 12, 240)], questions=[('How many rows are late?', 'overdue'), ('Which group is the biggest?', 'top')])
WORDS = [(r'\bjars?\b', ['Summer trip', 'Winter holidays', 'Birthday gifts', 'New bike', 'Rainy day', 'Garden bench', 'Car repair', 'School fees', 'New laptop']), (r'client|customer', CLIENTS), (r'company|business|vendor|supplier', CLIENTS), (r'store|shop', SHOPS),
         (r'\bname\b|person|contact|guest|member', PEOPLE), (r'email', ['name@example.com']), (r'^(?:income )?source$', ['Main job', 'Weekend job', 'Tutoring', 'Refund', 'Old bike sold']),
         (r'task|item|activity|entry|description', ['First draft', 'Weekly review', 'Order supplies', 'Call back', 'Print forms', 'Tidy files'])]


# A tab's own words win over the topic: a bill is paid, a goal is reached.
TAB_STATUS = [(r'\bbills?\b', (['To pay', 'Part paid', 'Paid'], 'Paid')), (r'invoice', PRESETS['invoices']['status']),
              (r'\borders?\b|sales', PRESETS['orders']['status']), (r'goal|fund\b|funds', PRESETS['funds']['status']),
              (r'subscription|renewal|member', PRESETS['subscriptions']['status']), (r'document|receipt|checklist', PRESETS['expenses']['status']),
              (r'task|project|chore|to-?do', GENERAL_STATUS)]
FINISHED = re.compile(r'(?i)^(?:done|paid(?: off)?|closed|delivered|completed?|finished|received|filed|cancelled|canceled|reached|published|'
                      r'billed|yes|resolved|sold|archived|approved)$')


AFFINITY = [(r'packing|mailer', r'packag'), (r'courier|stamps', r'shipping|post'), (r'listing fee', r'fees'), (r'flyer|sample cards', r'marketing'), (r'wax|clay|fabric', r'material'),
            (r'stall', r'rent'), (r'scissors|cutter', r'tool'), (r'phone|internet', r'phone|internet'), (r'insurance', r'insurance'), (r'electric|water|gas\b|boiler', r'util|electric'), (r'rent|electric|water|gas\b|boiler', r'hous|util|rent|electric|home|bills'), (r'grocer|market|basket|food|lunch', r'grocer|food|eating'),
            (r'bus|train|car\b|ticket|cars', r'transport|travel|car'), (r'shoe|coat', r'cloth|shopping|personal|kids'), (r'school|book|course', r'kids|textbook|course|learn|train|school'),
            (r'gift|birthday', r'gift'), (r'cinema|music|video', r'fun|music'), (r'medicine|check-up|vet', r'health|vet'), (r'paper|lamp|desk|printing|notebook|goggles', r'office|suppl'),
            (r'storage', r'storage'), (r'tool|calls|app\b', r'tool|software'), (r'news', r'news'), (r'label|parcel', r'post'), (r'filter', r'heat'), (r'gutter|roof', r'roof'),
            (r'alarm', r'safety'), (r'tap|plumb', r'plumb|kitchen'), (r'hedge|garden', r'garden'), (r'guitar', r'guitar'), (r'piano', r'key'), (r'microphone|interface', r'microphone'),
            (r'pedal', r'case|guitar'), (r'drum', r'drum'), (r'candle', r'candle'), (r'print', r'print'), (r'tote|pouch|bag', r'bag'), (r'mug', r'mug'), (r'box', r'gift'),
            (r'hall', r'venue'), (r'dinner|spoon', r'food'), (r'strings|evening', r'music'), (r'petal|flower', r'flower'), (r'photo|light', r'photo'), (r'nail', r'groom'),
            (r'toy', r'toy'), (r'boarding', r'board'), (r'articles', r'writ'), (r'logo|site|brand', r'design'), (r'workshop', r'train|teach|consult')]


def matching_category(row_text, words):
    """The category a made-up example row belongs to, or None when nothing fits."""
    low = row_text.lower()
    for pattern, group in AFFINITY:
        if re.search(r'\b(?:' + pattern + ')', low):
            found = next((w for w in words if re.search(group, w.lower())), None)
            if found:
                return found
    return None


def status_words(tab_text, preset, options=()):
    """(menu words, the word that means finished) for one tab."""
    options = [str(o) for o in options or ()]
    if options and {o.lower() for o in options} != {'open', 'done'}:
        last = next((o for o in options if FINISHED.match(o.strip())), options[-1])
        return options, last
    for pattern, words in TAB_STATUS:
        if re.search(pattern, tab_text.lower()):
            return words
    return preset['status']


def _tokens(text):
    return re.findall(r'[a-z0-9]+(?:-[a-z0-9]+)*', str(text or '').lower())


def pick(spec):
    """(topic id, preset). The title counts most, then tab names, then column names."""
    listing = spec.get('listing') if isinstance(spec.get('listing'), dict) else {}
    title = _tokens(f"{spec.get('name') or ''} {listing.get('title') or ''}")
    title += [part for word in title if '-' in word for part in word.split('-')]
    tabs, columns = [], []
    for sheet in spec.get('sheets') or []:
        tabs += _tokens(sheet.get('name'))
        for column in sheet.get('columns') or []:
            columns += _tokens(column.get('name') if isinstance(column, dict) else column)
    best, score = None, 2
    for topic, preset in PRESETS.items():
        keys = set(preset['keys'].split())
        points = 3 * len(keys & set(title)) + 2 * len(keys & set(tabs)) + len(keys & set(columns))
        if points > score:
            best, score = topic, points
    return (best, PRESETS[best]) if best else ('general', GENERAL)


def menu(name, preset):
    """The words of a menu column, or None when the column is not a menu."""
    low = name.lower()
    for pattern, words in (preset.get('lists') or {}).items():
        if re.search(pattern, low):
            return list(words)
    for pattern, words in COMMON_LISTS:
        if re.search(pattern, low):
            return list(words)
    return None


def example_words(name, preset):
    low = name.lower()
    if re.search(r'\bnotes?\b|comment|remark', low):
        own = next((words for pattern, words in preset['words'].items() if pattern == r'note'), None)
        return own or NOTES
    for pattern, words in list(preset['words'].items()) + WORDS:
        if re.search(pattern, low):
            return words
    return None


def number_range(name, preset):
    low = name.lower()
    return next(((a, b) for pattern, a, b in preset['ranges'] if re.search(pattern, low)), (5, 120))
