from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    region: str
    batch_size: int


def parse_batch_size(value):
    size = int(value)
    if size < 1:
        raise ValueError("batch size must be at least 1")
    return size


def load_settings(environ):
    try:
        batch_size = parse_batch_size(environ.get("BATCH_SIZE", "100"))
    except ValueError:
        # A bad value must not stop the nightly import, so use the default.
        batch_size = 100
    return Settings(region=environ.get("REGION", "ca-central-1"), batch_size=batch_size)
