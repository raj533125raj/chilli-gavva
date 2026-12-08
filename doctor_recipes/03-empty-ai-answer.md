id: empty-ai-answer
class: empty_ai
match: empty answer, ai response was empty, no answer from any ai, aiunavailable
auto: backoff_task,product_fallback

# 03. Empty Ai Answer

The AI replied with nothing usable.

1. Try again on the next run.
2. For a product build: use the fixed rules spec next time (no AI needed).
3. Never invent text to fill the gap.
