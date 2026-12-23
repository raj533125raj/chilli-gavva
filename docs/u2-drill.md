# Drill with 12 invented clients

Written by `python -m tests.u2_drill`. 12 clients, 50 messages to clients. All names are invented. Nothing was sent to anybody.

## 1. Easy

**Owner types**

> /order I have a small candle shop. I need a Google Sheet for my orders: date, customer, item, quantity, price, status. Totals for each month please, in euro.

**Owner forwards to the client**

```text
Hi! Thank you for your message.
This is what I understood:
- Orders: Date, Customer, Item, Quantity, Price, Status
- Totals for every month of the year
- Totals that add up by themselves
- Amounts with the sign €
- Works in Google Sheets
Before I start, please answer in one message:
1. Which words should the menu "Status" offer?
2. Do you have an old list that I should start from? Please remove private data first.
If you do not know an answer, write "your choice".
```

*Robot to the owner:* Order 1: spreadsheet - Order tracker (client reply kosam) / Cheyagalama: avunu. Points 11, time 2 rojulu. / Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 answer No old list. Go ahead.

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- Orders: Date, Customer, Item, Quantity, Price, Status
- Totals for every month of the year
- Totals that add up by themselves
- Amounts with the sign €
- Works in Google Sheets
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - Order tracker (build ki ready) / Cheyagalama: avunu. Points 11, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 3 files: order-tracker.xlsx, order-tracker-guide-A4.pdf, order-tracker-guide-Letter.pdf*

**Owner forwards to the client**

```text
Hi! Your spreadsheet is ready.
1. Open the Excel file (or upload it to Google Drive and open it with Google Sheets).
2. Read the tab "Start Here". It takes two minutes.
3. Type your data in the pale blue cells. The dashboard fills in by itself.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 15/15 points OK, 3 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your spreadsheet helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 1: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

## 2. Unclear

**Owner types**

> /order hi can you help me

**Owner forwards to the client**

```text
Hi! Thank you for your message.
I make three things: custom spreadsheets, resumes with a cover letter, and printable planners or log books.
Please tell me:
1. What do you need: a spreadsheet, a resume with a cover letter, or a printable planner?
2. What is it for? One or two sentences are enough.
3. When do you need it?
```

*Robot to the owner:* Order 1: inka teliyadu (client reply kosam) / Cheyagalama: konchem matrame (emi kavalo inka cheppaledu). / Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 answer I need something for my piano lessons in Excel. Who came and who paid.

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- Lessons: Date, Student, Subject, Came?, Fee, Status (my idea)
- What is not paid yet, calculated
- Works in Excel
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - Lesson tracker (build ki ready) / Cheyagalama: avunu. Points 9, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 1 answer date, student, minutes, fee, paid. Pounds. Show me who has not paid. No old list.

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- Lessons: Date, Student, Minutes, Fee, Paid
- What is not paid yet, calculated
- Amounts with the sign £
- Works in Excel
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - Lesson tracker (build ki ready) / Cheyagalama: avunu. Points 9, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 3 files: lesson-tracker.xlsx, lesson-tracker-guide-A4.pdf, lesson-tracker-guide-Letter.pdf*

**Owner forwards to the client**

```text
Hi! Your spreadsheet is ready.
1. Open the Excel file (or upload it to Google Drive and open it with Google Sheets).
2. Read the tab "Start Here". It takes two minutes.
3. Type your data in the pale blue cells. The dashboard fills in by itself.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 13/13 points OK, 3 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your spreadsheet helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 1: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

## 3. Too big

**Owner types**

> /order I need a complete Excel system for my company with these tabs: customers, orders, invoices, stock, suppliers, purchases, employees, holidays, vehicles, projects, budget, expenses.

**Owner forwards to the client**

```text
Hi! Thank you for your message.
This is a big wish, so let us start small. Then you see quickly if you like my work.
Step 1: Customers, Orders, Invoices, with a dashboard.
Step 2, when step 1 is right: Stock, Suppliers, Purchases, Employees, Holidays, Vehicles and the rest.
Before I start, please answer in one message:
1. Is step 1 right for you? If other parts are more important, write: only these tabs, and their names.
2. Which columns do you need? My idea: Customer, Phone, Notes. What should change?
3. Which numbers do you want to see at a glance? For example: totals each month, or what is still open.
4. Which currency sign should the amounts have, or none?
5. Do you have an old list that I should start from? Please remove private data first.
If you do not know an answer, write "your choice".
```

