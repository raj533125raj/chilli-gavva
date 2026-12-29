# The owner deletes something by mistake

30 December 2026. "Played" = real robot code with a fake shop. "Read" = only looked up in the code.

| What is gone | Before | Now | Way back | Proof |
|---|---|---|---|---|
| A product of the robot in the shop | counted as live for ever; pins and website link to a page that is gone; nobody is told | after two days with it missing: off the robot's list, one line on the evening card | `/gone 201 back`: listed again as a new product, through every normal check. The link is new, the reviews stay lost | played, `tests/test_y5_gone.py` |
| `/unlist` or `/relist` for such a product | **the whole listing work of the robot went OFF** | only this product is taken off the list | - | played (patch for Y6) |
| A product is only hidden | the robot shows it again by itself (`hidden_repair.py`) | the same | `/unlist N` when it shall stay hidden | read |
| A message or card in Telegram | nothing is lost, the robot keeps its own list | the same | `/list`, `/todo`, `/more` | read |
| A wrong button | `/undo` within ten minutes | the same | `/undo` | read |
| A key | one line on the evening card, the rest goes on | the same | `/keys NAME` tells where to make a new one | played (Y5-E) |
| The public channel | the robot says "not found" when it looks | the same | make a new one, then `/channel` | read |
| The robot's memory in GitHub | an earlier saved state is taken | the same | by itself | played (Y5-A) |

Rules of the new part: one reading a day; one missing day decides nothing; when more than half of the shelf is missing the answer is not believed; nothing is listed again without the owner's word.

Also found: one damaged pack file stopped the whole shop step in every run. With the patch for Y6 only the renaming of that run is skipped.
