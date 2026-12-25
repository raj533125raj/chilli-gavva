title: 100 Spreadsheet Exercises
subtitle: Small Tables to Type In, a Real Question, a Hint, and an Answer You Can Check
author: Chilli Gavva
---
# Ten Doors, One Hundred Questions
There is a house with ten doors, and behind each of them somebody keeps a list. Hester counts cups of tea. Amir collects money for a class trip. Marit writes down how far she ran, and Dilys would like her cake tin back. None of them loves spreadsheets. They have questions, and the lists have the answers.

This book gives you their lists and their questions. You type a small table, read what somebody wants to know, and try to get the answer out of the sheet. If you are stuck there is a hint. When you have a number, you compare it with the one in the answers.

You need a computer with any spreadsheet program, and about forty minutes for one door. A tablet works too. A phone is possible, in the way that it is possible to paint a fence with a toothbrush.

## Who is this book for?
For people who once knew how to add up a column and are no longer sure. For people who inherited a file at work and are afraid to touch it. And for complete beginners, provided they start at door one and type everything.

## In which order should I go?
The doors go from easy to hard, and so do the ten exercises behind each. If all this is new, begin with chapter two and walk straight on. If you are only rusty, open the chapter whose theme you like. Every table is complete in itself, and no exercise needs a tab from another chapter.

| If you want to practise | Go to the tab | Exercises |
|---|---|---|
| Times, plus, sums, averages | Tea | 1 to 10 |
| Counting and simple decisions | Trip | 11 to 20 |
| Sharing costs, percent, rounding | Kitty | 21 to 30 |
| Running totals and best days | Runs | 31 to 40 |
| Days between dates, empty cells | Books | 41 to 50 |
| Two conditions, places, change | Garden | 51 to 60 |
| Due dates and late things | Loans | 61 to 70 |
| Cutting and joining words | Choir | 71 to 80 |
| Hours, breaks and pay | Hours | 81 to 90 |
| Looking things up | Parts | 91 to 100 |

## How do I type a practice table?
Make one new file and call it **practice**. Each chapter gets its own tab in this file. The label of a tab is at the bottom of the window; double-click it to give it a name. Use the short names from the table above, exactly as they are written.

Every practice table begins in cell A1, the box in column A and row 1. The headings go into row 1, and the first line of data goes into row 2. When a chapter says B7, you will therefore land on the same value as the book.

1. Open a new tab and give it the name from the chapter.
2. Type the headings into row 1, one in each cell.
3. Type the rows below without leaving an empty line.
4. Where the book prints a single dash, leave the cell empty.
5. Compare three cells with the book: the first, the last and one in the middle.

Type amounts as bare numbers, without a currency sign. Type words exactly as they are printed, because "Food" and "Foods" are two different things to a sheet.

## Where do the answers go?
There is one simple rule for the whole book. The table fills the columns A to E at most. A single answer goes into column H, and the last digit of the exercise is the row. The answer to number 17 stands in H7, the answer to number 24 in H4. The tenth of each chapter goes to H10.

Column G stays free for a short note, such as "all cups", so that next week you still know what 280 meant.

Some exercises need a whole new column, with one result for each row of the table. The first of these is usually F, right beside the data. Later ones go to J, K and further right. The exercise always tells you the cell where you start.

## What does "pull down" mean?
You write a formula once, in the first row, and the program repeats it below. Click on the cell with the formula. In its lower right corner sits a small square. Hold it with the mouse and drag it down to the last row of the table.

The formula changes on its way. If F2 says =B2*C2, then F3 receives =B3*C3, and so on. The sheet understood "take the two cells beside me", which is nearly always what you want. Door three has an exercise about the case when it is not.

## Three settings to test before you begin
Programs follow the habits of a country. In some, a number has a decimal point; in others, a decimal comma. Dates differ as well, and so does the sign between the parts of a formula. Make a tab for a two-minute test.

## Two pieces of fruit for the tab Test
| Fruit | Weight | Picked |
|---|---|---|
| Pear | 2.5 | 1 Jun 2027 |
| Plum | 4 | 15 Jun 2027 |

Type the dates in the way your country writes them. Look where things land when you press Enter: numbers and dates move to the right side of the cell, words stay on the left. A number on the left is a word in disguise.

Now type three formulas. Each begins with an equals sign.

| No. | Cell | What you type | What you see |
|---|---|---|---|
| Test | Test H1 | =B2+B3 | 6.5 |
| Test | Test H2 | =C3-C2 | 14 |
| Test | Test H3 | =ROUND(B2*B3/3, 1) | 3.3 |

If H1 shows an error or a huge number, your program did not read 2.5 as two and a half. Type 2,5 and use a comma in all decimal numbers of this book. If H2 shows an error, the dates are only words; type them again in your usual short form. Should H2 show some date in January 1900, the sum is right and only the clothes are wrong: give the cell a number format.

If H3 is refused at once, your program probably wants a semicolon between the parts: =ROUND(B2*B3/3; 1). Then read every comma inside the brackets of a formula as a semicolon, except a comma between quotation marks.

> Type the formulas yourself
> Copying from an e-book often brings curved quotation marks along, and a sheet accepts only the straight ones.

## How should I work on an exercise?
Read the question and say aloud what the answer will look like: a number, a date, a word, one for each row? Guess roughly how large it will be. Then try. Use the hint when you have been staring at the cell for two minutes.

When you see a result, compare it with the answer table at the end of the chapter. The table shows the cell, the formula and what appears there. Your formula may look different and still be right.

If your number differs, the reason is nearly always a typing slip in the table, and each chapter tells you where to look first.

[ ] The file is called practice and is saved.
[ ] The tab Test shows 6.5, 14 and 3.3.
[ ] I know whether my program wants a point or a comma in numbers.
[ ] I know whether it wants a comma or a semicolon in formulas.
[ ] I know which corner of a cell to pull.

{notes 5: My settings (decimal sign, sign between the parts of a formula, how I type a date)}
# Door One: The Tea Stall in the Yard
Hester lives behind the first door and owns the largest teapot in the house. In the first week of May she put a table in the yard and sold tea and cake to everybody who came past. She wrote five things on a card each evening, and now she would like to know whether the week was any good.

This chapter needs plus, minus, times, divided by, and four small functions. A function is a word that does a job for you: SUM adds up, AVERAGE finds the middle value of the everyday kind, MAX and MIN pick the largest and the smallest.

## The week to type into the tab Tea
| Day | Cups | Price | Cakes | Costs |
|---|---|---|---|---|
| Saturday | 42 | 1.50 | 12 | 18.00 |
| Sunday | 55 | 1.50 | 20 | 22.50 |
| Monday | 18 | 1.50 | 5 | 9.00 |
| Tuesday | 23 | 1.50 | 6 | 9.50 |
| Wednesday | 31 | 1.20 | 8 | 12.00 |
| Thursday | 27 | 1.50 | 9 | 11.00 |
| Friday | 36 | 1.50 | 10 | 14.50 |
| Last day | 48 | 1.50 | 16 | 20.00 |

Price is the price of one cup. On Wednesday Hester was in a generous mood. Cakes means pieces, and each piece cost 2.00 all week. Costs are milk, tea, sugar and flour for that day.

## 1. How much did the tea bring on Saturday?
Hester sold 42 cups on the first day, at 1.50 each. Let the sheet work it out, but do not type 42 or 1.50 into the formula. Point at the cells where these numbers live, so that the result follows when she corrects a typing slip. Your answer goes into H1.

Hint: the star on your keyboard means "times", and the row for Saturday is row 2.

## 2. What was left of Saturday when the shopping was paid?
Now the whole day in one cell, H2: the money for the tea, plus the money for twelve pieces of cake at 2.00, minus the costs of that day. Hester thinks it was "about seventy". Is she right?

Hint: write it in the order in which you would say it. You need no brackets, because a sheet multiplies before it adds, just as you learned at school.

## 3. What did the tea bring on each of the eight days?
One day is nice, but Hester wants all of them. Give column F the heading Tea money in F1. Write the formula once in F2 and let the sheet repeat it down to F9. Before you look at the result, guess which day will win.

Hint: this is number 1 again, only this time you use the small square in the corner of the cell.

## 4. How many cups did she have to wash?
Every cup came back dirty. Show in H4 how many there were in all eight days.

Hint: there is a function for adding up a block of cells. In its brackets you name the first cell and the last one, with a colon between them.

## 5. How much money was in the tin after eight days?
The tin holds the money for all the tea and for all the cake. Column F already knows the tea money, if you have done number 3. For the cake you have only the pieces, at 2.00 each. Find the contents of the tin in H5, before any costs.

Hint: add up the pieces first and multiply once.

## 6. How many cups are an ordinary day?
A neighbour wants to take over the stall for one day and asks how many cups to bring. "It depends," says Hester, which is true and useless. Give the neighbour one number in H6 that stands for a usual day of that week.

Hint: there is a function with the everyday English name for this. It wants the same block of cells as your sum in number 4.

## 7. How far apart are the best day and the weakest?
If the days are all alike, planning is simple. If they are not, Hester needs a second teapot in the cupboard. Work out how many cups lie between her busiest day and her quietest one, and put the difference into H7.

Hint: two functions in one formula, with a minus sign in the middle.

## 8. Why does the middle of the week look so good?
Hester wanted the average of Wednesday and Thursday and typed =B6+B7/2 into H8. The sheet says 44.5. That cannot be right, since neither day had more than 31 cups. Type her formula, look at the result, then find out what the sheet really calculated and repair it in the same cell.

Hint: read the formula as the sheet does. Which sign is worked out first?

## 9. What did a guest really pay for a cup?
Seven days had one price and Wednesday had another. Hester took the average of the price column and got 1.46. Her sister says that this is wrong, because a day with 55 cups must count for more than a day with 18. Find the true average price of one cup in H9.

Hint: forget the price column. Think of all the tea money and of all the cups.

## 10. What if every cup had cost 1.70?
Type the new price into I10. In H10, work out how much more the tea would have brought in the whole week, compared with what it really brought. The formula should use I10, so that Hester can try 1.60 or 1.80 by changing one cell. Of course fewer people might come then. No sheet can taste that.

Hint: all cups times the new price, and then take away what you have in column F.

## Answers for the tab Tea, numbers 1 to 10
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 1 | Tea H1 | =B2*C2 | 63 |
| 2 | Tea H2 | =B2*C2+D2*2-E2 | 69 |
| 3 | Tea F2 to F9 | =B2*C2 | 63 |
| 4 | Tea H4 | =SUM(B2:B9) | 280 |
| 5 | Tea H5 | =SUM(F2:F9)+SUM(D2:D9)*2 | 582.70 |
| 6 | Tea H6 | =AVERAGE(B2:B9) | 35 |
| 7 | Tea H7 | =MAX(B2:B9)-MIN(B2:B9) | 37 |
| 8 | Tea H8 | =(B6+B7)/2 | 29 |
| 9 | Tea H9 | =SUM(F2:F9)/SUM(B2:B9) | 1.47 |
| 10 | Tea I10 | 1.70 | 1.70 |
| 10 | Tea H10 | =SUM(B2:B9)*I10-SUM(F2:F9) | 65.30 |

Your cells may show 582.7 or 1.466785714. The value is the same. If you like two decimals, choose them in the number format; the sheet goes on counting with all of them.