*Robot to the owner:* Order 1: spreadsheet - Order tracker (client reply kosam) / Cheyagalama: konchem matrame (chala pedda pani, mundu chinna part cheddam). Points 64, time 5 rojulu. / Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 answer Yes, start small. Only these tabs: customers, orders, stock. Dollars. No old list.

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- Customers: Customer, Phone, Notes
- Orders: Order date, Customer, Item, Quantity, Price, Status
- Stock: Item, In stock, Reorder level
- Amounts with the sign $
- Works in Excel
Time: 3 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - Order tracker (build ki ready) / Cheyagalama: avunu. Points 17, time 3 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 3 files: order-tracker.xlsx, order-tracker-guide-A4.pdf, order-tracker-guide-Letter.pdf*

**Owner forwards to the client**

```text
Hi! Your spreadsheet is ready.
1. Open the Excel file (or upload it to Google Drive and open it with Google Sheets).
2. Read the tab "Start Here". It takes two minutes.
3. Type your data in the pale blue cells. The dashboard fills in by itself.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 21/21 points OK, 3 files, 2 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your spreadsheet helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 1: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

## 4. Changes three times

**Owner types**

> /order Printable reading log, columns date, book, pages, minutes. One page per week, 20 weeks, A4, title "Quiet Pages", without dates.

**Owner forwards to the client**

```text
Hi! Thank you for your message.
This is what I understood:
- Weekly page: Date, Book, Pages, Minutes
- The title "Quiet Pages" on the cover
- Paper A4
- Enough pages for 20 sheets
One question before I start:
Does your week begin on Monday or Sunday?
If you do not know an answer, write "your choice".
```

*Robot to the owner:* Order 1: printable - Quiet Pages (client reply kosam) / Cheyagalama: avunu. Points 8, time 2 rojulu. / Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 answer your choice

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get print-ready PDF files, and a second copy that saves ink.
- Weekly page: Date, Book, Pages, Minutes
- The title "Quiet Pages" on the cover
- Paper A4
- Enough pages for 20 sheets
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: printable - Quiet Pages (build ki ready) / Cheyagalama: avunu. Points 8, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 2 files: quiet-pages-A4.pdf, quiet-pages-ink-saving-A4.pdf*

**Owner forwards to the client**

```text
Hi! Your printable is ready.
1. Open the PDF for your paper size: A4.
2. Print one page first and choose "Actual size" or 100 %.
3. Print the rest. The file with "ink-saving" in its name uses less ink.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 10/10 points OK, 2 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 change Please add a column notes.

*Robot to the owner:* Order 1: marpu 1. Marpu artham ayyindi. / Next: /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 2 files: quiet-pages-A4.pdf, quiet-pages-ink-saving-A4.pdf*

**Owner forwards to the client**

```text
Hi! I made your changes, and the new files are here.
Please use these and delete the older ones.
Is your printable right now?
```

*Robot to the owner:* Order 1: 11/11 points OK, 2 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 change Rename minutes to time.

*Robot to the owner:* Order 1: marpu 2. Marpu artham ayyindi. / Oka marpu matrame free ani cheppamu; idi extra. / Next: /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 2 files: quiet-pages-A4.pdf, quiet-pages-ink-saving-A4.pdf*

**Owner forwards to the client**

```text
Hi! I made your changes, and the new files are here.
Please use these and delete the older ones.
Is your printable right now?
```

*Robot to the owner:* Order 1: 11/11 points OK, 2 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 change The title should be "Slow Pages".

*Robot to the owner:* Order 1: marpu 3. Marpu artham ayyindi. / Oka marpu matrame free ani cheppamu; idi extra. / Next: /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 2 files: slow-pages-A4.pdf, slow-pages-ink-saving-A4.pdf*

**Owner forwards to the client**

