title: Spreadsheets for Small Shops
subtitle: Forty Small Steps from an Empty Sheet to Stock, Orders and a Monthly Result
author: Chilli Gavva
---
# Tonight You Need One Empty Sheet
Tilda Marsh binds notebooks in a back room behind a bicycle shop. She sells eight articles, opens her door on Saturdays, and posts the rest. Until last February her stock lived in a school exercise book, and her orders lived in her coat pocket. When a customer asked for two sketchbooks, she walked to the shelf and counted.

This book builds the file that replaced the exercise book. It takes forty steps, and most of them need less than ten minutes. By the last line of this chapter you will have a file with a sensible name and a list of what you sell. That is all for one evening, and it is more useful than it sounds.

## What will the finished file be able to answer?
Four questions, every Monday, without counting anything on a shelf: What came in this month? What is left after the costs? Which orders are late? What must I make or buy again? Everything between here and there is typing lists and writing about twenty short formulas.

You do not need to know any of them yet. If you can write an e-mail with an attachment, you can do this.

## Step 1: Make one file and give it a dull name
Open your spreadsheet program and choose a new, empty file. Save it at once, before you type anything. Tilda's file is called **shop-2027**. It is not called "new", "new2" or "stock final really".

The year belongs in the name because you will start a fresh copy every January. Put the file in a folder of its own, called **shop**.

## Step 2: Type in three cells and learn their addresses
A sheet is a grid. Letters run along the top, numbers run down the side, and every box has an address made from both. The box in column B and row 3 is B3. People call the boxes cells.

Click on A1, type your shop's name and press Enter. Click on B3 and type 12. Click on B4 and type =B3*2, then press Enter. The cell shows 24. Now go back to B3, change 12 to 15, and watch B4 turn into 30.

You have just written a formula. Everything that starts with an equals sign is one. The star means "times". The cell shows the answer, while the long line above the grid shows what you typed. Delete all three cells again.

> Before you copy any formula from this book
> Menus and button names differ between programs, so this book says what to look for, not where to click. The formulas are nearly the same everywhere.
> In some countries the program wants a semicolon where this book has a comma, and a decimal comma where it has a point. If a formula is refused at once, try the semicolon first.
> Type the formulas; do not copy them out of the e-book. Books like curved quotation marks. Spreadsheets accept only the straight ones from your keyboard.

## Step 3: Write headings, one fact in each column
Tilda's exercise book had lines like "large notebook 16, 12 left, blue ones too". A person can read that. A spreadsheet sees one long word. The way out is to cut the line into facts and give each fact its own column.

At the bottom of the window is a small label for the sheet, usually "Sheet1". Double-click it, or look for "rename", and call it **Stock**. Such a sheet inside the file is a tab. Then type these five words into row 1, from A1 to E1.

| Column | Heading | What goes in |
|---|---|---|
| A | Code | A short name that never changes, such as N01 |
| B | Article | The words a customer would use |
| C | Kind | One of a few groups, such as Card |
| D | Price | The number only, for one piece |
| E | Start | How many you counted on the first day |

The code earns its place later. You will rename "Large notebook" one day; N02 stays N02. Start each code with a letter. A code like 007 looks charming until the program decides that it is a number and shows 7.

## Step 4: Type eight articles and stop
Tilda counted on Monday, 1 March 2027. Here is her whole list, as it stands in rows 2 to 9.

| Code | Article | Kind | Price | Start |
|---|---|---|---|---|
| N01 | Pocket notebook | Notebook | 9.50 | 24 |
| N02 | Large notebook | Notebook | 16.00 | 12 |
| N03 | Sketchbook | Notebook | 19.50 | 8 |
| C01 | Card set of 5 | Card | 7.00 | 30 |
| C02 | Single card | Card | 2.20 | 60 |
| P01 | Wrapping sheet | Paper | 3.40 | 40 |
| P02 | Gift tags, pack | Paper | 4.50 | 18 |
| B01 | Bookmark | Paper | 1.80 | 35 |

Type exactly this list first, even if you sell honey spoons. The formulas in the next chapters will then show you the same numbers as the book, and you will know that they work. Your own articles come in afterwards. Changing eight rows is quick; looking for a mistake in two hundred is not. Keep the order of the rows as well, because later chapters name cells such as D4.

Leave no empty row between the articles, and none under the headings. Many tools in a spreadsheet stop at the first empty row, because they take it for the end of the list.

## What if I sell two hundred things?
Then type the eight that leave the shop most often and use the file for them for a month. A half list that is right beats a full list that was right in February. You can add ten rows a week without noticing.

Things in many colours need a decision now. If a customer may choose the colour, each colour is its own article with its own code: N02B for blue, N02R for red. If you choose what goes in the parcel, one row is enough.

## Twenty minutes with your own shelf
Take a sheet of paper to the shelf, not the laptop. Write down eight articles with a code, a kind, a price and a count. Read the counts aloud and count the smallest pile twice, because that is the one you will be asked about.

[ ] The file has a dull name with the year in it.
[ ] The tab is called Stock.
[ ] Row 1 has five headings, one fact each.
[ ] Every article has a code that starts with a letter.
[ ] There is no empty row in the list.

## The number jumped to the left. Is something broken?
Usually not. Numbers and dates sit on the right side of a cell, and words sit on the left. If a price sits on the left, the program thinks it is a word: perhaps you typed "16 each", or a point where your program wants a comma. Delete the cell and type the number alone. That small habit of looking left and right will save you an hour in chapter twelve.

{notes 6: My first eight articles, with a code for each}
# Room to Read, Dates That Count
On Tuesday Tilda opened the file and could not read it. "Pocket noteb" stood where "Pocket notebook" should be, the prices were 9.5 and 16 and 2.2, and as soon as she scrolled down, the headings vanished. None of this is a mistake in the data. The sheet only needs wider columns, one number format and a heading that stays in place.

When you close this chapter, the list will be easy to read, and you will have a tab for movements whose dates the sheet can really compare.

## Step 5: Make room and show two decimals
Move the mouse to the thin line between the letters B and C at the top of the grid. The arrow changes its shape. Double-click, and column B becomes as wide as its longest word. On a phone or tablet you may have to drag the line instead.

Now click on the letter D, so that the whole price column is marked, and look for the number format. Choose a plain number with two decimals. The price 9.5 turns into 9.50 and 16 into 16.00.

The format changes only what you see. If you type 2.249 into such a cell, it shows 2.25, but the sheet goes on counting with 2.249. Shop prices have two decimals anyway, so type them with two at most.

Do not type a currency sign into the price cells. If you want one on display, choose it as a format, and leave the typing to pure numbers.

## What do the hash signs mean?
Sooner or later a cell shows a row of signs like ####. Nothing is lost. The column is too narrow for the number, and the program prefers to show nothing rather than half a price. Make the column wider and the number is back.

## Step 6: Type a date that is really a date
Make a second tab. There is usually a plus sign beside the word Stock. Call the new one **Moves**, because it will list everything that comes into or goes out of the shelf. Type five headings into A1 to E1: Date, Code, In or out, Pieces, Why.

In A2 type the 2nd of March 2027 in the way you normally write a date. Press Enter and look where it sits. On the right: the program understood. On the left: it is only text that resembles a date, and no formula will ever find it.

Now comes the test that surprises people. Is 3/4 the third of April or the fourth of March? That depends on the country set in your program. Tilda ended the guessing with a format: she marked column A, opened the date formats and picked one that spells the month, such as 2 Mar 2027. Since then a wrong month jumps out at her.

| You type | It sits | What the sheet knows |
|---|---|---|
| The date as your country writes it | right | A real date; it can be compared and sorted |
| 2 March (without a year) | right | Usually this year is added; check it in January |
| 2nd of March | left | Just words |
| 2.3. | left or right | A gamble that differs between programs |
| yesterday | left | A word, and tomorrow it is wrong as well |

## Why does a date sometimes turn into 46448?
Behind the format every date is a number of days. The 1st of March 2027 is 46447 in most programs, and the 2nd is 46448. If you see such a number, somebody has given the cell a number format. Choose a date format again and the day returns.

This is good news. Because dates are numbers, the sheet can answer "is it later than" and "how many days between". Type two dates below each other in an empty corner, subtract the older from the newer with a formula, and you get the days. If the answer appears as a date, give that cell a number format.

| Cell | What you type | What you see |
|---|---|---|
| Any empty cell | =DATE(2027, 3, 26)-DATE(2027, 3, 17) | 9 |

The word DATE in a formula builds a date from year, month and day, in this order, in every country. Here it says that an order from the 17th, promised for the 26th, gives Tilda nine days.

{pic calendar-2027-monday: The year 2027 on one page, with weeks that start on Monday. Tilda pinned it over the desk to see at a glance whether a promised day falls on a Sunday.}

## Step 7: Freeze the top row
Go to the Stock tab and look for a command with the word "freeze" in it, often in the menu for the view. Choose to freeze one row. Scroll down: the headings stay, and the articles slide away underneath them.

Do the same on Moves. That tab will be long by summer, and in row 140 nobody remembers whether the 6 in column D was a price or a number of pieces.

If the wrong rows are frozen, "unfreeze" is in the same place. The command only holds rows on the screen. It changes nothing in your list and nothing on paper.

