"""Free tools of the public site: small calculators and makers that run inside the page.

Each tool = a form, one pure function calc(v) (tested against Python) and one function show(r, v) that only turns the
result into text. No network, no tracking, no currency: the visitor types plain numbers. The pages are made here, so
publish.yml needs nothing but Python. site/tools holds the same pages without product links (python3 free_tools.py).
"""
from __future__ import annotations

import html
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOOLS_SRC = ROOT / "site" / "tools"


def F(name, label, value="", kind="number", **attrs):
    return dict(name=name, label=label, value=value, kind=kind, attrs=attrs)


def ROWS(name, label, cols, rows):
    """A small table of inputs. cols = [(key, label, kind)], rows = start values ('' = an empty line)."""
    return dict(name=name, label=label, kind="rows", cols=cols, rows=rows)


MONTHS_JS = ("var MONTHS=['January','February','March','April','May','June','July','August','September','October',"
             "'November','December'];")
ROUND_JS = "function cents(x){return Math.floor(x*100+0.5)/100;}"

TOOLS = [
    dict(slug="debt-payoff-calculator", title="Debt Payoff Calculator: Snowball or Avalanche", short="Debt payoff calculator",
         line="See the month you finish, smallest debt first or highest rate first.",
         desc="Free debt payoff calculator. Type your debts, compare smallest first (snowball) with highest rate first (avalanche) and print the order.",
         intro="Type each debt once. The calculator pays every minimum, puts the extra on one debt at a time, and moves the freed payment to the next debt.",
         topic="debt-payoff", product=("debt", "budget planner", "budget"), guide=("snowball", "debt"),
         fields=[ROWS("debts", "Your debts", [("name", "Name", "text"), ("bal", "Balance", "number"), ("rate", "Yearly rate %", "number"),
                                             ("min", "Minimum per month", "number")],
                      [("Card", 1800, 22, 60), ("Car loan", 5200, 7, 150), ("Family loan", 600, 0, 50), ("", "", "", "")]),
                 F("extra", "Extra you can pay each month", 100),
                 F("method", "Which debt gets the extra first?", "small", "select",
                   options=[("small", "Smallest balance first (snowball)"), ("rate", "Highest rate first (avalanche)")])],
         js=ROUND_JS + """
function plan(debts,extra,method){
  var d=debts.map(function(x,i){return {i:i,name:x.name||('Debt '+(i+1)),bal:cents(Math.max(0,x.bal)),rate:Math.max(0,x.rate),min:Math.max(0,x.min),done:0};})
    .filter(function(x){return x.bal>0;});
  var pay=Math.max(0,extra);d.forEach(function(x){pay+=x.min;});
  var order=d.slice().sort(function(a,b){return method==='rate'?(b.rate-a.rate||a.bal-b.bal||a.i-b.i):(a.bal-b.bal||b.rate-a.rate||a.i-b.i);});
  var month=0,interest=0;
  while(order.some(function(x){return x.bal>0;})&&month<600){
    month++;var left=pay;
    order.forEach(function(x){if(x.bal>0){var n=cents(x.bal*x.rate/1200);interest=cents(interest+n);x.bal=cents(x.bal+n);}});
    order.forEach(function(x){if(x.bal>0){var p=Math.min(x.min,x.bal,left);x.bal=cents(x.bal-p);left=cents(left-p);}});
    order.forEach(function(x){if(x.bal>0&&left>0){var p=Math.min(x.bal,left);x.bal=cents(x.bal-p);left=cents(left-p);}});
    order.forEach(function(x){if(x.bal<=0&&!x.done)x.done=month;});
  }
  var ok=!order.some(function(x){return x.bal>0;});
  return {ok:ok,months:ok?month:0,interest:ok?interest:0,pay:cents(pay),order:order.map(function(x){return {name:x.name,done:x.done};})};
}
function calc(v){return {chosen:plan(v.debts,v.extra,v.method),other:plan(v.debts,v.extra,v.method==='rate'?'small':'rate')};}
""", show="""
function show(r,v){var c=r.chosen,o=r.other;
  if(!c.order.length)return {big:'Type at least one debt',line:''};
  if(!c.ok)return {big:'These payments do not finish the debts',line:'The interest is as large as the payments. Try a larger monthly payment.'};
  var line='You pay '+num(c.pay)+' each month. Interest in total: '+num(c.interest)+'.';
  if(o.ok)line+=' With '+(v.method==='rate'?'smallest balance first':'highest rate first')+': '+span(o.months)+', interest '+num(o.interest)+'.';
  return {big:'Finished in '+span(c.months),line:line,head:['Pay in this order','Paid off in month'],rows:c.order.map(function(x,i){return [(i+1)+'. '+x.name,x.done];})};}
function span(m){var y=Math.floor(m/12),k=m%12;return (y?y+(y===1?' year':' years'):'')+(y&&k?' ':'')+(k||!y?k+(k===1?' month':' months'):'');}
""",
         steps=["List every debt with its balance, yearly rate and minimum payment. Your last statement shows all three.",
                "Type the extra amount you can add each month. Zero is fine too.",
                "Pick smallest first or highest rate first. The result shows both, so you can compare them.",
                "Print the order and mark each debt when it is gone."],
         about="Smallest first gives you a finished debt early, which many people find easier to keep up. Highest rate first never costs more interest than smallest first when the payments are the same. The calculator uses one interest step per month and assumes the rates stay as they are and that you add no new debt. Your lender may count interest by the day, so the real last month can differ a little.",
         faq=[("Which method is better?", "Highest rate first costs the same or less interest. Smallest first clears the first debt sooner. Compare both results and choose the one you will keep doing."),
              ("What happens to a payment when a debt is finished?", "It moves to the next debt in the list, so your total monthly payment stays the same until everything is paid."),
              ("Is my list saved or sent?", "No. The numbers stay in this page and are gone when you close it. Print the result if you want to keep it.")]),
    dict(slug="sinking-fund-calculator", title="Sinking Fund Calculator: Save a Little Each Month", short="Sinking fund calculator",
         line="Turn yearly bills into one small monthly amount.",
         desc="Free sinking fund calculator. Type the bills that come once a year and see how much to set aside each month for all of them.",
         intro="Some bills come once a year and still surprise us. Type them here and see the monthly amount that covers them in time.",
         topic="budget", product=("sinking", "home maintenance", "budget"), guide=("sinking", "yearly", "home costs"),
         fields=[ROWS("funds", "Costs that are coming", [("name", "What for", "text"), ("need", "Amount needed", "number"),
                                                         ("have", "Already saved", "number"), ("months", "Months left", "number")],
                      [("Car insurance", 600, 100, 5), ("Gifts", 300, 0, 11), ("School supplies", 180, 0, 8), ("", "", "", "")])],
         js=ROUND_JS + """
function calc(v){var total=0,rows=v.funds.filter(function(x){return x.need>0;}).map(function(x){
    var left=Math.max(0,x.need-Math.max(0,x.have)),m=Math.max(1,Math.floor(x.months||1)),per=Math.ceil(cents(left/m*100))/100;
    total=cents(total+per);return {name:x.name||'Cost',left:cents(left),months:m,per:per};});
  return {total:total,rows:rows};}
""", show="""
function show(r){if(!r.rows.length)return {big:'Type at least one cost',line:''};
  return {big:'Set aside '+num(r.total)+' each month',line:'When one cost is paid, its part is free for the next one.',
    head:['Cost','Still needed','Months','Each month'],rows:r.rows.map(function(x){return [x.name,num(x.left),x.months,num(x.per)];})};}
""",
         steps=["Look through last year's bank statements for bills that came once or twice.", "Type each one with the months left until it is due.",
                "Set the monthly total aside on the day you are paid.", "Check the list again when a bill is paid or its amount changes."],
         about="A sinking fund is money you set aside for a cost you already know is coming: insurance, gifts, school supplies, a car service, a yearly subscription. It is different from an emergency fund, which is for things you cannot plan. Each monthly part is rounded up to the next cent, so the money is there on time.",
         faq=[("How many sinking funds should I have?", "Start with the three costs that hurt most last year. You can add more when those are running."),
              ("What if I cannot set aside the full amount?", "Put the nearest due date first, then spread the others over more months or choose a smaller amount."),
              ("Do I need separate bank accounts?", "No. One savings account and a list of what each part is for is enough.")]),
    dict(slug="rent-and-bills-split", title="Rent and Bills Split Calculator for Roommates", short="Rent and bills split",
         line="Split shared costs equally or by income.",
         desc="Free rent split calculator for roommates and couples. Split rent and shared bills equally or by income and print the list.",
         intro="Add the shared bills and the people in the home. Split them equally, or by income so that everyone gives the same share of what they earn.",
         topic="budget", product=("family budget", "couples", "budget", "expense"), guide=("subscription", "budget", "category"),
         fields=[ROWS("bills", "Shared bills for one month", [("name", "Bill", "text"), ("amount", "Amount", "number")],
                      [("Rent", 1500), ("Electricity", 90), ("Internet", 45), ("", "")]),
                 ROWS("people", "People", [("name", "Name", "text"), ("income", "Monthly income", "number")],
                      [("Person 1", 3000), ("Person 2", 2000), ("", ""), ("", "")]),
                 F("method", "How to split", "equal", "select", options=[("equal", "Equal parts"), ("income", "By income")])],
         js=ROUND_JS + """
function calc(v){var total=0;v.bills.forEach(function(b){total=cents(total+Math.max(0,b.amount));});
  var p=v.people.filter(function(x){return x.name||x.income>0;}),sum=0;p.forEach(function(x){sum+=Math.max(0,x.income);});
  var byIncome=v.method==='income'&&sum>0,used=0,rows=p.map(function(x,i){
    var part=i===p.length-1?cents(total-used):cents(byIncome?total*Math.max(0,x.income)/sum:total/p.length);used=cents(used+part);
    return {name:x.name||('Person '+(i+1)),part:part,share:total?cents(part/total*100):0};});
  return {total:total,rows:rows,byIncome:byIncome};}
""", show="""
function show(r,v){if(!r.rows.length||!r.total)return {big:'Type a bill and at least one person',line:''};
  return {big:'Shared costs: '+num(r.total),line:r.byIncome?'Split by income.':(v.method==='income'?'No income typed, so the split is equal.':'Split in equal parts.'),
    head:['Name','Pays each month','Share'],rows:r.rows.map(function(x){return [x.name,num(x.part),x.share+'%'];})};}
""",
         steps=["Write down only the bills you really share.", "Agree on equal parts or a split by income before you look at the result.",
                "Print the result and note who pays which bill and on which day.", "Do it again when a bill or an income changes."],
         about="An equal split is simple and works well when incomes are close. A split by income asks each person for the same percentage, so the person who earns less keeps more for their own costs. If rooms differ in size you can also agree on a fixed rent for each room and use this page only for the other bills. The last person's part takes the rounding, so the parts always add up to the total.",
         faq=[("Should we use income before or after tax?", "Use the money that reaches the bank account, and use the same kind of number for everyone."),
              ("Does groceries belong in the list?", "Only if you really eat together. Many homes keep groceries separate and share the household items."),
              ("Is a split by income fair?", "It is one fair way, not the only one. Talk about it first; the calculator only does the sums.")]),
    dict(slug="savings-goal-date", title="Savings Goal Calculator: When Will I Get There?", short="Savings goal date",
         line="Find the month your savings reach the goal.",
         desc="Free savings goal calculator. Type the goal, what you have and what you add each month, and see the month you reach it.",
         intro="Type the goal and the amount you add each month. You get the month you reach it, and what changes if you add a little more.",
         topic="budget", product=("saving", "sinking", "budget"), guide=("new year money", "money check", "budget"),
         fields=[F("goal", "Savings goal", 2400), F("have", "Saved so far", 300), F("add", "You add each month", 150),
                 F("start", "First month you add money", "2027-01", "month")],
         js=MONTHS_JS + """
function calc(v){var left=Math.max(0,v.goal-Math.max(0,v.have)),s=String(v.start).match(/^([0-9]{4})-([0-9]{2})$/)||['','2027','01'];
  function when(add){if(left<=0)return {months:0};if(add<=0)return {months:-1};
    var n=Math.ceil(Math.round(left*100)/Math.round(add*100)),m=(+s[1])*12+(+s[2])-1+n-1;return {months:n,year:Math.floor(m/12),month:m%12+1};}
  var add=Math.max(0,v.add);return {left:left,plan:when(add),faster:when(add*1.2)};}
""", show="""
function show(r,v){var p=r.plan;if(p.months===0)return {big:'You are already there',line:''};
  if(p.months<0)return {big:'Type the amount you add each month',line:''};
  if(p.months>1200)return {big:'That takes more than 100 years',line:'Try a larger monthly amount or a smaller first goal.'};
  var f=r.faster,line='Still to save: '+num(r.left)+', in '+p.months+(p.months===1?' month.':' months.');
  if(f.months<p.months)line+=' With one fifth more each month: '+MONTHS[f.month-1]+' '+f.year+'.';
  return {big:MONTHS[p.month-1]+' '+p.year,line:line};}
""",
         steps=["Choose one goal and write its full amount.", "Type what you have saved for it so far.",
                "Type an amount you can add every month, also in an expensive month.", "Put the finish month on your calendar and check once a month."],
         about="The date counts only the money you add. It leaves out interest, because rates change and a small goal hardly feels the difference. If the finish month is too far away, look at the second date: it shows the same plan with one fifth more each month. A smaller first goal is often easier to keep than one large one.",
         faq=[("What if I miss a month?", "Type the new saved amount and look at the new date. One missed month usually moves the finish by one month."),
              ("Should I save or pay debt first?", "That depends on your rates and your situation. This page only does the date; the debt payoff calculator shows the other side."),
              ("Why is interest not included?", "So that the date does not promise something your bank may change.")]),
    dict(slug="invoice-due-date", title="Invoice Due Date Calculator and Reminder Text", short="Invoice due date",
         line="Get the due date and three polite reminder texts.",
         desc="Free invoice due date calculator. Pick the invoice date and payment terms, get the due date and three polite reminder texts to copy.",
         intro="Pick the invoice date and the payment terms. You get the due date and three short reminder texts you can copy into an email.",
         topic="small-business", product=("invoice", "client", "freelance"), guide=("invoice", "waiting for payment"),
         fields=[F("date", "Invoice date", "2027-01-04", "date"), F("days", "Payment terms in days", 30, min=0, step=1),
                 F("number", "Invoice number", "2027-001", "text"), F("client", "Client name", "", "text"),
                 F("weekend", "Move a weekend date to Monday", True, "checkbox")],
         js=MONTHS_JS + """
function calc(v){var s=String(v.date).match(/^([0-9]{4})-([0-9]{2})-([0-9]{2})$/);if(!s)return {ok:false};
  var day=86400000,t=Date.UTC(+s[1],+s[2]-1,+s[3])+Math.min(3650,Math.max(0,Math.floor(v.days)))*day,w=new Date(t).getUTCDay();
  if(v.weekend)t+=w===6?2*day:(w===0?day:0);
  function iso(x){return new Date(x).toISOString().slice(0,10);}
  return {ok:true,due:iso(t),before:iso(t-3*day),after:iso(t+7*day)};}
""", show="""
function nice(s){var p=s.split('-'),d=new Date(Date.UTC(+p[0],+p[1]-1,+p[2]));
  return ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'][d.getUTCDay()]+', '+(+p[2])+' '+MONTHS[+p[1]-1]+' '+p[0];}
function show(r,v){if(!r.ok)return {big:'Pick the invoice date',line:''};
  var hi='Hello'+(v.client?' '+v.client:'')+',',n='invoice '+(v.number||'(number)'),d=nice(r.due);
  return {big:'Due: '+d,line:'Send the first reminder on '+nice(r.before)+' and the last one on '+nice(r.after)+'.',
    texts:[['Three days before',hi+'\\n\\nThis is a short note that '+n+' is due on '+d+'. Please tell me if you need anything from me before then.\\n\\nThank you'],
      ['On the due date',hi+'\\n\\n'+n.charAt(0).toUpperCase()+n.slice(1)+' is due today. If the payment is already on its way, please ignore this note.\\n\\nThank you'],
      ['One week late',hi+'\\n\\nI have not seen the payment for '+n+' yet. It was due on '+d+'. Could you tell me when it will be paid, or if something on the invoice needs a change?\\n\\nThank you']]};}
""",
         steps=["Pick the date printed on the invoice, not the day you wrote it.", "Type the terms from your agreement, for example 14 or 30 days.",
                "Copy the first text and plan it in your calendar three days before the due date.", "Log the due date in your invoice list."],
         about="Terms like \"net 30\" usually mean 30 calendar days after the invoice date, not 30 working days. If your contract says something else, the contract counts. Moving a weekend date to Monday is a common courtesy, because many bank transfers do not run on weekends. Public holidays differ by country and are not included here.",
         faq=[("What does net 30 mean?", "The full amount is due 30 calendar days after the invoice date."),
              ("When should I send a reminder?", "A short note a few days before the due date often prevents a late payment. After the date, wait a few days and then ask when it will be paid."),
              ("Can I add a late fee?", "Only if your contract and your local rules allow it. The late fee calculator helps with the sum.")]),
    dict(slug="invoice-late-fee", title="Invoice Late Fee Calculator", short="Invoice late fee",
         line="Work out the fee for an overdue invoice.",
         desc="Free invoice late fee calculator. Type the invoice amount, the yearly rate in your contract and the days overdue.",
         intro="Work out a late fee for an overdue invoice. Check your contract and your local rules before you charge one.",
         topic="small-business", product=("invoice", "client", "freelance"), guide=("invoice",),
         fields=[F("amount", "Invoice amount", 1200), F("rate", "Yearly late fee rate in %", 12), F("days", "Days overdue", 15, min=0, step=1)],
         js=ROUND_JS + """
function calc(v){var a=Math.max(0,v.amount),fee=cents(a*Math.max(0,v.rate)/100*Math.max(0,v.days)/365);return {fee:fee,total:cents(a+fee)};}
""", show="""
function show(r,v){return {big:'Late fee: '+num(r.fee),line:'Invoice and fee together: '+num(r.total)+'.'};}
""",
         steps=["Type the original invoice amount.", "Type the yearly rate that your client agreed to in the contract.",
                "Count the days from the day after the due date.", "Add the fee as its own line on a new invoice, with the old invoice number."],
         about="The sum is the amount, times the yearly rate, times the days overdue divided by 365. If your contract names a monthly rate, multiply it by 12 first. If it names a fixed fee, you do not need this page. A fee that was never agreed is hard to collect, so many people send two polite reminders first.",
         faq=[("Can I charge a late fee without a contract?", "That depends on where you and your client are. Check your local rules first."),
              ("Do I count the due date itself?", "Usually not. The first overdue day is the day after the due date."),
              ("Is this legal advice?", "No. It is only a calculator for a rate you already agreed on.")]),
    dict(slug="freelance-hourly-rate", title="Freelance Hourly Rate Calculator", short="Freelance hourly rate",
         line="Go from the income you need to an hourly rate.",
         desc="Free freelance hourly rate calculator. Type the income you need, your costs and your billable hours and see a rate that covers them.",
         intro="Go from the money you need each month to an hourly rate, with room for weeks off and a buffer.",
         topic="small-business", product=("freelance", "invoice", "client"), guide=("client costs", "freelanc", "invoice"),
         fields=[F("income", "Income you need each month", 3000), F("expenses", "Business costs each month", 500),
                 F("hours", "Billable hours each week", 25), F("weeksOff", "Weeks off each year", 4), F("buffer", "Buffer in % for tax and quiet weeks", 20)],
         js="""
function calc(v){var weeks=Math.max(1,52-Math.min(52,Math.max(0,v.weeksOff))),hours=Math.max(1,v.hours)*weeks,
  year=(Math.max(0,v.income)+Math.max(0,v.expenses))*12,gross=year/(1-Math.min(95,Math.max(0,v.buffer))/100);
  return {rate:gross/hours,gross:gross,hours:hours,weeks:weeks};}
""", show="""
function show(r){return {big:num(r.rate)+' per hour',line:'That is '+num(r.gross)+' in a year, over '+Math.round(r.hours)+' billable hours in '+r.weeks+' working weeks.'};}
""",
         steps=["Type the money you want to have for yourself each month.", "Add the costs of the business: software, equipment, insurance.",
                "Count only hours a client pays for. Email, offers and bookkeeping are not billable.", "Compare the result with your current rate and with what clients in your field pay."],
         about="Most people overestimate billable hours. If you work 40 hours a week, 20 to 28 paid hours is a common honest number to start with. The buffer is there for tax and for weeks without work. It is a planning number, not a tax calculation: ask a local tax office or accountant what applies to you.",
         faq=[("Should I show clients an hourly rate?", "You can use it only for yourself: multiply it by the hours you expect and offer a fixed amount for the project."),
              ("What counts as a business cost?", "Everything you pay only because you do this work. Leave your private bills in the income line."),
              ("Why is my rate so high?", "Usually because the billable hours are low. Try one more paid hour a day and look at the change.")]),
    dict(slug="budget-50-30-20", title="50/30/20 Budget Calculator", short="50/30/20 budget",
         line="Split your take-home pay into needs, wants and savings.",
         desc="Free 50/30/20 budget calculator. Split your monthly take-home pay into needs, wants and savings, or change the percentages.",
         intro="Split your monthly take-home pay into needs, wants and savings. Change the percentages if your rent is high.",
         topic="budget", product=("family budget", "budget"), guide=("budget", "spending category", "january budget"),
         fields=[F("income", "Monthly take-home pay", 2500), F("needs", "Needs in %", 50), F("wants", "Wants in %", 30)],
         js=ROUND_JS + """
function calc(v){var i=Math.max(0,v.income),n=Math.min(100,Math.max(0,v.needs)),w=Math.min(100-n,Math.max(0,v.wants));
  var a=cents(i*n/100),b=cents(i*w/100);return {needs:a,wants:b,savings:cents(i-a-b),pct:[n,w,100-n-w]};}
""", show="""
function show(r){return {big:'Needs '+num(r.needs)+' · Wants '+num(r.wants)+' · Savings '+num(r.savings),line:'',head:['Part','Percent','Each month'],
  rows:[['Needs: rent, food, transport, minimum payments',r.pct[0]+'%',num(r.needs)],['Wants: eating out, hobbies, subscriptions',r.pct[1]+'%',num(r.wants)],['Savings and extra debt payments',r.pct[2]+'%',num(r.savings)]]};}
""",
         steps=["Type the pay that reaches your bank account.", "Add up last month's needs and see whether they fit in half of it.",
                "If they do not fit, raise the needs percentage and lower the wants.", "Write the three amounts at the top of your monthly budget page."],
         about="The 50/30/20 split is a starting point, not a rule you can fail. In a city with high rent, needs may take 60 or 65 percent for a while. What helps is to name the three parts once, and then check one time a month whether the real numbers are close.",
         faq=[("Where do debt payments go?", "Minimum payments are needs. Anything extra you pay belongs to the savings part."),
              ("Do I use pay before or after tax?", "After tax: the amount that reaches your account."),
              ("What if my income changes every month?", "Use a low month as the base. In a better month, put the difference in savings first.")]),
    dict(slug="resume-keyword-match", title="Resume Keyword Match: Compare It With a Job Ad", short="Resume keyword match",
         line="See which words of the job ad are missing in your resume.",
         desc="Free resume keyword check. Paste a job ad and your resume and see the matching and missing words. The text never leaves your browser.",
         intro="Paste a job ad and your resume. You see which words of the ad your resume already has and which are missing. The text stays in this page.",
         topic="job-search", product=("resume", "job"), guide=("resume", "cover letter", "job posting"),
         fields=[F("job", "Job ad", "We need a project coordinator who plans schedules, writes clear reports and keeps the budget up to date. Experience with spreadsheets, vendors and client meetings is helpful.", "textarea"),
                 F("resume", "Your resume", "Office assistant. Planned schedules for a team of six, wrote weekly reports and kept spreadsheets for the budget.", "textarea")],
         js="""
var STOP=(' a about above after again all also am an and any are as at be because been before being below between both but by can could did do does doing down during each etc few for from further had has have having he help helpful her here hers him his how i if in into is it its just keep keeps like looking make may me more most must my need needs new no nor not now of off on once only or other our out over own per please she should so some such than that the their them then there these they this those through to too under until up us use using very was we well were what when where which while who whom why will with within work working would year years you your able across experience including join role team strong good great date ').split(' ');
function words(t){return (String(t).toLowerCase().match(/[a-z][a-z0-9+#]*(?:[-.][a-z0-9+#]+)*/g)||[]).filter(function(w){return w.length>1&&STOP.indexOf(w)<0;});}
function stem(w){if(w.length>5&&/ing\\b/.test(w))w=w.slice(0,-3);else if(w.length>4&&/ies\\b/.test(w))w=w.slice(0,-3)+'y';else if(w.length>4&&/ed\\b/.test(w))w=w.slice(0,-2);else if(w.length>3&&/[^s]s\\b/.test(w))w=w.slice(0,-1);
  if(w.length>4&&/e\\b/.test(w))w=w.slice(0,-1);if(w.length>4&&w[w.length-1]===w[w.length-2])w=w.slice(0,-1);return w;}
function calc(v){var mine={},seen={},list=[];words(v.resume).forEach(function(w){mine[stem(w)]=1;});
  words(v.job).forEach(function(w){var s=stem(w);if(seen[s])seen[s].n++;else{seen[s]={word:w,n:1,has:!!mine[s]};list.push(seen[s]);}});
  list=list.map(function(x,i){return {x:x,i:i};}).sort(function(a,b){return b.x.n-a.x.n||a.i-b.i;}).slice(0,40).map(function(y){return y.x;});
  var has=list.filter(function(x){return x.has;});return {total:list.length,found:has.map(function(x){return x.word;}),missing:list.filter(function(x){return !x.has;}).map(function(x){return x.word;})};}
""", show="""
function show(r){if(!r.total)return {big:'Paste a job ad',line:''};
  return {big:r.found.length+' of '+r.total+' words found',line:'Add a missing word only when it is true for you.',head:['In your resume','Missing'],rows:[[r.found.join(', ')||'none yet',r.missing.join(', ')||'none']]};}
""",
         steps=["Paste the whole job ad, without the company text at the end.", "Paste the text of your resume.",
                "Look at the missing words and mark the ones that are true for you.", "Write them into a real line about your work, not into a hidden list."],
         about="This page only compares words. It cannot tell how a company sorts applications, and a high number does not mean an interview. It is useful for one thing: noticing that the ad says \"scheduling\" while your resume calls the same work \"planning\". Close forms such as plan, plans and planning count as one word. English text works best.",
         faq=[("Is my resume uploaded?", "No. The comparison runs inside this page. Nothing is sent and nothing is kept when you close it."),
              ("What is a good score?", "There is no official one. Read the missing words instead: two true words you forgot are worth more than a number."),
              ("Should I copy the job ad into my resume?", "No. Use the same word for work you really did, once, in a normal sentence.")]),
    dict(slug="study-hours-planner", title="Study Hours Planner", short="Study hours planner",
         line="See how many hours a day you need before the exam.",
         desc="Free study hours planner. Type the hours you need and the days left, and see the hours for each study day and week.",
         intro="Find out how many hours you need on each study day to be ready before a test or deadline.",
         topic="students", product=("study", "student", "planner"), guide=("milestones", "school project", "term"),
         fields=[F("total", "Hours you need in total", 40), F("done", "Hours already done", 10), F("days", "Days until the deadline", 20, min=1, step=1),
                 F("daysPerWeek", "Study days each week", 5, min=1, max=7, step=1)],
         js="""
function calc(v){var left=Math.max(0,v.total-Math.max(0,v.done)),days=Math.max(1,v.days),w=Math.min(7,Math.max(1,v.daysPerWeek||5)),
  n=Math.min(days,Math.max(1,days/7*w)),per=left/n;return {left:left,studyDays:n,perDay:per,perWeek:Math.min(left,per*w)};}
""", show="""
function show(r){if(!r.left)return {big:'You have done all the hours',line:'Use the days left for review and rest.'};
  var h=Math.floor(r.perDay),m=Math.round((r.perDay-h)*60);if(m===60){h++;m=0;}
  return {big:h+' h '+m+' min on each study day',line:num(r.left)+' hours left over about '+Math.round(r.studyDays)+' study days, '+num(r.perWeek)+' hours a week.'+(r.perDay>6?' That is a lot. Start with the topics that count most.':'')};}
""",
         steps=["Guess the hours for each topic and add them up.", "Type the days left and how many days a week you can really study.",
                "Put the result into fixed blocks on a timetable.", "Every Sunday, type the hours you have done and look at the new number."],
         about="The first guess is always rough, and that is fine: the number becomes better each week when you type what you really did. Leave the last two days free for review. If the result is more than you can do, cut a topic now instead of sleep later.",
         faq=[("How long should one study block be?", "Many students use blocks of 25 to 50 minutes with a short break. Try both and keep the one you can repeat."),
              ("Do lessons count as study hours?", "Count only the time you work on your own: reading, exercises and review."),
              ("What if I fall behind?", "Type the new hours and days. The planner spreads the rest over the days that are left.")]),
    dict(slug="study-timetable-maker", title="Study Timetable Maker: Make and Print a Week", short="Study timetable maker",
         line="Fill a week with your subjects and print it.",
         desc="Free study timetable maker. Type your subjects, pick the days and hours, get a balanced week and print it on one page.",
         intro="Type your subjects and pick your days. The maker spreads the subjects evenly over the week, and you print it on one page.",
         topic="students", product=("study", "student", "planner"), guide=("term", "weekly steps", "planning habit"),
         fields=[F("subjects", "Subjects, with a comma between them", "Maths, History, Biology, English", "text"),
                 F("start", "First hour (0 to 23)", 16, min=0, max=23, step=1), F("blocks", "Study hours each day", 3, min=1, max=8, step=1),
                 F("days", "Study days", "Monday,Tuesday,Wednesday,Thursday,Friday", "days")],
         js="""
function calc(v){var s=String(v.subjects).split(',').map(function(x){return x.trim();}).filter(Boolean).slice(0,12),
  start=Math.min(23,Math.max(0,Math.floor(v.start))),n=Math.min(8,24-start,Math.max(1,Math.floor(v.blocks||1))),rows=[],count={},d=v.days.length,b,i;
  for(b=0;b<n;b++){var row=[];for(i=0;i<d;i++){if(!s.length){row.push('');continue;}
      var x=s[(i*n+b)%s.length];row.push(x);count[x]=(count[x]||0)+1;}rows.push({hour:start+b,cells:row});}
  return {days:v.days,rows:rows,count:s.map(function(x){return [x,count[x]||0];})};}
""", show="""
function show(r){if(!r.days.length||!r.count.length)return {big:'Type a subject and pick a day',line:''};
  function hh(h){return (h<10?'0':'')+h+':00';}
  return {big:'My study week',line:r.count.map(function(x){return x[0]+' '+x[1]+' h';}).join(' · '),head:['Time'].concat(r.days),
    rows:r.rows.map(function(x){return [hh(x.hour)].concat(x.cells);})};}
""",
         steps=["Type your subjects. Write a hard subject twice and it gets twice the time.", "Pick the days and hours when you are really free.",
                "Print the page and put it where you study.", "After one week, move the block that never worked."],
         about="A timetable works when it is a little too easy. Leave one day free for the work that did not fit. The maker fills the week in turns, so every subject comes back every few blocks and no subject waits for a whole week.",
         faq=[("Can I give one subject more time?", "Yes. Write it twice in the list, for example Maths, Maths, History."),
              ("How do I print only the timetable?", "Press the print button. The form and the text on this page are left out on paper."),
              ("Does the page remember my timetable?", "No. Print it or save it as a PDF from the print window.")]),
    dict(slug="calendar-2027-maker", title="2027 Calendar Maker: Print Any Month", short="2027 calendar maker",
         line="Pick a month, Sunday or Monday start, and print.",
         desc="Free 2027 calendar maker. Pick one month or the whole year, start the week on Sunday or Monday, and print it.",
         intro="Pick a month or the whole year, choose Sunday or Monday as the first day, and print. Large boxes leave room for your notes.",
         topic="planners-2027", product=("2027", "planner", "calendar", "habit"), guide=("planner", "weekly planning", "focus"),
         fields=[F("month", "Month", "1", "select", options=[(str(n), m) for n, m in enumerate(
                     "January February March April May June July August September October November December".split(), 1)] + [("0", "Whole year, 12 pages")]),
                 F("first", "First day of the week", "0", "select", options=[("0", "Sunday"), ("1", "Monday")]),
                 F("title", "Your own title (optional)", "", "text")],
         js=MONTHS_JS + """
function weeks(year,month,first){var lead=(new Date(Date.UTC(year,month-1,1)).getUTCDay()-first+7)%7,n=new Date(Date.UTC(year,month,0)).getUTCDate(),out=[],row=[],i;
  for(i=0;i<lead;i++)row.push(0);for(i=1;i<=n;i++){row.push(i);if(row.length===7){out.push(row);row=[];}}
  if(row.length){while(row.length<7)row.push(0);out.push(row);}return out;}
function calc(v){var m=+v.month,f=+v.first,list=m?[m]:[1,2,3,4,5,6,7,8,9,10,11,12];
  return {months:list.map(function(x){return {month:x,weeks:weeks(2027,x,f)};})};}
""", show="""
function show(r,v){var d=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'],f=+v.first,head=d.slice(f).concat(d.slice(0,f));
  return {big:v.title||'',line:'',tables:r.months.map(function(x){return {name:MONTHS[x.month-1]+' 2027',head:head,rows:x.weeks.map(function(w){return w.map(function(n){return n||'';});})};})};}
""",
         steps=["Pick the month and the first day of the week.", "Press print and choose landscape if you want wide boxes.",
                "Write birthdays, bills and school dates first.", "Print the next month on the last Sunday."],
         about="Most calendars in the United States start on Sunday. Most of Europe starts on Monday. If you share a calendar with someone, choose the same start as their phone, so nobody reads the wrong column. Public holidays are not printed, because they differ by country: add the ones you need.",
         faq=[("Which day does 2027 start on?", "1 January 2027 is a Friday."), ("Is 2027 a leap year?", "No. February 2027 has 28 days."),
              ("Can I print it on A4 and Letter?", "Yes. The table fits the paper you choose in the print window.")]),
]

