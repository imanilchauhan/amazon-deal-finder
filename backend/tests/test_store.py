from datetime import timedelta

import pytest

from deal_finder.store import DealStore, StoreError, needs_post
from tests.conftest import NOW, make_deal


@pytest.fixture
def clock():
    state = {"now": NOW}
    return state


@pytest.fixture
def store(fake_db, clock):
    return DealStore(fake_db, clock=lambda: clock["now"])


def test_insert_new_deal(store, fake_db):
    [res] = store.upsert_deals([make_deal()])
    assert res.status == "new"
    doc = fake_db.data["deals"]["B0TESTASIN"]
    assert doc["active"] is True and doc["posted"] == {}
    assert doc["first_seen_at"] == NOW and doc["updated_at"] == NOW
    assert doc["url"].endswith("?tag=mytag-21")


def test_dedupe_same_deal_is_unchanged_and_keeps_first_seen(store, fake_db, clock):
    store.upsert_deals([make_deal()])
    clock["now"] = NOW + timedelta(hours=4)
    [res] = store.upsert_deals([make_deal()])
    assert res.status == "unchanged"
    assert len(fake_db.data["deals"]) == 1
    doc = fake_db.data["deals"]["B0TESTASIN"]
    assert doc["first_seen_at"] == NOW
    assert doc["updated_at"] == NOW + timedelta(hours=4)


def test_price_drop_is_updated_and_flagged(store, fake_db):
    store.upsert_deals([make_deal(price=1299)])
    [res] = store.upsert_deals([make_deal(price=999)])
    assert res.status == "updated"
    assert fake_db.data["deals"]["B0TESTASIN"]["price"] == 999
    assert "last_drop_at" in fake_db.data["deals"]["B0TESTASIN"]


def test_mark_posted_merges_per_platform(store, fake_db, deal):
    store.upsert_deals([deal])
    store.mark_posted(deal, "x", "111")
    store.mark_posted(deal, "instagram", "222")
    posted = fake_db.data["deals"][deal.asin]["posted"]
    assert posted["x"]["id"] == "111" and posted["instagram"]["id"] == "222"
    assert posted["x"]["price"] == deal.price
    with pytest.raises(ValueError):
        store.mark_posted(deal, "myspace", "1")


def test_social_mapping(store, fake_db, deal):
    store.map_social_post("ig_media", "17890000", deal)
    m = fake_db.data["ig_media"]["17890000"]
    assert m["asin"] == deal.asin and m["url"] == deal.url


def test_deactivate_stale(store, fake_db, clock):
    store.upsert_deals([make_deal(asin="B0OLDXXXXX")])
    clock["now"] = NOW + timedelta(hours=30)
    store.upsert_deals([make_deal(asin="B0NEWXXXXX")])
    assert store.deactivate_stale(24) == 1
    assert fake_db.data["deals"]["B0OLDXXXXX"]["active"] is False
    assert fake_db.data["deals"]["B0NEWXXXXX"]["active"] is True


def test_read_failure_raises_store_error(store, fake_db):
    fake_db.fail_reads = True
    with pytest.raises(StoreError, match="read failed"):
        store.upsert_deals([make_deal()])


def test_write_failure_raises_store_error(store, fake_db):
    fake_db.fail_writes = True
    with pytest.raises(StoreError, match="write failed"):
        store.upsert_deals([make_deal()])


def test_empty_input_does_nothing(store, fake_db):
    assert store.upsert_deals([]) == []
    assert fake_db.writes == 0


@pytest.mark.parametrize(
    "posted,price,hours_ago,expected",
    [
        (None, 1000, 0, True),                       # never posted
        ({"price": 1000}, 1000, 0, True),            # malformed state (no "at") -> post
        ({"price": 1000}, 1000, 48, False),          # same price, already posted
        ({"price": 1000}, 900, 2, False),            # dropped but posted too recently
        ({"price": 1000}, 960, 120, False),          # only 4% lower
        ({"price": 1000}, 900, 48, False),           # 10% lower but within 4 days
        ({"price": 1000}, 900, 120, True),           # 10% lower and >4 days
    ],
)
def test_needs_post(posted, price, hours_ago, expected):
    if posted and hours_ago:
        posted = {**posted, "at": NOW - timedelta(hours=hours_ago)}
    doc = {"price": price, "posted": {"x": posted} if posted else {}}
    assert needs_post(doc, "x", NOW) is expected


