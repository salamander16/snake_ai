# @author: sander schepers (with Mistral Large 4)
# @date: 2026-12-05
"""Snake-playing bots/controllers. All bots subclass `bots.base.Bot`.

Import concrete bots from their modules, e.g.:
    from bots.hardcoded import HardcodedBot
"""

from .base import Bot

__all__ = ["Bot"]
