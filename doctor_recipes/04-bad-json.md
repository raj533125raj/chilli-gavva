id: bad-json
class: json_parse
match: json, expecting value, decode, parse
auto: backoff_task,product_fallback

# 04. Bad Json

The AI's reply could not be read as JSON.

1. Retry later; the repair parser already fixes small slips.
2. For a product build: next try uses the rules spec.
3. Keep the bad reply out of chat and logs (only its type is saved).