def test_x_status_starts_unposted_and_flips_when_posted(store, fake_db, deal):
    store.upsert_deals([deal])
    assert fake_db.data["deals"][deal.asin]["x_status"] == "unposted"
    store.mark_posted(deal, "x", "111")
    assert fake_db.data["deals"][deal.asin]["x_status"] == "posted"
    store.upsert_deals([deal])  # a later scrape must not reset it
    assert fake_db.data["deals"][deal.asin]["x_status"] == "posted"


def test_x_status_backfilled_for_old_docs(store, fake_db, deal):
    store.upsert_deals([deal])
    del fake_db.data["deals"][deal.asin]["x_status"]
    store.upsert_deals([deal])
    assert fake_db.data["deals"][deal.asin]["x_status"] == "unposted"


def test_manual_products_also_hide_after_24_hours(store, fake_db, clock, deal):
    store.upsert_deals([deal])
    fake_db.data["deals"][deal.asin]["source"] = "manual"
    clock["now"] = NOW + timedelta(hours=20)
    assert store.deactivate_stale(24) == 0
    clock["now"] = NOW + timedelta(hours=25)
    assert store.deactivate_stale(24) == 1


def test_trending_products_are_tagged_and_refreshed_oldest_first(store, fake_db, clock, deal):
    from datetime import timedelta

    from tests.conftest import make_deal
    other = make_deal("B0OTHER000", title="Philips Air Fryer HD9200")
    store.upsert_deals([deal, other])
    assert store.mark_trending([deal.asin]) == 1
    doc = fake_db.data["deals"][deal.asin]
    assert doc["source"] == "trending" and "trending_at" in doc

    clock["now"] = NOW + timedelta(hours=20)
    assert store.trending_to_refresh(15) == [deal.asin]   # old enough, and only trending ones
    assert store.trending_to_refresh(0) == []
    assert store.deactivate_stale(24) == 0
    clock["now"] = NOW + timedelta(hours=30)               # 30 h without a refresh: both go
    assert store.deactivate_stale(24) == 2



def test_collection_picks_refresh_never_checked_first_then_oldest(store, fake_db, clock):
    fake_db.data["collections"] = {
        "winter-essentials": {"asins": ["B0AAAAAAAA", "B0TESTASIN"]},
        "gifts-for-her": {"asins": ["B0TESTASIN", "B0BBBBBBBB"]},
        "empty": {"asins": []},
    }
    store.upsert_deals([make_deal()])                       # B0TESTASIN checked at NOW
    assert store.collection_picks() == {"winter-essentials": ["B0AAAAAAAA", "B0TESTASIN"],
                                        "gifts-for-her": ["B0TESTASIN", "B0BBBBBBBB"]}
    assert store.collection_asins_to_refresh(10) == ["B0AAAAAAAA", "B0BBBBBBBB"]  # fresh one skipped
    clock["now"] = NOW + timedelta(hours=17)
    assert store.collection_asins_to_refresh(10) == ["B0AAAAAAAA", "B0BBBBBBBB", "B0TESTASIN"]
    assert store.collection_asins_to_refresh(1) == ["B0AAAAAAAA"]
    assert store.mark_collection_picks(["B0TESTASIN"]) == 1
    assert fake_db.data["deals"]["B0TESTASIN"]["collection_pick"] is True


def test_stale_checks_read_only_the_stale_deals(store, fake_db, clock):
    fresh = [make_deal(asin=f"B0FRESH{i:03d}") for i in range(40)]
    store.upsert_deals([make_deal(asin="B0OLDXXXXX")])
    clock["now"] = NOW + timedelta(hours=30)
    store.upsert_deals(fresh)
    fake_db.reads = 0
    assert store.deactivate_stale(24) == 1
    assert store.deactivated == ["B0OLDXXXXX"]
    assert fake_db.reads == 1          # not 41: fresh deals are never read
    fake_db.reads = 0
    assert store.trending_to_refresh(5) == []
    assert fake_db.reads == 0


def test_catalog_docs_reads_live_deals_and_recently_ended_ones(store, fake_db, clock):
    store.upsert_deals([make_deal(asin="B0ANCIENT0")])
    clock["now"] = NOW + timedelta(days=40)
    store.upsert_deals([make_deal(asin="B0RECENT00")])
    clock["now"] = NOW + timedelta(days=41, hours=2)
    store.upsert_deals([make_deal(asin="B0LIVE0000")])
    store.deactivate_stale(24)                       # ancient + recent go inactive
    docs = store.catalog_docs(31)
    assert set(docs) == {"B0LIVE0000", "B0RECENT00"}  # ancient ended > 31 days ago
