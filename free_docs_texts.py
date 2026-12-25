"""The 20 letters and forms (job V2-D). {hint|example}; no real people, no amounts with a currency."""
from free_docs import D

HEAD = ('p', '{Your name|Asha Vale}\n{Your address|12 Garden Street, Northfield}\n{Phone or e-mail|asha@example.com}')


def letter_to(date, who, where):
    return ('p', '{Date|%s}\n\n{Name of the person or company|%s}\n{Their address|%s}' % (date, who, where))


D('rent-receipt', 'Rent Receipt', 'rent receipt template word', 'form', 'budget', ('budget', 'bill', 'rent'),
  [('f', [('Receipt number', '2027-03'), ('Date', '3 March 2027'), ('Received from', 'Noel Hart'), ('Amount', '850.00'), ('For the home at', '21 Hill Road, flat 3'), ('Rent for', 'March 2027')]),
   ('h', 'How it was paid'), ('c', ['Cash', '+Bank transfer', 'Check, number {number|}', 'Other: {how|}']), ('f', [('Rent due', '850.00'), ('Paid now', '850.00'), ('Still open', '0.00'), ('Next rent due on', '1 April 2027')]),
   ('p', 'Received by: {name of the landlord or manager|Rosa Field}'), ('sign', [('Signature', ''), ('Date', '3 March 2027')])],
  'Proof of a rent payment on one page: who paid, how much, for which month.',
  'Cash leaves no trace. A rent receipt protects both sides: the tenant can show that the month is paid, and the landlord knows what is still open. This one has a line for part payments too, so nobody has to remember them.',
  ('Give every receipt a number, for example the year and the month.', 'Write the amount and the month it is for, not only the day of payment.', 'Tick how it was paid, sign it, and keep a copy or a photo.'),
  'Type your address and your name into the Word file once and save it as your own pattern. After that only the date, the month and the amount change.',
  ('Writing only the payment day. Without the month it is not clear what was paid.', 'Leaving “Still open” empty after a part payment.', 'Giving the only copy away.'),
  (('Who writes the receipt?', 'The person who gets the money: the landlord or the manager.'), ('Do I need one for a bank transfer?', 'The bank statement often does the job, but a receipt says which month was meant.'), ('Is it valid everywhere?', 'Some places ask for extra details, such as a tax number. Check the rules where you live.')))

D('notice-to-vacate-letter', 'Notice to Vacate Letter', 'notice to vacate letter from tenant', 'letter', 'budget', ('budget', 'moving', 'bill'),
  [HEAD, letter_to('1 March 2027', 'Rosa Field', '8 Lake Street, Northfield'), ('p', '**Notice: I am moving out of {address of the home|21 Hill Road, flat 3}**'),
   ('p', 'Dear {name|Rosa Field},'), ('p', 'With this letter I end my rental contract for the home named above. My last day there will be {last day|30 April 2027}. This follows the notice period of {weeks or months|two months} in our contract.'),
   ('p', 'I suggest {day and time|Friday, 30 April, at 16:00} to look at the home together and to give back the keys. Please tell me if another time is better for you.'),
   ('p', 'Please send my deposit to the account you know. My new address from {date|1 May 2027} is {new address|5 Mill Road, Easton}.'),
   ('p', 'Please confirm in writing that you have received this letter.'), ('p', 'Kind regards,'), ('sign', [('Signature', ''), ('Name', 'Asha Vale')])],
  'A short letter to your landlord: when you move out, when the keys come back, where the deposit goes.',
  'Moving out starts with one letter, and its date matters. This pattern says the last day, points to the notice period in your contract and suggests a time for the keys. It asks for a written answer, so you know that it arrived.',
  ('Look into your contract for the notice period and count the days.', 'Fill in the last day, the address and your new address.', 'Print it, sign it, and send it in a way that shows when it arrived.'),
  'Start with the last day. Everything else depends on it: the notice period, the key date and the date of your new address.',
  ('Sending it a day too late. Count from the day it arrives, not from the day you write.', 'Sending only a phone message when the contract asks for a letter.', 'Forgetting the second tenant. All who signed the contract should sign the letter.'),
  (('How long is the notice period?', 'It is in your contract, and the law of your place may set limits. Check both.'), ('Do I have to give a reason?', 'Often not, but this depends on the contract and on local law.'), ('Can I send it by e-mail?', 'Only if your contract or your local rules accept that. Paper with a signature is the safe choice.')))

