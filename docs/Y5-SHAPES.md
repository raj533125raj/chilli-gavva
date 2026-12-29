# When a service answers in another form

30 December 2026. 55 changes, played with `python3 tools/safety_shape_trial.py`: the real code runs, only the answer is changed.

**Before 33 good, after 55 good.** "Before" is without `docs/Y5-HANDOFF-y6.patch` and without the repair in `deploy_worker.py`. The patch belongs to chat Y6 and must be put in, otherwise the shop rows stay as before.

How it works: every answer the robot uses is compared with a small table of the fields our code reads (`safety_shapes.py`). Only field names are kept, never a value. A changed form stops only its own part, the owner hears it once, and the next good answer lets the part go on. Taking a product down always works.

| Service | Change | Before | After |
|---|---|---|---|
| Gumroad sales | list renamed | waited, told, right again later | waited, told, right again later |
| Gumroad sales | id gone | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | product gone | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | time gone | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | price gone | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | currency gone | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | refund mark gone | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | id is a number | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | time without zone | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | time is a number | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | price is text | **wrong or missing sale, told** | waited, told, right again later |
| Gumroad sales | price with decimals | **wrong or missing sale, told** | waited, told, right again later |
| Gumroad sales | refund mark is text | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | list is a group | waited, told, right again later | waited, told, right again later |
| Gumroad sales | row inside a row | **wrong or missing sale, nobody told** | waited, told, right again later |
| Gumroad sales | page key renamed | right all the same | waited, told, right again later |
| Gumroad sales | pages of one | right all the same | right all the same |
| Gumroad sales | new field | right all the same | right all the same |
| Gumroad products | list renamed | waited, right again later | waited, right again later |
| Gumroad products | id gone | waited, right again later | waited, right again later |
| Gumroad products | name gone | waited, right again later | waited, right again later |
| Gumroad products | address gone | **would make the product a second time** | waited, right again later |
| Gumroad products | address renamed | **would make the product a second time** | waited, right again later |
| Gumroad products | published gone | right all the same | waited, right again later |
| Gumroad products | published is text | right all the same | waited, right again later |
| Gumroad products | id is a number | right all the same | waited, right again later |
| Gumroad products | page key gone | **would make the product a second time** | waited, right again later |
| Gumroad products | page key renamed | **would make the product a second time** | waited, right again later |
| Gumroad products | row inside a row | **would make the product a second time** | waited, right again later |
| Gumroad products | pages of two | right all the same | right all the same |
| Gumroad products | new field | right all the same | right all the same |
| Gumroad new product | new must-field | asked once, said no, nothing twice | asked once, said no, nothing twice |
| Gumroad new product | answer without id | asked once, said no, nothing twice | asked once, said no, nothing twice |
| Gumroad new product | answer renamed | asked once, said no, nothing twice | asked once, said no, nothing twice |
| Gumroad new product | answer is a list | asked once, said no, nothing twice | asked once, said no, nothing twice |
| Pinterest | list renamed | waited, right again later | waited, right again later |
| Pinterest | name gone | **made a second board or did not go on** | waited, right again later |
| Pinterest | name is a group | **made a second board or did not go on** | waited, right again later |
| Pinterest | bookmark renamed | **made a second board or did not go on** | waited, right again later |
| Pinterest | pages of one | right all the same | right all the same |
| Pinterest | new must-field | said no, no second board | said no, no second board |
| Pinterest | new board without id | said no, no second board | said no, no second board |
| GitHub repairs | maker gone | nothing merged, the run goes on | nothing merged, the run goes on |
| GitHub repairs | head gone | nothing merged, the run goes on | nothing merged, the run goes on |
| GitHub repairs | title is a number | nothing merged, the run goes on | nothing merged, the run goes on |
| GitHub repairs | state gone | nothing merged, the run goes on | nothing merged, the run goes on |
| GitHub repairs | list is a group | nothing merged, the run goes on | nothing merged, the run goes on |
| Alarm clock | bindings gone | alarm clock left alone (binding_refused) | alarm clock left alone (binding_refused) |
| Alarm clock | bindings are a group | alarm clock left alone (binding_refused) | alarm clock left alone (binding_refused) |
| Alarm clock | answer is a list | **the step broke** | alarm clock left alone (unavailable) |
| AI | answer list renamed | no answer, the next AI is asked | no answer, the next AI is asked |
| AI | text in parts | no answer, the next AI is asked | no answer, the next AI is asked |
| AI | text empty | no answer, the next AI is asked | no answer, the next AI is asked |
| AI | candidates renamed | no answer, the next AI is asked | no answer, the next AI is asked |
| AI | part renamed | no answer, the next AI is asked | no answer, the next AI is asked |

## Good to know

- Gumroad's own page (https://gumroad.com/api, read on 30 December 2026) names the refund mark `refunded` for one single sale, **but not in the list of sales**, which is what the robot reads. Whether the real list has it: not checked. The robot now learns it: if it was there twice and then goes, sales wait. If it never comes, refunds are not seen by the robot. Chat Y6 should look at one real answer.
- One odd row (an empty price, for example) stops nothing. The address may come as `short_url` or `url`: our code takes both, so the check does too (an existing test found this false alarm).
- A new must-field for a new product can not be seen by reading. The shop says no, the robot asks once and makes nothing twice.
- The forms of Telegram, Cloudflare, Groq and Gemini come from our own code, not from a real answer.
