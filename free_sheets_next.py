"""Free sheets: the next ones (job V2, endless list)."""
from free_sheets import C, F, H, K, N, P, S, T

_WIN = '=IF(OR([Points A]="",[Points B]=""),"",IF([Points A]>[Points B],[Team A],IF([Points B]>[Points A],[Team B],"draw")))'
_DAYS = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')


def _next(table, place):
    return f'=IF(INDEX({{{table}.Winner}},{place})="","",INDEX({{{table}.Winner}},{place}))'


def _round(name, title, rows, before, sample):
    teams = [C('Team A', 20), C('Team B', 20)] if not before else [C('Team A', 20, f=_next(before, '2*{#}-1')), C('Team B', 20, f=_next(before, '2*{#}'))]
    return T(name, rows, [C('Match', 9, fix=[str(n) for n in range(1, rows + 1)]), teams[0], C('Points A', 10, 'int'), C('Points B', 10, 'int'), teams[1], C('Winner', 20, f=_WIN)], sample, title=title, height=24,
             rules=(('[Winner]="draw"', 'stop', 'Winner'), ('AND([Winner]<>"",[Winner]<>"draw")', 'good', 'Winner')))


S('tournament-bracket', 'Tournament Bracket', 'events', 'tournament bracket excel template',
  'Type eight teams and the points of each match. The winner moves into the next round.',
  [F(('Tournament', 'text', 'Spring cup'), ('Date', 'date', '2027-04-10')),
   K(('Champion', '=IF({f.Winner}="","",{f.Winner})', 'text'), ('Matches played', '=COUNT({q.Points A})+COUNT({h.Points A})+COUNT({f.Points A})', 'int')),
   _round('q', 'Quarter-finals', 4, '', [('Blue Gate', 3, 1, 'Harbor Lane'), ('Old Oaks', 0, 2, 'Mill Road'), ('North Side', 4, 2, 'Red Barn'), ('Lake Club', 1, 3, 'Hill Top')]),
   _round('h', 'Semi-finals', 2, 'q', [(1, 2), (3, 0)]), _round('f', 'Final', 1, 'h', [(2, 1)])],
  P('Eight teams, three rounds: type the points and each winner moves on by itself.',
    'Drawing a bracket by hand is easy until the second round, when names have to be copied while the next teams are waiting. In this tournament bracket you write the eight teams once. After each match you type two numbers, and the winner stands in the next round.',
    ('Draw lots, and write the eight teams into the quarter-finals.', 'Type the points of both teams after each match.', 'Read the pairs of the next round, and the champion at the top.'),
    ('IF compares the two numbers and shows the name of the team with more points. The next round reads this cell with INDEX.', 'Winner'),
    ('Leaving a draw as it is. The bracket waits: play on, and type the result after extra time.', 'Typing a name into a grey cell of the next round. That deletes its formula.', 'Placing the two favourites side by side in the first round.'),
    (('We have only six or seven teams. What now?', 'Write “free” as the other team and give the real team 1 to 0. It moves on without playing.'), ('Can I use it for sixteen teams?', 'Copy the tab: eight teams on each. The two champions then play the last match.'), ('Can I print an empty bracket?', 'Yes. The first tab prints on one page, and you can write on it with a pen.'))),
  want=(('Champion', lambda r, f: 'Mill Road'), ('Matches played', lambda r, f: 7), ('col:h.Winner', lambda r, f: ['Mill Road', 'North Side'])), words=('event', 'team', 'planner'), topic='', tab='Bracket')