D('meeting-minutes', 'Meeting Minutes', 'meeting minutes template word', 'form', 'small-business', ('client', 'small business', 'planner'),
  [('f', [('Meeting', 'Summer market, planning'), ('Date and time', '18 January 2027, 18:00'), ('Place', 'School library'), ('Written by', 'Mira Stone'), ('Here', 'Asha, Noel, Mira, Theo'), ('Not here', 'Rosa')]),
   ('h', 'What we talked about'), ('t', [('Topic', 3), ('In short', 5), ('Decided', 4)], [('Place', 'Garden or hall, garden is cheaper', 'Garden, hall if it rains'), ('Music', 'Two bands asked, no answer yet', 'Theo asks a third one'), ('Food stand', 'Permit is needed', 'Apply this week')], 6),
   ('h', 'Who does what'), ('t', [('Task', 6), ('Who', 2), ('Until', 2)], [('Permit form to the town', 'Asha', '25 January'), ('Ask the third band', 'Theo', '22 January'), ('Prices for tents', 'Noel', '29 January')], 5),
   ('f', [('Next meeting', '1 February 2027, 18:00'), ('Sent to all on', '19 January 2027')])],
  'One page for a meeting: topics, decisions, and who does what until when.',
  'Nobody reads four pages of notes. What people look for later is a decision or a name. So this page has a column for what was decided and a second table for tasks, each with one person and one day.',
  ('Fill in the top part before the meeting begins.', 'Write one line per topic and put the decision into the last column.', 'Read the tasks aloud at the end, and send the page on the same day.'),
  'Put your fixed topics into the first table and save the file as your own pattern. For a regular meeting half of the page is then already done.',
  ('Writing down who said what. Write what was decided.', 'Tasks without a name. “We should” means nobody.', 'Sending the notes a week later, when the first tasks are already late.'),
  (('Do minutes have to be signed?', 'For most team meetings, no. For a club or company board the rules may ask for it.'), ('How long should they be?', 'One page is enough for an hour. More topics need a second table, not longer sentences.'), ('Can I type during the meeting?', 'Yes. The tables in the Word file grow as you type.')))

D('sign-in-sheet', 'Sign-In Sheet', 'sign in sheet template word', 'form', 'small-business', ('client', 'small business', 'student'),
  [('f', [('Event', 'First aid course'), ('Date', '6 February 2027'), ('Place', 'Hall B'), ('Leader', 'Theo Lane')]),
   ('t', [('No.', 1), ('Name', 6), ('Time in', 2), ('Time out', 2), ('Signature', 5)], [('1', 'Asha Vale', '08:55', '12:10', ''), ('2', 'Noel Hart', '09:02', '12:10', ''), ('3', 'Mira Stone', '08:50', '11:30', '')], 22)],
  'A page with 22 lines to print: name, time in, time out and signature.',
  'For a course, a meeting or an open day you need a list that works with a pen. This page has large lines, room for a signature and nothing else. Print it, put it at the door with two pens, and you have your proof of who was there.',
  ('Fill in the event, the date and the place before you print.', 'Print one page for every 20 people and number the pages.', 'Ask guests to write clearly, and check the first lines yourself.'),
  'Only the four lines at the top change. If you do not need the time out, delete that column in the Word file and the name gets more room.',
  ('One pen for forty people. Put out several pages and pens.', 'Asking for phone and e-mail on an open list. Everyone behind can read them.', 'Forgetting to note who left early.'),
  (('How many lines are on a page?', 'There are 22, and they are high enough for handwriting.'), ('Can I collect e-mail addresses with it?', 'Better on separate cards, with a sentence that says what you will send.'), ('Is there a version that counts?', 'Yes. The free attendance sheet for Excel counts present and absent people.')))

D('reference-letter', 'Reference Letter', 'reference letter template for employee', 'letter', 'job-search', ('job', 'resume', 'cover letter'),
  [HEAD, ('p', '{Date|8 February 2027}'), ('p', '**Reference for {name of the person|Mira Stone}**'), ('p', 'To whom it may concern,'),
   ('p', '{Name|Mira Stone} worked with us at {company|Corner Bakery} as {job|shift leader} from {month and year|May 2023} to {month and year|January 2027}. I was {your role|the owner and her direct manager}.'),
   ('p', 'In this time {name|Mira} was responsible for {two or three tasks|the morning shift, the weekly order and the training of new colleagues}. One example shows how {name|Mira} works: {a real example with a result|when our supplier closed, she compared three others in two days and no shelf stayed empty}.'),
   ('p', 'Colleagues and customers value {name|Mira} because {what others say|she stays calm and keeps her word}. I would gladly work with {name|Mira} again.'),
   ('p', 'If you have questions, please call me at {phone|555 0134}.'), ('p', 'Kind regards,'), ('sign', [('Signature', ''), ('Name and role', 'Asha Vale, owner')])],
  'A one-page reference with room for the one thing that counts: a real example.',
  'Most references sound the same: reliable, friendly, a team player. A reader remembers something else: one true story. This pattern leads you through the facts first, then asks for an example with a result.',
  ('Ask which job the reference is for, and choose the tasks that fit it.', 'Fill in the dates and the role exactly as they are in the resume.', 'Write one example from your own memory, in two sentences.'),
  'Begin with the example. If you cannot think of one, ask the person what they are proud of. The rest of the letter is only facts.',
  ('Praise without an example. It sounds like a form.', 'Dates that differ from the resume.', 'Writing about health, family or age. Leave private things out.'),
  (('Who can write a reference?', 'Somebody who has really worked with the person: a manager, a teacher, a client.'), ('How long should it be?', 'One page. Three short paragraphs are enough.'), ('May I say no?', 'Yes. If you cannot write something good and true, say so kindly and early.')))

