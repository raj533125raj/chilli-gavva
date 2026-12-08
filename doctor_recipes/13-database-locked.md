id: database-locked
class: db_locked
match: database is locked, db locked
auto: backoff_task

# 13. Database Locked

Two writers wanted the private database at the same moment.

1. Wait and retry later; the other writer finishes first.
2. Never delete the lock or the database file.