## How do I keep the look calm?
Make the headings bold and give the first row a light grey. That is enough. Tilda spent an hour on pastel stripes, then sorted the list, and the stripes ended up in a random order. Colour will have a job in chapter seven, where it means "do something". Until then it would only be paint.

## A quarter of an hour in the Moves tab
Type three dates into column A, on purpose in three different ways. See which ones move to the right. Then empty the cells again, choose your format for the whole column, and type the date of Tilda's first move, 2 March 2027, into A2.

1. Mark column A in Moves by clicking on its letter.
2. Pick a date format that spells the month.
3. Type the date in A2 and check that it sits on the right.
4. Freeze row 1 on both tabs.
5. Save, close the file, open it again and see that everything is still there.

## Everything I type becomes a date. Help
Type 5-10 for "five to ten pieces" and many programs will turn it into the 5th of October or the 10th of May. Even giving the cell a different format afterwards does not bring your text back. Press undo, set the column to plain text first, and then type. Better still, avoid ranges in cells: two columns called "from" and "to" can be used in a formula, and one cell with a dash cannot.
# A Word Has Only One Spelling
Oskar Marsh, Tilda's brother, helps on Saturdays. He types fast. After his first afternoon the kinds in the stock list were Card, card, Cards and "crad". Oskar knew what he meant each time. The sheet counted four different kinds.

After three steps such words can only be picked, no longer typed. You will have a small tab with the allowed words, and cells that offer them in a list.

## Step 8: Write the allowed words on their own tab
Make a tab called **Lists**. It is the quiet back office of the file: nothing is counted here, but the other tabs come and ask. Type each group of words into its own column.

| Row | A | B | C | D |
|---|---|---|---|---|
| 1 | Kinds | In or out | Order status | Cost kinds |
| 2 | Notebook | In | New | Material |
| 3 | Card | Out | Making | Packing |
| 4 | Paper | - | Sent | Postage |
| 5 | - | - | Cancelled | Workshop |
| 6 | - | - | - | Fees |

Leave the cells with a dash empty; the dash is only for the eye. Column A will be used tonight, B in Step 10, C in chapter eight and D in chapter ten.

Choose words that do not overlap. Tilda first had "Making" and "In progress" and needed a week to notice that nobody knew the difference, including her.

## How many kinds are enough?
Three to seven. With one kind the column tells you nothing. With fifteen you will hesitate at every new article, and the hesitation is where the mess begins. Ask what you want to add up one day. Tilda wants to know how much her notebooks bring compared with bought paper goods, so "Notebook" and "Paper" must be separate. She will never ask about blue things against red things, so colour is not a kind.

"Other" is allowed once. If more than a tenth of your articles end up there, a real kind is hiding in it.

## Step 9: Build a drop-down list for the kind
Mark the cells C2 to C200 in the Stock tab. Click on C2, scroll to row 200, hold the shift key and click on C200. Then look for a command called "data validation", "drop-down" or something close. It asks what is allowed. Choose the kind of rule that takes a list from a range, and point it at the cells A2 to A8 on the tab Lists.

There are only three words, but the range runs to A8 so that you can add a fourth one later without coming back. Empty cells at the end do no harm in most programs. If yours then accepts any word at all, shorten the range to the filled cells.

Now click on C2. A small arrow appears, and behind it stand Notebook, Card and Paper. You may still type, but only one of these words will be accepted.

Many programs let you choose what happens after a wrong word: a warning, or a refusal. Take the refusal. A warning can be clicked away, and Oskar clicks very quickly.

> Why the range goes down to row 200
> A rule on C2 to C9 protects the eight rows you have today. Article nine would come in through the open back door. Giving two hundred rows the rule costs nothing and saves you from remembering it.

## Does the list also mend the old mistakes?
No, and this catches almost everybody. The rule watches what is typed from now on. A "crad" that is already in the cell stays there. Some programs mark such cells with a small corner or a circle; others say nothing.

So go down the column once by hand after you have set the rule. Click on each cell and pick the word again if you are in doubt. With eight rows that takes a minute, which is another reason to start small.

Watch out for the invisible mistake too. "Card " with a space at the end looks perfect and is a different word. Picking from the list is the only spelling test that sees it.

## Step 10: Give the Moves tab its two words
In Moves, column C may contain In or Out and nothing else. Mark C2 to C500 and set the same sort of rule, this time with the range B2 to B3 on Lists. Column B gets a rule as well: B2 to B500 may only contain a code from the tab Stock, cells A2 to A200. Now nobody can send out an article that does not exist.

Then type the first complete line. On 2 March Avery's order 101 went to the post: four card sets.

| Date | Code | In or out | Pieces | Why |
|---|---|---|---|---|
| 2 Mar 2027 | C01 | Out | 4 | Order 101 |

Pieces are always written as a plain positive number. The word Out already says the direction. Somebody who writes Out and -4 has said it twice, and the sheet will believe that four pieces came back.

The column Why has no list. It is the place for free words, because in October you will want to know why a notebook left without an order.

## Four things that happened, written twice
On the left is what happened in March. In the middle is how Oskar would have typed it freely, and on the right is what the lists make of it.

| What happened | Typed freely | Typed with lists |
|---|---|---|
| Nine single cards sold | crads, 9, sold | C02, Out, 9 |
| Twelve wrapping sheets sold | paper -12 | P01, Out, 12 |
| Delivery from the printer | 25 new sheets!! | P01, In, 25 |
| Coffee over one notebook | (nothing) | N01, Out, 1, Coffee |

The right-hand column is not tidier because Oskar became tidier. He has fewer chances to be creative.

## Ten minutes: try to break your own rule
Type "Crad" into C2 of the Stock tab and see what happens. Try "card" with a small c: many programs accept it, some do not, and the formulas in this book treat both as the same word. Then try a code that does not exist in Moves. If all three attempts end as you wish, put the correct values back.

[ ] The tab Lists has its four columns.
[ ] The kind can be chosen in Stock down to row 200.
[ ] In or Out can be chosen in Moves down to row 500.
[ ] A code that is not in the stock list is refused.
[ ] The first move, order 101, is in row 2.

## The arrow is there, but the list is empty
Then the rule points at the wrong cells. Open it again and read the range letter by letter: is it the tab Lists, is it the right column, does it begin in row 2? If you renamed the tab after making the rule, most programs follow, but not all.

If pasted cells ignore your rule, that is normal as well. Pasting brings the format and the rules of the old cell along. Look for "paste values only"; it drops the bare content into the new cell and leaves your rule alone.
# The Afternoon a Sketchbook Cost 3.40
It happened between two customers. Oskar wanted to see the cheapest articles first. He clicked on the letter D, found a button with A, Z and an arrow, and pressed it. The program asked something about "expanding the selection". Oskar said no, because he did not want to expand anything.

Three minutes later he asked 3.40 for a sketchbook. This chapter takes his click apart. Afterwards you can sort any list without fear, look at a part of it without sorting, and get back to yesterday if it goes wrong all the same.

## What exactly had he done?
He had sorted one column and left its neighbours where they were. The prices moved; the articles did not.

| Code | Article | True price | Price after the click |
|---|---|---|---|
| N01 | Pocket notebook | 9.50 | 1.80 |
| N02 | Large notebook | 16.00 | 2.20 |
| N03 | Sketchbook | 19.50 | 3.40 |
| C01 | Card set of 5 | 7.00 | 4.50 |
| C02 | Single card | 2.20 | 7.00 |
| P01 | Wrapping sheet | 3.40 | 9.50 |
| P02 | Gift tags, pack | 4.50 | 16.00 |
| B01 | Bookmark | 1.80 | 19.50 |

The nasty part is how healthy this looks. No red sign, no empty cell, eight good prices in a neat order. A sheet does not know that a bookmark for 19.50 is absurd. Only you know that.

The customer had paid 19.50 for one at Christmas and asked, kindly, whether he was sure. He was not. Nobody lost anything that day, but Tilda wrote 16.10, the difference, on a yellow note and stuck it to the screen, where it still hangs.

## Step 11: Sort whole rows, never one column
Click on one single cell inside the list, for example D4. Do not mark anything. Then choose the sort command from the menu, not the quick button. In the window that opens, check two things: that the program has found the whole list from A to the last column, and that it knows row 1 is a heading. Now pick the column and the direction.

One cell is safer than a marked column because the program then looks for the edges of the list by itself. It finds them where an empty row or an empty column begins. This is the reason why your list has no gaps.

If a question about expanding the selection appears, the answer is yes. Yes means: take the whole row along.

While you follow this book, try your sorts in a copy only. The later chapters expect the articles in the order of Step 4, and no sort button brings that order back.

Look at one article you know by heart after every sort. Tilda's is the sketchbook. If its row is still correct, all the rows travelled together.

## Do I have to sort at all?
Rarely. Formulas in this book find an article by its code, wherever it stands, so the order of the rows is only for your eyes. Tilda sorts Stock by code once a month. She never sorts Moves, because its rows arrive in the order of time, and that order tells a story.

A new article goes at the bottom, in the first empty row. If it bothers you there, sort by code afterwards.

## Step 12: Use a filter when you only want to look
Oskar did not want a new order. He wanted to see the cheap things. For looking there is the filter: click in the list and find a command with a funnel or the word "filter". Every heading gets a small arrow. Click the one on Kind, leave a tick only at Card, and two rows remain: C01 and C02.

The other six rows are hidden, not deleted. The row numbers at the edge betray it, because they jump from 1 to 5, 6 and on to 10. When you have seen enough, clear the filter.