D('payment-reminder-letter', 'Payment Reminder Letter', 'payment reminder letter format in word', 'letter', 'small-business', ('invoice', 'freelance', 'client'),
  [HEAD, letter_to('15 February 2027', 'Harbor Lane Co, Noel Hart', '30 Harbor Lane, Easton'), ('p', '**Friendly reminder: invoice {number|2027-014} from {date|14 January 2027}**'), ('p', 'Dear {name|Noel},'),
   ('p', 'I hope the {what you delivered|new shelves} are doing their job. According to my records the invoice named above is still open:'),
   ('f', [('Amount', '465.00'), ('Was due on', '4 February 2027')]),
   ('p', 'Perhaps the payment is already on its way. If so, please forget this letter. If not, please send it by {new date|25 February 2027}. A copy of the invoice is attached.'),
   ('p', 'If something was wrong with the work or with the invoice, please call me at {phone|555 0109}. We will find a solution.'), ('p', 'Kind regards,'), ('sign', [('Signature', ''), ('Name', 'Asha Vale')])],
  'A friendly first reminder with invoice number, amount and a new date.',
  'Most late invoices are simply forgotten. A first reminder should therefore be friendly, short and complete: number, amount, new date. The client can pay without searching. This pattern also leaves a door open if something was wrong.',
  ('Check your bank account on the same day before you send it.', 'Fill in the number, the amount and the old due date.', 'Name a new date about ten days ahead and attach the invoice again.'),
  'The new date is the most important line. “Soon” is not a date. Choose a normal working day and write it into your calendar.',
  ('Waiting two months to be polite. A week after the due date is fine.', 'Threatening in the first letter.', 'Not attaching the invoice. Then the client has to look for it.'),
  (('Can I add a late fee?', 'Only if it was agreed or if your local law allows it. Look at the free late fee calculator on this site for the sum.'), ('What comes after this letter?', 'A second, shorter one with a last date. After that, ask for advice in your country.'), ('Letter or e-mail?', 'An e-mail is quicker. Use paper when you need proof that it arrived.')))

D('delivery-note', 'Delivery Note', 'delivery note template word', 'form', 'small-business', ('order', 'inventory', 'small business'),
  [('f', [('From', 'Oak and Ivory, 8 Lake Street'), ('To', 'Blue Gate Cafe, 21 Hill Road'), ('Delivery number', 'D-2027-031'), ('Order number', 'PO-2027-008'), ('Date', '28 January 2027'), ('Boxes in all', '3')]),
   ('t', [('No.', 1), ('What', 7), ('Ordered', 2), ('Delivered', 2), ('Still to come', 2)], [('1', 'Oak shelf, 90 cm', '8', '8', '0'), ('2', 'Brackets, pair', '8', '6', '2'), ('3', 'Screws, box of 50', '1', '1', '0')], 12),
   ('p', 'Damage or missing things: {what is wrong|one box is dented, the shelf inside is fine}'), ('p', 'Received in good order, unless noted above.'), ('sign', [('Name', 'Noel Hart'), ('Signature', ''), ('Date and time', '28 January, 10:40')])],
  'What was ordered, what is in the boxes, and what will follow, with a line for the signature.',
  'A delivery note travels with the goods. Whoever opens the door can count the boxes, note damage and sign. It shows no prices, so it can lie in the box without telling everybody what was paid.',
  ('Copy the lines from the order and type what is really in the boxes.', 'Write what is still to come, so nobody has to call you.', 'Print two pages: one stays with the customer, one comes back signed.'),
  'The three number columns do the work: ordered, delivered, still to come. If the last one is not zero, write the day of the second delivery under the table.',
  ('Listing the order instead of the boxes.', 'Signing before counting.', 'Putting the invoice into the box instead of the note.'),
  (('Is a delivery note an invoice?', 'No. It says what arrived. The invoice says what has to be paid.'), ('Do I need one for small orders?', 'It is not always needed, but it settles questions quickly.'), ('Should prices be on it?', 'Usually not. The person at the door does not need them.')))

