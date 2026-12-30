"""GSA Auctions, through its official public API (https://open.gsa.gov/api/gsaauctions/).

The live field names differ from the published reference (`biddersCount`, not
`BiddersCount`; `reserve` is true/false), so this follows the live answer.
"""

from __future__ import annotations

import html
import os
import re
import urllib.parse
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

from ..http import get_json
from ..models import Listing

NAME = "GSA Auctions"
URL = "https://api.gsa.gov/assets/gsaauctions/v2/auctions?format=JSON"
EASTERN = ZoneInfo("America/New_York")


def plain(markup) -> str:
    text = re.sub(r"<[^>]+>", " ", str(markup or ""))
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def parse(row: dict) -> Listing:
    # Only a date is given, so a lot counts as open until that day is over in Eastern time.
    last_day = date.fromisoformat(row["aucEndDt"])
    bid = float(row["highBidAmount"] or 0)
    return Listing(
        source=NAME,
        id=f"{row['saleNo']}-{row['lotNo']}",
        title=plain(row["itemName"]) or "Untitled",
        url=row["itemDescURL"] or "https://www.gsaauctions.gov/",
        ends_at=datetime.combine(last_day, time(23, 59), EASTERN).astimezone(timezone.utc),
        end_time_known=False,
        current_bid=bid,
        next_bid=bid + float(row["aucIncrement"] or 0),
        bidders=row["biddersCount"] or 0,  # null until the first bid
        description=plain(row["lotInfo"]),
        city=(row["propertyCity"] or "").strip().title(),
        state=(row["propertyState"] or "").strip(),
        image=row["imageURL"] or "",
    )


def fetch() -> list[Listing]:
    # The key goes in the URL, not a header: the API redirects to a file on another
    # host, and Python would pass a header along to it.
    key = urllib.parse.quote(os.environ.get("GSA_API_KEY", "DEMO_KEY"))
    rows = get_json(f"{URL}&api_key={key}")["Results"]
    # "Preview" lots can't be bid on yet, so having no bids means nothing.
    return [parse(row) for row in rows if row["auctionStatus"] == "Active"]
