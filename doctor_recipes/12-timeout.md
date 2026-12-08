id: timeout
class: timeout
match: timeout, timed out, 504, gateway timeout
auto: backoff_task

# 12. Timeout

A network call took too long.

1. Retry on a later run.
2. If one provider keeps timing out, the router rests it.