S('raffle-ticket-tracker', 'Raffle Ticket Tracker', 'events', 'raffle ticket tracker excel',
  'One line for each buyer: the first and the last ticket number. Money and double numbers are checked.',
  [F(('Raffle', 'text', 'Summer market raffle'), ('Draw on', 'date', '2027-06-12'), ('One ticket costs', 'money', 2), ('Prizes cost', 'money', 45)),
   K(('Tickets sold', '=SUM({Tickets})', 'int'), ('Money received', '=SUM({Paid})', 'money'), ('Still open', '=SUM({Open})', 'money'), ('Left after prizes', '=@Money received@-@Prizes cost@', 'money')),
   T('r', 30, [C('Buyer', 22), C('Phone or e-mail', 22), C('Sold by', 14), C('First number', 9, 'plain'), C('Last number', 9, 'plain'), C('Tickets', 9, 'int', '=IF(OR([First number]="",[Last number]=""),"",[Last number]-[First number]+1)'),
               C('To pay', 10, 'money', '=IF(OR([Tickets]="",@One ticket costs@=""),"",[Tickets]*@One ticket costs@)'), C('Paid', 10, 'money'), C('Open', 10, 'money', '=IF([To pay]="","",[To pay]-[Paid])'),
               C('Numbers', 11, 'text', '=IF([Tickets]="","",IF([Tickets]<1,"check",IF(COUNTIFS({First number},"<="&[Last number],{Last number},">="&[First number])>1,"twice","ok")))')],
     [('Asha Vale', '555 0102', 'Mira', 1, 10, 20), ('Noel Hart', '555 0117', 'Mira', 11, 15, 10), ('Rosa Field', 'rosa@example.com', 'Theo', 16, 25, None), ('Ivo Brandt', '555 0164', 'Theo', 26, 30, 10), ('Lena Moss', '555 0139', 'Mira', 30, 34, 10)],
     rules=(('OR([Numbers]="twice",[Numbers]="check")', 'stop', 'Numbers'), ('AND(ISNUMBER([Open]),[Open]>0)', 'soon', 'Open')))],
  P('Who bought which numbers, who still has to pay, and a warning for a number sold twice.',
    'A raffle goes wrong at two moments: when a number was sold twice, and when nobody can find the winner. This raffle ticket tracker keeps the numbers of each buyer with a way to reach them, and marks double numbers before the draw.',
    ('Type the cost of one ticket and of the prizes.', 'Write one line for each buyer, with the first and the last number of the strip.', 'Before the draw look for the words “twice” and “check”, and call the open lines.'),
    ('COUNTIFS looks for lines whose numbers overlap with this line. A line always finds itself, so more than one means that a number was sold twice.', 'Numbers'),
    ('Selling from two rolls that begin with the same number.', 'Writing only first names. There will be two Annas.', 'Counting tickets that nobody has paid for.'),
    (('How do I draw a winner?', 'Put the paper stubs into a box and let a child draw. Then look for the number between the first and the last number.'), ('Do I need a permit for a raffle?', 'In many places there are rules. Ask your town before you sell the first ticket.'), ('What if a buyer takes single numbers?', 'Write one line for each number, with the same first and last number.'))),
  want=(('Tickets sold', lambda r, f: 35), ('Money received', lambda r, f: 50), ('Still open', lambda r, f: 20), ('col:Numbers', lambda r, f: ['ok', 'ok', 'ok', 'twice', 'twice'])), words=('event', 'fundraising', 'sales'), topic='', tab='Raffle', wide=True)

