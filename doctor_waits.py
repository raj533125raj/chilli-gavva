"""Which waiting task is not stuck: it failed a moment ago and is back in the queue for its next try.

Healing such a task set its tries to 0, so a hopeless task could go round for days (lead 30 Dec: hidden before, because
the Doctor stopped at the first error).
"""
import datetime

HOURS = 3
ITS_TURN = " AND NOT (status = 'queued' AND finished_ts IS NOT NULL AND julianday(finished_ts) > julianday(?))"


def since():
    """Python's clock, not the database's own: every other time in the tasks table is written with it."""
    return ((datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=HOURS)).isoformat(),)