**Number 1.** The usual mistake is =42*1.50. It shows the right 63 today, and it will still show 63 after Hester remembers two more cups. A formula with addresses keeps up with the table.

**Number 2.** Hester was nearly right: 69. The 2 for a piece of cake is typed into the formula, which is acceptable for a price that never changed. As soon as it does, it deserves a cell of its own, as in number 10.

**Number 3.** From top to bottom you should see 63, 82.5, 27, 34.5, 37.2, 40.5, 54 and 72. Sunday wins.

**Number 8.** Dividing comes before adding, so the sheet took half of Thursday and added all of Wednesday: 31 plus 13.5. The brackets say "do this first". AVERAGE(B6:B7) would do the job as well and is harder to get wrong.

**Number 9.** The sister is right. Only a day with many cups may pull the price strongly, and Wednesday was a rather small one. The difference is small here, 1.467 against 1.4625.

**Number 10.** Change I10 to 1.50 and the answer becomes 9.30, the 0.30 she let off for each of the 31 cups on Wednesday. A what-if cell is worth testing with a value whose answer you can check in your head.

## When a tea number is different from mine
Look at H4 first. If it is not 280, one cup number is mistyped, or the block begins or ends in the wrong row. If H4 is right and H5 is not, compare the prices, above all the 1.20 on Wednesday, and then the cakes.

[ ] Column F has eight numbers and none of them was typed.
[ ] I repaired number 8 without looking, or I now know why it was wrong.
[ ] I changed one cup number, watched the sums move, and changed it back.

{notes 4: One thing in my own week that I could count like Hester}
# Door Two: Twelve Children and a Castle
Amir teaches the class that will visit a castle with a very deep well. Twelve children, 18 for each of them, one form signed at home, one sandwich ordered in advance. He keeps the list on a sheet of paper that has been through the washing machine once already.

Here you count things instead of adding them, and you let the sheet decide between two words. The empty cells in this table are important. They are the parents Amir has to write to.

## The class list for the tab Trip
| Child | Group | Paid | Form | Lunch |
|---|---|---|---|---|
| Alma | Red | 18 | Yes | Meat |
| Joris | Blue | 18 | Yes | Cheese |
| Fenna | Red | - | - | Cheese |
| Edgar | Green | 10 | Yes | Meat |
| Linnea | Blue | 18 | - | Own |
| Cyril | Green | 18 | Yes | Cheese |
| Olga | Red | 18 | Yes | Meat |
| Leo | Blue | - | Yes | Meat |
| Saskia | Green | 18 | Yes | Own |
| Teo | Red | 9 | - | Cheese |
| Juna | Blue | 18 | Yes | Own |
| Mika | Green | 18 | Yes | Meat |

Remember that a dash means an empty cell. Paid is what has reached Amir so far. Own in the last column means that the child brings a lunch from home.

## 11. How many children are on the list?
The coach company wants to know. You can count to twelve without help, but Amir's colleague with the whole school on one sheet cannot. Let H1 count the names in the first column.

Hint: the function you may remember for counting only looks at numbers. For words there is a sister function whose name is one letter longer.

## 12. How many families have sent some money?
Any amount counts here, even a part of it. Use the Paid column and put the count into H2.

Hint: this time the cells hold numbers, so the plain counting function is the right tool.

## 13. How many forms are still in a school bag?
A form that has come back is marked Yes. The others are somewhere between a lunch box and a wet towel. Count the empty cells of the Form column in H3.

Hint: look for a function whose name begins with COUNT and ends with the English word for "empty".

## 14. How much money is missing for the whole class?
Every child costs 18. Find out in H4 what still has to come in, all families together. The formula should count the children by itself.

Hint: what should be there, minus what is there. You need two functions and a multiplication.

## 15. How many meat sandwiches must the kitchen make?
The castle kitchen wants one number by Friday. Column E has three kinds of lunch, and only one of them interests the cook with the ham. Count these lines in H5.

Hint: there is a function that counts under a condition. First it wants to know where to look, then what to look for. A word inside a formula needs quotation marks.

## 16. Whom does Amir have to ask for money?
Give column F the heading Money. Each child whose amount is below 18 should get the word Ask beside the name, and all others the word Paid. Begin in F2 and pull down to F13. Then read the names with Ask aloud, as if you had to telephone them.

Hint: a decision has three parts: the test, the word if it is true, the word if it is not. An empty cell counts as zero in such a test.

## 17. Who sent a part and forgot the rest?
Amir writes two different messages: one to families who have sent nothing, and a gentler one to those who sent a part. How many need the gentle one? Count in H7 the amounts that are above zero and at the same time below 18.

Hint: the counting function from number 15 has a big sister that takes several conditions. You may name the same column twice. A condition such as "more than 5" is written in quotation marks, sign and number together.

## 18. Who can get on the coach today?
A child may travel when the money is complete and the form is back. If either of the two is missing, the child has to stay at school with the other class. Put the heading Coach into J1, and in J2 to J13 the word Go or Stay.

Hint: ask for the bad news. If this is wrong or that is wrong, the answer is Stay. There is a function named after the little word between the two.

## 19. How much has each group collected?
The children have invented a race. Type the three groups below each other into L2, L3 and L4: Red, Blue, Green. Beside them, in M2 to M4, show the money each group has brought so far. Write one formula and pull it down, instead of writing three.

Hint: adding under a condition works like counting under a condition, with one part more. Let the condition be the cell with the group name, so that it moves along when you pull.

## 20. Why does the sheet believe that nobody has paid?
A colleague wanted to help and typed =IF(C2="18","Paid","Open") into H10 to test it on Alma. It says Open. Alma's mother is not amused, for she paid first. Type the formula, compare it with the table, and repair it.

Hint: the test compares the cell with something. Is that something a number?

## Answers for the tab Trip, numbers 11 to 20
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 11 | Trip H1 | =COUNTA(A2:A13) | 12 |
| 12 | Trip H2 | =COUNT(C2:C13) | 10 |
| 13 | Trip H3 | =COUNTBLANK(D2:D13) | 3 |
| 14 | Trip H4 | =COUNTA(A2:A13)*18-SUM(C2:C13) | 53 |
| 15 | Trip H5 | =COUNTIF(E2:E13,"Meat") | 5 |
| 16 | Trip F2 to F13 | =IF(C2<18,"Ask","Paid") | Paid |
| 17 | Trip H7 | =COUNTIFS(C2:C13,">0",C2:C13,"<18") | 2 |
| 18 | Trip J2 to J13 | =IF(OR(C2<18,D2=""),"Stay","Go") | Go |
| 19 | Trip L2 | Red | Red |
| 19 | Trip L3 | Blue | Blue |
| 19 | Trip L4 | Green | Green |
| 19 | Trip M2 to M4 | =SUMIF(B:B,L2,C:C) | 45 |
| 20 | Trip H10 | =IF(C2=18,"Paid","Open") | Paid |

**Number 11.** The A in COUNTA stands for "anything". COUNT(A2:A13) would show 0, because it sees twelve words and no numbers. A cell with a lonely space in it counts as filled, by the way, which has ruined many a guest list.

**Number 14.** Twelve times 18 is 216, and 163 has arrived. The mistake to avoid is counting the Paid column instead of the names. Then the two families who sent nothing would vanish from the bill, and they are the main reason for the bill.

**Number 16.** You should find four times Ask: Fenna, Edgar, Leo and Teo. If the empty cells worry you, type 0 into one of them, see that the word stays the same, and empty it again.

**Number 17.** Edgar with 10 and Teo with 9. For this function an empty cell is not a zero, it is simply not there. The condition ">0" is for the day when somebody types a real 0.

**Number 18.** Five children stay: Fenna, Edgar, Linnea, Leo and Teo. Linnea is the interesting one, because she has paid and only her form is missing. With AND in place of OR you would stop only children who lack both, and Linnea would travel without a signature. The pair of quotation marks with nothing between them means "empty".

**Number 19.** Red has 45, Blue 54 and Green 64. The three together make 163 again, and this is a good way to check any list of parts. B:B means the whole of column B. If you write B2:B13 instead, the block slides down as you pull, and the last formula looks at B4:B15. The top rows are lost without any warning.

**Number 20.** Inside quotation marks everything is a word, and the word "18" never equals the number 18. Quotation marks belong around Paid and Open and nowhere else in this line.

> A small rule for quotation marks
> Words get them. Numbers and addresses do not. A comparison sign inside COUNTIF or SUMIF gets them together with its number.

## If the class refuses to add up
Compare H1, H2 and H3 with the book: 12, 10 and 3. A wrong count there almost always means that a dash was typed where a cell should be empty. Delete the dash, press Enter, and look again.

[ ] The three group sums together give the sum of the Paid column.
[ ] I typed 18 beside Fenna, watched four cells change, and emptied the cell again.

{notes 4: A list with empty cells in my own life, and what the gaps mean}
# Door Three: The Kitty in the Kitchen
Silas, Iris and Joost share the flat behind the third door, and with it a fridge, a mop and a glass jar full of receipts. Whoever is near a shop buys what is missing. At the end of the month they sit around the table and each of them is sure to have paid the most.

## Ten receipts from April for the tab Kitty
| Date | Who | What | Amount | Kind |
|---|---|---|---|---|
| 1 Apr 2027 | Silas | Rice and oil | 14.60 | Food |
| 3 Apr 2027 | Iris | Floor cleaner | 6.30 | Home |
| 6 Apr 2027 | Joost | Vegetables | 11.20 | Food |
| 9 Apr 2027 | Iris | Light bulbs | 8.90 | Home |
| 12 Apr 2027 | Silas | Coffee | 9.80 | Food |
| 15 Apr 2027 | Iris | Pasta and cheese | 17.50 | Food |
| 19 Apr 2027 | Joost | Bin bags | 4.20 | Home |
| 22 Apr 2027 | Silas | Internet | 30.00 | Fixed |
| 25 Apr 2027 | Iris | Pancake evening | 23.40 | Food |
| 28 Apr 2027 | Joost | Soap | 5.10 | Home |

The amounts were paid by the person named beside them, out of their own pocket. All costs are meant to be split into three equal parts.

## 21. What is one fair share of the month?
Add up all the receipts and divide by the three people, in H1. Write the sum so that it also takes in receipts which are typed below row 11 next week.

Hint: you can name a whole column by its letter alone, twice, with a colon between. The heading does no harm, because a sum ignores words.

## 22. Where does the extra cent come from?
Each of the three writes 43.67 on a piece of paper. Iris adds up the three pieces and gets a cent more than the receipts. Show this cent in H2: round one share to two decimals, take it three times, and subtract the true sum.

Hint: a cell that shows two decimals has not been rounded, it is only dressed that way. There is a function that really rounds; it needs the number and how many decimals you want.

## 23. Who gets money back, and who owes some?
Now make the small table that ends the discussion. Type the names Silas, Iris and Joost into J2 to J4. In K2 to K4 show what each has paid, and in L2 to L4 the difference to the fair share. Plus means that the person gets money back.

Hint: one condition is enough for column K. For column L take the paid amount and subtract number 21, written out again, so that nothing slips when you pull.

## 24. How much of the money did they eat?
Joost claims that the flat spends "nearly everything" on food. Put the share of the kind Food into H4 and give the cell the percent format. Is Joost exaggerating?

Hint: a share is always the part divided by the whole. Do not multiply by a hundred; the percent format does that for you, and doing it twice makes 5840%.

