id: gumroad-5xx
class: gumroad_5xx
match: gumroad 500, gumroad 502, gumroad 503, gumroad 504, gumroad unavailable
auto: backoff_task

# 09. Gumroad 5Xx

The store had a temporary problem on its side.

1. Try again on the next run (uncertain writes are read back first, never repeated).
2. No owner step unless it lasts a day.
