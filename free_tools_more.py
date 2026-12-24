"""Eight more free tools (job U3-I): makers that print one page. Same rules as free_tools.py: a form, a pure calc(v),
a show(r, v) that only turns the result into text, no network, no currency. free_tools adds them to its TOOLS."""

MONTH_JS = """
function days(year,month){return new Date(Date.UTC(year,month,0)).getUTCDate();}
function weeks(year,month,first,cell){var lead=(new Date(Date.UTC(year,month-1,1)).getUTCDay()-first+7)%7,n=days(year,month),out=[],row=[],i;
  for(i=0;i<lead;i++)row.push('');for(i=1;i<=n;i++){row.push(cell(i));if(row.length===7){out.push(row);row=[];}}
  if(row.length){while(row.length<7)row.push('');out.push(row);}return out;}
function names(first){var d=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];return d.slice(first).concat(d.slice(0,first));}
function words(s,max){return String(s||'').split(',').map(function(x){return x.trim();}).filter(Boolean).slice(0,max);}
"""
DAY_JS = """
function add(iso,n){var d=new Date(iso+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10);}
function good(iso){return /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(iso||'')&&!isNaN(new Date(iso+'T00:00:00Z'));}
"""
SAY_JS = """
function say(iso){var d=new Date(iso+'T00:00:00Z');return ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][d.getUTCDay()]+' '+d.getUTCDate()+' '+MONTHS[d.getUTCMonth()].slice(0,3)+' '+d.getUTCFullYear();}
"""


