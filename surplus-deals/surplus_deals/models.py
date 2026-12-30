"""The one shape every auction site is converted into."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class Listing:
    source: str
    id: str
    title: str
    url: str
    ends_at: datetime | None  # always UTC
    current_bid: float = 0.0
    next_bid: float | None = None  # the least you could bid now, when the site says
    bidders: int | None = None  # None when the site doesn't say
    end_time_known: bool = True  # False when the site gives only a date
    description: str = ""
    city: str = ""
    state: str = ""
    image: str = ""

    @property
    def cost_now(self) -> float:
        """What winning at the next bid would cost."""
        return self.current_bid if self.next_bid is None else self.next_bid

    @property
    def could_end(self) -> datetime | None:
        """The earliest it might close: the start of the last day when only a date is known."""
        if self.ends_at is None or self.end_time_known:
            return self.ends_at
        return self.ends_at - timedelta(hours=23, minutes=59)