import free_tools_more  # noqa: E402  (job U3-I: eight makers, same rules)

TOOLS += free_tools_more.more(F, ROWS, MONTHS_JS)

RUN_JS = """
function el(i){return document.getElementById(i);}
function num(x){var s=(Math.round(x*100)/100).toFixed(2).split('.');return s[0].replace(/\\B(?=([0-9]{3})+(?![0-9]))/g,',')+(s[1]==='00'?'':'.'+s[1]);}
function read(){var v={},f=el('tool');
  f.querySelectorAll('[data-f]').forEach(function(x){v[x.dataset.f]=x.type==='number'?(parseFloat(x.value)||0):(x.type==='checkbox'?x.checked:x.value);});
  f.querySelectorAll('[data-days]').forEach(function(g){v[g.dataset.days]=Array.prototype.filter.call(g.querySelectorAll('input'),function(x){return x.checked;}).map(function(x){return x.value;});});
  f.querySelectorAll('[data-rows]').forEach(function(t){v[t.dataset.rows]=Array.prototype.map.call(t.querySelectorAll('tbody tr'),function(r){var o={};
    r.querySelectorAll('input').forEach(function(x){o[x.dataset.c]=x.type==='number'?(parseFloat(x.value)||0):x.value.trim();});return o;});});
  return v;}
function make(tag,text,into){var n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(into)into.appendChild(n);return n;}
function table(head,rows,into,cls){var w=make('div',undefined,into);w.className='scroll';var t=make('table',undefined,w);if(cls)t.className=cls;var h=make('tr',undefined,make('thead',undefined,t));
  head.forEach(function(x){make('th',x,h).scope='col';});var b=make('tbody',undefined,t);rows.forEach(function(r){var tr=make('tr',undefined,b);r.forEach(function(c){make('td',String(c),tr);});});}
function draw(){var v=read(),s=show(calc(v),v),o=el('more');el('big').textContent=s.big;el('line').textContent=s.line;o.textContent='';
  if(s.rows)table(s.head,s.rows,o);
  (s.tables||[]).forEach(function(t){make('h3',t.name,o);table(t.head,t.rows,o,'cal');});
  (s.texts||[]).forEach(function(t){make('h3',t[0],o);var p=make('p',t[1],o);p.className='pre';var b=make('button','Copy this text',o);b.type='button';b.className='second no-print';
    b.addEventListener('click',function(){if(navigator.clipboard)navigator.clipboard.writeText(t[1]).then(function(){b.textContent='Copied';});});});}
el('tool').addEventListener('submit',function(x){x.preventDefault();draw();el('result').scrollIntoView({block:'nearest'});});
el('tool').addEventListener('input',draw);
el('print').addEventListener('click',function(){window.print();});
draw();
"""
WEEK = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