D('permission-slip', 'Permission Slip', 'permission slip template field trip', 'form', 'students', ('student', 'teacher', 'study'),
  [('p', 'Dear parents, class {class|4a} plans a trip. Please fill in the lower part and give it back by {date|12 April 2027}.'),
   ('f', [('Where to', 'City museum'), ('Date', '22 April 2027'), ('We leave at', '08:30, school gate'), ('Back at', 'about 14:00'), ('How we travel', 'Bus, line 6'), ('Please bring', 'Lunch, water, rain coat')]),
   ('p', 'Cost per child: {amount|6.50}. Teacher: {name|Rosa Field}. Phone on the day: {phone|555 0171}.'),
   ('h', 'Please cut here and give this part back'), ('f', [('Name of the child', 'Theo Lane'), ('Class', '4a')]), ('c', ['+My child may take part.', 'My child may not take part.', 'I can come along and help.']),
   ('p', 'Allergies, medicine or anything we should know: {short note|allergic to nuts, has a pen in the red bag}'), ('f', [('Phone of a parent', '555 0134'), ('Second phone', '555 0188')]), ('sign', [('Signature of a parent', ''), ('Date', '6 April 2027')])],
  'The plan for the trip on top, the part to sign below, on one page.',
  'Parents need the plan, the school needs a signature. On this page both have their place: the top half stays on the fridge, the lower half comes back. The phone number for the day of the trip is on it as well.',
  ('Fill in the plan: where, when, how, and what to bring.', 'Give a date for the answer, about a week before the trip.', 'Take the signed parts and the phone numbers with you on the day.'),
  'Change the plan at the top first. The lower part can stay as it is for every trip.',
  ('Collecting slips without checking the medicine line.', 'Forgetting the time when the children are back.', 'Leaving the signed slips at school on the day of the trip.'),
  (('Is a signature enough?', 'Your school has its own rules. Ask the office before the first trip.'), ('Can parents answer by e-mail?', 'If your school accepts it. The Word file can be filled in and sent back.'), ('What about private notes?', 'Keep the slips in one folder and destroy them after the trip.')))

D('thank-you-letter', 'Thank You Letter', 'thank you letter template for donation', 'letter', 'budget', ('event', 'budget', 'client'),
  [HEAD, letter_to('14 March 2027', 'Maple Studio, Ivo Brand', '3 Station Road, Easton'), ('p', 'Dear {name|Ivo},'),
   ('p', 'Thank you for {the gift or help|your gift for the new roof of our club house}. It arrived on {day|2 March} and made our whole group smile.'),
   ('p', 'With your help we {what it makes possible|have already ordered the wood}. {One small, true detail|The children asked if they may paint the first board.}'),
   ('p', 'If you like to see the result, come by on {day|Saturday, 5 June, from 14:00}. {Something personal|There will be coffee, and I would like to show you the view from the new door.}'),
   ('p', 'With warm thanks from all of us,'), ('sign', [('Signature', ''), ('Name', 'Asha Vale, for the club')])],
  'Thanks for a gift, a donation or help, with a place for the small detail that makes it real.',
  'A good thank-you letter is short and names one thing that happened because of the gift. This pattern asks you for that detail. It works for donations, for helpers after an event, and for the aunt who sent a parcel.',
  ('Write within two weeks, while everybody remembers.', 'Say what the gift was and what it made possible.', 'Sign by hand, even if the rest is typed.'),
  'Replace the sentence in the middle first. It should be something only you could write.',
  ('Asking for the next gift in the same letter.', 'The same text for everybody, with the wrong name in one of them.', 'Writing so long that the thanks get lost.'),
  (('Do I name the amount?', 'For a donation some people need it for their papers. Ask, and put it into a separate receipt.'), ('Letter or message?', 'A message today is better than a letter never. For large gifts take paper.'), ('Can I use it after an interview?', 'Yes. Replace the gift with the talk, name one topic from it, and keep it to five sentences.')))

D('resignation-letter', 'Resignation Letter', 'resignation letter template simple', 'letter', 'job-search', ('job', 'resume', 'cover letter'),
  [HEAD, letter_to('1 March 2027', 'Corner Bakery, Rosa Field', '3 Mill Road, Northfield'), ('p', '**Resignation from my job as {your job|shift leader}**'), ('p', 'Dear {name|Rosa},'),
   ('p', 'I am leaving my job as {your job|shift leader} at {company|Corner Bakery}. My last working day will be {last day|31 March 2027}, as our contract asks for {notice period|four weeks} of notice.'),
   ('p', 'Until then I will finish {open work|the spring rota} and explain my tasks to {colleague|Theo}. I still have {number|4} days of leave. Please tell me if I should take them before my last day.'),
   ('p', 'Thank you for {something true|the trust you gave me with the morning shift}. I learned a lot here.'), ('p', 'Please confirm this letter and my last day in writing.'), ('p', 'Kind regards,'), ('sign', [('Signature', ''), ('Name', 'Asha Vale')])],
  'A calm letter on one page: your last day, open work, days of leave, thanks.',
  'A resignation letter needs only a few facts, and it stays in your file for years. This pattern keeps it calm: the last day, the notice period, how the work is handed over, and one true thank-you. Reasons are not needed.',
  ('Read your contract and count the notice period before you write the last day.', 'Talk to your manager first and hand over the letter after the talk.', 'Ask for a written answer, and keep a copy at home.'),
  'Write the last day first and check it with a calendar. Then change the open work and the days of leave.',
  ('Using the letter to complain. Say it in a talk, if at all.', 'A last day that does not fit the notice period.', 'Telling colleagues before your manager knows.'),
  (('Do I have to say why?', 'Usually not. “I am leaving” is enough.'), ('Is an e-mail enough?', 'That depends on your contract and the law. A signed letter is the safe way.'), ('Can I take it back?', 'Only if your employer agrees. So sleep on it once more.')))