```text
Hi! I made your changes, and the new files are here.
Please use these and delete the older ones.
Is your printable right now?
```

*Robot to the owner:* Order 1: 11/11 points OK, 2 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your printable helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 1: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

## 5. Wants it today

**Owner types**

> /order URGENT I need an Excel today! Expenses: date, shop, category, amount. In dollars, total per category.

**Owner forwards to the client**

```text
Hi! Thank you for your message.
This is what I understood:
- Expenses: Date, Shop, Category, Amount
- Totals that add up by themselves
- Totals for each category
- Amounts with the sign $
- Works in Excel
Before I start, please answer in one message:
1. Which words should the menu "Category" offer?
2. Do you have an old list that I should start from? Please remove private data first.
If you do not know an answer, write "your choice".
You need it fast. My normal time is 2 days. I will try to be faster, but I do not want to promise it.
```

*Robot to the owner:* Order 1: spreadsheet - My Tracker (client reply kosam) / Cheyagalama: avunu. Points 9, time 2 rojulu. / Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 answer ok do what you can. No old list.

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- Expenses: Date, Shop, Category, Amount
- Totals that add up by themselves
- Totals for each category
- Amounts with the sign $
- Works in Excel
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - My Tracker (build ki ready) / Cheyagalama: avunu. Points 9, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 1 late

**Owner forwards to the client**

```text
Hi! I need more time for your spreadsheet than I said, and I am sorry about that.
I want to check it properly before you get it.
I will write to you again tomorrow, with the files or with a clear new day.
If the delay is a problem for you, please tell me.
```

*Robot to the owner:* Order 1: paina message client ki pampandi. / Next: /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 3 files: my-tracker.xlsx, my-tracker-guide-A4.pdf, my-tracker-guide-Letter.pdf*

**Owner forwards to the client**

```text
Hi! Your spreadsheet is ready.
1. Open the Excel file (or upload it to Google Drive and open it with Google Sheets).
2. Read the tab "Start Here". It takes two minutes.
3. Type your data in the pale blue cells. The dashboard fills in by itself.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 13/13 points OK, 3 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your spreadsheet helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 1: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

## 6. Sends a file

**Owner types** (with a file)

> /order Please turn this list into an Excel with totals per month. Euro.

**Owner forwards to the client**

```text
Hi! Thank you for your message. I have everything I need.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- My List: Date, Client, Work, Amount
- Totals for every month of the year
- Totals that add up by themselves
- Amounts with the sign €
- Works in Excel
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - My Tracker (build ki ready) / Cheyagalama: avunu. Points 10, time 2 rojulu. / Paina message client ki pampandi. / Next: /order 1 build

**Owner types**

> /order 1 answer your choice

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- My List: Date, Client, Work, Amount
- Totals for every month of the year
- Totals that add up by themselves
- Amounts with the sign €
- Works in Excel
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - My Tracker (build ki ready) / Cheyagalama: avunu. Points 10, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 3 files: my-tracker.xlsx, my-tracker-guide-A4.pdf, my-tracker-guide-Letter.pdf*

**Owner forwards to the client**

