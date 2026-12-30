# A run dies in the middle

Four runs, each dying at every one of its calls to the outside world: 568 deaths (284 of them after the call had done its work). 568 end as if nothing had happened.

Nothing stays wrong on the next day.

| Died at | Times | Not good |
|---|---|---|
| GET api.gumroad.com/N/products/N | 178 | 0 |
| GET api.gumroad.com/N/products | 68 | 0 |
| PUT storage.example.com/image | 50 | 0 |
| POST api.gumroad.com/N/direct_uploads | 50 | 0 |
| POST api.gumroad.com/N/products/N/covers | 40 | 0 |
| GET api.gumroad.com/N/categories | 22 | 0 |
| POST api.telegram.org/bot/sendMessage | 18 | 0 |
| POST api.gumroad.com/N/products | 12 | 0 |
| POST api.gumroad.com/N/files/presign | 12 | 0 |
| POST api.pinterest.com/N/pins | 12 | 0 |
| POST api.gumroad.com/N/files/complete | 12 | 0 |
| PUT storage.example.com/zip | 12 | 0 |
| POST api.gumroad.com/N/products/N/thumbnail | 10 | 0 |
| PUT api.gumroad.com/N/products/N/enable | 10 | 0 |
| POST api.groq.com/openai/N/chat/completions | 8 | 0 |
| POST uploads.github.com/repos/someone/something/releases/N/assets | 8 | 0 |
| GET api.github.com/repos/someone/something/releases/tags/robot-state | 8 | 0 |
| GET api.github.com/repos/someone/something/releases/N/assets | 8 | 0 |
| GET api.gumroad.com/N/sales | 8 | 0 |
| POST api.pinterest.com/N/boards | 6 | 0 |
| GET api.pinterest.com/N/boards | 6 | 0 |
| GET api.pinterest.com/N/boards/board-fixture/pins | 6 | 0 |
| PUT api.gumroad.com/N/products/N/disable | 2 | 0 |
| PUT api.gumroad.com/N/products/N | 2 | 0 |

Played on 30 December 2026 with `tools/safety_deaths.py`, patch y6 in. A fake shop, fake Pinterest and fake GitHub; the real ones can answer differently.

Two harms were found this way and repaired (patch y6):

- A half-made draft stayed in the shop and the robot made a second one with the same address. The real shop may refuse that address; then the pack would never be listed. Now the robot goes on with its own draft. Nothing is deleted.
- Pins were posted twice when the run could not save. Now the robot looks at its board once before it posts. Pinterest's public page names this call, but not the fields of the answer: if they are missing, it posts as before.
