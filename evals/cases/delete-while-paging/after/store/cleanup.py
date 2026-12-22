import logging
from datetime import datetime, timedelta, timezone

from store.db import connection
from store.files import delete_upload

log = logging.getLogger(__name__)
PAGE = 500


def delete_old_sessions(days=30):
    """Deletes sessions nobody has used for `days` days, with their uploaded files."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    offset = deleted = 0
    with connection() as db:
        while True:
            rows = db.execute(
                "SELECT id, upload_key FROM sessions WHERE last_seen < %s ORDER BY id LIMIT %s OFFSET %s",
                (cutoff, PAGE, offset),
            ).fetchall()
            if not rows:
                break
            for session_id, upload_key in rows:
                if upload_key:
                    delete_upload(upload_key)
                db.execute("DELETE FROM sessions WHERE id = %s", (session_id,))
            db.commit()
            deleted += len(rows)
            offset += PAGE
    log.info("Deleted %d old sessions", deleted)
    return deleted
