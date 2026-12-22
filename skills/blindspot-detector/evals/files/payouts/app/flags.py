"""Feature flags, read from config/flags.yaml."""

import os

import yaml

_PATH = os.path.join(os.path.dirname(__file__), "..", "config", "flags.yaml")

with open(_PATH) as handle:
    _FLAGS = yaml.safe_load(handle) or {}


def is_enabled(name):
    return bool(_FLAGS.get(name, {}).get("enabled", False))