D('receipt-template', 'Receipt', 'receipt template word editable', 'form', 'small-business', ('invoice', 'freelance', 'small business'),
  [('f', [('Receipt number', 'R-2027-052'), ('Date', '23 January 2027'), ('From', 'Maple Studio, 3 Station Road'), ('For', 'Rosa Field')]),
   ('t', [('What', 7), ('Quantity', 2), ('Price each', 2), ('Amount', 2)], [('Poster print, large', '2', '18.00', '36.00'), ('Frame, black', '1', '24.50', '24.50')], 8),
   ('f', [('Sum', '60.50'), ('Tax', '6.05'), ('Paid in all', '66.55'), ('Paid with', 'Card')]), ('p', 'Received with thanks: {name|Ivo Brand}'), ('sign', [('Signature', ''), ('Date', '23 January 2027')])],
  'A plain receipt for goods or work: what, how much, how it was paid.',
  'At a market stand or after a small job people ask for a receipt. This page is ready to print and fill in by hand, or to type in Word. It has room for eight lines, the tax and the way of payment.',
  ('Print a few pages, or save the Word file with your address in it.', 'Write each thing on its own line and add up the amounts.', 'Tick off the number in your own list, so that no number comes twice.'),
  'Your address belongs at the top of the Word file. Type it once, save the file as your own pattern, and count up the number each time.',
  ('Using the same number twice.', 'Leaving out how it was paid.', 'Mixing up a receipt and an invoice: a receipt says that the money has arrived.'),
  (('Do I have to show the tax?', 'This depends on your business and your country. If you do not charge tax, delete the line.'), ('Can I use it for rent?', 'There is a separate rent receipt with the month on it.'), ('Does it add up by itself?', 'No, this is a page for Word and paper. The free invoice for Excel does the sums.')))

D('work-order', 'Work Order', 'work order form template word', 'form', 'small-business', ('order', 'client', 'small business'),
  [('f', [('Order number', 'W-118'), ('Date', '25 January 2027'), ('Client', 'Blue Gate Cafe'), ('Phone', '555 0171'), ('Where', '21 Hill Road, kitchen'), ('Finish by', '29 January 2027')]),
   ('h', 'What has to be done'), ('space', 3, 'The door of the cold room does not close. Check the seal and the hinges, change what is worn.'),
   ('t', [('Material', 6), ('Quantity', 2), ('Hours', 2), ('Done by', 3)], [('Door seal, 2 m', '1', '1.5', 'Theo'), ('Hinge', '2', '0.5', 'Theo')], 7),
   ('c', ['+Finished', 'Not finished, because: {reason|}']), ('p', 'The work was done and looked at together.'), ('sign', [('Client', ''), ('Worker', ''), ('Date', '27 January 2027')])],
  'The job, the place, the material, the hours and two signatures on one page.',
  'Between the phone call and the invoice a lot gets lost: which door, which part, how many hours. A work order goes with the person who does the job and comes back with everything the invoice needs.',
  ('Write the job in words the client used on the phone.', 'Let the worker note material and hours on the spot, not in the evening.', 'Look at the result together and let the client sign.'),
  'Add your usual materials to the table in the Word file, so that the worker only writes the quantity.',
  ('“Repair door” without saying what is wrong.', 'Extra work without a note. Write it down before it is done.', 'Signing before anybody has looked.'),
  (('Is it a contract?', 'It can count as proof of what was ordered. This is a simple pattern, so ask an expert for large jobs.'), ('Do I write prices on it?', 'You can add a column. Many leave them for the quote and the invoice.'), ('How long do I keep it?', 'As long as the invoice it belongs to.')))

D('incident-report', 'Incident Report', 'incident report form template word', 'form', 'small-business', ('small business', 'client', 'employee'),
  [('f', [('Date', '19 January 2027'), ('Time', '10:20'), ('Place', 'Stock room, row 3'), ('Written by', 'Mira Stone')]), ('h', 'What happened, in order'),
   ('space', 5, 'A box slid from the top shelf when Theo pulled out the one below. It fell on the floor next to him. Nobody was hit. Two jars broke.'),
   ('f', [('Who was there', 'Theo Lane, Mira Stone'), ('Who saw it', 'Mira Stone')]), ('c', ['Somebody was hurt: {who, where on the body, first help|}', '+Something was damaged: {what|two jars}', 'Photos were taken']),
   ('h', 'What we did at once, and what we change'), ('space', 3, 'Cleaned the floor, moved heavy boxes down. A bar at the edge of the top shelf will be put up by 26 January.'), ('f', [('Told to', 'Rosa Field'), ('On', '19 January 2027')]), ('sign', [('Signature', ''), ('Date', '19 January 2027')])],
  'What happened, who was there, what was done and what will change, on one page.',
  'After an accident or a near miss everybody remembers it differently a week later. An incident report catches the facts on the same day. It is not about blame. The last part asks what you will change, and that is the reason to write it.',
  ('Write it on the same day, in the order in which things happened.', 'Only write what you saw or heard yourself.', 'Fill in what changes, with a date.'),
  'Keep the page as it is and add your own fixed fields, for example the number of the machine or the phone of your safety contact.',
  ('Guessing at reasons. Write “the floor was wet”, not “he was careless”.', 'Forgetting near misses. They show where the next accident will happen.', 'Leaving the page on a desk where everyone can read it.'),
  (('Do I have to report it to an office?', 'Serious accidents often have to be reported, within a set time. Check the rules of your country and your insurance.'), ('Who keeps the page?', 'The person who is responsible for safety, in a closed folder.'), ('Is it for schools as well?', 'Yes. Change “worker” to “child” and add the time the parents were called.')))