## 25. Why do the shares add up to far more than 100%?
Column F, headed Share, should tell for every receipt which part of the month it was. Silas typed =D2/SUM(D2:D11) into F2, chose the percent format and pulled it down to F11. The first line is right, but soap now seems to be 100% of the month. Do the same in your sheet, click on F11, and find out what went wrong. Then repair F2 and pull again.

Hint: read the block inside the sum in F2, in F3 and in F11. Which part of the formula should not have moved? A small sign in front of a row number keeps it where it is, and on most keyboards you find it above the 4.

## 26. How large is a typical purchase by Joost?
Joost defends himself: "I go often, I just buy small things." Work out the average amount on his receipts in H6. Leave the other two out of it.

Hint: you know a function that adds up under a condition. There is one that makes an average in the same way, with the same three parts in the same order.

## 27. What do the big receipts come to?
Small things add up, says the proverb. Test the opposite. Add in H7 only those receipts that are larger than 10, whoever paid them, and compare the result with the sum of the month.

Hint: this time the column with the condition and the column you add up are the same one. The condition is a sign and a number, together in quotation marks.

## 28. How much did Iris pay, apart from food?
Iris suspects that she is the only one who ever buys cleaning things. Find the sum of her receipts that do not belong to the kind Food and put it into H8.

Hint: two conditions need the big sister of the adding function. Careful: in her brackets the column to add up comes first. "Is not" is written with the two pointed signs, < and >, side by side.

## 29. What if Joost was away for half of the month?
Joost spent two weeks with his parents. The others agree that he should carry only half as much as each of them. Write weights beside the names from number 23: 2 for Silas, 2 for Iris and 1 for Joost, in M2 to M4. Work out the new share for each person in N2 to N4.

Hint: how many parts are there now altogether? One part is the whole sum divided by that number. Let the sheet count the parts.

## 30. The new receipt is in the list. Why does the sum not move?
Type one more line into row 12: 30 Apr 2027, Silas, Tea, then "8.40 cash" as the amount, and Food. The fair share in H1 stays as it was. Build an alarm in H10 that shows how many receipts have an amount the sheet cannot read. It should say 1 now, and 0 after you type 8.40 properly.

Hint: compare how many lines have a date with how many amounts are numbers. Dates are numbers too, so the same function can count both.

