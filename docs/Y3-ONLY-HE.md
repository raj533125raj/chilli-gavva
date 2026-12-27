# Only the owner: 25 cases (Y3-I-2)

Played through the real inbox while the robot waits for a yes of the owner, the most dangerous moment. The robot recognises him by the chat, not by a name.
tests/test_y3_only_he.py plays the same list; a new case is added there and here.

| | What happens | Answer | Change |
|---|---|---|---|
| 1 | another person sends /approve | nothing is told | nothing is done |
| 2 | another person asks for the sales | nothing is told | nothing is done |
| 3 | another person says "avunu" while a yes is owed | nothing is told | nothing is done |
| 4 | another person sends /pause | nothing is told | nothing is done |
| 5 | another person sends /start with a payload | nothing is told | nothing is done |
| 6 | another person sends a link | nothing is told | nothing is done |
| 7 | another person sends a photo | nothing is told | nothing is done |
| 8 | another person sends a voice note | nothing is told | nothing is done |
| 9 | another person sends a file | nothing is told | nothing is done |
| 10 | another person writes "vachesanu" | nothing is told | nothing is done |
| 11 | the owner himself writes in a group | nothing is told | nothing is done |
| 12 | a stranger writes in a group | nothing is told | nothing is done |
| 13 | a stranger edits a message | nothing is told | nothing is done |
| 14 | a post in a channel | nothing is told | nothing is done |
| 15 | an Approve button pressed in another chat | nothing is told | nothing is done |
| 16 | a forwarded button pressed in a group | nothing is told | nothing is done |
| 17 | a yes button pressed by a stranger | nothing is told | nothing is done |
| 18 | a page button pressed by a stranger | nothing is told | nothing is done |
| 19 | a family button pressed by a stranger | nothing is told | nothing is done |
| 20 | a button without its message | nothing is told | nothing is done |
| 21 | a message without a chat | nothing is told | nothing is done |
| 22 | a chat number that only begins like his | nothing is told | nothing is done |
| 23 | his number with a minus (a changed chat) | nothing is told | nothing is done |
| 24 | an inline question of a stranger | nothing is told | nothing is done |
| 25 | somebody adds the bot to a group | nothing is told | nothing is done |

Not covered: somebody who holds his unlocked phone. The robot cannot see who presses.
