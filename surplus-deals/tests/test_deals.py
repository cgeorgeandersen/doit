from datetime import datetime, timedelta, timezone

from surplus_deals import collect
from surplus_deals.models import Listing
from surplus_deals.score import judge, rank
from surplus_deals.sources import gsa
from surplus_deals.value import estimate

NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)


def item(title="Office desk", hours=5, **kw):
    return Listing("Test", title, title, "https://x.test", NOW + timedelta(hours=hours), **kw)


def test_vehicle_value_falls_with_age_and_needs_a_year():
    new, old = estimate("2022 Ford F-150", this_year=2026), estimate("2008 Ford F-150", this_year=2026)
    assert new.low > old.low > 0
    assert estimate("Ford F-150") is None


def test_parts_and_accessories_are_not_valued_as_the_whole_thing():
    assert estimate("Seats for 2018 Ford F-150", this_year=2026) is None
    assert estimate("Forklift attachment, 6 ft") is None
    assert estimate("WHIRLPOOL SIDE-BY-SIDE REFRIGERATOR") is None
    assert estimate("Mystery pallet") is None


def test_damage_in_the_description_cuts_the_value():
    working = estimate("Forklift", "The battery is inoperable. Horn does not work.")
    assert not working.damaged
    for text in ("The vehicle does not run well", "The item is in salvage condition.", "Operating condition is unknown."):
        assert estimate("Forklift", text).high < working.low, text


def test_damage_in_real_titles():
    for title in ("2018 DODGE GRAND CARAVAN - TRANSMISSION NEEDS REPLACED", "2019 RAM 1500 -  ENGINE NEEDS TO BE REPLACED",
                  "2024 NISSAN FRONTIER -  FRONT END DAMAGE", "2016 FORD EXPLORER -  TRANSMISSION REPAIRS NEEDED"):
        assert estimate(title, this_year=2026).damaged, title
    assert not estimate("2019 RAM 1500 -  BATTERY INOPERABLE", this_year=2026).damaged
    assert not estimate("2016 DODGE DURANGO - ENGINE WARNING LIGHT IS ON", this_year=2026).damaged


def test_cost_is_the_next_bid():
    assert item(current_bid=100, next_bid=110).cost_now == 110


def test_tags():
    assert judge(item(bidders=0), NOW).tags == ["no-bids"]
    assert judge(item(bidders=2), NOW).tags == ["few-bidders"]
    assert judge(item("Forklift", bidders=30, current_bid=500), NOW).tags == ["far-below"]
    assert judge(item(bidders=30), NOW) is None
    assert judge(item(), NOW) is None  # unknown activity is not "no bids"
    assert judge(item(bidders=0, hours=-1), NOW) is None


def test_ranking_prefers_value_then_time():
    lift = lambda **kw: item("Forklift", bidders=0, current_bid=200, **kw)
    deals = rank([item(bidders=0), lift(hours=100), lift(hours=2)], NOW)
    assert deals[0].listing.ends_at == NOW + timedelta(hours=2)
    assert deals[-1].listing.title == "Office desk"


ROW = {"saleNo": "A1", "lotNo": "007", "itemName": " LATHE ", "aucEndDt": "2026-12-31", "biddersCount": None,
       "highBidAmount": None, "aucIncrement": 25.0, "propertyCity": "WACO", "propertyState": "TX", "reserve": True,
       "auctionStatus": "Active", "itemDescURL": "https://x.test/1", "imageURL": None,
       "lotInfo": "<p>Good&nbsp;<b>lathe</b></p>"}


def test_gsa_row():
    got = gsa.parse(ROW)
    assert (got.id, got.title, got.bidders, got.cost_now, got.city) == ("A1-007", "LATHE", 0, 25, "Waco")
    assert got.description == "Good lathe"
    assert got.ends_at == datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    assert got.could_end == datetime(2026, 12, 31, 5, tzinfo=timezone.utc)


def test_gsa_leaves_out_lots_that_have_not_opened(monkeypatch):
    monkeypatch.setattr(gsa, "get_json", lambda url: {"Results": [ROW, {**ROW, "auctionStatus": "Preview"}]})
    assert len(gsa.fetch()) == 1


class Broken:
    NAME = "Test"

    @staticmethod
    def fetch():
        raise OSError("down")


class Working(Broken):
    @staticmethod
    def fetch():
        return [item("</script><script>alert(1)</script>", bidders=0)]


def test_a_failed_update_keeps_the_last_listings_and_says_so(tmp_path):
    path = tmp_path / "d" / "listings.json"
    first = collect.refresh(path, [Working])
    after = collect.refresh(path, [Broken])
    assert not first["problems"] and "couldn't be updated (down)" in after["problems"][0]
    assert after["listings"] == collect.load(path)["listings"] == first["listings"]


def test_listing_text_cannot_break_out_of_the_page():
    html = collect.render({**collect.EMPTY, "listings": Working.fetch()}, live=False, now=NOW)
    assert "<script>alert(1)" not in html and "alert(1)" in html