Some programs also offer a filter that only you see while somebody else works in the same file. If you share the file, use that kind. Otherwise your brother will ring you up because half of the shop has disappeared.

> The rule on the yellow note
> Look with the filter. Sort with one cell clicked. Change a price only when the filter is off.

## Why switch the filter off before changing anything?
Because copying down through hidden rows is a trap. In some programs the hidden cells are changed too, in others they are skipped, and you see neither. Filter, look, clear, then change.

## Step 13: Learn the way back before you need it
There are three ways back, and they reach different distances.

1. **Undo.** Hold the control key (on some keyboards the command key) and press Z. It takes back your last action, then the one before. It works best at once, before you close the file.
2. **An earlier version.** Programs that save on the internet usually keep older versions. Look for "version history" in the file menu. Find the version from this morning and open it for a look before you restore anything.
3. **Your own copy.** Before a big change, copy the file and add the date to the name: shop-2027 before sorting 6 March.

Undo would have helped Oskar for as long as the file was open. He closed it, politely, before he went home. Tilda found the version from 13:40 and copied the eight prices back.

Do not restore a whole old version if somebody has typed new moves since. You would bring back the prices and lose the afternoon. Open the old version beside the new one and carry over only what was damaged.

## Fifteen minutes on a copy of your file
Make a copy first and call it "practice". In the practice file, repeat Oskar's click: mark column D, sort, refuse to expand. See how innocent it looks. Press undo. Then do it properly.

[ ] I have sorted by price with one cell clicked, and the sketchbook still costs 19.50.
[ ] I have filtered the cards and found the jump in the row numbers.
[ ] I have cleared the filter and counted eight articles.
[ ] I have found the place where older versions are kept, or I know that my program has none.
[ ] The practice file is deleted, so that nobody types orders into it.

## The headings are suddenly in the middle of the list
The program took your heading for an article and sorted it in with the rest. Undo it, open the sort window again and tick the box which says that the first row is a heading. Bold headings help some programs to recognise them.

And if the list is sorted 1, 10, 11, 2, 3, the numbers are words. Go back to the end of chapter one: look at which side of the cell they sit.
# First Sums, and the Trick of Pulling Down
"How much is all this worth?" asked Wim. Wim Dekker owns the bicycle shop, lets the back room to Tilda, and likes a straight question. Tilda looked at the shelf and said, "Not enough." That was back on the 1st of March, on the evening of the first count, and she let the sheet answer.

At the end of this evening yours can answer too. You will write one formula, use it eight times without typing it again, and add up a column that may grow as long as it likes.

## Step 14: Multiply two cells
Go to the tab Stock and type six more headings into F1 to K1: **In**, **Out**, **Now**, **Line**, **Status**, **Value**. The first five will be filled in the next two chapters. They are written today so that no gap opens in the middle of the list and every sort still takes whole rows along.

In K2 comes the value of the first article: the price times the number of pieces. Type the formula as it stands in the table, press Enter, and give column K the format with two decimals.

| Cell | What you type | What you see |
|---|---|---|
| Stock K2 | =D2*E2 | 228.00 |

The pocket notebook costs 9.50, there are 24 of them, and 24 times 9.50 is 228.00. Check the first result of a new formula in your head or on a calculator every time. If the first is right, the copies are usually right as well.

Why not simply type 228? Because on Friday there will be thirty notebooks. A typed 228 would stay as it is. The formula changes with the shelf.

## Can I click instead of typing the addresses?
Yes. Type the equals sign, click on D2, type the star, click on E2, press Enter. Clicking avoids typing mistakes, above all when the cell is on another tab. If the program writes a longer name than D2 while you click, because your list is a special "table" in its eyes, that works too. It only looks different from the book.

## Step 15: Pull the formula down
Click on K2. In its lower right corner sits a tiny square. Take it with the mouse and pull it down to K9. Eight values appear.

Now click on K5 and look at the long line above the grid. It does not say D2*E2. It says =D5*E5. The program did not copy the letters; it copied the idea "the price in my row times the pieces in my row".

| Cell | What you type | What you see |
|---|---|---|
| Stock K3 | =D3*E3 | 192.00 |
| Stock K4 | =D4*E4 | 156.00 |
| Stock K5 | =D5*E5 | 210.00 |
| Stock K6 | =D6*E6 | 132.00 |
| Stock K7 | =D7*E7 | 136.00 |
| Stock K8 | =D8*E8 | 81.00 |
| Stock K9 | =D9*E9 | 63.00 |

You did not have to type any of these seven. When article nine arrives in row 10, take the square on K9 and pull it one row further.

## What if I do not want the address to move?
Then you need an anchor. In other people's files you will see dollar signs in front of letters and numbers; they have nothing to do with money, and mean "do not move this part". This book gets by without them. It uses two friendlier methods: whole columns, which you meet in a minute, and cells with a name, which come in chapter nine.

## Step 16: Add up a column that keeps growing
Type **Stock value** into M1, away from the list. Column L stays empty as a gap, so that the program does not take your sum for a part of the list. Below it goes the sum.

| Cell | What you type | What you see |
|---|---|---|
| Stock M2 | =SUM(K:K) | 1198.00 |

K:K means "all of column K, however long it gets". The heading "Value" in K1 does no harm, since SUM skips words. Add a hundred articles and the formula stays as it is.

Compare that with =SUM(K2:K9). It gives the same 1198.00 today. But type article nine in row 10, and it may go on adding only eight rows, without any warning.

> One place where K:K must not stand
> Never write =SUM(K:K) inside column K itself. The cell would have to add itself to itself. The program complains about a "circular reference" or shows 0. Sums live beside the list, not under it.

## What did Wim make of 1198.00?
He whistled. Tilda had to slow him down, and you should be slowed down as well: this is the value at selling prices. It is what the shelf would bring if every piece were sold for its full price, which has never happened on a single day in the history of the back room. What the things cost her is a different number, and chapter nine works it out for the pieces she makes.

Still, the figure is useful for comparing. If it doubles by June and sales do not, the shelf is filling up with things nobody asks for.

## Twelve minutes for one more sum
How many pieces are on the shelf, all articles together? Write the label into M4 and the formula into M5. Think first, then compare.

| Cell | What you type | What you see |
|---|---|---|
| Stock M4 | Pieces at the start | Pieces at the start |
| Stock M5 | =SUM(E:E) | 227 |

A second test costs nothing: mark the cells E2 to E9 with the mouse and look at the lower edge of the window. Most programs show the sum of the marked cells there. If it also says 227, two witnesses agree.

## The sum is too small and nobody complains
SUM steps over everything that is not a number, silently. If the 60 single cards were typed as a word, M5 would show 167 and say nothing. Look down column E: is anything sitting on the left?

For a test, type =COUNT(E:E) into an empty cell beside the list. COUNT counts only real numbers, so eight articles must give 8. If you see 7, one of the counts is text. Delete the contents of that cell, choose a number format and type the count again.

A price that is a word, such as "16 each", is easier to find. It puts an error into column K, and the stock value in M2 then shows the same error.
# A Week of Coming and Going
Until now the sheet knows how much Tilda had on the 1st of March. By Saturday evening that is history. She could change the 24 to 18 whenever six notebooks leave, but then nobody would ever know why, and a slip of the finger would be hidden for good.

So the first count stays as it is, and every change gets its own line in Moves. By the end of this chapter the Stock tab works out from these lines what should be on the shelf. You will not touch the counted numbers again until the next stocktaking.

## Step 17: Add up only the notebooks
Before the big formula, a small one of the same family. SUM adds everything. SUMIFS adds only the rows that pass a test. How many of the 227 pieces are notebooks?

| Cell | What you type | What you see |
|---|---|---|
| Stock M7 | Notebooks at the start | Notebooks at the start |
| Stock M8 | =SUMIFS(E:E, C:C, "Notebook") | 44 |

Read it from left to right like a sentence: add the numbers in column E, but only where column C says Notebook. 24 and 12 and 8 make 44.

Words that you test for stand in straight quotation marks. Capital letters do not matter, spelling does. "Notebooks" with an s would give 0, and this is why the drop-down list from chapter three was worth the evening.

## Step 18: Write down one week, day by day
Here is Tilda's week, as it happened. Type each move into the tab Moves as you read. Row 2 is already there.

**Tuesday, 2 March.** Four card sets go to Avery, order 101. Tilda weighs the parcel twice, because the first parcel of a month always makes her nervous.

**Wednesday, 3 March.** Twelve pocket notebooks come out of the press. In, 12, Bound.

**Thursday, 4 March.** Two large notebooks leave for Bram, order 102.

**Friday, 5 March.** The printer delivers 25 wrapping sheets. An hour later, six pocket notebooks go to Cleo, order 103. That makes two lines, although it is one day.

**Saturday, 6 March.** The door is open from ten to two. Nine single cards and twelve wrapping sheets are sold over the counter. Oskar makes strokes on paper and types two lines when the door is shut.

| Date | Code | In or out | Pieces | Why |
|---|---|---|---|---|
| 2 Mar 2027 | C01 | Out | 4 | Order 101 |
| 3 Mar 2027 | N01 | In | 12 | Bound |
| 4 Mar 2027 | N02 | Out | 2 | Order 102 |
| 5 Mar 2027 | P01 | In | 25 | From the printer |
| 5 Mar 2027 | N01 | Out | 6 | Order 103 |
| 6 Mar 2027 | C02 | Out | 9 | Saturday door |
| 6 Mar 2027 | P01 | Out | 12 | Saturday door |

