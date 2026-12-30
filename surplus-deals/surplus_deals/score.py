"""Decide which listings are deals, and rank them.

Score, out of 100:
  up to 40  how far the cost sits below the LOW end of the resale range
  up to 25  how many dollars that is (log scale, full marks at $10,000)
  up to 20  how few people are bidding
  up to 15  how soon it ends, because an early low bid says little about the final price
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from .models import Listing
from .value import Estimate, estimate

FEW_BIDDERS = 2
FAR_BELOW = 0.5  # cost is at most half the low estimate


@dataclass
class Deal:
    listing: Listing
    estimate: Estimate | None
    score: int
    tags: list[str]

    @property
    def margin(self) -> float | None:
        return None if self.estimate is None else self.estimate.low - self.listing.cost_now


def judge(listing: Listing, now: datetime) -> Deal | None:
    """The deal in this listing, or None if it's over or nothing stands out."""
    if listing.ends_at is None or listing.ends_at <= now:
        return None
    value = estimate(listing.title, listing.description, now.year)
    cost, bidders = listing.cost_now, listing.bidders
    tags, score = [], 0.0

    if value and cost < value.low:
        margin = value.low - cost
        discount = margin / value.low
        score += 40 * discount + 25 * min(1, math.log10(1 + margin) / 4)
        if discount >= 1 - FAR_BELOW:
            tags.append("far-below")
    if bidders == 0:
        tags.append("no-bids")
        score += 20
    elif bidders is not None and bidders <= FEW_BIDDERS:
        tags.append("few-bidders")
        score += 12
    if not tags:
        return None

    hours = max(0, (listing.could_end - now).total_seconds() / 3600)
    score += 15 / (1 + hours / 24)
    return Deal(listing, value, round(score), tags)


def rank(listings: list[Listing], now: datetime) -> list[Deal]:
    deals = [deal for item in listings if (deal := judge(item, now))]
    return sorted(deals, key=lambda d: (-d.score, d.listing.ends_at))
