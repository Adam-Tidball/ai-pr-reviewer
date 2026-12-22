import logging
import re
from dataclasses import dataclass

log = logging.getLogger(__name__)
DEFAULT_BATCH_SIZE = 100
MAX_BATCH_SIZE = 1000


@dataclass(frozen=True)
class Settings:
    region: str
    batch_size: int


def parse_batch_size(value):
    """Returns a usable batch size. Bad values become the default, and large ones the maximum."""
    if not re.fullmatch(r"[1-9][0-9]{0,8}", value):
        log.warning("Ignoring BATCH_SIZE=%r", value)
        return DEFAULT_BATCH_SIZE
    return min(int(value), MAX_BATCH_SIZE)


def load_settings(environ):
    try:
        batch_size = parse_batch_size(environ.get("BATCH_SIZE", str(DEFAULT_BATCH_SIZE)))
    except ValueError:
        # A bad value must not stop the nightly import, so use the default.
        batch_size = DEFAULT_BATCH_SIZE
    return Settings(region=environ.get("REGION", "ca-central-1"), batch_size=batch_size)