One rule keeps the tab honest: a move is written when the thing crosses the edge of the shelf. Not when it is ordered, not when it is paid. The large notebooks for Bram were paid on Tuesday, but they lay on the shelf until Thursday, so Thursday is the date.

## Step 19: Let Stock collect what came in and went out
Now back to Stock, where the headings In and Out have been waiting in F1 and G1. Type the two formulas, each once, and pull both down to row 9.

| Cell | What you type | What you see |
|---|---|---|
| Stock F2 | =SUMIFS(Moves!D:D, Moves!B:B, A2, Moves!C:C, "In") | 12 |
| Stock G2 | =SUMIFS(Moves!D:D, Moves!B:B, A2, Moves!C:C, "Out") | 6 |

This is the longest formula so far, so take it slowly. **Moves!D:D** is column D on the tab Moves; the exclamation mark separates the tab from the column. The first piece says what to add: the pieces. Then come two pairs. Column B must be the code that stands in A2. Column C must be "In". Both tests must be passed at once.

Pull it down and A2 becomes A3, then A4, so each article asks for its own code. The whole columns stay where they are, because a whole column has no row number that could move.

A few programs put a point between the tab and the column instead of the exclamation mark. If yours refuses the formula, click on the tab Moves and on the column letter while you are typing, and the program will write the address in its own way.

Most articles show 0 in F, and that is correct: nothing came in for them.

## Step 20: Work out what is on the shelf now
Column H is called Now. It takes the start, adds what came in and subtracts what went out.

| Cell | What you type | What you see |
|---|---|---|
| Stock H2 | =E2+F2-G2 | 30 |
| Stock K2 | =D2*H2 | 285.00 |

The second line repairs the value from the last chapter. K2 multiplied the price by the start; from today it should use the present. Type the new K2 and pull it down to K9 as well. The sum in M2 changes by itself.

After the first week the shelf, on paper, looks like this.

| Code | Start | In | Out | Now | Value |
|---|---|---|---|---|---|
| N01 | 24 | 12 | 6 | 30 | 285.00 |
| N02 | 12 | 0 | 2 | 10 | 160.00 |
| N03 | 8 | 0 | 0 | 8 | 156.00 |
| C01 | 30 | 0 | 4 | 26 | 182.00 |
| C02 | 60 | 0 | 9 | 51 | 112.20 |
| P01 | 40 | 25 | 12 | 53 | 180.20 |
| P02 | 18 | 0 | 0 | 18 | 81.00 |
| B01 | 35 | 0 | 0 | 35 | 63.00 |
| Total | 227 | 37 | 33 | 231 | 1219.40 |

## What about things that break, vanish or come back?
They are moves like all the others, and the column Why tells them apart. A notebook with a coffee ring goes Out, 1, Coffee. A parcel that comes back undamaged goes In, 2, with the order number and "returned". Pieces you use as samples go Out as well. The shelf does not care whether anybody paid.

What you must not do is delete the old line when something is returned. Both things happened. Write both.

## Half an hour with real moves
Copy the file first and call the copy **trial**. In the file itself Tilda's numbers must stay, because the next chapters go on with them. In the trial file, empty the rows of Moves, replace her articles with yours and type your own last seven days, as well as you can remember them. Then go to the shelf with the list and count three articles.

[ ] Every move of the week has a date, a code, a direction, pieces and a reason.
[ ] Column H agrees with the shelf for the three articles I counted.
[ ] If it did not agree, I found the forgotten move and wrote it down with its real date.

## A new line in Moves changes nothing. Why?
Look at the code first. If it was pasted, it may carry a space at the end. Then look at the third column: is the word In, or was it left empty? Finally, look at the pieces: a 6 on the left side of the cell is a word.

If F2 shows 0 for every article, compare the formula with the book, piece by piece. The usual slip is a swapped order: SUMIFS wants the column to add first and the tests afterwards.
# When Should I Make More?
On the 11th of March Esme ordered eight packs of gift tags. Tilda had eighteen and felt rich. She sent eight and gave the matter no further thought, and it was only luck that Oskar asked on the 29th how long the punch for the tags would be away for sharpening. Three weeks, said Tilda, and then she looked at the shelf.

After tonight the sheet looks for you. Each article gets a lowest number, which Tilda calls its line. When the shelf falls to that number, the word ORDER appears in colour, and one cell counts how many articles are calling.

## First bring the shelf up to date
The rest of March, up to Monday the 29th, needs seven more lines in Moves. Type them in rows 9 to 15.

| Date | Code | In or out | Pieces | Why |
|---|---|---|---|---|
| 12 Mar 2027 | N03 | Out | 3 | Order 106 |
| 12 Mar 2027 | P02 | Out | 8 | Order 107 |
| 13 Mar 2027 | N01 | Out | 5 | Saturday door |
| 17 Mar 2027 | C01 | Out | 10 | Order 109 |
| 20 Mar 2027 | B01 | Out | 15 | Saturday door |
| 22 Mar 2027 | N01 | Out | 1 | Coffee |
| 26 Mar 2027 | C02 | Out | 20 | Order 113 |

Column H on Stock now reads, from top to bottom: 24, 10, 5, 16, 31, 53, 10, 20. If one of yours differs, look for a missing or doubled line before you go on.

## Step 21: Choose a line for every article
The line answers one question: how many do I need while I am waiting for new ones? Multiply what leaves in a normal week by the weeks until new pieces are on the shelf. Add a few for a busy week.

| Code | Leaves in a week | Weeks to wait | A few extra | Line |
|---|---|---|---|---|
| N01 | 3 | 2 | 4 | 10 |
| N02 | 1 | 4 | 2 | 6 |
| N03 | 1 | 4 | 2 | 6 |
| C01 | 4 | 2 | 4 | 12 |
| C02 | 8 | 2 | 4 | 20 |
| P01 | 5 | 2 | 5 | 15 |
| P02 | 2 | 4 | 2 | 10 |
| B01 | 4 | 2 | 4 | 12 |

Tilda did this with a pencil and rounded generously. After four weeks nobody has a "normal week" yet, only a guess, and a guess is good enough to start. Type the last column of the table into I2 to I9 on the Stock tab, under the heading Line.

Things that take long to arrive need a high line even if they sell slowly. That is why the slow sketchbook, with one a week, has a line of 6.

## Step 22: Let the sheet say ORDER
IF asks a question and has two answers ready, one for yes and one for no. Type the formula into J2, under Status, and pull it down to J9.

| Cell | What you type | What you see |
|---|---|---|
| Stock J2 | =IF(H2<=I2, "ORDER", "ok") | ok |
| Stock J4 | =IF(H4<=I4, "ORDER", "ok") | ORDER |
| Stock J8 | =IF(H8<=I8, "ORDER", "ok") | ORDER |

In words: if the number now is smaller than the line or equal to it, write ORDER, otherwise write ok. The two signs <= belong together, and the smaller-than sign comes first.

Equal counts as "yes" on purpose. The gift tags stand at exactly 10 with a line of 10. When you reach the line, the waiting time has already begun.

## Step 23: Count how many are calling
COUNTIFS is the sister of SUMIFS. It adds nothing up; it counts the rows that pass the test.

| Cell | What you type | What you see |
|---|---|---|
| Stock M10 | To reorder | To reorder |
| Stock M11 | =COUNTIFS(J:J, "ORDER") | 2 |
| Stock M13 | Notebooks to reorder | Notebooks to reorder |
| Stock M14 | =COUNTIFS(J:J, "ORDER", C:C, "Notebook") | 1 |

Two articles are calling, the sketchbook and the gift tags, and one of them is a notebook. As with SUMIFS you may add further pairs, always first the column and then the test. Unlike SUMIFS, there is no column to add at the front. Mixing up these two openings is the commonest slip with this family.

## Step 24: Give the word a colour
Mark J2 to J200 and look for "conditional formatting" or "rules for colours". Choose a rule of the sort "text is exactly", type ORDER, and pick a light orange background. Leave the letters black; dark red on orange looks urgent and cannot be read.

From now on the colour follows the word. Type 12 pieces In for P02 on a trial line, and J8 loses its orange at once. Delete the trial line.

One colour is enough. Tilda tried green for "ok" as well. The page looked like a lawn, and the two orange cells no longer stood out.

## Does ORDER mean that I must order today?
No. It means that you must decide today. Here is what Tilda decided on that Monday, and why.

| Article | Now | Line | Decision |
|---|---|---|---|
| Sketchbook | 5 | 6 | Cut paper for ten on Thursday; Gita has asked for two |
| Gift tags, pack | 10 | 10 | Punch is away; ask for its return this week |
| Large notebook | 10 | 6 | Says ok, but Finn is waiting for four |

The third line shows what the sheet cannot see yet. Finn's four large notebooks are ordered and paid, but they stay on the shelf until his initials are on the covers. When they leave, six remain, and six is the line. An article with a big open order deserves a look even when it says ok.

## Ten minutes: find lines for your slowest and your fastest article
Take these two only. Ask yourself how many left last month and divide by four. Ask how long new ones really took last time, including the days you forgot to order them.