S('cleaning-log-sheet', 'Cleaning Log Sheet', 'work', 'cleaning log sheet template',
  'Print it for the door, or fill it in here. The table on the right counts each room.',
  [F(('Place', 'text', 'Harbor Lane Cafe'), ('Month', 'month', '2027-01-01')),
   K(('Times cleaned', '=COUNTA({Room})', 'int'), ('Not checked yet', '=COUNTA({Room})-COUNTA({Checked by})', 'int')),
   T('c', 30, [C('Date', 13, 'date'), C('Time', 9, 'time'), C('Room', 16, opts=['Toilet 1', 'Toilet 2', 'Kitchen', 'Guest room', 'Entrance', 'Store room']), C('What was done', 28), C('Cleaned by', 14), C('Checked by', 14)],
     [('01-18', '08:00', 'Toilet 1', 'Floor, sink, paper', 'Noel', 'Rosa'), ('01-18', '08:20', 'Toilet 2', 'Floor, sink, soap', 'Noel', 'Rosa'), ('01-18', '16:30', 'Kitchen', 'Worktops and bins', 'Mira', 'Rosa'), ('01-19', '08:05', 'Toilet 1', 'Floor, sink', 'Theo', None), ('01-19', '10:15', 'Entrance', 'Door glass, mats', 'Theo', None)], height=20),
   T('r', 6, [C('Rooms', 14, fix=['Toilet 1', 'Toilet 2', 'Kitchen', 'Guest room', 'Entrance', 'Store room']), C('Times', 8, 'int', '=COUNTIF({c.Room},[Rooms])'),
              C('Last time', 13, 'date', '=IF([Times]=0,"",SUMPRODUCT(MAX(({c.Room}=[Rooms])*{c.Date})))')], right=True, rules=(('[Times]=0', 'soon'),))],
  P('Date, time, room and two names, with a count and the last day for every room.',
    'Guests judge a cafe by its toilet, and a log on the door shows that somebody looks after it. This cleaning log sheet works on paper with a pen. When you type the lines, you also see which room was forgotten.',
    ('Write your rooms into the small table on the right, and into the menu if you need others.', 'Add one line each time, with the name of the person who cleaned.', 'Let a second person check, and write the name behind it.'),
    ('The formula keeps only the dates of this room and takes the latest one. Every other line counts as zero.', 'Last time'),
    ('Signing the whole week on Monday. Then the sheet proves nothing.', 'Writing “cleaned” everywhere. Name the things: floor, sink, soap.', 'Keeping the full pages nowhere. A folder in the office is enough.'),
    (('How often should a toilet be cleaned?', 'It depends on the number of guests and on your local rules. Choose a rhythm, and use the log to see if it happens.'), ('Can I hang it on the door?', 'Yes. Print the empty tab, one page for 30 cleanings.'), ('How do I change the rooms in the menu?', 'Select the cells below “Room” and open Data, Data validation. Type your own rooms.'))),
  want=(('Times cleaned', lambda r, f: 5), ('Not checked yet', lambda r, f: 2), ('col:r.Times', lambda r, f: [2, 1, 1, 0, 1, 0])), words=('cleaning', 'home', 'maintenance'), topic='small-business', tab='Cleaning', wide=True)

S('chore-chart', 'Chore Chart', 'home', 'weekly chore chart excel template',
  'An x for every day a job is done. Points add up for each person.',
  [F(('Family', 'text', 'Family Hart'), ('Week from', 'date', '2027-01-18')),
   K(('Jobs done', '=SUM({Done})', 'int'), ('Points together', '=SUM({Score})', 'int')),
   T('c', 20, [C('Job', 24), C('Who', 12), C('Points each', 8, 'int')] + [C(d, 6, 'mark') for d in _DAYS] + [C('Done', 7, 'int', '=IF([Job]="","",COUNTIF([Mon]:[Sun],"x"))'), C('Score', 8, 'int', '=IF([Job]="","",[Done]*[Points each])')],
     [('Set the table', 'Mira', 1, 'x', 'x', None, 'x', 'x'), ('Dishwasher', 'Theo', 2, 'x', None, 'x', None, 'x'), ('Take out the bins', 'Theo', 2, None, 'x'), ('Feed the cat', 'Mira', 1, 'x', 'x', 'x', 'x', 'x', 'x', 'x'), ('Vacuum the stairs', 'Noel', 3, None, None, None, None, None, 'x')], height=20),
   T('p', 6, [C('Person', 14, fix=['Mira', 'Theo', 'Noel']), C('Points', 9, 'int', '=IF([Person]="","",SUMIF({c.Who},[Person],{c.Score}))')], right=True)],
  P('Jobs, names and seven boxes for the week, with fair points for the harder jobs.',
    'Every family has the same talk about who does more. On this chore chart each job has a name and points: feeding the cat counts one, vacuuming the stairs three. On Sunday the small table shows the week without a discussion.',
    ('Write the jobs of a normal week and who does them.', 'Agree on points together. A job that nobody likes gets more.', 'Put an x on the day it is done, and copy the tab for the next week.'),
    ('COUNTIF counts the x from Monday to Sunday. The number of days times the points of the job is the score of the line.', 'Score'),
    ('Twenty jobs in the first week. Start with six.', 'Taking points away as a punishment. Nobody looks at the chart after that.', 'Another spelling of a name. “Theo ” with a space gets no points.'),
    (('What are the points good for?', 'That is up to you: choosing the film, a later bedtime on Friday, or only a fair feeling.'), ('Can I print it for the fridge?', 'Yes. The empty tab prints on one page, with boxes for a pen.'), ('How do I change the names?', 'Type yours into the small table on the right. The points follow.'))),
  want=(('Jobs done', lambda r, f: 4 + 3 + 1 + 7 + 1), ('col:p.Points', lambda r, f: [11, 8, 3])), words=('home', 'habit', 'cleaning', 'planner'), topic='planners-2027', tab='Chores', wide=True)

