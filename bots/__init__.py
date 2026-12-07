"""Snake-playing bots/controllers. All bots subclass `bots.base.Bot`.

Import concrete bots from their modules, e.g.:
    from bots.hardcoded import HardcodedBot

Or let `discover_bots()` find them all: every concrete `Bot` subclass defined
in a module of this package is returned, so tools (like the benchmark runner)
never need a hardcoded bot list — dropping a new bot file in `bots/` is enough.
"""

import importlib
import inspect
import pkgutil
import sys

from .base import Bot

__all__ = ["Bot", "discover_bots"]


def discover_bots() -> dict[str, type[Bot]]:
    """Map bot name -> Bot subclass for every bot in this package.

    Imports each module in `bots/` and collects the concrete `Bot` subclasses
    it defines (keyed by their `name`). A module that fails to import (e.g. a
    missing optional dependency) is skipped with a warning. Adding a bot =
    adding a module here; no other code needs to change.
    """
    found: dict[str, type[Bot]] = {}
    for info in pkgutil.iter_modules(__path__):
        module_name = f"{__name__}.{info.name}"
        try:
            module = importlib.import_module(module_name)
        except Exception as exc:  # keep one broken bot from hiding the others
            print(f"warning: skipping bot module {module_name}: {exc}", file=sys.stderr)
            continue
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, Bot)
                and obj is not Bot
                and obj.__module__ == module.__name__  # defined here, not imported
                and not inspect.isabstract(obj)
            ):
                if obj.name in found and found[obj.name] is not obj:
                    raise ValueError(f"duplicate bot name {obj.name!r} in {module_name}")
                found[obj.name] = obj
    return dict(sorted(found.items()))
