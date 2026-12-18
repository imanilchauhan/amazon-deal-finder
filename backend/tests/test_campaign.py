from datetime import datetime, timedelta, timezone

from deal_finder.post_queue import IST, campaign_pick, is_campaign_slot, run_once, upcoming_slots
from tests.conftest import make_deal
from tests.test_post_queue import MORNING, Poster, Store, doc, ist


def at_ist(hour):
    return datetime(2026, 11, 13, hour, 0, tzinfo=IST).astimezone(timezone.utc)


def test_two_of_three_slots_are_campaign_slots():
    camp = [h for h in range(9, 23) if is_campaign_slot(at_ist(h))]
    assert camp == [10, 11, 13, 14, 16, 17, 19, 20, 22]
    assert all(is_campaign_slot(at_ist(h), every=1) for h in range(9, 23))


def jackets():
    names = ["XYXX Quilted Puffer Jacket Men", "Brazo Women Long Puffer Jacket", "Boys Hooded Winter Jacket",
             "RC Woolen Socks Men"]
    return [make_deal(f"B0CAMP{i:04d}", title=n) for i, n in enumerate(names)]


def test_campaign_pick_follows_order_and_skips_stale_and_posted():
    d = jackets()
    docs = [doc(d[0], updated=MORNING - timedelta(hours=30)),          # stale price
            doc(d[1], posted={p: {"at": MORNING - timedelta(hours=2), "price": d[1].price} for p in ("x", "facebook", "instagram")}),
            doc(d[2]), doc(d[3])]
    deal, _ = campaign_pick(docs, ["x", "facebook", "instagram"], MORNING, MORNING, set(), [])
    assert deal.asin == d[2].asin
    deal, _ = campaign_pick(docs, ["x"], MORNING, MORNING, {d[2].asin}, [])
    assert deal.asin == d[3].asin


class CampStore(Store):
    def __init__(self, docs, camp_docs, every=3):
        super().__init__(docs)
        self.camp_docs, self.every = camp_docs, every

    def campaign(self):
        return {"name": "winter", "asins": [d["asin"] for d in self.camp_docs], "every": self.every}

    def deals_by_asin(self, asins):
        return list(self.camp_docs)


def test_run_once_puts_campaign_items_in_campaign_slots():
    normal = [doc(make_deal("B0NORM0001", title="Philips Air Fryer HD9200"))]
    camp = [doc(d) for d in jackets()]
    store = CampStore(normal, camp)
    poster = Poster()
    slots = upcoming_slots(MORNING)  # 12:00..17:00 IST
    res = run_once(store, {"x": poster}, MORNING, slots=slots)
    by_slot = {ist(datetime.fromisoformat(p["slot"].replace("Z", "+00:00"))): p["asin"] for p in res.posts}
    assert by_slot["12:00"] == "B0NORM0001"            # 12 is a normal slot
    assert [by_slot[h] for h in ("13:00", "14:00", "16:00", "17:00")] == [d["asin"] for d in camp]