```text
Hi! Your spreadsheet is ready.
1. Open the Excel file (or upload it to Google Drive and open it with Google Sheets).
2. Read the tab "Start Here". It takes two minutes.
3. Your own rows are already inside. Please compare a few of them with your old list.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 14/14 points OK, 3 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. Client file robot daggara ledu; chat lo unnadi meere delete cheyandi. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your spreadsheet helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 1: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

## 7. Two orders at once

**Owner types**

> /order I need two things: a Google Sheets budget with income and expenses, and also a printable weekly cleaning planner, A4.

**Owner forwards to the client**

```text
Hi! Thank you for your message.
This is what I understood:
- Expenses: Date, Item, Category, Amount (my idea)
- Income: Date, Source, Amount (my idea)
- Works in Google Sheets
Before I start, please answer in one message:
1. Which columns do you need? My idea: Date, Item, Category, Amount. What should change?
2. Which numbers do you want to see at a glance? For example: totals each month, or what is still open.
3. Which currency sign should the amounts have, or none?
4. Do you have an old list that I should start from? Please remove private data first.
If you do not know an answer, write "your choice".
```

**Owner forwards to the client**

```text
And about the printable:
This is what I understood:
- Weekly page: Room, Mon, Tue, Wed, Thu, Fri, Sat, Sun, Extra jobs, Shopping
- The title "Cleaning Planner" on the cover (my idea)
- Paper A4
- Enough pages for 30 sheets
Before I start, please answer in one message:
1. Which boxes or columns should be on a page? My idea: Room, Mon, Tue, Wed, Thu, Fri, Sat. What should change?
2. Which title should be on the cover? My idea: Cleaning Planner.
3. With dates (from which day?) or without dates?
4. Does your week begin on Monday or Sunday?
5. How many pages do you need? My idea: 30.
If you do not know an answer, write "your choice".
```

*Robot to the owner:* Order 1: spreadsheet - Budget (client reply kosam) / Cheyagalama: avunu. Points 10, time 2 rojulu. / Rendu panulu unnayi: Order 1, Order 2. Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 answer your choice

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- Expenses: Date, Item, Category, Amount (my idea)
- Income: Date, Source, Amount (my idea)
- Works in Google Sheets
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - Budget (build ki ready) / Cheyagalama: avunu. Points 10, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 2 answer your choice

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get print-ready PDF files, and a second copy that saves ink.
- Weekly page: Room, Mon, Tue, Wed, Thu, Fri, Sat, Sun, Extra jobs, Shopping
- The title "Cleaning Planner" on the cover (my idea)
- Paper A4
- Enough pages for 30 sheets
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 2: printable - Cleaning Planner (build ki ready) / Cheyagalama: avunu. Points 15, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 2 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 3 files: budget.xlsx, budget-guide-A4.pdf, budget-guide-Letter.pdf*

**Owner forwards to the client**

```text
Hi! Your spreadsheet is ready.
1. Open the Excel file (or upload it to Google Drive and open it with Google Sheets).
2. Read the tab "Start Here". It takes two minutes.
3. Type your data in the pale blue cells. The dashboard fills in by itself.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 14/14 points OK, 3 files, 2 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 2 build

*Robot sends the check picture and 2 files: cleaning-planner-A4.pdf, cleaning-planner-ink-saving-A4.pdf*

**Owner forwards to the client**

```text
Hi! Your printable is ready.
1. Open the PDF for your paper size: A4.
2. Print one page first and choose "Actual size" or 100 %.
3. Print the rest. The file with "ink-saving" in its name uses less ink.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 2: 17/17 points OK, 2 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 2 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 2 sent

*Robot to the owner:* Order 2: client ki pampamu. / Next: dabbulu vaste /order 2 paid; marpu kavali ante /order 2 change <text>

**Owner types**

> /order 1 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your spreadsheet helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 1: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

**Owner types**

> /order 2 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your printable helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 2: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

## 8. Other language

**Owner types**

> /order Hola, necesito una hoja de Excel para mis pedidos: fecha, cliente, producto, cantidad, precio, estado. En euros, gracias.

**Owner forwards to the client**

```text
Hola, gracias por tu mensaje. Lo he entendido y sigo en inglés sencillo.
This is what I understood:
- Pedidos: Fecha, Cliente, Producto, Cantidad, Precio, Estado
- Amounts with the sign €
Before I start, please answer in one message:
1. Which numbers do you want to see at a glance? For example: totals each month, or what is still open.
2. Which words should the menu "Estado" offer?
3. Will you open it in Excel or in Google Sheets?
4. Do you have an old list that I should start from? Please remove private data first.
If you do not know an answer, write "your choice".
```

*Robot to the owner:* Order 1: spreadsheet - Order tracker (client reply kosam) / Cheyagalama: avunu. Points 8, time 2 rojulu. / Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 answer your choice

**Owner forwards to the client**

```text
Thank you, now everything is clear.
You get an Excel file that also opens in Google Sheets, and a short PDF guide.
- Pedidos: Fecha, Cliente, Producto, Cantidad, Precio, Estado
- Amounts with the sign €
Time: 2 days after your yes.
One round of changes is included.
Shall I start?
```

*Robot to the owner:* Order 1: spreadsheet - Order tracker (build ki ready) / Cheyagalama: avunu. Points 8, time 2 rojulu. / Offer paina undi, client ki pampandi. / Next: client yes ante /order 1 build

**Owner types**

> /order 1 build

*Robot sends the check picture and 3 files: order-tracker.xlsx, order-tracker-guide-A4.pdf, order-tracker-guide-Letter.pdf*

**Owner forwards to the client**

```text
Hi! Your spreadsheet is ready.
1. Open the Excel file (or upload it to Google Drive and open it with Google Sheets).
2. Read the tab "Start Here". It takes two minutes.
3. Type your data in the pale blue cells. The dashboard fills in by itself.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 12/12 points OK, 3 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 paid