S('score-sheet', 'Score Sheet', 'events', 'score sheet excel template',
  'Write the players and the points of each round. Total and place count by themselves.',
  [F(('Game', 'text', 'Card evening'), ('Date', 'date', '2027-02-06'), ('Best is', 'text', 'highest', ['highest', 'lowest'])),
   K(('In front', '=IF(COUNT({Total})=0,"",INDEX({Player},MATCH(1,{Place},0)))', 'text'), ('Rounds played', '=MAX({Played})', 'int')),
   T('s', 10, [C('Player', 18)] + [C(f'R{n}', 7, 'int') for n in range(1, 11)] + [C('Played', 8, 'int', '=IF([Player]="","",COUNT([R1]:[R10]))'), C('Total', 9, 'int', '=IF(OR([Played]="",[Played]=0),"",SUM([R1]:[R10]))'),
               C('Place', 8, 'int', '=IF([Total]="","",1+COUNTIF({Total},IF(@Best is@="lowest","<",">")&[Total]))')],
     [('Asha', 12, 8, 15, 4), ('Noel', 9, 14, 6, 11), ('Mira', 20, 3, 7, 13), ('Theo', 5, 10, 9, 8)], height=24, rules=(('[Place]=1', 'good'),))],
  P('Ten players, ten rounds, the total and the place, for games with high or low points.',
    'The paper with the points is always the one that gets a glass put on it. This score sheet adds up ten rounds for up to ten players and shows the leader after every round. In games where few points are good, you change one word.',
    ('Write the players in the order they sit.', 'Choose whether the highest or the lowest total wins.', 'Type the points after each round. The green line is in front.'),
    ('The place is one plus the number of players with a better total. Two equal totals share the place.', 'Place'),
    ('Leaving a cell empty when somebody made no points. Type 0, or the rounds do not match.', 'Changing the word at the top in the middle of a game.', 'Typing minus points without the minus sign.'),
    (('Can I print it and write by hand?', 'Yes. The empty tab has ten lines and ten rounds on one page.'), ('We play more than ten rounds. What now?', 'Copy the tab. Type the total of the first page as round 1 of the second.'), ('Does it work for teams?', 'Yes, write a team where the sheet says player.'))),
  want=(('In front', lambda r, f: 'Mira'), ('Rounds played', lambda r, f: 4), ('col:Total', lambda r, f: [39, 40, 43, 32]), ('col:Place', lambda r, f: [3, 2, 1, 4])), words=('event', 'team', 'habit'), topic='', tab='Points', wide=True)