def _e(value):
    return html.escape(str(value), quote=True)


def field_html(f):
    name, label, value, kind = f["name"], f["label"], f.get("value", ""), f["kind"]
    if kind == "rows":
        head = "".join(f'<th scope="col">{_e(c[1])}</th>' for c in f["cols"])
        body = ""
        for n, row in enumerate(f["rows"], 1):
            body += "<tr>" + "".join(
                f'<td><input data-c="{k}" type="{t}" value="{_e(v)}" aria-label="{_e(lab)}, line {n}"'
                + (' min="0" step="any" inputmode="decimal"' if t == "number" else ' maxlength="60"') + "></td>"
                for (k, lab, t), v in zip(f["cols"], row)) + "</tr>"
        return (f'<fieldset><legend>{_e(label)}</legend><div class="scroll"><table data-rows="{name}"><thead><tr>{head}</tr></thead>'
                f"<tbody>{body}</tbody></table></div></fieldset>")
    if kind == "days":
        on = value.split(",")
        return (f'<fieldset class="days" data-days="{name}"><legend>{_e(label)}</legend>' + "".join(
            f'<label><input type="checkbox" value="{d}"{" checked" if d in on else ""}>{d}</label>' for d in WEEK) + "</fieldset>")
    if kind == "select":
        inner = "".join(f'<option value="{_e(k)}"{" selected" if k == value else ""}>{_e(t)}</option>' for k, t in f["attrs"]["options"])
        return f'<label>{_e(label)}<select data-f="{name}">{inner}</select></label>'
    if kind == "textarea":
        return f'<label>{_e(label)}<textarea data-f="{name}" rows="8">{_e(value)}</textarea></label>'
    if kind == "checkbox":
        return f'<label class="check"><input data-f="{name}" type="checkbox"{" checked" if value else ""}>{_e(label)}</label>'
    attrs = dict({"min": 0, "step": "any", "inputmode": "decimal"} if kind == "number" else {"maxlength": 200} if kind == "text" else {}, **f["attrs"])
    return (f'<label>{_e(label)}<input data-f="{name}" type="{kind}" value="{_e(value)}"'
            + "".join(f' {k}="{_e(v)}"' for k, v in attrs.items()) + "></label>")