1. Write the pieces for a normal week.
2. Multiply by the real waiting time in weeks.
3. Add a small extra.
4. Type the result into column I of your trial file, pull down the formulas in H and J there, and see what J says.
5. If ORDER appears at once, write the first step on a real list for tomorrow.

{notes 5: Articles that take longer to arrive than I like to admit}

## Everything says ORDER, or nothing ever does
If ORDER stands in rows without an article, you pulled the formula past the end of the list. The sheet treats an empty count and an empty line as 0, and 0 is equal to 0. Delete the surplus formulas, or M11 will count them too. If a real article calls although its shelf is full, look for a forgotten In line in Moves.

If an article never calls although the shelf is bare, its moves are not being written down. The formula knows only what somebody has typed.

# Orders That Tell You Where They Are
"Did my sketchbooks go out?" asked Gita on the phone. Tilda looked in the coat pocket, on the desk, and in the bin. Then she said the sentence that every small shop knows: "I'll call you right back."

With the tab from this chapter the answer takes as long as typing a name. Every order has one row, one status and two dates. The price comes from the stock list by itself, and two cells tell you how many orders are open and how many are late.

## Step 25: Give every order a row
Make a tab called **Orders**. The ten headings go into A1 to J1: Order, Date, Customer, Code, Pieces, Price, Total, Status, Promised, Paid on. Give the three date columns your date format, freeze the first row, and set the drop-down lists: the code from Stock, the status from column C on Lists.

Here are the first five columns up to the 25th of March. Type them all; it takes ten minutes, and the later sums need every row.

| Order | Date | Customer | Code | Pieces |
|---|---|---|---|---|
| 101 | 1 Mar 2027 | Avery | C01 | 4 |
| 102 | 2 Mar 2027 | Bram | N02 | 2 |
| 103 | 4 Mar 2027 | Cleo | N01 | 6 |
| 104 | 6 Mar 2027 | Saturday door | C02 | 9 |
| 105 | 6 Mar 2027 | Saturday door | P01 | 12 |
| 106 | 9 Mar 2027 | Dov | N03 | 3 |
| 107 | 11 Mar 2027 | Esme | P02 | 8 |
| 108 | 13 Mar 2027 | Saturday door | N01 | 5 |
| 109 | 15 Mar 2027 | Avery | C01 | 10 |
| 110 | 17 Mar 2027 | Finn | N02 | 4 |
| 111 | 20 Mar 2027 | Saturday door | B01 | 15 |
| 112 | 23 Mar 2027 | Gita | N03 | 2 |
| 113 | 24 Mar 2027 | Hollis | C02 | 20 |
| 114 | 25 Mar 2027 | Jory | P01 | 5 |

The sales over the counter get a row too, one per article, with "Saturday door" as the customer. Otherwise the money from the door would be missing at the end of the month.

If one customer orders two articles, use two rows with the same order number. One row holds one code; a cell with "N01 and C01" cannot be looked up.

## Step 26: Fetch the price instead of typing it
The price already stands in the stock list. XLOOKUP goes there and gets it.

| Cell | What you type | What you see |
|---|---|---|
| Orders F2 | =XLOOKUP(D2, Stock!A:A, Stock!D:D, "no such code") | 7.00 |
| Orders F4 | =XLOOKUP(D4, Stock!A:A, Stock!D:D, "no such code") | 9.50 |

Four pieces of information, in this order: what am I looking for, where do I look, from which column do I bring the answer, and what do I say if I find nothing. For Avery's row it looks for C01 in the code column, finds it in row 5, and brings back the price from row 5 of column D.

Pull the formula down to the last order. A new order gets the formula by pulling the little square one row further.

## Step 27: Use the older pair if your program does not know the word
Wim wanted the same thing for his inner tubes. His program is eleven years old and answered #NAME?, which means "I have never heard of that". For him there is a pair of older functions, and the result is the same.

| Cell | What you type | What you see |
|---|---|---|
| Orders M11 | =MATCH(D2, Stock!A:A, 0) | 5 |
| Orders F2 | =INDEX(Stock!D:D, MATCH(D2, Stock!A:A, 0)) | 7.00 |

MATCH says in which row the code stands: the fifth. INDEX goes to column D and brings what stands in that row. One finds the house number, the other rings the bell.

The 0 at the end of MATCH means "only an exact match". Do not leave it out. Without it many programs take the nearest thing in alphabetical order, and you get a wrong price that looks perfectly reasonable. If the code does not exist, this pair answers #N/A instead of your own words. You need one of the two methods, not both.

## Step 28: Add the total, the status and the two dates
The total is quickly done. Then fill in the last three columns. Promised is the day by which you said it would leave. Paid on stays empty until the money has really arrived.

| Cell | What you type | What you see |
|---|---|---|
| Orders G2 | =E2*F2 | 28.00 |
| Orders G11 | =E11*F11 | 64.00 |

| Order | Status | Promised | Paid on |
|---|---|---|---|
| 101 | Sent | 5 Mar 2027 | 1 Mar 2027 |
| 102 | Sent | 8 Mar 2027 | 2 Mar 2027 |
| 103 | Sent | 12 Mar 2027 | 5 Mar 2027 |
| 104 | Sent | 6 Mar 2027 | 6 Mar 2027 |
| 105 | Sent | 6 Mar 2027 | 6 Mar 2027 |
| 106 | Sent | 16 Mar 2027 | 10 Mar 2027 |
| 107 | Sent | 17 Mar 2027 | 11 Mar 2027 |
| 108 | Sent | 13 Mar 2027 | 13 Mar 2027 |
| 109 | Sent | 22 Mar 2027 | 16 Mar 2027 |
| 110 | Making | 26 Mar 2027 | 18 Mar 2027 |
| 111 | Sent | 20 Mar 2027 | 20 Mar 2027 |
| 112 | New | 2 Apr 2027 | (empty) |
| 113 | Sent | 31 Mar 2027 | 24 Mar 2027 |
| 114 | Cancelled | 1 Apr 2027 | (empty) |

Payment is not a status, although it is tempting. An order can be paid and not yet finished, like Finn's, or sent and not yet paid. Two different questions need two columns.

Never delete a cancelled order. Jory changed his mind about the wrapping paper after one day; the row stays, says Cancelled, and does not disturb any sum.

## Step 29: Count the open orders and the late ones
Beside the list, in column M, comes a small counter. For a try-out, type a fixed day into M2, so that you see the same numbers as the book. In chapter eleven the real date will take over.

| Cell | What you type | What you see |
|---|---|---|
| Orders M1 | Today | Today |
| Orders M2 | 29 March 2027, as a date | 29 Mar 2027 |
| Orders M4 | Open orders | Open orders |
| Orders M5 | =COUNTIFS(H:H, "New")+COUNTIFS(H:H, "Making") | 2 |
| Orders M7 | Late orders | Late orders |
| Orders M8 | =COUNTIFS(I:I, "<" & M2, H:H, "New")+COUNTIFS(I:I, "<" & M2, H:H, "Making") | 1 |

The new thing is "<" & M2. The & glues two pieces together, so the test reads "smaller than the date in M2". For dates, smaller means earlier. An order promised for today is not late yet; it has until tonight.

The one late order is number 110: Finn, four large notebooks, promised for the 26th. The filter on Status shows it in two clicks.

## What Tilda wrote to Finn
A late order is not fixed by a formula. It is fixed by a message, sent before the customer has to ask.

> Three sentences that Finn received at 9:15
> Hello Finn, your four large notebooks were promised for Friday, and they are still here. The initials on the last cover are drying today, and all four leave tomorrow, Tuesday the 30th. I am sorry for the wait; please tell me if you need them sooner than Thursday.

It names the thing, the new day and a way to object. It tells no long story about the ink.

## Twenty minutes: put your open orders in the trial file
Make a tab called Orders there, with the same headings, rules and formulas, but with your own orders. Do not copy the tab from one file to the other, or its formulas may go on reading Tilda's stock list. Take only the open orders. The past can wait, and most of it will wait forever.

[ ] Every open order has a number, a status and a promised date.
[ ] The price comes from the stock list, not from my memory.
[ ] An order for two articles has two rows.
[ ] The counter in M5 shows as many open orders as I can name aloud.
[ ] Everyone who is late has a message by tonight.

## The price says "no such code", although the code is there
Compare the two cells character by character. An O instead of a zero, as in NO1, is the classic. After that comes the space at the end of the word. Click into the cell on Stock, press the key for "end", and see whether the cursor stands directly behind the last figure.

If a price is found but is wrong, look for the same code twice in the stock list. A lookup takes the first one it meets and does not mention the second.
# What a Sketchbook Really Costs
For two years Tilda was certain that a sketchbook took her thirty-five minutes. On Tuesday, 30 March, Oskar held a stopwatch and said nothing. She cut, folded, sewed, glued and pressed. The watch said fifty.

This chapter turns material and minutes into a cost, and then puts the cost beside the price. It ends with a price change that leaves the past alone. It is the least comfortable evening in this book, so make tea first.

## What belongs in the cost of one piece?
Three things, for a start. The material that is in it. The work, in minutes, at an hourly pay that you choose. And a small share of the costs that run even when you are asleep, such as the workshop.

Tilda chose 18.00 for an hour. That is a decision, not a fact about the world. The workshop costs 110.00 a month, and roughly a hundred pieces left the shelf in March, so she puts 1.10 on each piece. This is crude: a single card and a sketchbook carry the same share. It is still better than pretending that the room is free.