D('authorization-letter', 'Authorization Letter', 'authorization letter template to claim', 'letter', 'budget', ('bill', 'budget', 'planner'),
  [HEAD, letter_to('10 February 2027', 'Post office Northfield', 'Station Road 1, Northfield'), ('p', '**Authorization to {what the person may do|collect a parcel for me}**'),
   ('p', 'I, {your full name|Asha Vale}, born on {date of birth|4 May 1990}, allow {full name of the other person|Noel Hart} to {what exactly|collect the parcel with the number 88 1204 and to sign for it} in my name.'),
   ('p', 'This is valid from {first day|10 February 2027} to {last day|17 February 2027} and only for the matter named above.'),
   ('p', '{Name of the other person|Noel Hart} will show an identity card. A copy of mine is attached.'), ('p', 'If you have questions, please call me at {phone|555 0134}.'), ('p', 'Kind regards,'), ('sign', [('My signature', ''), ('Signature of the other person', ''), ('Date', '10 February 2027')])],
  'Allow somebody to collect or sign one thing for you, with a first and a last day.',
  'You are at work, the office closes at four, and a friend could go for you. An authorization letter makes that possible. It should allow one thing for a short time and nothing more. This pattern keeps it that narrow.',
  ('Name the one thing the person may do, with a number if there is one.', 'Set a first and a last day.', 'Sign by hand, and let the other person sign too.'),
  'The sentence with “allow” is the heart of the letter. Write it so exactly that a stranger at a counter cannot read it in two ways.',
  ('“May act for me in all matters.” That is far too much for a parcel.', 'No last day.', 'Forgetting the identity cards. Most offices want to see them.'),
  (('Is it the same as a power of attorney?', 'No. For banks, property or health other forms and rules apply. Ask the office or a lawyer.'), ('Does it have to be stamped?', 'For small things usually not. Some offices have their own form, so call first.'), ('Can I take it back?', 'Yes. Tell the person and the office, best in writing.')))

D('babysitter-information-sheet', 'Babysitter Information Sheet', 'babysitter information sheet template free', 'form', 'planners-2027', ('planner', 'routine', 'habit'),
  [('f', [('Children and ages', 'Lena, 6 and Omar, 3'), ('Tonight we are at', 'Blue Gate Cafe'), ('Phone, parent 1', '555 0134'), ('Phone, parent 2', '555 0188'), ('We are back at', '23:00'), ('Neighbour', 'Rosa, 555 0109')]),
   ('f', [('Our address', '12 Garden Street'), ('Doctor', '555 0140')]), ('h', 'The evening'), ('t', [('Time', 2), ('What', 8)], [('18:30', 'Dinner is in the blue pot'), ('19:00', 'Bath, only with you in the room'), ('19:30', 'Teeth, one story, light off'), ('20:00', 'Lena may read in bed until 20:15')], 6),
   ('p', 'Allergies and medicine: {what and how much|Omar: no nuts. No medicine tonight}'), ('p', 'Allowed: {what is fine|one film, fruit, drawing}'), ('p', 'Not allowed: {what is not|sweets after teeth, the balcony}'), ('p', 'Good to know: {what helps|the grey rabbit is behind the sofa}'), ('p', '**In an emergency call the emergency number first, then us.**')],
  'Phones, times, allergies and house rules on one page for the kitchen table.',
  'The questions always come when the door is closed: where is the rabbit, may they watch a film, what is the address? Fill in this page once, change only the evening, and leave it on the kitchen table.',
  ('Fill in the phones, the address and the doctor once, and save the file.', 'Before you go out, change the place, the time and the plan for the evening.', 'Read the allergy line together with the sitter.'),
  'Most of the page stays the same. Change the four lines at the top and the table, then print it again.',
  ('No address on the page. In a hurry even a friend forgets the house number.', 'Rules only in your head.', 'A phone that is on silent. Leave a second number.'),
  (('Which emergency number do I write?', 'The one of your country. Write it large by hand on top of the page.'), ('Can grandparents use it?', 'Yes, and they often like it more than they say.'), ('Is there one for pets?', 'You can use the same page: food instead of dinner, walks instead of stories.')))