S('job-costing-sheet', 'Job Costing Sheet', 'work', 'job costing template excel',
  'What a job should cost and what it really cost, line by line, next to your quote.',
  [F(('Job', 'text', 'Garden fence, Mill Road'), ('Client', 'text', 'Noel Hart'), ('Quote without tax', 'money', 1850), ('Finished on', 'date', '2027-03-19')),
   K(('Planned cost', '=SUM({Plan})', 'money'), ('Real cost', '=SUM({Real})', 'money'), ('Profit', '=IF(@Quote without tax@="","",@Quote without tax@-@Real cost@)', 'money'), ('Margin', '=IF(OR(@Profit@="",@Quote without tax@=0),"",@Profit@/@Quote without tax@)', 'pct1')),
   T('j', 28, [C('Kind', 13, opts=['Work', 'Material', 'Machine', 'Travel', 'Other']), C('What', 28), C('Unit', 9), C('Cost each', 10, 'money'), C('Planned pieces', 9, 'num'), C('Used pieces', 9, 'num'), C('Plan', 11, 'money', '=IF(OR([Cost each]="",[Planned pieces]=""),"",[Cost each]*[Planned pieces])'),
               C('Real', 11, 'money', '=IF(OR([Cost each]="",[Used pieces]=""),"",[Cost each]*[Used pieces])'), C('More than planned', 11, 'money', '=IF(OR([Plan]="",[Real]=""),"",[Real]-[Plan])')],
     [('Material', 'Oak posts', 'piece', 18, 14, 14), ('Material', 'Boards, 2 m', 'piece', 6.5, 60, 66), ('Material', 'Concrete', 'bag', 5.2, 14, 16), ('Work', 'Two people', 'hour', 28, 20, 25), ('Machine', 'Post hole digger', 'day', 65, 1, 1), ('Travel', 'Van', 'trip', 15, 2, 3)], rules=(('AND(ISNUMBER([More than planned]),[More than planned]>0)', 'soon', 'More than planned'),)),
   T('k', 5, [C('Costs by kind', 14, fix=['Work', 'Material', 'Machine', 'Travel', 'Other']), C('Real ', 11, 'money', '=SUMIF({j.Kind},[Costs by kind],{j.Real})')], right=True)],
  P('Planned and real cost of one job, with the profit and the margin that is left.',
    'A full order book can still lose money. The hours are usually the reason: planned twenty, needed twenty-five. This job costing sheet puts plan and reality side by side, so the next quote is better than the last one.',
    ('Copy the numbers of your quote into the columns for the plan.', 'During the job write what you really used, best on the same day.', 'After the job look at the yellow cells, and change your next quote.'),
    ('The profit is the quote minus all real costs. Divided by the quote it is the margin.', 'Margin'),
    ('Leaving out your own hours. They are the largest cost.', 'Writing the material with tax and the quote without it.', 'Filling the page in weeks later from memory.'),
    (('What cost do I use for an hour of work?', 'The wage and everything you pay on top of it, not the rate on your invoice.'), ('Where do rent and insurance go?', 'Not into a single job. The margin has to pay for them, so it must not be zero.'), ('Can I use it for several jobs?', 'Make a copy of the tab for each job, and keep them in one file.'))),
  want=(('Planned cost', lambda r, f: 252 + 390 + 72.8 + 560 + 65 + 30), ('Real cost', lambda r, f: 252 + 429 + 83.2 + 700 + 65 + 45), ('Margin', lambda r, f: (1850 - 1574.2) / 1850), ('col:k.Real ', lambda r, f: [700, 764.2, 65, 45, 0])), words=('invoice', 'client', 'business', 'expense'), topic='small-business', tab='Job', wide=True)