## Answers for the tab Kitty, numbers 21 to 30
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 21 | Kitty H1 | =SUM(D:D)/3 | 43.67 |
| 22 | Kitty H2 | =ROUND(SUM(D:D)/3,2)*3-SUM(D:D) | 0.01 |
| 23 | Kitty J2 | Silas | Silas |
| 23 | Kitty J3 | Iris | Iris |
| 23 | Kitty J4 | Joost | Joost |
| 23 | Kitty K2 to K4 | =SUMIF(B:B,J2,D:D) | 54.40 |
| 23 | Kitty L2 to L4 | =K2-SUM(D:D)/3 | 10.73 |
| 24 | Kitty H4 | =SUMIF(E:E,"Food",D:D)/SUM(D:D) | 58.4% |
| 25 | Kitty F2 to F11 | =D2/SUM(D&#36;2:D&#36;11) | 11.1% |
| 26 | Kitty H6 | =AVERAGEIF(B:B,"Joost",D:D) | 6.83 |
| 27 | Kitty H7 | =SUMIF(D:D,">10",D:D) | 96.70 |
| 28 | Kitty H8 | =SUMIFS(D:D,B:B,"Iris",E:E,"<>Food") | 15.20 |
| 29 | Kitty M2 | 2 | 2 |
| 29 | Kitty M3 | 2 | 2 |
| 29 | Kitty M4 | 1 | 1 |
| 29 | Kitty N2 to N4 | =SUM(D:D)*M2/SUM(M:M) | 52.40 |
| 30 | Kitty A12 | 30 Apr 2027 | 30 Apr 2027 |
| 30 | Kitty D12 | 8.40 cash | 8.40 cash |
| 30 | Kitty H10 | =COUNT(A:A)-COUNT(D:D) | 1 |
| 30 | Kitty D12 | 8.40 | 8.40 |
| 30 | Kitty H10 | =COUNT(A:A)-COUNT(D:D) | 0 |

**Number 21.** All receipts together make 131.00. If you ever put a total at the bottom of the same column, the sum would include itself, and the program would complain about a circle.

**Number 22.** 131 cannot be cut into three equal parts of whole cents. Somebody has to pay the odd cent or be spared it. Round once, at the very end, and give the difference to one person by agreement.

**Number 23.** Silas gets 10.73, Iris gets 12.43, and Joost owes 23.17. To test such a table, add the three differences: the result must be zero, or a tiny rest from rounding. If yours is not, a name in J is spelled in another way than in the list.

**Number 24.** A little over half is far from "nearly everything". The formula first collects 76.50 for food.

**Number 25.** When Silas pulled the formula, the block moved down with it. In F11 it had become D11:D20, and there the soap was alone. The dollar sign is a nail: it stands in front of the part that must not move. D&#36;2 may be pulled down as far as you like and stays D&#36;2, while the first D2 in the formula has no nail and goes along, as it should. If you also pull to the right, nail the letter too: &#36;D&#36;2. The whole column, D:D, would work here as well, because it has no row that could slide.

**Number 27.** Five receipts out of ten make 96.70 of the 131.00, or nearly three quarters of the month.

**Number 28.** Floor cleaner and light bulbs, 6.30 and 8.90. The order inside the brackets is the trap: SUMIF names the column to add up last, SUMIFS names it first.

**Number 29.** Silas and Iris carry 52.40 each, Joost 26.20. The weights are only a comparison, so 4, 4 and 2 would give the same shares. This one formula also splits a heating bill by rooms or a holiday house by nights.

**Number 30.** SUM skips words without saying so, and "8.40 cash" is a word. After the repair the fair share rises to 46.47. Delete row 12 when you have seen enough, or the other results will no longer agree with the table above.

## When the flat gets another result
Check K2 to K4 first; together they must be 131.00. If the sum is right and one person is not, look for a space behind a name.

1. Choose three people and one kind of cost you share with them.
2. Type six real receipts into a new tab, with the same five headings.
3. Copy the idea of number 23, with your own names.
4. Add the differences and see whether they make zero.

That takes a quarter of an hour.
# Door Four: Marit Runs, the Sheet Adds
Marit began to run because the lift was broken, and went on after it was repaired. She writes four things into her diary on the days when she runs, and nothing at all on the others. The diary is honest. It also raises questions that she cannot answer while tying her shoes.

## Ten runs in June for the tab Runs
| Date | Km | Minutes | Route |
|---|---|---|---|
| 2 Jun 2027 | 3 | 21 | Park |
| 5 Jun 2027 | 4 | 27 | River |
| 8 Jun 2027 | 3.5 | 24 | Park |
| 10 Jun 2027 | 5 | 35 | River |
| 13 Jun 2027 | 6 | 43 | Hill |
| 16 Jun 2027 | 4 | 26 | River |
| 19 Jun 2027 | 7 | 49 | River |
| 22 Jun 2027 | 3 | 20 | Park |
| 26 Jun 2027 | 8 | 58 | Hill |
| 29 Jun 2027 | 5 | 33 | River |

## 31. How far had she run by the evening of each day?
Give E the heading So far. In every row Marit wants to see all kilometres from the first run up to that line. The first row is simply the first run. From the second row on, each line takes the line above and adds its own kilometres.

Hint: you need two different formulas, one for E2 and one for E3. Only the second one is pulled down.

## 32. How many minutes did one kilometre take?
Runners call this the pace. Give F the heading Pace and work it out for each of the ten runs. A small number means fast. Choose two decimals for the column, or the sevenths will run off the page.

Hint: "minutes per kilometre" already contains the formula. The word "per" is a division, and what comes after it goes below the line.

## 33. On which day was she fastest?
She does not want the pace but the date, because she would like to remember what she had for breakfast. Find the best value of column F and let H3 show the date that stands in the same row. If H3 shows a number above 46000, give it a date format.

Hint: first ask which number is the smallest. Then use the function that looks for a value in one column and brings back what stands beside it in another. It wants three things: what, where, and what to bring.

## 34. How long are her three longest runs together?
A friend trains for a relay with three legs and asks what Marit could manage. Add her three longest distances in H4. If two runs were equally long, both should count.

Hint: the maximum is only the first place. There is a function for "the first, second or third largest", and you tell it the place as a number.

## 35. How many days did she rest between two runs?
Put the heading Rest into J1. The first run has no run before it, so begin in J3 and pull down to J11. Two runs on neighbouring days should give 0 rest days. Which break was the longest?

Hint: subtracting two dates gives the distance between them. Try it on 2 June and 5 June with your fingers, and count only the days when the shoes stayed in the cupboard.

## 36. With which run did she pass twenty kilometres?
The number wanted is the place in the list: the third run, the sixth run, or some other. Use the column So far from number 31 and put the answer into H6.

Hint: how many lines are still below twenty? The run she is looking for is the very next one.

## 37. Is she faster by the river or in the park?
Marit feels that the park is quicker. Show the pace for all river runs together in H7 and for all park runs together in I7. A long run should weigh more than a short one, so do not take an average of column F.

Hint: all minutes on that route, divided by all kilometres on that route. That makes two conditional sums in one formula.

## 38. How far did she run from the middle of the month on?
Type 16 Jun 2027 into K8. H8 should add the kilometres of that day and of all later ones. When Marit changes the date in K8, the sum has to follow.

Hint: a condition can be glued together. The sign for "from this day on" stands in quotation marks, then comes the & sign, then the address of the cell with the date.

## 39. How much of her goal has she reached?
The goal for June was 60 kilometres; type 60 into K9. Show the part she reached in H9 as a percentage. One wish: if she runs further than her goal, the cell should stop at 100%.

Hint: you want whichever is smaller, the true share or 1. The function for the smallest value can compare just two things as well.

## 40. What is 6.75 minutes in minutes and seconds?
Her watch says 6 minutes 45 seconds, the sheet says 6.75, and beginners read it as six minutes seventy-five. Under the heading Watch in L1, turn every pace of column F into words such as "6 min 45 s". Start in L2 and go down to L11.

Hint: INT cuts off everything behind the decimal point. What is left over is a part of a minute, and a minute has sixty seconds. Join numbers and words with the & sign.

## Answers for the tab Runs, numbers 31 to 40
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 31 | Runs E2 | =B2 | 3 |
| 31 | Runs E3 to E11 | =E2+B3 | 7 |
| 32 | Runs F2 to F11 | =C2/B2 | 7.00 |
| 33 | Runs H3 | =XLOOKUP(MIN(F2:F11),F2:F11,A2:A11) | 16 Jun 2027 |
| 34 | Runs H4 | =LARGE(B2:B11,1)+LARGE(B2:B11,2)+LARGE(B2:B11,3) | 21 |
| 35 | Runs J3 to J11 | =A3-A2-1 | 2 |
| 36 | Runs H6 | =COUNTIF(E2:E11,"<20")+1 | 5 |
| 37 | Runs H7 | =SUMIF(D:D,"River",C:C)/SUMIF(D:D,"River",B:B) | 6.80 |
| 37 | Runs I7 | =SUMIF(D:D,"Park",C:C)/SUMIF(D:D,"Park",B:B) | 6.84 |
| 38 | Runs K8 | 16 Jun 2027 | 16 Jun 2027 |
| 38 | Runs H8 | =SUMIF(A2:A11,">="&K8,B2:B11) | 27 |
| 39 | Runs K9 | 60 | 60 |
| 39 | Runs H9 | =MIN(1,SUM(B2:B11)/K9) | 80.8% |
| 40 | Runs L2 to L11 | =INT(F2)&" min "&ROUND((F2-INT(F2))*60,0)&" s" | 7 min 0 s |

**Number 31.** The column runs 3, 7, 10.5, 15.5, 21.5, 25.5, 32.5, 35.5, 43.5 and 48.5. The last value must equal the plain sum of column B, which is the quickest test. If you type =E1+B2 into the first row, you add a heading to a number and get an error; that is why the first row has its own formula.

**Number 32.** If you see values around 0.14, you divided the other way round and got kilometres per minute.

**Number 33.** The date is 16 June, with a pace of 6.5. The function XLOOKUP is missing in older programs. There the pair INDEX and MATCH does the same job: =INDEX(A2:A11,MATCH(MIN(F2:F11),F2:F11,0)). You will practise that pair behind door ten, and it can stand in for every XLOOKUP in this book.

**Number 35.** The longest rest was three days, before 26 June. Forgetting the minus one is the classic mistake with dates: from the 2nd to the 5th there are three steps but only the 3rd and the 4th to sleep in. If the cells look like dates in the year 1900, choose a number format.

**Number 36.** Four lines are below twenty, so the fifth run, on 13 June, took her across. This works because a running total never goes down. For the date itself, put the result into another formula: =INDEX(A2:A11,H6).

**Number 37.** The river wins by a hair. Marit's feeling came from 22 June, a short and quick run in the park.

**Number 38.** The & sign glues ">=" to the date in K8. If you write ">=K8" inside the quotation marks, the sheet looks for the letters K8 and finds nothing. The result is then 0, without an error.

**Number 39.** She reached 48.5 of 60. Type 45 into K9 to see the lid at work.

**Number 40.** For 5 June you see 6 min 45 s. The result is a word, so you cannot calculate with it any further. Keep column F for calculating and column L for reading.

## If your Marit runs further than mine
Look at E11. It has to be 48.5, and the ten minute values together make 336. A wrong pace in one line only is a slip in that line. A wrong pace everywhere means that B and C were swapped in the formula.

[ ] E11 is the same as the sum of column B.
[ ] The longest rest in column J is 3.
[ ] I changed K8 to 26 Jun 2027 and saw 13 in H8.

{notes 5: Something I do now and then, and what I would write down each time}
# Door Five: Lionel and the Unfinished Books
Lionel, retired, reads in a chair that has taken his shape. His reading log has a line for every book since New Year. Two of them have no last day. One bored him, and the other lies under the chair, where he will find it in summer.

Empty cells are the theme behind this door, together with days between dates. A sheet does not know whether an empty cell means "zero", "not yet" or "forgotten". You have to tell it.

## Ten books to type into the tab Books
| Title | Pages | Start | End | Stars |
|---|---|---|---|---|
| The Blue Kettle | 240 | 4 Jan 2027 | 12 Jan 2027 | 4 |
| Nine Dull Kings | 510 | 13 Jan 2027 | 5 Feb 2027 | 2 |
| A Map of Crumbs | 180 | 6 Feb 2027 | 10 Feb 2027 | 5 |
| Fog and Butter | 320 | 11 Feb 2027 | 26 Feb 2027 | 4 |
| The Long Shelf | 288 | 1 Mar 2027 | - | - |
| Uncle Moth | 150 | 9 Mar 2027 | 13 Mar 2027 | 3 |
| Seven Ferries | 396 | 14 Mar 2027 | 2 Apr 2027 | 5 |
| The Quiet Goose | 205 | 5 Apr 2027 | 14 Apr 2027 | 4 |
| Winter in Orlo | 432 | 15 Apr 2027 | - | - |
| The Paper Boat | 264 | 3 May 2027 | 14 May 2027 | 4 |

Stars go from 1 to 5, and only finished books get any. All titles are invented, so please do not order them.

## 41. On how many days did he read The Blue Kettle?
Lionel opened it on 4 January and closed it on 12 January, and he read on both of these days. Let H1 tell him how many reading days that makes. Count them on your fingers once before you trust the sheet.

Hint: the plain difference between two dates counts the nights, so to speak. Which day is still missing?

## 42. How long did each book take, if it has an end?
Give F the heading Days and fill it for all ten books. Where the last day is missing, the cell should say reading.

Hint: ask first whether the end is empty. Only if it is not should the sheet do the calculation from the exercise before.

## 43. Did he really give only 3.1 stars on average?
Lionel added up the stars, divided by the ten books on the list and got 3.1. That seems strict for such a friendly reader. Find the true average in H3 and say where his method went wrong.

Hint: how many books have stars at all? The everyday averaging function already treats empty cells sensibly.

## 44. How thick is a book in the middle of the pile?
The plain average is 298.5 pages, but one royal brick of 510 pages pulls it up. Imagine all ten books in a row, from thin to thick, and take the thickness in the middle. Put it into H4.

Hint: the function has the name of this middle value, which in some countries is also a word for the strip in the middle of a wide road.

## 45. How many pages has he truly read to the end?
The whole list has 2985 pages. The two open books should not count, because nobody knows where the bookmark is. Add the pages of the finished ones in H5.

Hint: the condition is "the end is not empty". You can write "is not" with its two pointed signs and simply put nothing behind them.

## 46. How many pages a day did each book get?
Head column J with Pace and divide the pages by the days from column F. For the open books F contains a word, and dividing by a word gives an ugly error. Catch it, and let the cell stay empty instead.

Hint: there is a function that means "if this ends in an error, show that". Put the whole division into its first part.

## 47. How many books did he finish from January to March?
The library runs a winter challenge for the first quarter, and Lionel wants to hand in an honest figure. What counts is the last day, not the first. Write the count into H7.

Hint: you need a "not before" and a "not after" for the same column. Glue the comparison sign to a date built with DATE(year, month, day).

## 48. Does he like thick books less?
Lionel blames the kings for making him careful. Compare the average stars for books with at least 300 pages, in H8, with those for all thinner ones, in I8.

Hint: the condition looks at one column and the average is taken from another. "At least" includes the 300 itself.

## 49. Can the stars look like stars?
Numbers are dry, and Lionel's granddaughter wants to see at a glance what was good. Show one small letter o for each star in column K, with the heading Bar: four stars become oooo. Open books show nothing. Start in K2.

Hint: there is a function that repeats a piece of text, and its name is the word "repeat" with two letters left out.

## 50. When would he finish Winter in Orlo?
Suppose he had begun on 15 April, as the log says, and read 22 pages every day. Type 22 into I10. On which day would he have read the last page? The answer in H10 must be a date.

Hint: work out how many days he needs, and count a started day as a whole one. The start day is already the first of them.

## Answers for the tab Books, numbers 41 to 50
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 41 | Books H1 | =D2-C2+1 | 9 |
| 42 | Books F2 to F11 | =IF(D2="","reading",D2-C2+1) | 9 |
| 43 | Books H3 | =AVERAGE(E2:E11) | 3.88 |
| 44 | Books H4 | =MEDIAN(B2:B11) | 276 |
| 45 | Books H5 | =SUMIFS(B2:B11,D2:D11,"<>") | 2265 |
| 46 | Books J2 to J11 | =IFERROR(B2/F2,"") | 26.67 |
| 47 | Books H7 | =COUNTIFS(D2:D11,">="&DATE(2027,1,1),D2:D11,"<="&DATE(2027,3,31)) | 5 |
| 48 | Books H8 | =AVERAGEIF(B2:B11,">=300",E2:E11) | 3.67 |
| 48 | Books I8 | =AVERAGEIF(B2:B11,"<300",E2:E11) | 4.00 |
| 49 | Books K2 to K11 | =REPT("o",E2) | oooo |
| 50 | Books I10 | 22 | 22 |
| 50 | Books H10 | =C10+ROUNDUP(B10/I10,0)-1 | 4 May 2027 |

**Number 41.** Ask yourself each time: do both ends count? For reading days they do, so add one. For nights in a hotel they do not, and the plain difference is right.

**Number 42.** You should see 9, 24, 5, 16, reading, 5, 20, 10, reading and 12. The word is a good marker for people.

**Number 43.** There are 31 stars, but only eight books received any. Dividing by ten treats the two open books as if they had got zero stars. A typed 0 would indeed count. So leave a cell empty when you do not know, and type 0 when the value is zero.

**Number 44.** With ten books there is no single one in the middle. The sheet takes the fifth and the sixth, 264 and 288 pages, and goes halfway between them. Change the 510 to 5100: the average leaps up, and the median does not even blink.

**Number 46.** Use this safety net with care. It catches every error, also the ones that you should hear about, such as a mistyped function name.

**Number 47.** Five: the four from the beginning of the list and Uncle Moth. Seven Ferries was started in March and finished on 2 April, so it has to wait for spring. Typing a date directly between the quotation marks is risky, because each country reads it in its own way. DATE is understood everywhere.

**Number 48.** Three thick books with stars give 3.67 and five thin ones give 4.00. Take away the kings and the thick ones would lead with 4.5.

**Number 50.** 432 divided by 22 is 19.6, so he needs 20 days, and the twentieth is 4 May. Normal rounding happens to give 20 as well. Try 25 pages a day: 17.28 days must become 18, and there normal rounding fails.

## When Lionel's numbers and yours part ways
Start with column F. A number that is off by one means that the plus one is missing. An error usually means that a date landed in the sheet as a word, and a very large or negative number that it has the wrong year.

[ ] F6 and F10 say reading, and J6 and J10 look empty.
[ ] I typed an end date for The Long Shelf, saw several results change, and took it out again.

{notes 4: The last three books I finished, with the days and the stars}
# Door Six: Rosalind Weighs Her Beans
Rosalind has two garden beds, a kitchen scale and generous neighbours, or rather, the neighbours have a generous Rosalind. In July 2027 she weighed every basket. Now she wants to know what the garden gave, who deserves more space next year, and whether anything at all reached her own kitchen.

## Twelve baskets for the tab Garden
| Date | Crop | Bed | Kilos | Gifts |
|---|---|---|---|---|
| 3 Jul 2027 | Beans | North | 1.2 | - |
| 3 Jul 2027 | Peas | South | 0.8 | - |
| 6 Jul 2027 | Courgettes | South | 2.5 | 1.5 |
| 10 Jul 2027 | Beans | North | 1.6 | 0.5 |
| 10 Jul 2027 | Potatoes | North | 4.0 | 1.0 |
| 13 Jul 2027 | Courgettes | South | 3.1 | 2.1 |
| 17 Jul 2027 | Tomatoes | South | 1.4 | - |
| 17 Jul 2027 | Beans | South | 0.9 | - |
| 20 Jul 2027 | Potatoes | North | 5.2 | 2.0 |
| 24 Jul 2027 | Tomatoes | South | 2.8 | 0.8 |
| 24 Jul 2027 | Courgettes | North | 2.3 | 2.0 |
| 31 Jul 2027 | Beans | North | 0.7 | - |

Kilos is the weight of the basket. Gifts is the part of it that she gave away on the same day.

## 51. How often did beans come from the north bed?
Rosalind planted beans in both beds as a test. Count in H1 the baskets that contained beans and came from the bed called North.

Hint: two conditions in two different columns, in pairs: where to look, what for, where to look, what for.

## 52. Which crop takes first place?
Make a helper table. Type Crop, Sum and Place into J1 to L1, and under Crop the names Beans, Peas, Courgettes, Potatoes and Tomatoes in J2 to J6. Fill in the kilos of each crop in K, and its place in L, with 1 for the heaviest.

Hint: for the place there is a function named like a position in the army. It needs the value and the whole column that takes part in the contest.

## 53. Which bed suits which crop?
Now split each sum into two. Head M with North and N with South, and show how many kilos of each crop came from which bed. The two numbers together must give the sum in column K.

Hint: write the word for the bed into the formula in M2, and change just that word in N2. Then pull each column down by itself.

## 54. When did she give away more than half?
Rosalind's daughter thinks that her mother is too kind. Put the heading Mood into F1, and in F2 to F13 the word Generous where more than half of the basket was given away, otherwise Normal. Which crop is mostly behind it?

Hint: compare the gift with half of the kilos in the same row. An empty gift needs no special treatment here.

## 55. By how much did the second courgette harvest grow?
The first basket of courgettes, on 6 July, weighed 2.5 kilos and the second, a week later, 3.1. Express the growth as a percentage in H5. It is less dramatic than Rosalind tells it over the fence.

Hint: new divided by old tells you how many times as large it is. What do you take away to be left with only the growth?

## 56. On how many different days was she out with the basket?
There are twelve lines, but on some days she filled two baskets. Give column P the heading New day, and let P2 to P13 show 1 when the date differs from the line above, and 0 when it does not. Then add them up in H6.

Hint: the first line compares itself with the heading, and that is fine, since a heading is never equal to a date.

## 57. How many full sacks of potatoes, and what is left over?
She stores potatoes in sacks of 2.5 kilos. Take the whole potato harvest from column K and ignore the gifts. H7 shows the number of full sacks, I7 the kilos that remain in the basket.

Hint: dividing is the start for both. One function throws away everything behind the decimal point, and another gives you just the remainder of a division.

## 58. Why does the sheet find no beans?
A neighbour typed =SUMIF(B:B,"Bean",D:D) and got 0. The garden is full of beans. Type it into H8 and see it for yourself. Then write a condition that finds every crop beginning with Bean, however it goes on.

Hint: a condition compares the whole cell, not a part of it. There is a sign that stands for "and anything after this", and you have used it for multiplying.

## 59. What would this harvest cost at the market?
Beside the helper table, type the heading Price into O1 and the market prices per kilo into O2 to O6: 3 for beans, 5 for peas, 1.50 for courgettes, 1 for potatoes and 2.50 for tomatoes. Find the value of the whole harvest in H9 with a single formula.

Hint: you could multiply five times and add. One function does both: it takes two columns of the same length, multiplies them line by line and adds the products.

## 60. Will the July sum survive August?
Type 1 Jul 2027 into I10. H10 should show the kilos of the month that begins on this day, however long the list becomes. Afterwards, type a new line into row 14: 3 Aug 2027, Beans, North, 1.1. The July result must not move. Then change I10 to 1 Aug 2027.

Hint: one function finds the last day of a month for you, so you never have to think about 30 and 31. Give it the first day and a zero.

## Answers for the tab Garden, numbers 51 to 60
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 51 | Garden H1 | =COUNTIFS(B:B,"Beans",C:C,"North") | 3 |
| 52 | Garden J2 | Beans | Beans |
| 52 | Garden J3 | Peas | Peas |
| 52 | Garden J4 | Courgettes | Courgettes |
| 52 | Garden J5 | Potatoes | Potatoes |
| 52 | Garden J6 | Tomatoes | Tomatoes |
| 52 | Garden K2 to K6 | =SUMIF(B:B,J2,D:D) | 4.4 |
| 52 | Garden L2 to L6 | =RANK(K2,K:K) | 3 |
| 53 | Garden M2 to M6 | =SUMIFS(D:D,B:B,J2,C:C,"North") | 3.5 |
| 53 | Garden N2 to N6 | =SUMIFS(D:D,B:B,J2,C:C,"South") | 0.9 |
| 54 | Garden F2 to F13 | =IF(E2>D2/2,"Generous","Normal") | Normal |
| 55 | Garden H5 | =D7/D4-1 | 24% |
| 56 | Garden P2 to P13 | =IF(A2=A1,0,1) | 1 |
| 56 | Garden H6 | =SUM(P2:P13) | 8 |
| 57 | Garden H7 | =INT(K5/2.5) | 3 |
| 57 | Garden I7 | =MOD(K5,2.5) | 1.7 |
| 58 | Garden H8 | =SUMIF(B:B,"Bean*",D:D) | 4.4 |
| 59 | Garden O2 | 3 | 3 |
| 59 | Garden O3 | 5 | 5 |
| 59 | Garden O4 | 1.50 | 1.50 |
| 59 | Garden O5 | 1 | 1 |
| 59 | Garden O6 | 2.50 | 2.50 |
| 59 | Garden H9 | =SUMPRODUCT(K2:K6,O2:O6) | 48.75 |
| 60 | Garden I10 | 1 Jul 2027 | 1 Jul 2027 |
| 60 | Garden H10 | =SUMIFS(D:D,A:A,">="&I10,A:A,"<="&EOMONTH(I10,0)) | 26.5 |
| 60 | Garden A14 | 3 Aug 2027 | 3 Aug 2027 |
| 60 | Garden B14 | Beans | Beans |
| 60 | Garden C14 | North | North |
| 60 | Garden D14 | 1.1 | 1.1 |
| 60 | Garden H10 | =SUMIFS(D:D,A:A,">="&I10,A:A,"<="&EOMONTH(I10,0)) | 26.5 |

**Number 52.** The sums are 4.4, 0.8, 7.9, 9.2 and 4.2, so the places read 3, 5, 2, 1 and 4. If two crops weighed the same, both would get the better place and the next place would be left out, as in sport.

**Number 53.** North gave 3.5, 0, 2.3, 9.2 and 0; South gave 0.9, 0.8, 5.6, 0 and 4.2. A zero may mean "grew badly" or "was never planted there"; the sheet cannot tell these two apart.

**Number 54.** Three lines are Generous, on 6, 13 and 24 July, and all three are courgettes.

**Number 55.** 3.1 divided by 2.5 is 1.24, and without the 1 you keep 24%. The common slip is dividing by the new value. That gives 19%, the answer to a different question: how much smaller was the first basket?

**Number 56.** Eight days. If the list is out of order, the same date can turn up in two places and will be counted twice.

**Number 57.** Three sacks hold 7.5 kilos, and 1.7 remain. INT and MOD belong together like a jar and what did not fit into it. They also turn 200 minutes into 3 hours and 20 minutes, with 60 in the place of 2.5.

**Number 58.** The star means "any letters, or none". It would also catch a crop called Bean sprouts, so use it only when you want that.

**Number 59.** 13.20, 4.00, 11.85, 9.20 and 10.50 make 48.75. SUMPRODUCT needs both blocks to have the same number of rows, otherwise it stops with an error.

**Number 60.** With 1 Aug 2027 in I10 you see 1.1. One changed cell moves the whole formula to another month. Remove row 14 before you repeat other exercises, because K2 and H9 have grown with it.

## If the harvest weighs too much or too little
The five sums in K must make 26.5 together. If they do not, one crop is spelled in two ways, perhaps Tomatos in the list and Tomatoes in the helper table.

1. Pick something you collect or make in different kinds.
2. Type ten lines with date, kind, place and amount.
3. Build the helper table from number 52 beside it.
4. Test it: the sums of all kinds must equal the sum of the list.
# Door Seven: Dilys Wants Her Cake Tin Back
Dilys owns one of everything, and the whole house borrows it. She lends gladly and reminds people badly, so she has begun a list. In this chapter it is always Tuesday, 15 June 2027.

## Ten borrowed things for the tab Loans
| Thing | Who | Out | Days | Back |
|---|---|---|---|---|
| Ladder | Amir | 1 Jun 2027 | 14 | 10 Jun 2027 |
| Drill | Marit | 3 Jun 2027 | 7 | 14 Jun 2027 |
| Tent | Silas | 28 May 2027 | 21 | - |
| Cake tin | Hester | 8 Jun 2027 | 7 | - |
| Air pump | Marit | 10 Jun 2027 | 3 | 12 Jun 2027 |
| Sewing box | Magda | 1 May 2027 | 30 | - |
| Projector | Amir | 12 Jun 2027 | 2 | - |
| Suitcase | Lionel | 20 May 2027 | 28 | 11 Jun 2027 |
| Waffle iron | Rosalind | 13 Jun 2027 | 7 | - |
| Drill | Lionel | 14 Jun 2027 | 7 | - |

Out is the day on which the thing left her flat, and Days is how long it may stay away. Type two more cells beside the table: the word Today in J1 and the date 15 Jun 2027 in K1.

{pic calendar-2027-monday: The year 2027 on one page, weeks beginning on Monday. Put a finger on a date to test whether the sheet has found the right weekday.}

## 61. When is each thing due?
Name column F Due and work out for every line the day by which Dilys expects the thing at her door. If you see numbers in the 46000s, the column is waiting for a date format.

Hint: a date is a number of days, so a date plus some days is a later date.

## 62. How many things are late today?
Late means two things at once: the due day is before today, and the thing has not come back. Something that is due today is still in time. Count in H2, and use the date in K1 instead of typing it into the formula.

Hint: one condition is an empty cell, the other a sign glued to K1.

## 63. Can each line say what is going on?
Dilys wants one word in M2 to M11, under the heading Status: Back for things that have returned, Late for those from number 62, and Out for everything that is still allowed to be away.

Hint: two decisions, one inside the other. Ask about Back first; what remains is either late or not. To stop K1 from sliding when you pull, nail its row, as in number 25.

## 64. How many days too long did people keep things?
Only what has come back counts here. In column N, headed Days late, show how many days after the due day it returned. Whoever was early gets a 0, since Dilys does not hand out negative days. Leave the cell empty for things that are still away.

Hint: of the two numbers "back minus due" and zero, take the larger one.

## 65. What if the due day falls on a weekend?
At weekends Dilys visits her sister, and nobody can return anything. A due day on Saturday or Sunday should move to the following Monday; all other days stay. Show the corrected day in column O, with the heading Moved to. Two of the ten lines will change.

Hint: a function gives each weekday a number. Ask it to start with Monday as 1. How many days are missing from day 6 to the next Monday, and from day 7?

## 66. When does a pass from 31 January run out?
The house has a pass for the tool shed. It was bought on 31 January 2027 and is valid for one month. Type the day into K6 and find the last day in H6. A month is not 30 days, and there is no 31 February.

Hint: one function moves a date by whole months. It is a near relation of the one that finds the end of a month.

## 67. On how many working days can the tent still come back?
Silas works from Monday to Friday and can bring things only on such days. Type 30 Jun 2027 into K7. How many working days are there from today to that date, both included? Show them in H7.

Hint: the name of the function is made of three English words, "net", "work" and "days", written as one.

## 68. Which date is the last Friday of the month?
On the last Friday of each month Dilys checks her shelves. Let the sheet find this Friday in H8 for the month of the date in K1. The formula should work in any other month too, once K1 changes.

Hint: go to the last day of the month. If it is a Friday, stay. If not, walk back. How many steps? The remainder of a division by 7 can tell you, even if the number before it is negative.

## 69. Who has the drill at the moment?
The drill is in the list twice. A plain search finds Marit, who brought it back yesterday, and she will be offended. Build a helper in column P, headed Key, that joins the thing and its status from column M, such as Tent/Out. Then ask in H9 for the person who has the drill now.

Hint: when one column is not enough to find the right line, make a column that is. Search for the joined words.

## 70. Can the sheet write the reminder?
In column Q, under the heading Message, Dilys wants a line that she can copy to her telephone: "Tent is due on 18/6". Her first try, =A4&" is due on "&F4, ended in 46556. Write a better formula in Q2 and pull it down.

Hint: a date that is joined to words loses its clothes and shows the bare number. Take the day and the month out of it, each with its own small function.

## Answers for the tab Loans, numbers 61 to 70
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 61 | Loans J1 | Today | Today |
| 61 | Loans K1 | 15 Jun 2027 | 15 Jun 2027 |
| 61 | Loans F2 to F11 | =C2+D2 | 15 Jun 2027 |
| 62 | Loans H2 | =COUNTIFS(E2:E11,"",F2:F11,"<"&K1) | 2 |
| 63 | Loans M2 to M11 | =IF(E2<>"","Back",IF(F2<K&#36;1,"Late","Out")) | Back |
| 64 | Loans N2 to N11 | =IF(E2="","",MAX(0,E2-F2)) | 0 |
| 65 | Loans O2 to O11 | =F2+IF(WEEKDAY(F2,2)>5,8-WEEKDAY(F2,2),0) | 15 Jun 2027 |
| 66 | Loans K6 | 31 Jan 2027 | 31 Jan 2027 |
| 66 | Loans H6 | =EDATE(K6,1) | 28 Feb 2027 |
| 67 | Loans K7 | 30 Jun 2027 | 30 Jun 2027 |
| 67 | Loans H7 | =NETWORKDAYS(K1,K7) | 12 |
| 68 | Loans H8 | =EOMONTH(K1,0)-MOD(WEEKDAY(EOMONTH(K1,0),2)-5,7) | 25 Jun 2027 |
| 69 | Loans P2 to P11 | =A2&"/"&M2 | Ladder/Back |
| 69 | Loans H9 | =XLOOKUP("Drill/Out",P2:P11,B2:B11) | Lionel |
| 70 | Loans Q2 to Q11 | =A2&" is due on "&DAY(F2)&"/"&MONTH(F2) | Ladder is due on 15/6 |

**Number 62.** The sewing box and the projector. The cake tin is due today and will be late only tomorrow. In a list of your own, type =TODAY() into K1. It shows the present date every time you open the file, and the count follows without your help.

**Number 63.** The order of the questions matters. If you ask about lateness first, the returned drill would be called Late, although it hangs on its hook.

**Number 64.** Marit kept the drill four days too long; the other three were on time. Without MAX the ladder would show -5, and in an average those minus days would hide the lateness of others.

**Number 65.** The air pump moves from Sunday the 13th to the 14th, the waffle iron from Sunday the 20th to the 21st. The 2 inside WEEKDAY makes Monday day 1. If you leave it out, counting begins on Sunday, and your weekend turns into Friday and Saturday.

**Number 66.** The sheet takes the last day that exists, 28 February. If it shows a bare number, choose a date format. Adding 30 days would have ended on 2 March. For a chain of months always start from the first date, with 1, 2, 3 months. If you go from the 28th onwards, the 31st is lost for good.

**Number 67.** Four days this week, five in the next, three in the last. Public holidays count as working days unless you list them: type them into a few cells and name that block as the third part of the function.

**Number 68.** 30 June 2027 is a Wednesday, day 3. Three minus five is -2, and the remainder by 7 is 5, so we walk back five days. For the last Monday put 1 in the place of the 5.

**Number 69.** The key Drill/Back belongs to Marit, Drill/Out to Lionel. The recipe has one weak spot: once Lionel is late, his key says Drill/Late. Then join the thing with the cell in E instead, and search for the drill with nothing behind the slash.

**Number 70.** Which number comes first, day or month, is your choice, as long as the reader has the same habit. For things that are already back the message is silly.

## When a borrowed thing seems late and is not
Look at K1 before anything else. If it does not hold 15 Jun 2027 as a true date, F may be right while H2, M and H7 are wrong.

[ ] Exactly two lines in column M say Late.
[ ] I set K1 to 22 Jun 2027 and counted six late things.
[ ] K1 is back on 15 June.

{notes 4: Things I have lent, to whom, and when I would like them back}
# Door Eight: The Choir List Full of Codes
Magda sings alto and keeps the list of members. She inherited it from a man who loved codes. S-014-25 means: soprano, member number 014, joined in 2025. Names are written with the surname first, and nobody dares to change that.

## Ten singers for the tab Choir
| Member | Code | Fee | Paid |
|---|---|---|---|
| Hale, Olive | S-014-25 | 60 | 60 |
| Brook, Jasper | B-003-19 | 60 | 30 |
| Lindqvist, Sunniva | A-021-26 | 40 | 40 |
| Okoro, Farid | T-009-22 | 60 | 60 |
| Penn, Beatrix | A-002-18 | 60 | 0 |
| Tal, Leonie | S-017-27 | 40 | 20 |
| Moss, Rufus | B-011-23 | 60 | 60 |
| Arden, Oona | S-005-20 | 60 | 45 |
| Wick, Hannes | T-019-26 | 40 | 40 |
| Dunne, Ives | B-020-26 | 40 | 0 |

Type one space after each comma. The codes always have eight characters. S, A, T and B are soprano, alto, tenor and bass.

## 71. Which voice does each member sing?
The conductor needs the voices as a column of their own, because a sheet cannot sort by "the first letter of something". Head column E with Voice and fetch the letter from the code, for all ten members.

Hint: there is a function that takes characters from one end of a word. Its name is the side on which we begin to read.

## 72. In which year did they join?
The last two digits of the code are the year. Under the heading Joined in F1, show the full year as a number that can be used in sums, such as 2025. The word "25" alone would be only a piece of text.

Hint: take the end of the code with the twin of the function you have just used. All members came in this century, so something can be added.

## 73. Can we get the member number out of the middle?
The wardrobe has numbered hooks, and the hook is the middle part of the code. Put it into column J with the heading Hook. It should keep its zeros, as on the brass plate: 014, not 14.

Hint: for a piece in the middle you must say where it starts and how many characters you want. Count the dash as a character too.

## 74. How do we cut off the surname?
Surnames have different lengths, so "take the first four" works for Hale and ruins Lindqvist. Every surname ends just before the comma. Place the surnames in column K, under the heading Surname.

Hint: another function tells you at which position a character stands. If the comma is in place five, how long is the name in front of it?

## 75. And what is the first name?
Now the other half, without the space in front, in column L with the heading First. Do not count how long the first names are. A piece that is asked for more characters than exist simply stops at the end.

Hint: start two places after the comma, and be generous with the length.

## 76. Who gets a reminder, and who gets thanks?
Magda wants a ready sentence in column M, headed Note. Whoever still owes something reads "Dear Jasper, 30 is still open." Whoever has paid in full reads "Thank you, Olive." The amount and the name come out of the table.

Hint: decide first, join afterwards. A subtraction inside joined words belongs in brackets, so that it is finished before the gluing starts.

## 77. Why is Bass two not the same as Bass two?
Magda's filter shows two kinds of second bass. Type Bass two into I7, on purpose with two spaces between the words. Let I8 show how many characters it has. Then let H7 say whether the cleaned text equals Bass two with a single space, as TRUE or FALSE.

Hint: one function counts characters, and spaces are characters. Another removes spaces at both ends and extra ones in the middle.

## 78. Which voice owes the most?
The treasurer is planning a friendly competition. Type S, A, T and B into O2 to O5 and show in P2 to P5 how much is still open in each voice group. Give both columns a heading, Group and Open.

Hint: column E from number 71 is your condition. Money expected minus money received, in one formula with two sums.

## 79. What does the programme printer want?
The printer asks for names in the form O. HALE, with the first letter, a point, a space and the surname in capitals. Do not type them again; ten retyped names bring at least one angry singer. Use column N with the heading Print.

Hint: columns K and L already hold the two halves. One function turns small letters into capitals.

## 80. Which code was typed badly?
A new singer arrives. Type into row 12: Frey, Linus as the member, A-22-27 as the code, 40 as the fee and 0 as paid. Head column Q with Check and let it say fine or look again for the rows 2 to 12. A good code has eight characters, with a dash in place two and in place six. Count the bad ones in H10.

Hint: three tests must all be true. There is a function for "this and that and the other".

## Answers for the tab Choir, numbers 71 to 80
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 71 | Choir E2 to E11 | =LEFT(B2,1) | S |
| 72 | Choir F2 to F11 | =2000+RIGHT(B2,2) | 2025 |
| 73 | Choir J2 to J11 | =MID(B2,3,3) | 014 |
| 74 | Choir K2 to K11 | =LEFT(A2,FIND(",",A2)-1) | Hale |
| 75 | Choir L2 to L11 | =MID(A2,FIND(",",A2)+2,50) | Olive |
| 76 | Choir M2 to M11 | =IF(D2<C2,"Dear "&L2&", "&(C2-D2)&" is still open.","Thank you, "&L2&".") | Thank you, Olive. |
| 77 | Choir I7 | Bass  two | Bass  two |
| 77 | Choir I8 | =LEN(I7) | 9 |
| 77 | Choir H7 | =TRIM(I7)="Bass two" | TRUE |
| 78 | Choir O2 | S | S |
| 78 | Choir O3 | A | A |
| 78 | Choir O4 | T | T |
| 78 | Choir O5 | B | B |
| 78 | Choir P2 to P5 | =SUMIF(E:E,O2,C:C)-SUMIF(E:E,O2,D:D) | 35 |
| 79 | Choir N2 to N11 | =LEFT(L2,1)&". "&UPPER(K2) | O. HALE |
| 80 | Choir A12 | Frey, Linus | Frey, Linus |
| 80 | Choir B12 | A-22-27 | A-22-27 |
| 80 | Choir C12 | 40 | 40 |
| 80 | Choir D12 | 0 | 0 |
| 80 | Choir Q2 to Q12 | =IF(AND(LEN(B2)=8,MID(B2,2,1)="-",MID(B2,6,1)="-"),"fine","look again") | fine |
| 80 | Choir H10 | =COUNTIF(Q2:Q12,"look again") | 1 |

**Number 72.** RIGHT gives a piece of text. As soon as you calculate with it, the sheet turns it into a number, and 2000 plus 25 is 2025. If a member had joined in 1998, this formula would send them to the year 2098.

**Number 73.** The result sits on the left of the cell, because it is text, and that is what saves the zeros. If you ever want the bare number 14, multiply the result by 1.

**Number 74.** FIND answers 5 for Hale, and four characters is what we want, so one is taken away.

**Number 75.** The 50 is simply "more than any first name". If a stray space appears in front of the name, somebody typed two spaces after the comma. Wrap the formula in TRIM to be safe.

**Number 76.** Five people get a reminder: Jasper, Beatrix, Leonie, Oona and Ives. The dots and spaces belong inside the quotation marks.

**Number 77.** The text in I7 has nine characters, even if this page shows only one space in it, and the clean one has eight. A second space is hard to see on the screen, and one at the end is quite invisible. When a sum by name skips a line for no reason, LEN is the detective to send.

**Number 78.** Soprano 35, alto 60, tenor 0, bass 70. Together they make 165, which is the whole fee column, 520, minus the 355 that were paid.

**Number 80.** A-22-27 has seven characters. This check looks at the shape and nothing else; X-999-99 would pass as fine. You could add a fourth test for the first letter, with an OR inside the AND.

## If a name comes out one letter short
Then the plus or minus beside FIND is off by one. Test the formula on Tal, the shortest surname, and on Lindqvist, the longest. If both are right, all between them are right too.

1. Take five names of friends and write them as surname, comma, first name.
2. Cut them into two columns with numbers 74 and 75.
3. Join them in the order in which you would say them.
# Door Nine: Anselm Gets Up at Six
Anselm works in a bakery shop and on its market stall. The pay comes by the hour, and before the slip arrives at the end of the month, Anselm wants a number to compare it with. Two weeks in September are on the list.

Time is awkward in a sheet, so this table uses decimal hours: 8.5 is half past eight, 16.75 is a quarter to five. The break is written in minutes, because everybody does it like that.

## Twelve working days for the tab Hours
| Date | Start | End | Break | Place |
|---|---|---|---|---|
| 6 Sep 2027 | 8 | 16.5 | 30 | Shop |
| 7 Sep 2027 | 8 | 17 | 30 | Shop |
| 8 Sep 2027 | 9 | 13 | 0 | Market |
| 9 Sep 2027 | 8 | 18 | 60 | Shop |
| 10 Sep 2027 | 8 | 14.5 | 15 | Shop |
| 11 Sep 2027 | 7 | 13.5 | 30 | Market |
| 13 Sep 2027 | 8 | 16.5 | 30 | Shop |
| 14 Sep 2027 | 8.5 | 17 | 30 | Shop |
| 15 Sep 2027 | 9 | 13 | 0 | Market |
| 16 Sep 2027 | 8 | 19 | 60 | Shop |
| 17 Sep 2027 | 8 | 15 | 45 | Shop |
| 18 Sep 2027 | 7 | 12.5 | 30 | Market |

The hourly wage in this chapter is 14. All rules about pay and breaks are invented for practice; for your own work, ask your employer.

## 81. How long was each working day?
Fill column F, headed Hours, with the time from start to end without the break. The first day must give 8. If you see -21.5, the sheet has done exactly what you said.

Hint: two of the numbers are hours and one is minutes. Bring them to the same unit before you subtract.

## 82. What does each day bring if long days pay more?
The first eight hours of a day bring 14 each. Every hour beyond the eighth brings 21. Put the money for each day into column J, with the heading Pay. Days of eight hours or fewer must not be punished.

Hint: split the day in two. The normal part is the smaller of "hours" and 8. The extra part is whatever is above 8, but never below zero.

## 83. Which day of the week was it?
The bakery needs names of days, such as Mon or Sat. Let the sheet write them into column K, headed Day, from the date alone. There is a neat way with a single long word: MonTueWedThuFriSatSun.

Hint: Monday begins at letter 1, Tuesday at letter 4, Wednesday at letter 7. How do you get from the number of the weekday to the place where its name begins?

## 84. To which week does each day belong?
For a weekly sum every line needs a mark that is the same from Monday to Sunday. A good mark is the date of that week's Monday. Show it in column L with the heading Week of.

Hint: on Monday go back zero days, on Tuesday one, on Saturday five. The number of the weekday is just one too large.

## 85. How far above the contract was each week?
Anselm's contract says 38 hours a week. Type the two Mondays, 6 Sep 2027 and 13 Sep 2027, into N2 and N3, below the heading Monday. In O2 and O3, headed Extra, show how many hours each week lies above 38 or below it.

Hint: add the hours whose mark in column L is that Monday, and compare the sum with the contract.

## 86. On which days was the break too short?
The house rule of the bakery: whoever is there for more than six hours, from start to end, needs a break of at least 30 minutes. Mark each day in column M, headed Rule, with Too short or Fine. One day breaks the rule.

Hint: two things must be true at the same time. Take the time from door to door, not the hours without the break.

## 87. What went wrong with 16.45?
On a loose slip Anselm wrote 16.45 and meant a quarter to five, as on a clock. For the sheet this is 16 hours and 45 hundredths, eighteen minutes too early. Type 16.45 into I7 and turn it into proper decimal hours in H7.

Hint: keep the whole hours as they are. The rest, 0.45, stands for 45 minutes; how much of an hour is that?

## 88. How many days were longer than usual?
Find out in H8 on how many of the twelve days Anselm worked longer than the average of all twelve. Do it in one cell.

Hint: a condition can contain a calculation, if you glue the sign and the function together.

## 89. How many weekdays in September are still open?
From 6 to 30 September, Anselm could work on every day from Monday to Friday. Saturdays are extra and do not count. How many of these weekdays have no line in the list yet? Put it into H9, and use the names in column K.

Hint: all working days of the period, minus the lines that are not a Saturday.

## 90. Why does nobody ever get the big bonus?
The bakery gives a bonus of 5 for days from eight hours on, and of 10 for days from ten hours on. The boss typed =IF(F2>=8,5,IF(F2>=10,10,0)) into P2 and pulled it down. The sheet has never paid a 10, although 16 September had ten hours. Repair column P, and add up the bonuses in H10.

Hint: the sheet stops at the first question that is answered with yes. In which order must a sieve have its holes?

## Answers for the tab Hours, numbers 81 to 90
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 81 | Hours F2 to F13 | =C2-B2-D2/60 | 8 |
| 82 | Hours J2 to J13 | =MIN(F2,8)*14+MAX(0,F2-8)*21 | 112 |
| 83 | Hours K2 to K13 | =MID("MonTueWedThuFriSatSun",WEEKDAY(A2,2)*3-2,3) | Mon |
| 84 | Hours L2 to L13 | =A2-WEEKDAY(A2,2)+1 | 6 Sep 2027 |
| 85 | Hours N2 | 6 Sep 2027 | 6 Sep 2027 |
| 85 | Hours N3 | 13 Sep 2027 | 13 Sep 2027 |
| 85 | Hours O2 to O3 | =SUMIF(L:L,N2,F:F)-38 | 3.75 |
| 86 | Hours M2 to M13 | =IF(AND(C2-B2>6,D2<30),"Too short","Fine") | Fine |
| 87 | Hours I7 | 16.45 | 16.45 |
| 87 | Hours H7 | =INT(I7)+(I7-INT(I7))*100/60 | 16.75 |
| 88 | Hours H8 | =COUNTIF(F2:F13,">"&AVERAGE(F2:F13)) | 6 |
| 89 | Hours H9 | =NETWORKDAYS(A2,DATE(2027,9,30))-COUNTIF(K2:K13,"<>Sat") | 9 |
| 90 | Hours P2 to P13 | =IF(F2>=10,10,IF(F2>=8,5,0)) | 5 |
| 90 | Hours H10 | =SUM(P2:P13) | 35 |

**Number 81.** The hours are 8, 8.5, 4, 9, 6.25, 6, 8, 8, 4, 10, 6.25 and 5, together 83. The strange -21.5 appears when 30 minutes are taken away as if they were 30 hours.

**Number 82.** Check 16 September: eight hours at 14 are 112, two at 21 are 42, together 154. All twelve days bring 1186.50.

**Number 83.** For Tuesday, 2 times 3 minus 2 is 4, and from letter 4 on you read Tue. Put the short names of your own language into the long word; every name must have the same number of letters.

**Number 85.** The weeks lie 3.75 and 3.25 hours above the contract. A minus would mean that hours are missing. If you see -38, the date in N does not match anything in L; one of them is probably text.

**Number 86.** It is 10 September: six and a half hours from door to door with 15 minutes of rest. Exactly six hours would still be fine, because "more than" leaves out the six itself.

**Number 87.** 45 divided by 60 is 0.75. Writing clock times with a point is asking for trouble, as 8.30 and 8.5 look like different times and mean the same. Most programs also know real times, typed with a colon. They count in parts of a day, so you must multiply by 24 to get hours.

**Number 88.** The average is just under 7 hours, and six days are above it. The usual error is to put the whole condition into quotation marks. Only the sign belongs there.

**Number 89.** The period has 19 working days, and ten of them are in the list.

**Number 90.** With the wrong order, ten hours pass the first test, "at least eight", and the second question is never asked. Begin with the strictest limit. Five days get 5 and one gets 10, so the boss owes 35.

## When the hours look like nonsense
Look at column F for a value below zero or above 12. Below zero means that minutes were taken for hours, or that start and end were swapped. Above 12 usually means that a point is missing, as in 165 for 16.5.

[ ] Column F adds up to 83.
[ ] Column K shows no Sun.
[ ] I tested a day of exactly eight hours in the formulas for pay and bonus.
# Door Ten: Spare Parts in the Cellar
In the cellar, Torben and a few neighbours repair bicycles every second Saturday. Their spare parts live in four boxes, A to D. Every part has a code, because "the thin black one" has led to misunderstandings.

Here the sheet looks things up, orders what is short, and writes a report. Several exercises use a result from an earlier one, so go through this chapter in order.

## Ten spare parts for the tab Parts
| Code | Part | Box | Count | Price |
|---|---|---|---|---|
| P01 | Tube, large | A | 14 | 4.50 |
| P02 | Tube, small | A | 3 | 4.50 |
| P03 | Brake pads | B | 22 | 3.20 |
| P04 | Brake cable | B | 9 | 2.80 |
| P05 | Chain | C | 2 | 11.90 |
| P06 | Chain oil | C | 5 | 6.40 |
| P07 | Front lamp | D | 0 | 9.90 |
| P08 | Rear lamp | D | 6 | 8.50 |
| P09 | Bell | D | 17 | 2.10 |
| P10 | Patch kit | A | 8 | 1.60 |

Count is the number of pieces in the box. The zero for the front lamp is a real zero: Torben looked.

## 91. What does the part with this code cost?
Somebody shouts a code across the cellar, and Torben wants the price at once. Type P05 into I1 and let H1 show the price that belongs to it.

Hint: what am I looking for, in which column, and from which column do I want the answer? Give these three things in this order.

## 92. What if the code does not exist?
Type P77 into I2. H2 should show the name of the part, but for a code that nobody has ever used it should say no such code, in place of the program's own grumbling.

Hint: one function is a safety net. It shows a text of your choice when the formula inside it fails.

## 93. Can an older program find the code of the bell?
Torben's laptop comes from the last century, more or less, and does not know the search function. Use the older pair: one function finds the line, the other fetches what stands in that line. Type Bell into I3 and show its code in H3.

Hint: MATCH tells you in which row of a column something stands. INDEX takes a column and a row number. Put one into the other, and ask for an exact match with a zero.

## 94. Which box would hurt most to lose?
The cellar gets wet now and then. Work out the value of each part in column F, headed Value. Then type A, B, C and D into J2 to J5, headed Place, and the value of each box beside them in K, headed Worth. H4 should name the box that should stand on the highest shelf.

Hint: the last step is a search for the largest worth, which brings back the letter beside it.

## 95. How many pieces should Torben order?
The rule of the club: if fewer than five pieces are left, order as many as are needed to have twelve again. If there are five or more, order nothing. Show the number for each part in column L, headed Order.

Hint: a decision with a calculation in one of its two answers. What happens at exactly five?

## 96. What will the order cost with a discount?
The supplier takes 10% off a line if at least ten pieces of the same part are ordered. Show the cost of each line in column M, headed Cost, and the whole order in H6. Torben has 260 in the tin. Is it enough?

Hint: the full price is easy. Multiply it by either 1 or 0.9, and let a small decision choose which of the two.

## 97. What does this repair cost?
A neighbour needs one brake cable, two sets of brake pads and one patch kit. Type P04, P03 and P10 into N2 to N4, headed Used, and 1, 2 and 1 into O2 to O4, headed Pieces. Column P, headed Bill, shows the price of each line, and H7 the sum.

Hint: do not type a single price. Each line fetches its own by the code, then multiplies.

## 98. Which three parts do they have most of?
Torben wants a small list that sorts itself: the three best-stocked parts, by name, the largest count first. Type 1, 2 and 3 into Q2 to Q4, headed Rank, and let the names appear beside them in R, headed Most.

Hint: find the first, second and third largest count, and use each of them as the thing to search for.

## 99. Has somebody given out the same code twice?
Type a new part into row 12: P04, Spoke key, box B, 4 pieces, price 5.00. The code P04 is already taken. Build column S, headed Double, that says Twice beside each code that appears more than once, and stays empty otherwise. Fill it down to row 12.

Hint: let every line ask how often its own code occurs in the whole column.

## 100. Can one cell tell Torben everything?
Correct the code in A12 to P11 first. For the last exercise, H10 should say in one sentence: how many different parts there are, how many of them are used up, and how many are nearly used up, which means at least one piece but fewer than five.

Hint: three counts and some words, all glued together. Build and test each count by itself, then join them.

## Answers for the tab Parts, numbers 91 to 100
| No. | Cell | What you type | What you see |
|---|---|---|---|
| 91 | Parts I1 | P05 | P05 |
| 91 | Parts H1 | =XLOOKUP(I1,A:A,E:E) | 11.90 |
| 92 | Parts I2 | P77 | P77 |
| 92 | Parts H2 | =IFERROR(XLOOKUP(I2,A:A,B:B),"no such code") | no such code |
| 93 | Parts I3 | Bell | Bell |
| 93 | Parts H3 | =INDEX(A:A,MATCH(I3,B:B,0)) | P09 |
| 94 | Parts F2 to F11 | =D2*E2 | 63 |
| 94 | Parts J2 | A | A |
| 94 | Parts J3 | B | B |
| 94 | Parts J4 | C | C |
| 94 | Parts J5 | D | D |
| 94 | Parts K2 to K5 | =SUMIF(C:C,J2,F:F) | 89.30 |
| 94 | Parts H4 | =XLOOKUP(MAX(K2:K5),K2:K5,J2:J5) | B |
| 95 | Parts L2 to L11 | =IF(D2<5,12-D2,0) | 0 |
| 96 | Parts M2 to M11 | =L2*E2*IF(L2>=10,0.9,1) | 0 |
| 96 | Parts H6 | =SUM(M2:M11) | 254.52 |
| 97 | Parts N2 | P04 | P04 |
| 97 | Parts N3 | P03 | P03 |
| 97 | Parts N4 | P10 | P10 |
| 97 | Parts O2 | 1 | 1 |
| 97 | Parts O3 | 2 | 2 |
| 97 | Parts O4 | 1 | 1 |
| 97 | Parts P2 to P4 | =XLOOKUP(N2,A:A,E:E)*O2 | 2.80 |
| 97 | Parts H7 | =SUM(P2:P4) | 10.80 |
| 98 | Parts Q2 | 1 | 1 |
| 98 | Parts Q3 | 2 | 2 |
| 98 | Parts Q4 | 3 | 3 |
| 98 | Parts R2 to R4 | =XLOOKUP(LARGE(D:D,Q2),D:D,B:B) | Brake pads |
| 99 | Parts A12 | P04 | P04 |
| 99 | Parts B12 | Spoke key | Spoke key |
| 99 | Parts C12 | B | B |
| 99 | Parts D12 | 4 | 4 |
| 99 | Parts E12 | 5.00 | 5.00 |
| 99 | Parts S2 to S12 | =IF(COUNTIF(A:A,A2)>1,"Twice","") | (empty) |
| 100 | Parts A12 | P11 | P11 |
| 100 | Parts H10 | ="We have "&COUNTA(B2:B12)&" parts, "&COUNTIF(D2:D12,0)&" used up and "&COUNTIFS(D2:D12,">0",D2:D12,"<5")&" nearly used up." | We have 11 parts, 1 used up and 3 nearly used up. |

The entry (empty) means that the cell shows nothing, although a formula is in it.

**Number 91.** The search wants the whole code. A space behind P05 in I1 is enough to make it fail. If you see #N/A, that is the way a sheet says "not found".

**Number 92.** XLOOKUP can do this without help: write the message as a fourth part, after the column with the names.

**Number 93.** MATCH finds the bell in row 10 of column B, and INDEX takes row 10 of column A. Both blocks must start in the same row; if one begins at row 1 and the other at row 2, you always get the neighbour.

**Number 95.** The small tube gets 9, the chain 10 and the front lamp 12. The chain oil has exactly five, so nothing is ordered.

**Number 96.** The three lines cost 40.50, 107.10 and 106.92. Yes, 260 is enough, with 5.48 to spare. Nine small tubes cost 40.50 without a discount, and ten cost 40.50 with it. Torben orders ten.

**Number 97.** 2.80, 6.40 and 1.60. If the price of brake pads changes in the table, old bills change as well. For bills that you keep, paste the finished prices as values.

**Number 98.** Brake pads, bell and large tube. The weakness of this trick is a tie: two parts with the same count would show the first name twice.

**Number 99.** Twice appears in rows 5 and 12. This check is worth having in any list in which a code should be unique, since a search always takes the first match and keeps quiet about the second.

**Number 100.** Used up is the front lamp; nearly used up are the small tube, the chain and the new spoke key. If you wrote "<5" without ">0", the lamp would be counted in both groups.

## If the cellar report disagrees with the book
Go backwards. Is H6 wrong? Look at M, then at L, then at D. The leftmost column that differs from the book contains the slip; the columns to the right of it only pass it on.

[ ] H2 changes when I type P03 into I2.
[ ] The three order numbers are 9, 10 and 12.
[ ] I have done number 100. I may now make tea.
# What You Can Do Now, on a Few Pages
A hundred questions are answered, or at least you know where they live. This chapter is for the weeks afterwards: the functions on one page, the errors with their meaning, a plan for ten evenings, and a way to turn a question of your own into number 101.

## Which functions did we use, and for what?
| I want to | Function | See number |
|---|---|---|
| Add up; add under conditions | SUM, SUMIF, SUMIFS | 4, 19, 28 |
| Count numbers, anything, gaps | COUNT, COUNTA, COUNTBLANK | 12, 11, 13 |
| Count under conditions | COUNTIF, COUNTIFS | 15, 17 |
| Keep a row in its place when pulling | dollar sign, D&#36;2 | 25 |
| Take an average or a middle value | AVERAGE, AVERAGEIF, MEDIAN | 6, 26, 44 |
| Find the ends and the places | MIN, MAX, SMALL, LARGE, RANK | 7, 34, 52 |
| Round, cut, get a remainder | ROUND, ROUNDUP, INT, MOD | 22, 50, 57 |
| Decide | IF, AND, OR | 16, 18, 80 |
| Catch an error | IFERROR | 46, 92 |
| Look something up | XLOOKUP, INDEX, MATCH | 33, 91, 93 |
| Multiply two columns and add | SUMPRODUCT | 59 |
| Build a date or move by months | DATE, EDATE, EOMONTH | 47, 66, 60 |
| Take a date apart | DAY, MONTH, WEEKDAY | 70, 65 |
| Count working days; use today | NETWORKDAYS, TODAY | 67, 62 |
| Cut words | LEFT, RIGHT, MID, FIND, LEN | 71 to 74, 77 |
| Clean, enlarge or repeat words | TRIM, UPPER, REPT | 77, 79, 49 |

SMALL and TODAY have no exercise of their own. TODAY is explained under number 62. SMALL is LARGE seen from below: with a 2, it gives the second smallest value. In other languages the functions may have translated names.

## What does the error mean?
| You see | What the sheet says | Look here |
|---|---|---|
| #N/A | I searched and found nothing | Spelling, a space at the end |
| #VALUE! | I cannot calculate with a word | A number on the left of its cell |
| #DIV/0! | You divide by zero or by nothing | The cell you divide by is empty |
| #NAME? | I do not know this word | A mistyped function, missing quotation marks |
| #REF! | My cell is gone | A row or column was deleted; undo |
| #NUM! | This number is impossible here | The fifth largest of four values |
| ##### | The column is too narrow | Make it wider |
| 46553 | This is a date without its clothes | Choose a date format |
| The formula itself | I take this for text | A space before the equals sign, or a text format |

An error is the friendly kind of mistake, because it is loud. The quiet kind is a sum that is wrong and looks fine. Against that only a second way helps: a total you can count on your fingers, or parts that must add up to the whole.

## Ten evenings, ten doors
Forty minutes are enough for most doors: five for typing, twenty-five for the questions, ten for the notes. Leave a free evening when life demands one.

| Evening | Tab | Repeat first, without looking |
|---|---|---|
| 1 | Tea | The test with three formulas |
| 2 | Trip | 5 and 8 |
| 3 | Kitty | 16 and 19 |
| 4 | Runs | 23 and 25 |
| 5 | Books | 31 and 38 |
| 6 | Garden | 42 and 47 |
| 7 | Loans | 53 and 56 |
| 8 | Choir | 62 and 65 |
| 9 | Hours | 74 and 76 |
| 10 | Parts | 82 and 90 |

The third column is the important one. A formula that you can write again two days later is yours. One that you only understood when you read it has merely visited you.

## What if I miss a week?
Start with the last door you finished, and do three of its exercises in empty cells. If two of them work, go on. If not, do the chapter again; the table is already typed, so it takes half the time.

## How do I make number 101 myself?
Take a list that you have anyway: bills, plants, films, football results. Write down one question about it in everyday words, and guess the answer. Then ask what kind of answer it is, because that points to the function.

1. A number of things: count.
2. An amount: add, perhaps with a condition.
3. A word such as yes or late: decide.
4. A name, a price or a date from another column: look it up.
5. Something for every line: write it once and pull it down.

Test the formula on three lines whose result you can work out in your head. Only then let it loose on three hundred.

> One page to copy
> Point at cells; do not type numbers that already stand in the table.
> One fact in each column, one spelling for each word, no empty line in the middle.
> Results never go into a column that is added up as a whole.
> Break a long formula into two columns. Nobody gives points for length.
> Before you trust a sum, check it in a second way.
> Save a copy before you repair anything important.

## The last list
[ ] The file called practice has a copy in a second place.
[ ] I marked the exercises that I could not do without the hint.
[ ] I repeated at least five of them on another day.
[ ] One real list of mine has a formula in it that I wrote.
[ ] I helped somebody else with a sum, which is the best test of all.

Hester, by the way, has bought the second teapot. Lionel found the book under the chair. And the cake tin came back on the 16th, one day late, with cake in it.