D('donation-request-letter', 'Donation Request Letter', 'donation request letter template word', 'letter', 'budget', ('event', 'budget', 'small business'),
  [HEAD, letter_to('2 February 2027', 'Maple Studio, Ivo Brand', '3 Station Road, Easton'), ('p', '**{What you ask for, in one line|A new roof for the club house: will you help us?}**'), ('p', 'Dear {name|Ivo},'),
   ('p', 'I write for {your group|the Northfield garden club}. {Who you are and what you do, in one sentence|Every week 40 children grow vegetables with us.}'),
   ('p', 'This year we need {what exactly|a new roof for the club house}. The whole cost is {amount|4,000}, and we already have {amount|1,250}. {What happens with the gift|With every 100 we can cover two square metres.}'),
   ('p', 'Would you help us with {a clear wish|a gift, or with paint and wood}? {What you offer in return|We will gladly put your name on the poster for our garden day.} We need to decide by {date|30 April 2027}.'),
   ('p', 'I will call you on {day|Tuesday, 9 February}. You can reach me at {phone or e-mail|555 0134}.'), ('p', 'Thank you for reading this.'), ('p', 'Kind regards,'), ('sign', [('Signature', ''), ('Name', 'Asha Vale, for the club')])],
  'Ask for a gift with a clear goal, a clear wish and a date.',
  'Shops and firms get many letters that ask for “support”. The good ones say what the money buys. This pattern has a line for the whole cost, for what you already have, and for the one thing you want from this reader.',
  ('Write who you are in one sentence, with a number.', 'Say what the goal costs and what a small gift does.', 'Name a day when you will call, and then really call.'),
  'Change the wish for each reader. Ask the wood shop for wood and the printer for posters.',
  ('One letter for a hundred firms. Ten personal ones bring more.', 'Asking without saying how much is needed.', 'Forgetting to thank those who gave last year.'),
  (('Can a giver get a receipt?', 'Only groups with the right status may give receipts for taxes in many countries. Do not promise it before you have checked.'), ('How long should the letter be?', 'One page. A photo helps more than a second page.'), ('Do I need permission to collect?', 'In some places, yes. Ask your town or your umbrella group.')))

D('complaint-letter', 'Complaint Letter', 'complaint letter template bad service', 'letter', 'budget', ('expense', 'budget', 'bill'),
  [HEAD, letter_to('18 January 2027', 'Quiet River Furniture', '30 Harbor Lane, Easton'), ('p', '**Complaint: order {order number|88 1204} from {date|4 January 2027}**'), ('p', 'Dear Sir or Madam,'),
   ('p', 'On {date|12 January 2027} I received {what you bought|a bookcase from you}. {What is wrong, only facts|One side is scratched over 20 cm and two screws are missing.} Photos and a copy of the bill are attached.'),
   ('p', 'I have already {what you did|called on 13 January and spoke with a colleague of yours, who promised to call back}. {What happened then|Nobody has called so far.}'),
   ('p', 'Please {one clear wish|send me a new side and the screws} by {date|1 February 2027}. If that is not possible, I would like {second choice|to give the bookcase back and get my money back}.'),
   ('p', 'You can reach me at {phone or e-mail|asha@example.com}. Thank you for looking into it.'), ('p', 'Kind regards,'), ('sign', [('Signature', ''), ('Name', 'Asha Vale')])],
  'Facts, one clear wish and a date: a complaint that can be answered.',
  'Anger is easy to write and easy to put aside. A complaint works when the reader can act on it: what was bought, what is wrong, what you want, and until when. This pattern asks for exactly these four things.',
  ('Collect the order number, dates and photos first.', 'Describe what is wrong in two sentences, without judging anybody.', 'Ask for one thing and name a date about two weeks ahead.'),
  'Write the wish first: repair, exchange or money back. Then every other sentence only has to explain it.',
  ('Three wishes at once. The answer will be to the smallest one.', 'Sending the original bill. Send a copy.', 'Threats in the first letter.'),
  (('What if nobody answers?', 'Write once more with a shorter date. After that a consumer office can often help.'), ('What are my rights?', 'They depend on your country and on how you bought it. This letter is only a pattern, not legal advice.'), ('Letter or online form?', 'Use the form if there is one, and keep a copy of your text and the date.')))

