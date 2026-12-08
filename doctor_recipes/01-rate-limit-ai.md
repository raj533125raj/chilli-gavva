id: rate-limit-ai
class: rate_limit
match: 429, rate limit, too many requests, rpm, tpm
auto: cool_ai,backoff_task

# 01. Rate Limit Ai

An AI provider said 'too many requests' for this minute.

1. Rest the busy provider for a while (Groq 30 min, Gemini 15 min); the router uses the next free one.
2. Put the task back in the queue; it runs again on a later run.
3. If every provider is resting, the rules writer keeps drafts moving.
