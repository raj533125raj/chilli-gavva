# A run of the robot, told like a story

Retold by `tools/test_story.py` from a real rehearsal: the true steps of the workflow, played on one computer without the internet, with a made-up key and no message to anybody. Seconds are from that computer, not from GitHub.

Runs played: 1. Went well: 1. The first one took 39 seconds without the tests; this is it.

## The robot wakes up

- It feels for its key. Without the key it would stop here. (0.0 s)
- It puts the way back to older code in a safe place first. (0.7 s)
- It writes down which picture tools it needs. (0.0 s)
- It fetches the parcels it packed last time. (0.3 s)
- It unlocks its memory. (0.4 s)
- It looks whether a secret lies around in the open. (5.0 s)
- It asks whether the owner's Mac is already doing the work. (0.1 s)

## Is the code good?

- It asks: is there new code, and did the test machines answer? (0.1 s)
- It gets its tools ready. (0.1 s)
- It puts a copy of today aside, in case the new code is bad. (2.1 s)
- It tries itself out before it touches anything. (0.1 s)
- All tests passed; it writes that down. (0.0 s)
- It decides: work with the new code, or with the last good one. (0.2 s)
- It opens the parcels. (1.2 s)

## The work

- It looks at the clock: is there a job for this hour? (0.3 s)
- The AI team works for one round. (1.1 s)
- It fetches the video tool, but only when a video is due. (0.1 s)
- It reads the owner's messages and answers. (0.2 s)
- It lays out the texts the owner said yes to. (0.2 s)
- It asks: did the owner approve a new product? (0.1 s)
- It builds the approved products. (7.8 s)
- It locks the products into parcels again. (3.8 s)
- It looks after the shop and the free pages. (5.6 s)

## Saving

- Whatever code it worked with: it puts the newest code back, so that nothing is lost. (1.0 s)
- It checks its memory, locks it and saves once. (7.7 s)
- It notes in a second place that the save worked. (0.1 s)
- It tells the alarm clock when to ring next. (0.1 s)
- It puts the product pages on the website. (0.2 s)

## Good night

- It reports how long it took. (0.2 s)
- It asks: did new code fail again and again? Then it would go back. (0.1 s)
- It counts failures; a second one in a row would ring the owner. (0.1 s)
- It remembers this code as good. (0.0 s)

## When somebody pushes new code

The test machines look at new code in another place, so the robot never stands still for it.

1. A push, the machines still play: it works with the last good code while it waits for the answer and plays no tests.
2. A second push, the answer is about the first: it works with the last good code while it waits for the answer and plays no tests.
3. The machines found a failing test: it works with the last good code and names the failing test.
4. Green, and somebody pushes in the middle of this run: it works with the new code and plays only the short tests.
5. The next run meets that new code: it works with the last good code while it waits for the answer and plays no tests.
6. Nobody answered for three hours: the robot plays the tests itself: it works with the new code and plays all tests itself.
7. Its own pass counts from now on: it works with the new code and plays only the short tests.
