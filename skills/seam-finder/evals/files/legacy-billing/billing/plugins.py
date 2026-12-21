"""Discount plugins, named in settings.DISCOUNT_PLUGINS and loaded by name at run time."""

import importlib

from . import settings


def load_discount_plugins(names=None):
    plugins = []
    for name in names or settings.DISCOUNT_PLUGINS:
        module = importlib.import_module(name)
        plugins.append(getattr(module, "apply"))
    return plugins


def apply_plugins(amount_cents, customer, plugins=None):
    for plugin in plugins or load_discount_plugins():
        amount_cents = plugin(amount_cents, customer)
    return max(amount_cents, 0)
