# Free limits, and the warnings on the public run pages

30 December 2026.

## How near are we?

| Service | Free limit | We use | Near? | Source |
|---|---|---|---|---|
| **GitHub, size of the repository** | 10 GB is the recommended most; under 5 GB "strongly recommended" | **about 71 GB** (public answer of GitHub: 71,376,065 KB) | **far over** | docs.github.com: Repository limits; About large files |
| GitHub, minutes | none for a public repository on normal machines | about 18,000 a month (Y5-F-3) | no; a private repository would have 2,000 | docs.github.com: GitHub Actions billing |
| GitHub, cache | 10 GB a repository; not used for 7 days = gone | not checked (needs a login) | not checked | docs.github.com: Dependency caching |
| GitHub, own timer | goes off after 60 days without activity in a public repository | the robot saves every day | no | docs.github.com |
| Cloudflare, visits of the clock | 100,000 a day | 1,440 rings of its own and about 100 reports | no | developers.cloudflare.com: Workers limits |
| Cloudflare, memory reads | 100,000 a day | 7,393 (played day) | no, 7 % | developers.cloudflare.com: KV limits |
| Cloudflare, memory writes | 1,000 a day | 146 (played day) | no, 15 % | same |
| Our own AI limit | 500 calls a day | not checked (private state) | not checked | `guardrails.py` |
| Groq | the page does not say for which plan its table is | not checked | not checked | console.groq.com/docs/rate-limits |
| Gemini, OpenRouter, Pinterest, Telegram, Gumroad | not looked up | - | not checked | - |

The size of the repository is the only one that is over, and it is seven times over. GitHub writes that it may ask for a repair when a repository weighs on its machines. Chat Y1 owns the save; only the lead can make the old history smaller.

## Warnings

Read: the notes GitHub shows without a login, for 36 jobs in about 30 runs between 21 October and 29 December. The full logs need a login, so "the 30 most frequent" could not be counted; there were only two kinds of warning.

| Warning | Harmless? | Done |
|---|---|---|
| "Node.js 20 is deprecated" for older actions | yes today: GitHub runs them on Node 24 by itself | newer pinned versions in all my workflows; the last ones (`nightly-tests.yml`, `preflight.yml`) are in `docs/Y5-HANDOFF-y2.patch` |
| "ubuntu-latest will migrate to Ubuntu 26 beginning October 19, 2026" | no: the machine changes without a change of ours | `publish.yml` was the last one with `ubuntu-latest`; now `ubuntu-24.04` like all others |

## An AI model that is gone

Groq switched off `llama-3.1-8b-instant` and `llama-3.3-70b-versatile` on 16 August 2026 for free and developer use (console.groq.com/docs/deprecations). The robot's normal way (`llm_router.py`) already uses the new ones. The old way in `engine.py` line 177 still asks for the first one: that call can only fail, and then a ready-made sentence is taken. For chat Y4: use `openai/gpt-oss-20b` there, or take the old way out.