def more(F, ROWS, MONTHS_JS):
    names = "January February March April May June July August September October November December".split()
    month = lambda n: F("month", "Month of 2027", str(n), "select", options=[(str(i), m) for i, m in enumerate(names, 1)])
    first = F("first", "First day of the week", "0", "select", options=[("0", "Sunday"), ("1", "Monday")])
    return [
        dict(slug="bill-calendar-maker", title="Bill Calendar Maker: Due Dates and Paydays", short="Bill calendar maker",
             line="Your bills on a month page, next to your paydays.",
             desc="Free bill calendar maker. Type your bills and paydays, see which payday covers which bill, and print the month on one page.",
             intro="Type each bill with its due day and your two paydays. The maker writes the bills on a calendar page and adds up what each payday has to cover.",
             topic="budget", product=("subscription", "bill", "budget"), guide=("bill calendar", "yearly bills", "renewal"),
             fields=[ROWS("bills", "Your bills", [("name", "Bill", "text"), ("day", "Due day", "number"), ("amount", "Amount", "number")],
                          [("Rent", 3, 900), ("Phone", 8, 30), ("Power", 18, 80), ("Internet", 20, 40), ("Insurance", 21, 60), ("", "", ""), ("", "", ""), ("", "", "")]),
                     month(1), first, F("pay1", "First payday (day of the month)", 1, min=1, max=31, step=1),
                     F("pay2", "Second payday (0 = only one)", 15, min=0, max=31, step=1), F("early", "Write bills this many days early", 2, min=0, max=10, step=1)],
             js=MONTHS_JS + MONTH_JS + """
function calc(v){var m=+v.month,n=days(2027,m),two=v.pay2>0,a=Math.min(n,Math.max(1,Math.floor(v.pay1))),b=two?Math.min(n,Math.floor(v.pay2)):0,p=two?[Math.min(a,b),Math.max(a,b)]:[a],
  sums=p.map(function(){return 0;}),cells={},list=[];
  p.forEach(function(d){cells[d]=['Payday'];});
  v.bills.forEach(function(x){if(!x.name||!(x.day>0))return;var due=Math.min(n,Math.floor(x.day)),w=Math.max(1,due-Math.floor(v.early)),k=p.length-1;
    if(two&&w>=p[0]&&w<p[1])k=0;sums[k]+=Math.max(0,x.amount);(cells[w]=cells[w]||[]).push(x.name);list.push({name:x.name,due:due,write:w,pay:p[k]});});
  return {month:m,paydays:p,sums:sums,cells:cells,list:list,weeks:weeks(2027,m,+v.first,function(d){return d+(cells[d]?' '+cells[d].join(', '):'');})};}
""", show="""
function show(r,v){return {big:r.paydays.map(function(d,i){return 'Payday '+d+': '+num(r.sums[i]);}).join('  '),
  line:'Bills to pay from each payday. A bill before the first payday waits for the last payday of the month before.',
  tables:[{name:MONTHS[r.month-1]+' 2027',head:names(+v.first),rows:r.weeks}]};}
""",
             steps=["Look at the bank records of two months and type each bill once.", "Type your paydays. Write 0 if you have only one.",
                    "Print the page and tick a bill when it has left your account.", "Change the month and print the next page."],
             about="The maker writes each bill a few days before its due day, because a payment can take time. If one payday has to cover much more than the other, ask one company whether the due day can move. Some do this and others do not.",
             faq=[("Are my bills saved?", "No. Everything stays inside this page. Print it or save it as a PDF from the print window."),
                  ("What about a bill on day 31?", "In a shorter month it is counted on the last day."),
                  ("Can I use it for yearly bills?", "Yes. Type the bill only when you print the month in which it is due.")]),
        dict(slug="no-spend-month-tracker", title="No-Spend Month Tracker With Your Own Rules", short="No-spend month tracker",
             line="Your rules and a box for each day, on one page.",
             desc="Free no-spend month tracker. Write what is still allowed and what you pause, pick a month of 2027 and print the page.",
             intro="Write your own rules, pick the month, and print a page with a box for each day. Cross out every day without a purchase from your pause list.",
             topic="budget", product=("subscription", "budget", "expense"), guide=("no-spend", "January budget", "category"),
             fields=[month(1), first, F("yes", "Still allowed", "Rent, bills, groceries, the way to work", "text"),
                     F("no", "Paused this month", "Takeaway, clothes, things for the home", "text"), F("plan", "Exceptions you know now", "One birthday present", "text")],
             js=MONTHS_JS + MONTH_JS + """
function calc(v){var m=+v.month;return {month:m,days:days(2027,m),yes:words(v.yes,12),no:words(v.no,12),plan:words(v.plan,6),weeks:weeks(2027,m,+v.first,String)};}
""", show="""
function show(r,v){var t=[];if(r.yes.length)t.push('Still allowed: '+r.yes.join(', ')+'.');if(r.no.length)t.push('Paused: '+r.no.join(', ')+'.');if(r.plan.length)t.push('Planned: '+r.plan.join(', ')+'.');
  return {big:'No-spend '+MONTHS[r.month-1]+': '+r.days+' days',line:t.join(' '),tables:[{name:MONTHS[r.month-1]+' 2027',head:names(+v.first),rows:r.weeks}]};}
""",
             steps=["Write your rules before the first day.", "Print the page and put it where you see it in the evening.",
                    "Cross out each day without a paused purchase.", "On other days write one word about what happened."],
             about="There is no official list for a no-spend month, so your own list is the right one. Keep the pause list short. A month with twenty crosses tells you more about your habits than a strict plan that ends in the first week.",
             faq=[("Do groceries count?", "That is your rule. Most people allow food at home and pause takeaway."),
                  ("What if I slip?", "Leave the box open, write one word, and go on the next day."),
                  ("Can I begin in the middle of a month?", "Yes. Print two months and draw a line at your first day.")]),
        dict(slug="meal-plan-maker", title="Weekly Meal Plan Maker With a Shopping List", short="Meal plan maker",
             line="Seven dinners and one sorted shopping list.",
             desc="Free weekly meal plan maker. Type your dinners and what you need, get one shopping list sorted for the shop, and print both.",
             intro="Type a dinner for each day and what you still have to buy. The maker puts equal things together and sorts the list the way you walk through a shop.",
             topic="planners-2027", product=("planner", "habit", "2027"), guide=("dinners", "weekly schedule", "weekly planning"),
             fields=[ROWS("meals", "Your week", [("day", "Day", "text"), ("dinner", "Dinner", "text"), ("buy", "To buy, with commas", "text")],
                          [("Monday", "Pasta with tomato sauce", "Pasta, tomatoes, salad"), ("Tuesday", "Rice with vegetables", "Rice, carrots, eggs"), ("Wednesday", "Leftovers", ""),
                           ("Thursday", "Soup and bread", "Onions, carrots, bread"), ("Friday", "Baked potatoes", "Potatoes, beans, yoghurt"), ("Saturday", "Open", ""), ("Sunday", "Something new", "")]),
                     F("extra", "Other things for the list", "Milk, coffee, soap", "text")],
             js=MONTH_JS + """
var PLACES=[['Fruit and vegetables',/\\b(?:apple|banana|orange|lemon|berr|grape|tomato|salad|lettuce|carrot|onion|garlic|potato|pepper|cucumber|spinach|broccoli|cabbage|mushroom|herb|vegetable|fruit|courgette|zucchini|avocado|ginger)/],
  ['Bread',/\\b(?:bread|roll|bun|toast|tortilla|wrap|bagel)/],['Fridge',/\\b(?:milk|yog|cheese|butter|cream|egg|tofu|chicken|beef|pork|ham|sausage|meat|juice)/],
  ['Dry and tins',/\\b(?:pasta|rice|noodle|flour|sugar|salt|spice|oil|vinegar|bean|lentil|chickpea|oat|cereal|sauce|tin|cans|stock|nut|peanut|coffee|tea)/],['Home',/\\b(?:soap|paper|bag|clean|sponge|foil|shampoo|tooth)/]];
function place(x){for(var i=0;i<PLACES.length;i++)if(PLACES[i][1].test(x.toLowerCase()))return PLACES[i][0];return 'Other';}
function calc(v){var count={},label={},order=[];
  v.meals.map(function(m){return m.buy;}).concat([v.extra]).forEach(function(s){words(s,20).forEach(function(x){var k=x.toLowerCase();if(!count[k]){count[k]=0;label[k]=x;order.push(k);}count[k]++;});});
  var groups=PLACES.map(function(p){return p[0];}).concat(['Other']).map(function(g){return [g,order.filter(function(k){return place(k)===g;}).map(function(k){return label[k]+(count[k]>1?' x'+count[k]:'');})];}).filter(function(g){return g[1].length;});
  return {meals:v.meals.filter(function(m){return m.dinner;}),groups:groups,items:order.length};}
""", show="""
function show(r){if(!r.meals.length&&!r.items)return {big:'Type a dinner to begin',line:''};
  return {big:r.meals.length+' days planned, '+r.items+' things to buy',line:'',tables:[{name:'Dinners',head:['Day','Dinner'],rows:r.meals.map(function(m){return [m.day,m.dinner];})}].concat(
    r.items?[{name:'Shopping list',head:['Place','Things'],rows:r.groups.map(function(g){return [g[0],g[1].join(', ')];})}]:[])};}
""",
             steps=["Mark the busy evenings and give them the quickest dinners.", "Look into the fridge first, then type what is missing.",
                    "Print the page, or take a picture of the list.", "Keep the page. Next month you can use the week again."],
             about="Five planned dinners are enough for most weeks. Leave two evenings open for leftovers. The maker sorts by common words, so a thing it does not know goes to Other at the end of the list.",
             faq=[("Does it count amounts?", "It counts how often a thing is written. Add the amount yourself, for example 500 g rice."),
                  ("Does it give advice about food?", "No. It sorts what you type. For a special diet, follow the advice you were given."),
                  ("Is my plan saved?", "No. Print it or save it as a PDF from the print window.")]),
        dict(slug="chore-chart-maker", title="Chore Chart Maker: Fair Turns for the Family", short="Chore chart maker",
             line="Jobs, days and names that change every week.",
             desc="Free chore chart maker. Type the names and the jobs, and get a chart in which the names move on every week. Print it on one page.",
             intro="Type who lives with you and which jobs there are. The names move on by one every week, so that everybody gets every job once.",
             topic="planners-2027", product=("planner", "habit", "2027"), guide=("chore chart", "cleaning", "weekly planning"),
             fields=[ROWS("jobs", "The jobs", [("name", "Job", "text"), ("day", "Day", "text")],
                          [("Dishes", "every day"), ("Floors", "Saturday"), ("Bins and table", "Thursday"), ("Bathroom", "Sunday"), ("", ""), ("", ""), ("", ""), ("", "")]),
                     F("people", "Names, with a comma between them", "Ana, Ben, Mia", "text"), F("weeks", "Weeks on the page", 3, min=1, max=6, step=1)],
             js=MONTH_JS + """
function calc(v){var p=words(v.people,8),n=Math.min(6,Math.max(1,Math.floor(v.weeks||1))),jobs=v.jobs.filter(function(j){return j.name;}),count={};
  p.forEach(function(x){count[x]=0;});
  var rows=p.length?jobs.map(function(j,c){var r=[j.name,j.day];for(var w=0;w<n;w++){var x=p[(((c-w)%p.length)+p.length)%p.length];count[x]++;r.push(x);}return r;}):[];
  return {weeks:n,rows:rows,count:Object.keys(count).map(function(x){return [x,count[x]];})};}
""", show="""
function show(r){if(!r.rows.length)return {big:'Type a name and a job',line:''};var head=['Job','Day'];for(var i=1;i<=r.weeks;i++)head.push('Week '+i);
  return {big:'Chore chart for '+r.weeks+(r.weeks===1?' week':' weeks'),line:'Turns: '+r.count.map(function(x){return x[0]+' '+x[1];}).join(', ')+'.',head:head,rows:r.rows};}
""",
             steps=["Walk through the home and write every job.", "Give each job a day, or write every day.", "Print the chart and put it on the fridge.", "Look at it together on Sunday and swap what does not fit."],
             about="With as many weeks as people, everybody does each job once. Small children can do a part of a job with you. You know best what is safe in your home, so change a name by hand when a job is not right for a child.",
             faq=[("Can one person get fewer turns?", "Yes. Write the other names twice, for example Ana, Ben, Ana, Mia."),
                  ("How many jobs fit?", "Eight on one page. Put small jobs together, such as bins and table."),
                  ("What comes after the last week?", "Begin with week 1 again, or print a new page.")]),
        dict(slug="savings-challenge-maker", title="Savings Challenge Maker: Your Goal, Your Weeks", short="Savings challenge maker",
             line="Type a goal and get an amount for each step.",
             desc="Free savings challenge maker. Type your goal and the number of weeks, choose rising, falling or equal steps, and print the chart.",
             intro="The 52-week challenge has one fixed total. Here you choose the total and the number of steps, and the maker works out the amount for each one.",
             topic="budget", product=("budget", "sinking", "home maintenance"), guide=("52-week", "yearly bills", "sinking fund"),
             fields=[F("goal", "Goal", 1000), F("steps", "Number of steps", 26, min=1, max=60, step=1),
                     F("every", "One step every", "2", "select", options=[("1", "week"), ("2", "two weeks"), ("4", "four weeks")]),
                     F("order", "Order", "up", "select", options=[("up", "Small first"), ("down", "Large first"), ("same", "All the same")])],
             js="""
function calc(v){var n=Math.min(60,Math.max(1,Math.floor(v.steps||1))),goal=Math.round(Math.max(0,v.goal)*100),sum=n*(n+1)/2,a=[],i,used=0;
  for(i=1;i<=n;i++){var c=v.order==='same'?Math.floor(goal/n):Math.floor(goal*i/sum);a.push(c);used+=c;}
  for(i=n-1;used<goal;i=(i+n-1)%n){a[i]++;used++;}
  if(v.order==='down')a.reverse();var t=0;
  return {rows:a.map(function(c,k){t+=c;return {week:k*(+v.every)+1,amount:c/100,total:t/100};}),goal:goal/100,weeks:(n-1)*(+v.every)+1};}
""", show="""
function show(r){if(!r.goal)return {big:'Type a goal',line:''};var a=r.rows.map(function(x){return x.amount;}),half=Math.ceil(r.rows.length/2),out=[],i;
  function cell(x){return x?[String(x.week),num(x.amount),num(x.total)]:['','',''];}
  for(i=0;i<half;i++)out.push(cell(r.rows[i]).concat(cell(r.rows[i+half])));
  return {big:num(r.goal)+' in '+r.rows.length+' steps',line:'Smallest step '+num(Math.min.apply(null,a))+', largest step '+num(Math.max.apply(null,a))+'. The last step is in week '+r.weeks+'.',
    head:['Week','Amount','Total','Week','Amount','Total'],rows:out};}
""",
             steps=["Type the goal and the number of steps.", "Look at the largest step first. Is it possible in that month?", "Print the chart and cross out each step.", "If a step is too large, use more steps or equal ones."],
             about="Rising steps are easy at the start and heavy at the end. Falling steps are the other way round. Equal steps are the least exciting and the easiest to plan. The amounts always add up to your goal exactly.",
             faq=[("Which currency does it use?", "None. Type plain numbers in your own currency."),
                  ("What if I skip a step?", "Leave it open and do it later. The total is the same when every step is crossed out."),
                  ("Is this advice about money?", "No. It is a calculation. Whether you save and how much is your own choice.")]),
        dict(slug="invoice-number-helper", title="Invoice Number Generator With Due Dates", short="Invoice number and due date",
             line="The next invoice numbers and their due dates.",
             desc="Free invoice number generator. Type your format and the last number, and get the next invoice numbers with sent and due dates to copy.",
             intro="Type the start of your invoice numbers, the next number and the days to pay. You get a list of the next invoices for your records.",
             topic="small-business", product=("invoice", "freelance", "client"), guide=("number invoices", "payment reminder", "invoices"),
             fields=[F("prefix", "Start of the number", "2027-", "text"), F("next", "Next number", 1, min=0, step=1), F("digits", "Digits", 3, min=1, max=6, step=1),
                     F("count", "How many invoices", 6, min=1, max=24, step=1), F("date", "First invoice date", "2027-01-05", "date"),
                     F("gap", "Days between invoices", 7, min=0, max=366, step=1), F("days", "Days to pay", 14, min=0, max=180, step=1)],
             js=MONTHS_JS + DAY_JS + """
function calc(v){if(!good(v.date))return {ok:false};var n=Math.min(24,Math.max(1,Math.floor(v.count||1))),out=[],i;
  for(i=0;i<n;i++){var s=String(Math.max(0,Math.floor(v.next))+i),sent=add(v.date,i*Math.max(0,Math.floor(v.gap)));while(s.length<Math.min(6,v.digits))s='0'+s;
    out.push({number:String(v.prefix).trim()+s,sent:sent,due:add(sent,Math.max(0,Math.floor(v.days)))});}
  return {ok:true,rows:out};}
""", show=SAY_JS + """
function show(r){if(!r.ok)return {big:'Type a date',line:''};
  return {big:'Next: '+r.rows[0].number,line:'Due on '+say(r.rows[0].due)+'.',head:['Number','Sent','Due'],rows:r.rows.map(function(x){return [x.number,say(x.sent),say(x.due)];}),
    texts:[['For your list',r.rows.map(function(x){return x.number+', sent '+x.sent+', due '+x.due;}).join('\\n')]]};}
""",
             steps=["Look up the last number you used and type the next one.", "Type the days to pay that you agreed with the client.", "Copy the list into your own records.", "Use each number once, also when an invoice is cancelled."],
             about="A year and a running number are enough for most people who work alone. Some countries have their own rules for invoice numbers. Check the page of your tax office before you change your system.",
             faq=[("Does the tool remember my last number?", "No. Nothing is saved. Keep the list in your own file."),
                  ("Can I use letters?", "Yes. Write them in the start of the number, for example ACME-2027-."),
                  ("What if the due day is a weekend?", "The list shows the weekday. Our invoice due date tool can move it to Monday.")]),
        dict(slug="exam-countdown-plan", title="Exam Countdown Planner: A Topic for Each Day", short="Exam countdown plan",
             line="Your topics spread over the days that are left.",
             desc="Free exam countdown planner. Type the exam date and your topics, and get a plan for each study day, with old papers at the end.",
             intro="Type the day of the exam, your topics and the days on which you can study. The plan goes through the topics in turns and keeps the last days for old papers.",
             topic="students", product=("study", "student", "planner"), guide=("four-week", "two exams", "hours"),
             fields=[F("start", "First study day", "2027-01-04", "date"), F("exam", "Day of the exam", "2027-01-29", "date"),
                     F("topics", "Topics, with a comma between them", "Cells, Genetics, Plants, Ecology, Human body", "text"), F("blocks", "Study blocks a day", 2, min=1, max=6, step=1),
                     F("practice", "Last study days for old papers", 3, min=0, max=14, step=1), F("days", "Study days", "Monday,Tuesday,Wednesday,Thursday,Saturday", "days")],
             js=MONTHS_JS + MONTH_JS + DAY_JS + """
function calc(v){var t=words(v.topics,40),list=[],d=v.start,w=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'],i,k=0,b=Math.min(6,Math.max(1,Math.floor(v.blocks||1)));
  if(!good(v.start)||!good(v.exam)||v.exam<=v.start||!t.length)return {ok:false};
  for(i=0;i<366&&d<v.exam;i++,d=add(d,1))if(v.days.indexOf(w[new Date(d+'T00:00:00Z').getUTCDay()])>=0)list.push(d);
  var p=Math.min(Math.max(0,Math.floor(v.practice)),Math.max(0,list.length-1)),kind=['Learn','Questions','Repeat'];
  var rows=list.map(function(x,n){if(n>=list.length-p)return {day:x,work:['Old papers with a clock']};var a=[],j;
    for(j=0;j<b;j++,k++)a.push(kind[Math.min(2,Math.floor(k/t.length))]+': '+t[k%t.length]);return {day:x,work:a};});
  return {ok:rows.length>0,rows:rows,rounds:k/t.length,left:Math.max(0,t.length-k),practice:p};}
""", show=SAY_JS + """
function show(r){if(!r.ok)return {big:'Type two dates and a topic',line:'The exam has to be after the first study day.'};
  return {big:r.rows.length+' study days',line:r.left?r.left+' topics do not fit. Add a block or a day, or choose the topics that count most.':'Every topic comes up '+(r.rounds<2?'at least once':'at least '+Math.floor(r.rounds)+' times')+'. The last '+r.practice+' days are for old papers.',
    head:['Day','Plan'],rows:r.rows.map(function(x){return [say(x.day),x.work.join('; ')];})};}
""",
             steps=["Write the hardest topics first. They get the freshest days.", "Pick only the days on which you can really study.", "Print the plan and cross out each day.", "After a missed day, type today as the first study day and print again."],
             about="In the first round you learn a topic, in the second you answer questions about it, and after that you repeat. One empty block a week makes the plan easier to keep, so leave one weekday out.",
             faq=[("How long is one block?", "Many students use 25 to 50 minutes with a short break."),
                  ("Can I plan two exams?", "Make one plan for each and give each its own weekdays."),
                  ("Does the page remember my topics?", "No. Print the plan or save it as a PDF from the print window.")]),
        dict(slug="weekly-schedule-maker", title="Weekly Schedule Maker: Print Your Real Week", short="Weekly schedule maker",
             line="Your fixed hours and tasks in one weekly page.",
             desc="Free weekly schedule maker. Type what you do, on which days and from when to when, and print your week by the hour on one page.",
             intro="Type your fixed hours first, then meals, then two or three tasks. The maker draws the week by the hour and shows where two things meet.",
             topic="planners-2027", product=("planner", "2027", "habit"), guide=("weekly schedule", "weekly planning", "focus"),
             fields=[ROWS("items", "What and when", [("name", "What", "text"), ("days", "Days", "text"), ("from", "From", "text"), ("to", "To", "text")],
                          [("Work", "Mon-Fri", "9:00", "17:00"), ("Dinner", "every day", "18:00", "19:00"), ("Study", "Tue Thu", "19:00", "20:30"), ("Shopping", "Sat", "10:00", "11:30"),
                           ("Plan the week", "Sun", "17:00", "17:30"), ("", "", "", ""), ("", "", "", ""), ("", "", "", "")])],
             js="""
var DAYS=['mon','tue','wed','thu','fri','sat','sun'];
function which(s){s=String(s||'').toLowerCase();if(/every|daily|all/.test(s))return [0,1,2,3,4,5,6];var out=[];
  s=s.replace(/(mon|tue|wed|thu|fri|sat|sun)[a-z]*\\s*(?:-|to)\\s*(mon|tue|wed|thu|fri|sat|sun)[a-z]*/g,function(_,a,b){for(var i=DAYS.indexOf(a),k=0;k<7;k++,i=(i+1)%7){out.push(i);if(DAYS[i]===b)break;}return ' ';});
  DAYS.forEach(function(d,i){if(s.indexOf(d)>=0)out.push(i);});return out.filter(function(x,i){return out.indexOf(x)===i;}).sort();}
function clock(s){var m=/^\\s*([0-9]{1,2})(?:[:.]([0-9]{2}))?\\s*(am|pm)?\\s*$/i.exec(String(s||''));if(!m)return -1;var h=+m[1],p=(m[3]||'').toLowerCase();
  if(p){if(h>12)return -1;h=h%12+(p==='pm'?12:0);}var t=h*60+(+(m[2]||0));return h<=24&&t<=1440&&(+(m[2]||0))<60?t:-1;}
function calc(v){var good=[],bad=[],a=1440,b=0;v.items.forEach(function(x){if(!x.name)return;var d=which(x.days),f=clock(x.from),t=clock(x.to);
    if(!d.length||f<0||t<=f){bad.push(x.name);return;}good.push({name:x.name,days:d,from:f,to:t});a=Math.min(a,f);b=Math.max(b,t);});
  var rows=[],clash=0,sum=0,h;good.forEach(function(x){sum+=(x.to-x.from)*x.days.length;});
  good.forEach(function(x,i){good.slice(i+1).forEach(function(y){if(x.from<y.to&&y.from<x.to)clash+=x.days.filter(function(d){return y.days.indexOf(d)>=0;}).length;});});
  for(h=Math.floor(a/60);h<Math.ceil(b/60);h++)rows.push({hour:h,cells:DAYS.map(function(_,d){return good.filter(function(x){return x.days.indexOf(d)>=0&&x.from<h*60+60&&x.to>h*60;}).map(function(x){return x.name;});})});
  return {rows:rows,hours:sum/60,clash:clash,bad:bad};}
""", show="""
function show(r){if(!r.rows.length)return {big:'Type one line to begin',line:'For example: Work, Mon-Fri, 9:00, 17:00.'};
  return {big:num(r.hours)+' hours planned',line:(r.clash?'Two things meet '+r.clash+(r.clash===1?' time':' times')+' in the week. ':'Nothing meets. ')+(r.bad.length?'Look at the days and times of: '+r.bad.join(', ')+'.':''),
    head:['Time','Mon','Tue','Wed','Thu','Fri','Sat','Sun'],rows:r.rows.map(function(x){return [(x.hour<10?'0':'')+x.hour+':00'].concat(x.cells.map(function(c){return c.join(' / ');}));})};}
""",
             steps=["Write the fixed hours first, with the way there and back.", "Add meals, and only then two or three tasks.", "Look at the empty places. A third of your free time should stay empty.", "Print the page and look at it again on Sunday."],
             about="You can write days as Mon-Fri, Tue Thu or every day, and times as 9:00, 17.30 or 5 pm. The page shows a thing in every hour that it touches, so half hours fill the whole box.",
             faq=[("Can I plan a night shift?", "Write it in two lines: one until 24:00 and one from 0:00 on the next day."),
                  ("How do I print only the week?", "Press the print button. The form and the text are left out on paper."),
                  ("Is my week saved?", "No. Print it or save it as a PDF from the print window.")]),
    ]