def form_html(tool):
    rows = [f for f in tool["fields"] if f["kind"] in ("rows", "days")]
    plain = [f for f in tool["fields"] if f["kind"] not in ("rows", "days")]
    return ('<form id="tool" class="tool-box" autocomplete="off">' + "".join(field_html(f) for f in rows)
            + ('<div class="fields">' + "".join(field_html(f) for f in plain) + "</div>" if plain else "")
            + '<div class="acts"><button type="submit">Show the result</button>'
              '<button type="button" id="print" class="second">Print the result</button></div></form>'
              '<section id="result" class="result" aria-live="polite" aria-label="Result"><p class="big" id="big"></p>'
              '<p id="line"></p><div id="more"></div></section>'
              '<noscript><p>This tool needs JavaScript. It runs only inside this page.</p></noscript>')


def tool_page(ctx, tool):
    import site_extras as sx
    base, slug = ctx["base"], tool["slug"]
    url = f"{base}/tools/{slug}/"
    product = sx.pick_product(ctx["models"], tool["product"], tool["topic"])
    guide = sx.pick_guide(ctx, tool["guide"])
    body = (f"<p>{_e(tool['intro'])}</p>" + form_html(tool)
            + sx.product_card(product, "tool", slug, "Keep it in one file")
            + '<section class="about-tool"><h2>How to use it</h2><ol>' + "".join(f"<li>{_e(s)}</li>" for s in tool["steps"])
            + f"</ol><h2>Good to know</h2><p>{_e(tool['about'])}</p>"
            + (f'<p>Read next: <a href="{_e(guide[0])}">{_e(guide[1])}</a></p>' if guide else "") + "</section>"
            + sx.faq_html(tool["faq"]))
    image = sx.copy_asset(ctx, f"share/tool-{slug}.jpg", f"tools/{slug}/share.jpg")
    app = {"@context": "https://schema.org", "@type": "WebApplication", "name": tool["title"], "url": url,
           "description": tool["desc"], "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any",
           "isAccessibleForFree": True}
    sx.write_page(ctx, f"tools/{slug}", tool["title"], tool["desc"], body,
                  [("Free tools", f"{base}/tools/"), (tool["title"], url)], image,
                  (app, sx.faq_schema(tool["faq"])), script=tool["js"].strip() + tool["show"].strip() + RUN_JS.strip())
    ctx["items"].append(dict(kind="tool", slug=slug, title=tool["title"], line=tool["line"], topic=tool["topic"],
                             picture=image, link=url))
    return url