## Step 30: Give two cells a name
On the tab Lists, type **Pay for one hour** into F1 and 18.00 into F2. Type **Workshop share per piece** into G1 and 1.10 into G2.

Now click on F2 and look for "named ranges" or "define name". Many programs have a small box at the left above the grid that shows the address F2; you can type the name there and press Enter. Call the cell **HourPay**. Call G2 **PieceShare**. No spaces, and nothing that looks like an address.

From now on you may write HourPay in any formula on any tab. If your pay changes, you change one cell and every cost follows.

## Step 31: Work out the cost of one piece
Make a tab called **Prices** with eight headings in A1 to H1: Code, Material, Minutes, Work, Cost, At least, Price, Left. It lists only the things that Tilda makes herself. Type the first three columns.

| Code | Material | Minutes | Where the minutes come from |
|---|---|---|---|
| N01 | 1.90 | 15 | stopwatch |
| N02 | 3.10 | 24 | stopwatch |
| N03 | 4.20 | 50 | stopwatch; the old guess was 35 |
| C01 | 1.25 | 10 | stopwatch, for a set of five |
| P02 | 0.60 | 6 | a guess until the punch comes back |

The formulas for the sketchbook stand in row 4. Write yours in row 2 first and pull them down.

| Cell | What you type | What you see |
|---|---|---|
| Prices D2 | =C2/60*HourPay | 4.50 |
| Prices E2 | =B2+D2+PieceShare | 7.50 |
| Prices D4 | =C4/60*HourPay | 15.00 |
| Prices E4 | =B4+D4+PieceShare | 20.30 |

Minutes divided by 60 are hours, and hours times the pay for one hour is the work. The sketchbook costs 4.20 in material, 15.00 in work and 1.10 for the room. Together that is 20.30, and it is sold for 19.50.

Tilda looked at this for some time. "So I pay 0.80 to everyone who takes one," she said. Oskar put the stopwatch away.

## Step 32: Put the cost beside the price
The cost is not the lowest sensible price. Boxes, postage, card fees and spoiled pieces have to come from somewhere. In March, packing and postage swallowed about an eighth of what came in. Tilda adds a fifth to the cost, which leaves a little for coffee accidents. Choose your own part after looking at your own month.

| Cell | What you type | What you see |
|---|---|---|
| Prices F4 | =ROUND(E4*1.2, 2) | 24.36 |
| Prices G4 | =XLOOKUP(A4, Stock!A:A, Stock!D:D, "no such code") | 19.50 |
| Prices H4 | =G4-E4 | -0.80 |

ROUND gives the nearest number with two decimals. Times 1.2 means "the whole and a fifth on top". Pull everything down and the page tells its story.

| Code | Cost | At least | Price | Left |
|---|---|---|---|---|
| N01 | 7.50 | 9.00 | 9.50 | 2.00 |
| N02 | 11.40 | 13.68 | 16.00 | 4.60 |
| N03 | 20.30 | 24.36 | 19.50 | -0.80 |
| C01 | 5.35 | 6.42 | 7.00 | 1.65 |
| P02 | 3.50 | 4.20 | 4.50 | 1.00 |

Four articles stand above their "at least". One does not. With the old guess of 35 minutes, the cost would have been 15.80 and 3.70 would have been left. The wrong number was not the price. It was the minutes.

## What can you do about a minus?
More than one thing, and the price is only the most obvious. Tilda wrote down what each way would mean.

| Way | What it would mean here |
|---|---|
| Raise the price | 24.00 leaves 3.70 above the cost |
| Save minutes | Cutting for ten books at once might save eight each; time it before believing it |
| Change the thing | Fewer sewn sections, and a different book |
| Keep it as it is | Possible if it brings people through the door, but then on purpose |
| Drop it | Only after asking who buys it and what else they take home |

She chose the first way, 24.00 from the 1st of April, and the second as an experiment. The new price is still 0.36 below her own "at least" of 24.36. If the eight minutes can really be saved, the cost falls by 2.40 to 17.90 and the "at least" to 21.48. Then 24.00 is enough.

## Step 33: Raise a price without changing the past
A new price can change old orders without a word. Every price in Orders is fetched from Stock at this very moment. If Tilda types 24.00 there, Dov's three sketchbooks from the 9th of March change as well: from 58.50 to 72.00. Dov paid 58.50. March would suddenly claim 13.50 that nobody ever paid, and Gita would be asked for 48.00 instead of the 39.00 she agreed to.

So the old prices are frozen first.

1. Open the tab Orders and mark F2 to F15, all the prices up to the newest order.
2. Copy them.
3. Without moving, use "paste special" and choose "values only".
4. Click on F7. The line above the grid must now show 19.5 and no formula.
5. Only then change the price of N03 in the tab Stock to 24.00.
6. Look at Dov's total again: it still says 58.50.

Do this as soon as you have agreed a price with a customer, or on every Friday for all orders of the week. A lookup is right for a new order. For a closed one, a plain number is right.

## Half an hour with a stopwatch
Make one piece as you always make it. Do not hurry because somebody is watching. Stop the time when it is packed on the shelf, not when it is "basically finished". Write the minutes beside your old guess.

{notes 6: Three things I make, my guess in minutes, and the measured time}

## The result says 0.08 or 900. Which is wrong?
If the work comes out far below 1.00, you have divided twice by 60, or typed 0.5 for half an hour in a column that wants minutes. If it comes out in the hundreds, the 60 is missing. The sketchbook is a good yardstick: 50 minutes at 18.00 an hour must give 15.00.

# The Last Evening of March
31 March 2027, a Wednesday. The large notebooks went to Finn yesterday, and their move and their new status are typed. Tilda has a shoe box with nine slips of paper, a pot of tea and one question: did anything stay?

By bedtime there is one line for March: money in, money out, result. Yours can have one tonight as well, and the lines for the other months are already waiting beneath it.

## 19:10. The slips come out of the box
She sorts them by date and writes one word on each: Material, Packing, Postage, Workshop or Fees. Two slips are private, a bus ticket and a sandwich. They go back into the purse, because the shop did not eat the sandwich.

If you are unsure whether a cost belongs to the business in the eyes of the authorities, ask an accountant or the tax office. This sheet only keeps your own overview.

## Step 34: List every cost with a date and a kind
Make a tab called **Costs** with the headings Date, To whom, What for, Kind, Amount. The kind gets a drop-down list from column D on Lists. Then type the slips.

| Date | To whom | What for | Kind | Amount |
|---|---|---|---|---|
| 1 Mar 2027 | Wim | Back room, March | Workshop | 110.00 |
| 3 Mar 2027 | Board merchant | Board and cloth | Material | 62.40 |
| 5 Mar 2027 | Printer | 25 wrapping sheets | Material | 32.50 |
| 8 Mar 2027 | Packing shop | Envelopes, boxes | Packing | 27.30 |
| 12 Mar 2027 | Post office | Parcels | Postage | 18.90 |
| 17 Mar 2027 | Craft shop | Thread and glue | Material | 14.60 |
| 26 Mar 2027 | Post office | Parcels | Postage | 21.70 |
| 31 Mar 2027 | Card reader | Fee for March | Fees | 6.20 |

The date is the day the money left, not the day of the order. That is the same thinking as in Orders, where the date in Paid on decides.

A small list beside it shows where the money goes. Type the five kinds into G2 to G6, the headings Kind and So far into G1 and H1, and one formula into H2, which you pull down.

| Cell | What you type | What you see |
|---|---|---|
| Costs H2 | =SUMIFS(E:E, D:D, G2) | 109.50 |
| Costs H3 | =SUMIFS(E:E, D:D, G3) | 27.30 |
| Costs H4 | =SUMIFS(E:E, D:D, G4) | 40.60 |
| Costs H5 | =SUMIFS(E:E, D:D, G5) | 110.00 |
| Costs H6 | =SUMIFS(E:E, D:D, G6) | 6.20 |

This time the test word does not stand in quotation marks, because the formula takes it from the cell in column G. In April the list will go on growing; it shows the year so far, not one month.

## 19:50. Which bills come without a slip?
The card reader takes its fee quietly, and the slip for it exists only as an e-mail. Tilda nearly forgot it. Costs that come by themselves are the ones that vanish from a shoe box.

She made a paper list for them and hung it inside the cupboard door: the workshop on day 1, the card reader on the last day, the domain name in September. When a line is typed into Costs, the month gets a tick.

{pic bill-list: The bill list has a line for each bill with due day and amount, and twelve narrow columns to tick, one for every month.}

## Step 35: Put the month on one line
Make a tab called **Month** and type four headings: Month, Money in, Money out, Result. In A2 type the 1st of March 2027 as a date, and give column A a format that shows only the month and the year. The cell looks like Mar 2027, but behind it is the first day of the month. The formulas need that day.

| Cell | What you type | What you see |
|---|---|---|
| Month A3 | =EDATE(A2, 1) | Apr 2027 |
| Month B2 | =SUMIFS(Orders!G:G, Orders!J:J, ">=" & A2, Orders!J:J, "<" & EDATE(A2, 1)) | 524.60 |
| Month C2 | =SUMIFS(Costs!E:E, Costs!A:A, ">=" & A2, Costs!A:A, "<" & EDATE(A2, 1)) | 293.60 |
| Month D2 | =B2-C2 | 231.00 |

