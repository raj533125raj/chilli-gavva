# The free AI companies: limits, end dates, and what the robot does when

Read on 28 December 2026 on the companies' own pages. "Not found" means: the page does not say it. Nothing here is a guess.

| Company | Free limit | Limit starts again | End dates | Page |
|---|---|---|---|---|
| Groq, gpt-oss-20b and gpt-oss-120b | 10 questions a minute, 100 a day, 200,000 tokens a day, each model (the page shows one table and does not say clearly that it is the free one) | not found | none named for these two; llama-3.1-8b-instant and llama-3.3-70b-versatile ended 16 August 2026 | console.groq.com/docs/rate-limits, /docs/deprecations |
| Google Gemini Flash | the number is shown only inside the account (AI Studio) | midnight, Pacific time | gemini-3.8-flash: no date. gemini-3.5-flash: outdated, its questions go to gemini-3.6-flash. gemini-flash-latest: not found | aistudio.google.com/docs/rate-limits, /docs/deprecations |
| Cloudflare Workers AI | 10,000 neurons a day | 00:00 UTC | llama-3.1-8b-instruct-fp8 has a price row but is missing in the catalogue: watch it. No date found | developers.cloudflare.com/workers-ai/platform/pricing/, /workers-ai/models/ |
| OpenRouter, models with ":free" | 20 a minute and 50 a day; 1,000 a day after 10 bought credits | UTC day | not found | openrouter.ai/docs/api-reference/limits |
| GitHub Models | closed | - | fully closed since 30 July 2026: leave the switch OFF | docs.github.com/en/github-models |

Good to know: on the free plan Google may use what we send to improve its products (aistudio.google.com/docs/pricing). So no private fact may be in a question;
the router removes keys and addresses before it asks.

## What the robot does when ...

| When | How it is noticed | What happens |
|---|---|---|
| a model is stopped | error words of the company: 404, 410, model_not_found, model_decommissioned, Cloudflare 5007, 5028 (new) and 3042 | same question goes to the next model; the stopped one goes last the same day |
| a stopped model needs a successor | the company's own list of models is read that day, else once a week (Groq, Gemini) | at most two new names sit 12 entrance tasks; 65 of 100 right, then they may work |
| a model answers nonsense or far too long | a wrong exam answer is asked again at once; four wrong in a row | it gets no work; one new try a day |
| a model is slow | time limit, three failures close it for five minutes | next company |
| the daily limit is used up | quota words of the company | rest until its limit starts again |
| a company closes | every model fails | the others work; the exam stops when only one company is left |
| fewer than two companies answered today | gate B2 | one line in the evening card |

Not checked: Cloudflare and OpenRouter lists of models are not read by the robot; a new model there needs a new setting.
The exam is OFF until the owner sends `/cube exam on`.

## Rehearsal with stand-ins (python3 -m tools.brain_rehearsal, 8 days, trouble from day 4)

| Story | Right answers before | after |
|---|---|---|
| calm | 80 % | 82 % |
| model disappears | 86 % | 86 % |
| model gets slow | 90 % | 90 % |
| nonsense | 1 % | 83 % |
| too long | 0 % | 83 % |
| two companies close | 34 % | 34 % (the last company has 40 questions a day) |

The stand-ins' quality is made up; only the reaction of the robot is measured. Marks of the real models: not checked, they need real answers.