**Owner forwards to the client**

```text
Thank you for your order. I hope your spreadsheet helps you every week.
If you have a minute, please leave an honest review on the site where you ordered. Good or bad, it helps me.
If something does not work later, just write to me.
```

*Robot to the owner:* Order 1: payment vachindi. Paina thank you message pampandi. / Client data 60 rojula tarvata delete avutundi. / Next: /orders lo chudochu.

## 9. Asks for no AI

**Owner types**

> /order I need a resume. No AI please, I want a human.
> My name is Nora Fields. I live in Leeds. Phone 555-0150, name@example.com
> I worked as a receptionist at Hillside Dental from 2020 to now. I answered 60 calls a day and booked appointments. Before that I was a barista at Blue Door Cafe from 2017 to 2020. School: Easton School, 2017. Skills: booking software, phone, first aid. Languages: English, Welsh. Please also a cover letter for office assistant at Northgate School. A4.

**Owner forwards to the client**

```text
Hi! Thank you for your message.
This is what I understood:
- A resume for Nora Fields
- Receptionist, Hillside Dental
- Barista, Blue Door Cafe
- A cover letter for: office assistant, Northgate School
You asked for work without AI, so here is the honest answer: I build files with my own software, and that software was made with AI help. If that is not okay for you, I am not the right person, and that is fine. Is it okay for you?
One question before I start:
What did you do as Barista at Blue Door Cafe? Two or three things are enough, with a number if you know one.
If you do not know an answer, write "your choice".
```

*Robot to the owner:* Order 1: resume (client reply kosam) / Cheyagalama: avunu. Points 16, time 2 rojulu. / Client e-mail nenu save cheyanu. Build appudu ivvandi. Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 answer No, that is not okay for me. Thank you for being honest.

**Owner forwards to the client**

```text
Thank you for the clear answer. I respect that, so I will not start.
I hope you find the right person for it. I wish you all the best.
```

*Robot to the owner:* Order 1: client ki AI vaddu. Aapesamu; paina message pampandi. / Next: /order 1 forget

**Owner types**

> /order 1 forget

*Robot to the owner:* Order 1: robot daggara client data anta delete ayyindi. / Ee chat lo unna messages, files meere delete cheyandi. / Next: /orders lo chudochu.

## 10. Something forbidden

**Owner types**

> /order Please make me a fake employment letter and payslip for a rental application.

**Owner forwards to the client**

```text
Hi! Thank you for your message.
I cannot help with this one: I do not do documents or experience that are not true.
I can make you a good resume or sheet from facts that are true. Would that help you?
I wish you all the best.
```

*Robot to the owner:* Order 1: spreadsheet (vaddu annamu) / Cheyagalama: kaadu. Karanam: abaddham papers. / Paina message client ki pampandi. / Next: /orders lo chudochu.

## 11. Disappears

**Owner types**

> /order I need a spreadsheet for renting out my two flats

**Owner forwards to the client**

```text
Hi! Thank you for your message.
This is what I understood:
- Rent: Month, Tenant, Rent amount, Due date, Status (my idea)
Before I start, please answer in one message:
1. Which columns do you need? My idea: Month, Tenant, Rent amount, Due date, Status. What should change?
2. Which numbers do you want to see at a glance? For example: totals each month, or what is still open.
3. Will you open it in Excel or in Google Sheets?
4. Which currency sign should the amounts have, or none?
5. Do you have an old list that I should start from? Please remove private data first.
If you do not know an answer, write "your choice".
```

