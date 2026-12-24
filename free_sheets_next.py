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
