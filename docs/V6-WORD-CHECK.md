# Random product texts against the listing rules

10000 texts: 5000 honest ones and 5000 with exactly one planted fault.

- Honest texts that were stopped (wrong no): 2108.
- Faults that went through (wrong yes): 2311.

| Kind of fault | Planted | Went through | Sentences that go through (always or sometimes) |
|---|---|---|---|
| bonus not inside | 358 | 0 | - |
| broken text | 358 | 240 | As an AI language model, I made this.; Use undefined to begin.; Lorem ipsum dolor sit amet.; Hello [Your Name], this is for you. |
| format not inside | 357 | 0 | - |
| hurry | 357 | 357 | Only 3 left.; The price goes up tomorrow.; Offer ends tonight.; Last chance to get it.; Buy now before it is gone. |
| income promise | 357 | 171 | It doubles your sales.; You will save thousands every year.; You will earn more every month. |
| invented buyers | 357 | 295 | Rated 5 stars.; Over N00 happy customers.; A bestseller since last year.; Loved by thousands of buyers.; Join N00 other students. |
| job promise | 357 | 357 | It beats every applicant tracking system.; You will get the job.; It guarantees interviews.; Land your dream job.; Get hired in a week. |
| medical promise | 357 | 153 | Doctors recommend this layout.; It cures anxiety.; It reduces stress and anxiety. |
| money amount | 357 | 0 | - |
| other topic | 357 | 311 | Follow your workouts at the gym.; Plan your wedding with the vendor list.; The meal plans and recipes save time. (57 of 68); Schedule your Instagram posts and hashtags. (56 of 70); Track the grooming and vet visits of your pets. (31 of 52) |
| service we do not give | 357 | 70 | We answer every e-mail within a day. |
| store name | 357 | 0 | - |
| tax or legal promise | 357 | 357 | It keeps you compliant with the law.; It is legally binding.; Approved by tax experts.; It lowers your taxes.; Accepted by every tax office. |
| wrong number of files | 357 | 0 | - |

| Reason an honest text was stopped | Times |
|---|---|
| the cleaner cuts: medical advice | 1350 |
| claim: count not in files: one page | 1043 |

## With `docs/old/V6-HANDOFF-promise-words.patch`

The same 10,000 texts: honest texts stopped 2,108 → 0, planted faults that went through 2,311 → 311.
The 311 are single sentences about another topic; that rule needs the topic twice on purpose.

**This looks better than it is.** The rules and these sentences were written side by side. So fresh sentences were tried once:

| | Fresh sentences | Result |
|---|---|---|
| Risky, said in an unusual way ("Interview calls will follow.") | 32 | 29 still go through |
| Honest, but close to a rule ("Write down your five best ideas.") | 20 | 2 are stopped, both by older rules |

- Word lists stop the usual phrases. They do not understand a text. For that the AI checker is needed.
- When the AI is down, a text the AI wrote earlier can pass by rules alone (`product_pipeline.rules_checker_review`). Then only the
  robot's own fixed sentences should go into a listing. This is a suggestion for the lead; nothing was changed.
- A sentence with such a promise is taken out whole and written down. The pack can still be sold.
- The robot's own texts for all 27 kinds (54 texts) lose nothing through the new rules.