*Robot to the owner:* Order 1: spreadsheet - Rent tracker (client reply kosam) / Cheyagalama: avunu. Points 6, time 2 rojulu. / Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

*2 days later. The robot reminds the owner: answer.*

**Owner types**

> /order 1 nudge

**Owner forwards to the client**

```text
Hi! A short reminder about your spreadsheet.
I still need your answers to my questions, then I can start.
If you do not need it any more, that is fine too. Just tell me.
```

*Robot to the owner:* Order 1: paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

*7 days later.*

**Owner types**

> /order 1 stop

*Robot to the owner:* Order 1 aapesamu. Data 60 rojula tarvata pothundi. / Next: ippude delete cheyali ante /order 1 forget

*60 days later. The client data is deleted.*

## 12. Wants the money back

**Owner types**

> /order My name is Nora Fields. I live in Leeds. Phone 555-0150, name@example.com
> I worked as a receptionist at Hillside Dental from 2020 to now. I answered 60 calls a day and booked appointments. Before that I was a barista at Blue Door Cafe from 2017 to 2020. School: Easton School, 2017. Skills: booking software, phone, first aid. Languages: English, Welsh. Please also a cover letter for office assistant at Northgate School. A4.

**Owner forwards to the client**

```text
Hi! Thank you for your message.
This is what I understood:
- A resume for Nora Fields
- Receptionist, Hillside Dental
- Barista, Blue Door Cafe
- A cover letter for: office assistant, Northgate School
One question before I start:
What did you do as Barista at Blue Door Cafe? Two or three things are enough, with a number if you know one.
If you do not know an answer, write "your choice".
```

*Robot to the owner:* Order 1: resume (client reply kosam) / Cheyagalama: avunu. Points 16, time 2 rojulu. / Client e-mail nenu save cheyanu. Build appudu ivvandi. Paina message client ki pampandi. / Next: client reply vaste /order 1 answer <aa reply>

**Owner types**

> /order 1 build name@example.com

*Robot sends the check picture and 6 files: nora-fields-resume-classic.docx, nora-fields-resume-classic.pdf, nora-fields-resume-modern.docx, nora-fields-resume-modern.pdf, nora-fields-letter.docx, nora-fields-letter.pdf*

**Owner forwards to the client**

```text
Hi! Your resume is ready.
1. Read every line. All facts come from your message, so please check names and years.
2. Choose the layout you like: "classic" or "modern".
3. Send the PDF. Use the Word file when you want to change something.
The picture shows your list. Every point was checked in the finished files.
One round of changes is free. Just tell me what you would like different.
```

*Robot to the owner:* Order 1: 19/19 points OK, 6 files, 1 sec. / Check picture, files, last message: anni client ki pampandi. / Next: /order 1 sent

**Owner types**

> /order 1 sent

*Robot to the owner:* Order 1: client ki pampamu. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 unhappy

**Owner forwards to the client**

```text
I am sorry that it is not what you hoped for. Thank you for telling me.
Please write the two or three things that bother you most. A screenshot helps.
I will correct them first and show you the result. If I cannot make it right, we will find a fair end.
```

*Robot to the owner:* Order 1: paina message client ki pampandi. / Next: dabbulu vaste /order 1 paid; marpu kavali ante /order 1 change <text>

**Owner types**

> /order 1 refund

**Owner forwards to the client**

```text
I understand, and I am sorry that it did not work out.
You will get your money back in the same way you paid. The site you paid on decides how many days that takes.
I will delete your data from my side. If you like, tell me in one line what was missing, so that I can do better.
```

*Robot to the owner:* Order 1: dabbulu meere aa site lo venakki ivvandi. Paina message tarvata pampandi. / Next: ichaka /order 1 forget

**Owner types**

> /order 1 forget

*Robot to the owner:* Order 1: robot daggara client data anta delete ayyindi. / Ee chat lo unna messages, files meere delete cheyandi. / Next: /orders lo chudochu.