def build_pages(ctx):
    """site/tools: every tool that is not left out, and the overview page."""
    import site_extras as sx
    base = ctx["base"]
    made = [(t, tool_page(ctx, t)) for t in TOOLS if f"tools/{t['slug']}" not in ctx["skip"]]
    if not made or "tools" in ctx["skip"]:
        return []
    body = ("<p>Small tools for money, work, study and planning. They run inside the page: no sign-up, and nothing you type is sent.</p>"
            + sx.tiles([(u, t["short"], t["line"], sx.item_picture(ctx, u)) for t, u in made]))
    items = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": t["title"], "url": u} for n, (t, u) in enumerate(made, 1)]}
    hub = sx.write_page(ctx, "tools", "Free Tools for Money, Work and Study",
                        f"{len(made)} free tools that run in your browser: budget, bills, savings, invoices, study plans, chores, meals and a 2027 calendar.",
                        body, [("Free tools", f"{base}/tools/")], sx.copy_asset(ctx, "share/tools.jpg", "tools/share.jpg"), (items,))
    return [hub] + [u for _t, u in made]


# ---- the owner-started build (site_builder.build) still calls these ------------------------------------
def tool_pages():
    return ["tools/"] + [f"tools/{t['slug']}/" for t in TOOLS]


TOOL_PAGES = tool_pages()