D('meeting-agenda', 'Meeting Agenda', 'meeting agenda template word', 'form', 'small-business', ('client', 'planner', 'small business'),
  [('f', [('Meeting', 'Summer market, planning'), ('Date', '1 February 2027'), ('From and to', '18:00 to 19:00'), ('Place or link', 'School library'), ('Leads', 'Asha'), ('Writes', 'Mira')]),
   ('p', '**At the end we want to have:** {the result of the meeting|a decision on place, date and food stand}'),
   ('t', [('Start', 2), ('Minutes', 2), ('Topic', 6), ('Who', 2), ('Goal', 3)], [('18:00', '5', 'Tasks from last time', 'Asha', 'check'), ('18:05', '20', 'Garden or hall?', 'Noel', 'decide'), ('18:25', '15', 'Food stand and permit', 'Asha', 'decide'), ('18:40', '10', 'Music', 'Theo', 'ideas'), ('18:50', '10', 'Who does what', 'all', 'share out')], 9),
   ('h', 'Please read or bring'), ('space', 3, 'The two offers for tents. Your free weekends in May.')],
  'Topics with minutes, a person and a goal, so that the meeting ends on time.',
  'A list of topics is not yet an agenda. What helps is a goal for each topic: decide, collect ideas, or only inform. This page has a column for it, and one for minutes. If the minutes do not fit into the hour, you see it before the meeting.',
  ('Write first what you want to have at the end.', 'Give each topic minutes, a person and one goal word.', 'Send the page two days before, with everything people have to read.'),
  'Change the sentence “At the end we want to have”. If you cannot fill it in, you may not need the meeting.',
  ('Ten topics for one hour. Four are plenty.', 'The most difficult topic at the end, when everybody is tired.', 'Reading reports aloud that could have been sent.'),
  (('How long should a meeting be?', 'As long as the minutes in the table add up to, plus five.'), ('What is the difference to minutes?', 'The agenda is the plan before the meeting. The minutes say what was decided.'), ('Who sends the agenda?', 'The person who called the meeting.')))

D('weekly-report', 'Weekly Report', 'weekly work report template word', 'form', 'small-business', ('client', 'freelance', 'planner'),
  [('f', [('Name', 'Theo Lane'), ('Week', '18 to 22 January 2027'), ('Project', 'New shop front'), ('For', 'Mira Stone')]), ('p', '**The week in one sentence:** {the most important thing|the drawing is approved, the painter is still open}'),
   ('h', 'Done'), ('t', [('What', 7), ('Result', 5)], [('Measured the front', 'Plan with all sizes'), ('Drawing and colours', 'Approved on Thursday'), ('Asked three painters', 'Two offers are here')], 5),
   ('h', 'Next week'), ('t', [('What', 7), ('Until', 3)], [('Choose the painter', '27 January'), ('Order the sign', '29 January')], 4), ('h', 'I need help or a decision'), ('space', 2, 'Which of the two offers do we take? The cheaper one can start a week later.')],
  'Done, next, and what I need: a weekly report that is read in one minute.',
  'A weekly report is often a list of hours that nobody reads. This one puts the most important sentence first and ends with what you need from the reader. In between there are results, not activities.',
  ('Write the sentence at the top last. It is easier when the rest is done.', 'Write results: “offer sent”, not “worked on offer”.', 'If you need a decision, ask one clear question.'),
  'Save the file with your name and project. Each Friday copy “Next week” into “Done” and start from there.',
  ('Listing every e-mail.', 'Hiding a problem in the middle of the page. It belongs in the last part.', 'Writing it on Monday from memory.'),
  (('How long should it take?', 'About ten minutes, when you note results during the week.'), ('Can I use it for clients?', 'Yes. Leave out internal questions, and send it on the same day every week.'), ('Can I write several weeks into one file?', 'Yes. Copy the page in Word and put the newest week on top.')))

D('landlord-repair-letter', 'Repair Letter to a Landlord', 'letter to landlord requesting repairs', 'letter', 'budget', ('home', 'maintenance', 'budget', 'bill'),
  [HEAD, letter_to('11 January 2027', 'Rosa Field', '8 Lake Street, Northfield'), ('p', '**Please repair: {what is broken|the heating in the bedroom}, {address|21 Hill Road, flat 3}**'), ('p', 'Dear {name|Rosa Field},'),
   ('p', 'Since {date|8 January 2027} {what is wrong|the heater in the bedroom has stayed cold. In the morning the room has 14 degrees}. {What you have tried|I have let the air out and turned the valve, without success.} Photos are attached.'),
   ('p', 'Please have it repaired by {date|18 January 2027}. Somebody can come {days and times when you are at home|on workdays after 16:00, or any time on Friday}. Please tell me one day before.'),
   ('p', '{If it is urgent, say why|A small child sleeps in this room, so I ask you to be quick.}'), ('p', 'Please confirm that you have received this letter and tell me who will come.'), ('p', 'Kind regards,'), ('sign', [('Signature', ''), ('Name', 'Asha Vale')])],
  'Say what is broken since when, until when you need it repaired, and when you are at home.',
  'A call is quick, but later nobody knows when you made it. A letter has a date. This pattern says since when something is broken, asks for a repair by a certain day, and offers times, so that the landlord can simply send someone.',
  ('Take photos and note the first day of the problem.', 'Name a fair date: days for a cold room, weeks for a dripping tap.', 'Send it so that you can prove the date, and keep a copy.'),
  'Change the first sentence so that a stranger understands it: room, thing, what it does or does not do.',
  ('Waiting for weeks. Damage that grows can become your problem.', 'Paying a repair yourself before you have asked.', 'Holding back rent without advice. This can end badly.'),
  (('How long does the landlord have?', 'That depends on the damage and on the law where you live. Water, heating and locks are usually urgent.'), ('Who pays?', 'Look into your contract. Small things are sometimes for the tenant.'), ('What if nothing happens?', 'Write a second time, then ask a tenant group for help before you do anything else.')))
