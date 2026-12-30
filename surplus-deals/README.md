# Surplus Deals

A page of government surplus auctions that end soon and have no bids, one or two bidders, or a price far below what the item resells for.

Covers **GSA Auctions** through its official API. **GovDeals isn't included**; see [below](#govdeals).

## Run it

Needs Python 3.11 or newer and nothing else. (On Windows, also run `pip install tzdata`.)

```bash
cd surplus-deals
python3 -m surplus_deals
```

It gets the latest listings and opens the page at http://localhost:8642. **Get latest** on the page updates them. `--save deals.html` writes the page to a file instead, and `--no-fetch` reuses the last listings.

It uses GSA's shared `DEMO_KEY`, which allows only a few calls an hour. For more, get a free key at https://api.data.gov/signup/ and set it as `GSA_API_KEY`.

## How a deal is scored

| Points | For |
| --- | --- |
| up to 40 | how far the next bid is below the **low** end of the resale range |
| up to 25 | how many dollars that is, on a log scale, so a $5 chair at 95% off doesn't beat a truck |
| up to 20 | few bidders: 20 for none, 12 for one or two |
| up to 15 | ending soon, because an early low bid says little about the final price |

"Far below resale value" means the next bid is at most half the low estimate.

## Where resale values come from

`surplus_deals/price_guide.json`: a short list of patterns and rough prices, written by hand and not taken from sales data. Edit it to match what you know. Vehicles lose a fixed share of their price each year and need a model year in the title. Damaged or untested items count for 30%. Anything not on the list gets no value and can only appear for having few bidders. Each card links to eBay's sold prices so you can check.

## What the data can't tell you

- **The closing time.** The API gives only the day. A lot stays on the page until the end of that day, unless an update shows it has closed.
- **The reserve.** The API marks every lot the same way, so the page can't show whether a reserve has been met.
- Lots marked "Preview" can't be bid on yet and are left out.

## GovDeals

Its website refuses automated browsers, and pages fetched without one contain no listings. Third-party scrapers use an internal API with keys taken from the site's code; this project doesn't. To add it with permission, write `surplus_deals/sources/govdeals.py` with a `NAME` and a `fetch()` that returns `Listing`s, and add it to `SOURCES` in `collect.py`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```