def sitemap_urls(base_url: str) -> list[str]:
    base = (base_url or "").rstrip("/")
    return [f"{base}/{p}" for p in TOOL_PAGES]


def append_to_sitemap(site_dir, base_url: str, db_path=None) -> str:
    """Append free tool URLs to sitemap.xml if present. Creates minimal sitemap if missing."""
    import xml.etree.ElementTree as ET
    sitemap_path = Path(site_dir) / "sitemap.xml"
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", ns)
    root = ET.Element(f"{{{ns}}}urlset")
    if sitemap_path.exists():
        try:
            root = ET.parse(sitemap_path).getroot()
        except ET.ParseError:
            pass
    existing = {(loc.text or "").strip() for loc in root.findall(f".//{{{ns}}}loc")}
    for url in sitemap_urls(base_url):
        if url not in existing and (Path(site_dir) / url[len(base_url.rstrip("/")) + 1:] / "index.html").is_file():
            ET.SubElement(ET.SubElement(root, f"{{{ns}}}url"), f"{{{ns}}}loc").text = url
    ET.ElementTree(root).write(sitemap_path, encoding="utf-8", xml_declaration=True)
    import site_finish
    site_finish.sitemap(site_dir, base_url, db_path)
    return str(sitemap_path)


def build(site_dir, base_url: str, models=(), db_path=None) -> dict:
    """The tool pages alone (kept as they are when listed_site already made them), and their sitemap lines."""
    site = Path(site_dir)
    if not (site / "tools" / TOOLS[-1]["slug"] / "index.html").is_file():
        build_pages({"site": site, "models": list(models), "base": base_url.rstrip("/"), "db": db_path,
                     "products": None, "skip": set(), "items": []})
    copied = sorted(str(p.relative_to(site)) for p in (site / "tools").rglob("*") if p.is_file())
    return {"copied": copied, "sitemap": append_to_sitemap(site, base_url, db_path), "tools": list(TOOL_PAGES)}


if __name__ == "__main__":
    import tempfile
    import selltest_site
    with tempfile.TemporaryDirectory() as temp:
        build(temp, selltest_site.base_url(str(Path(temp) / "none.db")), db_path=str(Path(temp) / "none.db"))
        for page in (Path(temp) / "tools").rglob("index.html"):
            target = TOOLS_SRC / page.relative_to(Path(temp) / "tools")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(page, target)
    print(f"Free tools: {len(TOOLS)} pages in site/tools")