EDATE(A2, 1) means: the same day, one month later. The money in is therefore everything in Total whose day of payment is on or after the 1st of March and before the 1st of April. In this way nobody has to know whether a month has 30 or 31 days.

Orders without a payment date fall through both tests, so Gita and Jory are not in the sum. Finn is in, since he paid on the 18th.

Pull A3 down to A11, which is the month of December. Then pull B2, C2 and D2 down to row 11. The coming months show 0.00 until something happens in them.

## 20:30. Is 231.00 a good month?
Wim, who had come over to ask about the noise of the press, looked over her shoulder. "Two hundred and thirty-one. Is that your wage?"

It is what stayed after the costs that were paid. Tilda had written down about 33 working hours in March. Divided by them, 231.00 gives 7.00 for each hour. On the tab Lists she had promised herself 18.00.

That was not a pleasant discovery, but it was a clear one, and it has three causes she can name. The board and cloth will last until May, although March paid for all of it. The sketchbook was too cheap. And the back room cost the same as it would in a month with twice as many orders.

| Cell | What you type | What you see |
|---|---|---|
| Month F2 | =D2/33 | 7.00 |

## What this line does not tell you
It does not say what the shelf is worth now, or what customers still owe. It ignores the wear of the press. An accountant would draw up a different sheet, with different rules, and for official papers you need that person or that office.

What the line can do is stand beside the lines of other months. In June you will see whether 231.00 was a good month or a poor one, and no single month can tell you that.

## Forty minutes on the last evening of the month
Do it with the slips on the table, in this order. It gets shorter: Tilda needed two hours for March and forty minutes for May.

1. Type all costs, then look into your e-mail for those that came without paper.
2. Go through your account and fill in Paid on for every order that was paid.
3. Read the new line in Month.
4. Pick one order and one cost, and find each of them on the account as a test.
5. Write one sentence about the month under the table in Month, for the person you will be next year.

{notes 5: My sentence about last month}

## The month shows 0.00, although there were orders
Go to the dates first. If Paid on is empty or is only text, the order does not count. Then click on A2: does it hold the first day of the month, or perhaps the 31st of March, which would shift everything? If the money is too high, look for an order that was typed twice, or for a payment day with the wrong month. For a quick comparison, filter Paid on for one month and mark the totals that remain. The sum at the lower edge of the window must be the same as the one in Month.
# Four Numbers for Monday Morning
Monday, 5 April, a quarter to nine. The kettle is on. Tilda has fifteen minutes before Wim's compressor starts, and she does not want to visit six tabs. She wants one page with four numbers, large enough to read from the kettle.

That page takes half an hour to build, because all the work behind it is done. The second half of the chapter puts a list on paper, for the moments when a screen is no help.

## What has happened since the end of March?
To see the same numbers as the book, bring the file up to the 5th of April.

- Orders: number 110 is Sent. Number 112 is Sent, paid on 2 April.
- Two new orders, typed in rows 16 and 17: number 115, 1 April, Bram, N01, 8 pieces, New, promised for 9 April, paid on 1 April. Number 116, 3 April, Saturday door, C01, 3 pieces, Sent, promised and paid on 3 April. Pull the formulas for price and total down to both.
- Costs: 1 April, Wim, back room for April, Workshop, 110.00.
- Moves: the three lines below.

| Date | Code | In or out | Pieces | Why |
|---|---|---|---|---|
| 30 Mar 2027 | N02 | Out | 4 | Order 110 |
| 2 Apr 2027 | N03 | Out | 2 | Order 112 |
| 3 Apr 2027 | C01 | Out | 3 | Saturday door |

## Step 36: Bring four numbers to one page
Make a tab called **Board** and drag it to the very front, left of Stock. For the try-out type 5 April 2027 into B1. The words go into column A, the formulas into column B.

| Cell | What you type | What you see |
|---|---|---|
| Board A1 | Today | Today |
| Board B1 | 5 April 2027, as a date | 5 Apr 2027 |
| Board A2 | This month | This month |
| Board B2 | =EOMONTH(B1, -1)+1 | 1 Apr 2027 |
| Board A4 | Money in | Money in |
| Board B4 | =SUMIFS(Month!B:B, Month!A:A, B2) | 136.00 |
| Board A5 | Result | Result |
| Board B5 | =SUMIFS(Month!D:D, Month!A:A, B2) | 26.00 |
| Board A6 | Late orders | Late orders |
| Board B6 | =Orders!M8 | 0 |
| Board A7 | To reorder | To reorder |
| Board B7 | =Stock!M11 | 3 |

EOMONTH finds the last day of a month. The -1 means "the month before", so it answers 31 March, and one day later is the 1st of April. If B2 shows a five-figure number, give it a date format.

B4 and B5 pick the right line out of Month. B6 and B7 only repeat what other tabs have already worked out; an equals sign and an address are enough for that.

Now connect the calendars. In M2 on the tab Orders, replace the fixed day with =Board!B1. There is only one "today" in the file from now on. When all four numbers agree with the book, type =TODAY() into B1. The function has empty brackets and always knows the date. The four numbers will then change, because your today is a different one. Bram's open order will count as late as soon as your own calendar has passed the 9th of April 2027.

Make the four numbers big, the size of a headline, and write nothing else on the page. No chart, no logo.

## What does Tilda read in the four numbers?
136.00 has come in, after five days. The result is only 26.00, since the back room is paid on the first. In the early days of a month that second number may even stand below zero, and it is not a reason to panic. Compare it with the same day of another month, not with the end of March.

Three articles are calling: the sketchbooks, the gift tags and, since Finn's parcel left, the large notebooks. The board tells her how many. The orange cells on Stock tell her which.

> One Monday, three actions
> Ring about the punch for the tags. Cut covers for ten large notebooks before Wednesday. Pack Bram's eight pocket notebooks, promised for Friday.
> Four numbers that lead to no action are wallpaper.

## Why not ten numbers?
Tilda tried it. She added the best article, the average order and the number of customers. On the third Monday she caught herself skipping all of them. If you want a fifth number, name the action it would start. If none comes to mind, leave it out.

## Step 37: Print a list that fits on one page
Oskar will count the shelf today. He does not want a laptop among the glue pots. He gets paper.

1. On Stock, hide the columns C to K. Mark them, and look for "hide" with the right mouse button. Only the code and the article remain.
2. Type **Counted** into L1 for the moment and make the column wide enough for a pencil.
3. Look for "print area" and choose A1 to L9.
4. Choose upright paper, "fit to one page wide", and let row 1 repeat at the top of each page.
5. Switch on the grid lines, look at the preview, print.
6. Bring the hidden columns back and empty L1 again.

The preview saves the forest. If it announces forty-one pages, a stray character is standing somewhere far down, or no print area is set.

The column Now is hidden on purpose. Oskar admits it freely: when the paper says 53, he finds 53. So he counts blind, and Tilda compares later.

## The count, and what came of it
Oskar counted 51 wrapping sheets. The sheet said 53. The seven others were correct. They looked behind the shelf, found dust, and agreed on the only honest thing: a new line in Moves.

| Date | Code | In or out | Pieces | Why |
|---|---|---|---|---|
| 5 Apr 2027 | P01 | Out | 2 | Count, two missing |

The sheet now says 51 as well. The counted start of the 1st of March was not touched, and in December one filter on "Count" will show how much went astray in the year.

## Twenty-five minutes, once
Build the board with Tilda's numbers until all four agree with the book, then print the count list for one shelf only.

[ ] The board is the first tab and opens at once.
[ ] Four numbers, large, and nothing else.
[ ] B1 holds the function for today.
[ ] The count list fits on one page and shows no expected numbers.
[ ] Every difference became a line in Moves.

## All four numbers are zero this morning
Is it the first of the month? Then this is right for the first two. If not, look at Month: does column A have a line for the present month? In January the old file knows nothing about the new year; chapter thirteen takes care of that. If only the money is missing, somebody has typed Mar 2027 as a word.
# Ten Faults and What to Do About Each
A spreadsheet has two ways of being wrong. Sometimes it shouts, with capital letters and a hash sign. That is the friendly way. The other way is a clean number that is not true.

This chapter begins with a small alarm for the silent faults, then goes through ten cases from Tilda's first spring. Read it once now. Come back when something looks odd; you will know the page.

## Step 38: Build five checks that must all be zero
Make a tab called **Check**. In column A write what is being tested, in column B the formula.

| Cell | What you type | What you see |
|---|---|---|
| Check B2 | =SUM(Moves!D:D)-SUM(Stock!F:F)-SUM(Stock!G:G) | 0 |
| Check B3 | =COUNTIFS(Orders!F:F, "no such code") | 0 |
| Check B4 | =ROUND(SUM(Costs!E:E)-SUM(Costs!H:H), 2) | 0 |
| Check B5 | =COUNTA(Moves!A:A)-COUNT(Moves!A:A)-1 | 0 |
| Check B6 | =COUNTA(Orders!J:J)-COUNT(Orders!J:J)-1 | 0 |
| Check B8 | =IF(COUNTIFS(B2:B6, 0)=5, "all clear", "LOOK") | all clear |

What they watch, line by line:

- B2: every piece in Moves has arrived in Stock. A wrong code or a missing direction leaves a remainder.
- B3: no order carries an unknown code.
- B4: every cost has one of the five kinds.
- B5: every date in Moves is a real date.
- B6: the same for the days of payment in Orders.