S('risk-register', 'Risk Register', 'work', 'risk register template excel',
  'Chance and damage from 1 to 5. The product says what to talk about first.',
  [F(('Project', 'text', 'Summer market'), ('Updated on', 'date', '2027-02-15')),
   K(('Open risks', '=COUNTIFS({What could happen},"<>",{State},"<>closed")', 'int'), ('High', '=COUNTIFS({Level},"high",{State},"<>closed")', 'int'), ('Nobody named', '=COUNTIFS({What could happen},"<>",{Who},"")', 'int')),
   T('r', 24, [C('No.', 6, 'int'), C('What could happen', 30, wrap=True), C('Chance (1-5)', 8, 'int', opts=['1', '2', '3', '4', '5']), C('Damage (1-5)', 9, 'int', opts=['1', '2', '3', '4', '5']), C('Score', 8, 'int', '=IF(OR([Chance (1-5)]="",[Damage (1-5)]=""),"",[Chance (1-5)]*[Damage (1-5)])'),
               C('Level', 10, 'text', '=IF([Score]="","",IF([Score]>=15,"high",IF([Score]>=8,"middle","low")))'), C('What we do about it', 32, wrap=True), C('Who', 12), C('Until', 13, 'date'), C('State', 10, opts=['open', 'in work', 'closed'])],
     [(1, 'Heavy rain on the day', 3, 5, 'Reserve the hall as plan B', 'Theo', '03-01', 'in work'), (2, 'The permit comes late', 2, 5, 'Hand in the form in February', 'Asha', '02-20', 'open'), (3, 'Too few helpers', 4, 4, 'Sign-up sheet, ask the club', 'Mira', '04-15', 'open'), (4, 'Card reader fails', 2, 2, 'Bring change and a second one', 'Noel', '05-10', 'open'), (5, 'The band cancels', 2, 4, 'Second band has been asked', 'Theo', '03-10', 'closed')], height=30,
     rules=(('[Level]="high"', 'stop', 'Level'), ('[Level]="middle"', 'soon', 'Level'), ('[Level]="low"', 'good', 'Level'), ('[State]="closed"', 'quiet', 'State')))],
  P('Risks with chance, damage, a level in colour, and a person who takes care of each.',
    'Most trouble in a project was known to somebody weeks before. A risk register is the place where it gets written down, with a number, an answer and a name. Ten honest lines are worth more than fifty careful ones.',
    ('Ask everybody: what could stop us? Write one line for each answer.', 'Give the chance and the damage a number from 1 to 5.', 'Write what you do about the red lines, who does it and until when.'),
    ('Chance times damage gives a score from 1 to 25. From 15 it is high, from 8 middle, below that low.', 'Level'),
    ('Writing “bad weather” without an answer to it.', 'Giving every risk a 3. Then nothing comes first.', 'Filling it in at the start and never opening it again. Five minutes in each meeting are enough.'),
    (('What is the difference between a risk and a problem?', 'A risk may happen. A problem already has; it belongs on the list of tasks.'), ('Can I change the limits 15 and 8?', 'Yes. Change the two numbers in the first cell below “Level” and pull the formula down.'), ('How do I put the largest risk on top?', 'Select the lines with all columns and sort by “Score”, largest first.'))),
  want=(('Open risks', lambda r, f: 4), ('High', lambda r, f: 2), ('col:Level', lambda r, f: ['high', 'middle', 'high', 'low', 'middle'])), words=('project', 'client', 'business', 'planner'), topic='small-business', tab='Risks', wide=True)

