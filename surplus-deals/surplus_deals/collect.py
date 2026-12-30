"""Fetch every site, keep the listings on disk, and turn them into the page."""

from __future__ import annotations

import json
from dataclasses import asdict, fields
from datetime import datetime, timezone
from pathlib import Path

from .models import Listing
from .score import rank
from .sources import gsa

SOURCES = (gsa,)
PAGE = Path(__file__).with_name("page.html")
EMPTY = {"fetched_at": None, "problems": [], "listings": []}


def load(path: Path) -> dict:
    if not path.exists():
        return dict(EMPTY)
    saved = json.loads(path.read_text())
    known = {f.name for f in fields(Listing)}
    for row in saved["listings"]:
        row["ends_at"] = datetime.fromisoformat(row["ends_at"]) if row["ends_at"] else None
    saved["listings"] = [Listing(**{k: v for k, v in row.items() if k in known}) for row in saved["listings"]]
    return saved


def refresh(path: Path, sources=SOURCES) -> dict:
    """Get new listings. If one site fails, its last listings stay and the page says so."""
    before, listings, problems = load(path), [], []
    for source in sources:
        try:
            found = source.fetch()
            if not found:
                raise ValueError("no listings came back")
            listings += found
        except Exception as error:  # one site breaking must not hide the other
            old = [item for item in before["listings"] if item.source == source.NAME]
            listings += old
            problems.append(f"{source.NAME} couldn't be updated ({error})." + (" Showing older listings." if old else ""))
    result = {"fetched_at": datetime.now(timezone.utc).isoformat(), "problems": problems, "listings": listings}
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps({**result, "listings": [asdict(item) for item in listings]}, default=lambda d: d.isoformat()))
    temporary.replace(path)
    return result


def render(snapshot: dict, *, live: bool, now: datetime | None = None) -> str:
    deals = []
    for deal in rank(snapshot["listings"], now or datetime.now(timezone.utc)):
        row = asdict(deal.listing)
        row.pop("description")
        row.update(ends_at=deal.listing.ends_at.isoformat(), could_end=deal.listing.could_end.isoformat(), cost=deal.listing.cost_now, score=deal.score,
                   tags=deal.tags, value=deal.estimate and asdict(deal.estimate))
        deals.append(row)
    data = {"live": live, "fetched_at": snapshot["fetched_at"], "problems": snapshot["problems"],
            "checked": len(snapshot["listings"]), "deals": deals}
    # Listing text is written by strangers: "<" is escaped so it can't close the script tag.
    return PAGE.read_text().replace("__DATA__", json.dumps(data).replace("<", "\\u003c"))
