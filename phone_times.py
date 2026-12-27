"""phone_times.py - how long he waits: from the moment Telegram got his message to the answer. Only seconds are kept, never his words."""
import statistics
import time

DAYS, FEW = 7, 5


def _connect(db_path=None):
    import guardrails
    conn = guardrails.connect(db_path)
    conn.execute('CREATE TABLE IF NOT EXISTS phone_times(update_id INTEGER PRIMARY KEY, asked INTEGER NOT NULL, seconds REAL NOT NULL, instant INTEGER NOT NULL)')
    return conn


def record(update_id, asked, db_path=None, answered=None, instant=False):
    """One message and its first real answer ("Andindi" alone does not count). A second record of the same message changes nothing."""
    answered = time.time() if answered is None else answered
    if type(update_id) is not int or update_id <= 0 or type(asked) is not int or not 0 <= answered - asked <= 7 * 86400:
        return False
    with _connect(db_path) as conn:
        conn.execute('DELETE FROM phone_times WHERE asked < ?', (int(answered) - 21 * 86400,))
        return conn.execute('INSERT OR IGNORE INTO phone_times VALUES(?,?,?,?)', (update_id, asked, round(answered - asked, 1), int(instant))).rowcount == 1


def week(db_path=None, now=None):
    """{'count', 'middle', 'slowest', 'instant'} of the last seven days, or None with fewer than five messages."""
    end = time.time() if now is None else now.timestamp()
    with _connect(db_path) as conn:
        rows = conn.execute('SELECT seconds,instant FROM phone_times WHERE asked BETWEEN ? AND ?', (int(end) - DAYS * 86400, int(end))).fetchall()
    if len(rows) < FEW:
        return None
    seconds = [row[0] for row in rows]
    return {'count': len(rows), 'middle': statistics.median(seconds), 'slowest': max(seconds), 'instant': sum(row[1] for row in rows)}


def spoken(seconds):
    return f'{seconds:.0f} seconds' if seconds < 90 else f'{seconds / 60:.0f} nimishalu'
