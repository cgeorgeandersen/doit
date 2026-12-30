"""Estimate what an item resells for, from its title and an editable price guide."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

GUIDE = Path(__file__).with_name("price_guide.json")
YEAR = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")

# Government vehicles run high miles, so the range sits below the average-use curve.
LOW_SHARE, HIGH_SHARE = 0.55, 0.90
FLOOR_SHARE = 0.04  # even a very old machine is worth something
DAMAGED_SHARE = 0.3


@dataclass(frozen=True)
class Estimate:
    name: str
    low: float
    high: float
    damaged: bool = False


@lru_cache(maxsize=1)
def _guide():
    raw = json.loads(GUIDE.read_text())
    find = lambda pattern: re.compile(pattern, re.IGNORECASE)
    return find(raw["never"]), find(raw["damaged"]), find(raw["damaged_title"]), [(find(i["match"]), i) for i in raw["items"]]


def _rounded(dollars: float) -> int:
    """Two figures at most: anything finer would pretend to know more than it does."""
    return int(float(f"{dollars:.2g}"))


def estimate(title: str, description: str = "", this_year: int | None = None) -> Estimate | None:
    """Resale range for one working item, or None when we'd only be guessing."""
    never, damaged_words, damaged_title, items = _guide()
    if never.search(title):
        return None
    item = next((i for pattern, i in items if pattern.search(title)), None)
    if item is None:
        return None
    if "new" in item:
        year = YEAR.search(title)
        if not year:
            return None
        age = max(0, (this_year or datetime.now(timezone.utc).year) - int(year.group()))
        average = item["new"] * max(FLOOR_SHARE, item["yearly"] ** age)
        low, high = average * LOW_SHARE, average * HIGH_SHARE
    else:
        low, high = item["low"], item["high"]
    damaged = bool(damaged_title.search(title) or damaged_words.search(f"{title}. {description}"))
    if damaged:
        low, high = low * DAMAGED_SHARE, high * DAMAGED_SHARE
    return Estimate(item["name"], _rounded(low), _rounded(high), damaged)
