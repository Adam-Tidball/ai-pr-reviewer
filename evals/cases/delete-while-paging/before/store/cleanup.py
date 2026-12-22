from datetime import datetime, timedelta, timezone

from store.db import connection


def delete_old_sessions(days=30):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    with connection() as db:
        db.execute("DELETE FROM sessions WHERE last_seen < %s", (cutoff,))