S('garden-planner', 'Garden Planner', 'home', 'garden planner spreadsheet',
  'Plants, distance and days to harvest. Rows, plants and harvest days are worked out.',
  [F(('Garden', 'text', 'Bed by the fence'), ('Row length in cm', 'int', 240)),
   K(('Kinds of plants', '=COUNTA({Plant})', 'int'), ('Plants together', '=SUM({Plants})', 'int'), ('First harvest', '=IF(COUNT({Harvest from})=0,"",MIN({Harvest from}))', 'date')),
   T('g', 26, [C('Plant', 20), C('Bed', 9), C('Rows', 7, 'int'), C('Distance in cm', 10, 'int'), C('Plants', 8, 'int', '=IF(OR([Rows]="",[Distance in cm]="",[Distance in cm]=0,@Row length in cm@=""),"",[Rows]*INT(@Row length in cm@/[Distance in cm]))'), C('Sow or plant on', 13, 'date'), C('Days to harvest', 9, 'int'),
               C('Harvest from', 13, 'date', '=IF(OR([Sow or plant on]="",[Days to harvest]=""),"",[Sow or plant on]+[Days to harvest])'), C('Good neighbour', 18), C('Note', 24)],
     [('Radish', 'A', 2, 5, '04-03', 28, 'Lettuce', 'Sow again after two weeks'), ('Lettuce', 'A', 1, 25, '04-10', 55, 'Radish', ''), ('Carrots', 'B', 3, 6, '04-17', 85, 'Onions', 'Thin them out'), ('Bush beans', 'C', 2, 12, '05-20', 60, 'Potatoes', 'After the last frost'), ('Tomatoes', 'D', 1, 60, '05-22', 75, 'Basil', 'Young plants, with sticks')])],
  P('How many plants fit into your rows, when they go in and when you can harvest.',
    'In March everybody buys too many seeds. This garden planner counts how many plants really fit into a row, and shows which week brings everything at once. The numbers for distance and days stand on the seed packet.',
    ('Measure your rows in centimetres.', 'Copy distance and days to harvest from the packet.', 'Change a sowing day when too much ripens in the same week.'),
    ('The harvest begins on the sowing day plus the number of days on the packet. Weather can move it by a week or two.', 'Harvest from'),
    ('Trusting the small size of young plants. The distance is for the grown ones.', 'Sowing all the radishes on one day.', 'Forgetting where the tomatoes stood last year. Keep the old page.'),
    (('Can I use inches?', 'Yes. Use inches for the row and for the distance; the count stays right.'), ('When is the last frost?', 'It depends on your place. A neighbour or your local weather service knows the usual date.'), ('Does it work for pots?', 'Yes. Type the length of the box as the row length, and one row for each box.'))),
  want=(('Plants together', lambda r, f: 96 + 9 + 120 + 40 + 4), ('col:Harvest from', lambda r, f: [__import__('datetime').date(2027, 5, 1), __import__('datetime').date(2027, 6, 4)])), words=('home', 'planner', 'habit'), topic='planners-2027', tab='Garden', wide=True)

S('book-list', 'Book List', 'home', 'book list spreadsheet template',
  'Your books with shelf, state and the person who has borrowed one.',
  [F(('Library of', 'text', 'Family Vale'), ('Today', 'date', '2027-01-20')),
   K(('Books', '=COUNTA({Title})', 'int'), ('Read', '=COUNTIF({State},"read")', 'int'), ('Lent out', '=COUNTIFS({Lent to},"<>",{Back on},"")', 'int')),
   T('b', 30, [C('Title', 30), C('Author', 20), C('Shelf', 10), C('State', 10, opts=['new', 'reading', 'read']), C('Stars (1-5)', 8, 'int'), C('Lent to', 14), C('Lent on', 13, 'date'), C('Back on', 13, 'date'), C('Days away', 9, 'int', '=IF(OR([Lent on]="",AND([Back on]="",@Today@="")),"",IF([Back on]="",@Today@,[Back on])-[Lent on])')],
     [('The Quiet Harbor', 'L. Moss', 'A2', 'read', 4, 'Theo', '2026-11-08', None), ('Bread for Beginners', 'R. Field', 'Kitchen', 'reading', None, None, None, None), ('Night Train North', 'O. Brandt', 'A2', 'read', 5, 'Mira', '2026-12-01', '2027-01-05'), ('A Garden in Pots', 'S. Lane', 'B1', 'new', None, None, None, None)],
     rules=(('AND([Lent on]<>"",[Back on]="",ISNUMBER([Days away]),[Days away]>60)', 'soon', 'Days away'),))],
  P('Title, author, shelf and stars, and how long a friend has had your book.',
    'Two things happen to people with many books: they buy one twice, and they forget who has the best one. This book list answers both questions with a short search, in the shop or on the sofa.',
    ('Begin with one shelf, about ten minutes.', 'Give each book a state and, after reading, one to five stars.', 'When you lend a book, write the name and the date at once.'),
    ('The days run from the date you lent it until it came back, or until today when it is still away.', 'Days away'),
    ('Waiting until there is time for all the books. One shelf a week is fine.', 'Writing the author in three different ways.', 'Keeping the list only at home. In the bookshop you need it on the phone.'),
    (('How do I find a book?', 'Press Ctrl and F, or Command and F on a Mac, and type a part of the title.'), ('Can I sort by author?', 'Yes. Select all columns of the lines and sort by “Author”. Write the last name first if you want that order.'), ('Is it good for a class library?', 'Yes, write the names of the children under “Lent to”. For reading minutes there is a separate free reading log.'))),
  want=(('Books', lambda r, f: 4), ('Lent out', lambda r, f: 1), ('col:Days away', lambda r, f: [73, None, 35, None])), words=('student', 'home', 'inventory', 'college'), topic='students', tab='Books', wide=True)