COUNTA counts all filled cells, COUNT only those with a number, and dates are numbers. The difference must be 1, namely the heading. The formula takes this 1 away, and 0 remains.

B8 sums it up in two words. Put =Check!B8 into B9 on the Board, in small letters. If it ever says LOOK, repair first and read the four numbers afterwards.

## The ten cases
Tilda, Oskar and Wim are invented, but these are the faults that ordinary people make in ordinary files.

| Case | What was seen | What was wrong | What they did |
|---|---|---|---|
| 1 | #NAME? in Prices | HourPay was typed as HoursPay | Corrected the word |
| 2 | #REF! in Stock | Oskar had deleted a column in Moves | Undo, at once; retyping would take an hour |
| 3 | #N/A at Wim's | A code in the order that his list did not have | Added the article, then the order |
| 4 | #VALUE! in Orders | "4 pcs" stood in the column Pieces | Typed 4 |
| 5 | #DIV/0! in a trial sum | Money divided by an empty cell for the hours | Filled in the hours |
| 6 | Check B2 showed 3 | Three bookmarks went out with the direction left empty | Picked Out |
| 7 | April's money too low by 21.00 | A payment day typed as words | Typed the date; Check B6 went back to 0 |
| 8 | The stock value twice as high as expected | A sum stood under the list in column K | Moved the sum to the side |
| 9 | One article never called | The formula in J had been overwritten with "ok" | Pulled it down again from the row above |
| 10 | The total for ten pieces was too low by 0.01 | 2.249 behind the 2.25 | Typed the price with two decimals |

## Which of these does no alarm notice?
Numbers eight, nine and ten. The checks compare the file with itself. If something is wrong and consistent, they are content. Against that there is only the old remedy: take one order a week and follow it by hand from the parcel to the money.

## How do I hunt for a fault that I cannot see?
Halve the search. Suppose the total in Costs is wrong and there are eighty rows.

1. Mark the first forty amounts and read the sum at the lower edge of the window.
2. Compare it with your slips for the same forty.
3. If it agrees, the fault is in the second half. If not, in the first.
4. Halve again. After six rounds you are looking at one or two rows.

This feels slow and is quick. Staring at eighty rows from top to bottom feels quick, and the eye goes to sleep in row twelve.

> A conversation at the compressor
> Wim: "Mine shows an error, so I wrote the right number over it."
> Tilda: "Then it is right today."
> Wim: "What is wrong with today?"
> Tilda: "Nothing. Ring me on Thursday."

He did ring, on Thursday. A number typed over a formula is the fault you cannot see at all. Click on a cell and look at the line above the grid: a formula begins with an equals sign, and a typed number does not.

## Can I lock the formulas?
Most programs can protect a sheet or a range so that nobody types into it by accident. Tilda protects Month, Check, Board and the columns F to H, J and K of Stock. She leaves the others open, because a file that refuses everything gets replaced by a paper note.

If you set a password for the protection, write it down where your papers are. It is meant against tired fingers, not against burglars.

## Fifteen minutes of deliberate damage
Work in a copy again. Break three things and watch which check notices.

[ ] I typed the word "yesterday" as a date in Moves, and B5 showed 1.
[ ] I emptied one direction in Moves, and B2 showed the pieces of that line.
[ ] I took the drop-down rule off one code cell in Orders, typed N99 there while its price was still a formula, and B3 showed 1.
[ ] I put everything back, and B8 said "all clear".

## The checks themselves show an error
Then one of the cells they add up contains one. SUM cannot step over #N/A or #VALUE! as it does over words; it passes them on. Find the first error, not the last. Follow it backwards: from Board to Month, from Month to Orders, from there to the one row with "4 pcs". Repair that cell, and the whole chain goes quiet by itself.
# Copies, a New Year, and the Whole System
On the 14th of June Oskar put a glass of elderflower cordial on the desk, and then an elbow. The laptop did not recover. The shop did, in twenty minutes, because of a habit that takes two minutes every Friday.

Two steps are left. After them come the complete system on two pages and a plan for thirty days, both meant to be copied out and hung up.

## Step 39: Make a copy every Friday and open one every month
A copy must be in a different place from the original. The same laptop is not a different place, and neither is the bag in which it travels.

1. On Friday, save the file and copy it under a new name: **shop-2027 copy 11 Jun**.
2. Put the copy on a stick that lives in another building. Tilda's hangs on a hook at Wim's.
3. If your file is kept on the internet anyway, download one copy a month all the same. A locked account is as bad as a wet laptop.
4. Keep the last four Fridays and the last copy of every month. Delete the rest.
5. On the first Friday of a month, open one of the copies and read the Board.

Number five is the one that everybody leaves out. Until you have opened a copy, you do not know whether it works. Tilda's copy from the 11th opened, she typed the slips of one weekend, and the glass was forgiven by lunch.

The file contains names and perhaps addresses of customers. Do not leave the stick lying about, and ask the office in charge if you are unsure what you may keep, and for how long.

## Step 40: Start the new year in a fresh copy
On the last working day of December, not in the middle of January.

1. Count the shelf completely and type the differences into Moves.
2. Enter the last payments and costs. Read all twelve lines of Month, or ten, if you began in March.
3. Copy the file and call the copy **shop-2028**. From here on, work only in the copy.
4. In Stock, copy column H and paste it as values into column E. The end of the old year is the start of the new one. Do this before you empty Moves, or H will be wrong.
5. In Moves and Costs, empty the cells in columns A to E from row 2 downwards. Leave the small list in G and H of Costs alone, and delete no columns.
6. In Orders, keep the rows that are still open or unpaid. In the others, empty the cells from A to J, then sort A to J by order number so that the gaps close. Do not delete whole rows, because the counters in column M stand in rows 1 to 8. Go on counting the order numbers; two orders with number 101 would only cause trouble.
7. In Month, type 1 January 2028 into A2. Then mark A11 to D11 and pull them down to row 13, so that December is there. Empty F2 until you know the hours of the new January.
8. Look at Check. It should say "all clear".

The old file is not touched again. Give it a sign in the name, such as **shop-2027 closed**. How long such records must be kept is a question for the tax office or your accountant.

## The whole system, page one: what lives where
| Tab | One row is | You type | The sheet works out |
|---|---|---|---|
| Board | - | nothing | the four numbers |
| Stock | one article | code, name, kind, price, start, line | in, out, now, status, value |
| Moves | one movement | everything | nothing |
| Orders | one article in one order | all but two columns | price and total |
| Costs | one payment | everything | the sum of each kind |
| Prices | one thing you make | material and minutes | cost, "at least", what is left |
| Month | one month | the first date | money in, money out, result |
| Lists | allowed words | words, hourly pay, workshop share | nothing |
| Check | one test | nothing | zero, or trouble |

Look at the third column. Nearly all the daily typing happens in three tabs: Moves, Orders and Costs. If those are kept up, the rest follows.

## Page two: when do I do what?
**When something leaves or arrives**

[ ] One line in Moves, on the same day.
[ ] The status in Orders changed.

**When an order comes in**

[ ] A new row with a number, a customer, a code, pieces and a promised day.
[ ] The formulas for price and total pulled down one row.
[ ] The price frozen as a value as soon as it is agreed.

**On Monday, ten minutes**

[ ] The word on the Board is "all clear".
[ ] The four numbers read, and up to three actions written down.
[ ] A message to every customer whose order is late.

**On Friday, ten minutes**

[ ] The week's payments entered in Paid on.
[ ] The slips typed into Costs.
[ ] A copy made and carried out of the building.

**On the last evening of the month**

[ ] The account compared with Orders and Costs.
[ ] One sentence written about the result.
[ ] One shelf counted.

## The first thirty days
You have read forty steps. Do not build them in a weekend. A file grows best at the speed at which you begin to trust it.

| Days | Build | Then live with it |
|---|---|---|
| 1 to 3 | Steps 1 to 10, with Tilda's list | Type her first week of moves |
| 4 to 6 | Steps 11 to 16 | Break the practice file and mend it |
| 7 to 10 | Steps 17 to 24 | Put eight of your own articles into the trial file |
| 11 to 15 | Steps 25 to 29 | Enter your open orders in the trial file; send the overdue messages |
| 16 to 19 | Steps 30 to 33 | Time three things with a stopwatch |
| 20 to 23 | Steps 34 and 35 | Collect your own slips for the running month |
| 24 to 26 | Steps 36 to 38 | Read the Board on a Monday, aloud |
| 27 to 30 | Step 39 | Change to your own numbers; put Step 40 in the calendar for December |

For the change, copy the finished file and give the copy the name you want to keep. Replace Tilda's articles in Stock and Prices with yours from the trial file. Then empty her lines in Moves, Orders and Costs, as in Step 40, and type the first day of your first month into A2 on Month. Last, type your own moves, orders and slips. Keep her version as a sheet to practise on.

## Where do I stop?
Here, for a while. There will be an evening on which you discover charts, or a formula with nine brackets. Enjoy it. But before you add anything to the file, ask who will read it on a Monday at a quarter to nine.

In July Tilda had the file open while Gita rang once more. It was about two sketchbooks, as it happened. She typed four letters into the search box, read one row, and said: "They left on Tuesday." Then there was a short silence, since neither of them had planned for the conversation to be over so soon.

{notes 8: The three questions I want my own file to answer every Monday}
