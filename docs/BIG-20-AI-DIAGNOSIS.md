# Provider evidence and fixes

The saved public snapshot, checked without changing it, has a Groq success on `openai/gpt-oss-120b`, a Gemini timeout on `gemini-3.8-flash`, and no recent Cloudflare activity. The local checkout has no plaintext provider database. The earlier owner's report of Gemini failures and Groq rate limits therefore cannot establish a current invalid key or an exact historical quota. No private state was decrypted and no live key was tested.

The configured Gemini and Groq model names are current in their official model catalogs. Renaming them without evidence would not fix this incident. Code inspection found these repairable causes:

- Gemini quota violations in structured error details were discarded, turning a daily allocation failure into a generic short rate limit. Daily failures now wait for midnight Pacific time, converted to the owner's IST clock. Raw responses are not stored.
- Groq reset durations such as minutes plus seconds were ignored. Exhausted request/token headers now supply real pacing, alongside Retry-After. Existing daily attempt caps and shared request spacing remain enforced.
- Early providers could spend the entire chain deadline. Each configured provider now gets a share of the remaining time so native Cloudflare fallback gets a real request opportunity.
- A week of Cloudflare failures previously allowed only weekly probes even when every other helper was down. The normal weekly policy remains; actual fallback may reserve one recovery attempt per UTC day. The model cap and circuit breaker still apply.
- `/health` shows a separate plain reason for each configured or observed provider, with the saved retry time when known. Authentication failures give one exact GitHub secret replacement step; timeout, quota and empty answers do not ask for a new key.

The provider tests use fake HTTP responses and the actual router. They prove quota waits, daylight-saving changes, retry pacing, bounded recovery, and a successful native Cloudflare response after Groq and Gemini failures.

Sources checked during this job: [Gemini models](https://aistudio.google.com/docs/models/gemini-3.8-flash), [Gemini rate limits](https://aistudio.google.com/docs/rate-limits), [Groq models](https://console.groq.com/docs/models), [Groq rate-limit headers](https://console.groq.com/docs/rate-limits), [Cloudflare limits](https://developers.cloudflare.com/workers-ai/platform/limits/).