S('lesson-plan-template', 'Lesson Plan', 'school', 'lesson plan template excel',
  'Type the start and the minutes of each step. The times follow, and you see if it fits.',
  [F(('Class', 'text', '7b, Geography'), ('Date', 'date', '2027-02-03'), ('Topic', 'text', 'How rivers shape a valley'), ('Start', 'time', '09:40'), ('Minutes we have', 'int', 45), ('Goal', 'text', 'Explain one river bend')),
   K(('Minutes planned', '=SUM({Minutes})', 'int'), ('Minutes left', '=IF(@Minutes we have@="","",@Minutes we have@-@Minutes planned@)', 'int'), ('End', '=IF(@Start@="","",@Start@+@Minutes planned@/1440)', 'time')),
   T('l', 14, [C('Step', 18), C('Minutes', 9, 'int'), C('From', 9, 'time', '=IF(OR([Minutes]="",@Start@=""),"",@Start@+(SUM({Minutes^})-[Minutes])/1440)'), C('To', 9, 'time', '=IF([From]="","",[From]+[Minutes]/1440)'), C('What I do', 30, wrap=True), C('What the class does', 30, wrap=True), C('Material', 20, wrap=True)],
     [('Welcome', 5, 'Show a photo of a river from above', 'Say what they notice', 'Photo'), ('Question', 5, 'Why is the river not straight?', 'Guess in pairs', 'Board'), ('Experiment', 15, 'Help with sand and water', 'Pour, watch, draw', 'Two trays, sand'), ('Explain', 10, 'Collect the drawings', 'Label the two banks', 'Worksheet'), ('Check', 8, 'Ask three questions', 'Answer on a card', 'Cards')], height=34),
   N('After the lesson: what worked, and what do I change next time?')],
  P('A lesson minute by minute: the times, what you do, what the class does, and the material.',
    'A lesson of 45 minutes is rarely 45 minutes long. This lesson plan adds up your steps and shows the clock time of each one, so a glance at the wall tells you if you are late. One page fits next to your laptop.',
    ('Write the goal first, in words a pupil would use.', 'Give every step its minutes, and leave three for the end.', 'Fill in what the class does. If that column stays empty, you talk too much.'),
    ('All minutes from the first step up to this one, minus its own, are added to the start. One minute is 1/1440 of a day.', 'From'),
    ('Planning every single minute. Two or three must stay free.', 'A goal such as “treat rivers”. Write what they can do afterwards.', 'Forgetting the time for handing out trays and collecting them.'),
    (('Can I use it for a week?', 'Copy the tab for each lesson, and name the tabs Mon 2, Tue 4 and so on.'), ('Does it work for a workshop or a training?', 'Yes. Type 180 minutes, and add breaks as steps of their own.'), ('Can I change a time by hand?', 'Change the minutes instead. A typed time would delete the formula.'))),
  want=(('Minutes planned', lambda r, f: 43), ('Minutes left', lambda r, f: 2), ('col:From', lambda r, f: [580 / 1440, 585 / 1440, 590 / 1440, 605 / 1440, 615 / 1440])), words=('student', 'study', 'college', 'planner'), topic='students', tab='Lesson', wide=True)
