"""Static settings that don't vary between environments, from config/courier.toml."""

import tomllib
from pathlib import Path

with open(Path(__file__).parent.parent / "config" / "courier.toml", "rb") as handle:
    CONFIG = tomllib.load(handle)

POLL_INTERVAL_SECONDS = CONFIG["tracking"]["poll_interval_seconds"]
