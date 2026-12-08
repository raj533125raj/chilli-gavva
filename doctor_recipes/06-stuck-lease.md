id: stuck-lease
class: stuck
match: stuck, lease, running too long, stuckwork
auto: clear_leases

# 06. Stuck Lease

A task or build was left 'running' after a stop or crash.

1. Send tasks running for 10+ minutes back to the queue (attempts are kept).
2. Free build leases that are already past their time.
3. Nothing is deleted.
