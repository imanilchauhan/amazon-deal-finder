from datetime import datetime, timedelta, timezone

from deal_finder.picker import (LogEntry, blocked, family_key, is_winter_item, merge_logs, rank, score,
                                theme)

WHEN = datetime(2026, 11, 23, 4, 30, tzinfo=timezone.utc)


def d(asin, title, *, brand="", dept="fashion", cat="clothing", pct=60, price=999, gender=None, source=None):
    return {"asin": asin, "title": title, "brand": brand, "department": dept, "category": cat,
            "discount_pct": pct, "price": price, "gender": gender, "source": source}


def logged(doc, hours_ago):
    return LogEntry.from_doc(doc, WHEN - timedelta(hours=hours_ago))


def test_colour_and_size_variants_share_a_family():
    a = family_key("HRX Kyoto Medium Size Peach Polypropylene Hard Shell Suitcase", "HRX")
    b = family_key("HRX Kyoto Medium Size White Polypropylene Hard Shell Suitcase", "HRX")
    c = family_key("HRX Zanzibar Cabin Size Haileys Black Polypropylene Hard Shell", "HRX")
    assert a == b and a != c


def test_weak_discounts_variants_and_same_brand_are_blocked():
    shoe = d("B1", "Red Tape Sports Shoes for Men in White Blue", brand="Red", cat="footwear")
    assert blocked(d("B0", "Comfort Fabric Conditioner 2 L", pct=2), [], WHEN) == "weak discount"
    variant = d("B2", "Red Tape Sports Shoes for Men in Sea Green", brand="Red", cat="footwear")
    assert blocked(variant, [logged(shoe, 30)], WHEN) == "variant posted this week"
    other = d("B3", "Red Tape Casual Loafers Brown", brand="Red", cat="footwear")
    assert blocked(other, [logged(shoe, 5)], WHEN) == "variant posted this week" or blocked(
        other, [logged(shoe, 5)], WHEN).startswith("shoes posted")
    belt = d("B4", "Red Tape Leather Belt", brand="Red", cat="accessories")
    assert blocked(belt, [logged(shoe, 30)], WHEN) == "brand posted in the last 2 days"
    assert blocked(belt, [logged(shoe, 50)], WHEN) is None
    sandal = d("B5", "Red Tape Sandals Brown", brand="Red", cat="footwear")
    assert blocked(sandal, [logged(shoe, 72)], WHEN) == "brand posted in this category this week"
    assert blocked(sandal, [logged(shoe, 24 * 8)], WHEN) is None
    assert blocked(shoe, [logged(shoe, 5)], WHEN) is None  # own history is the queue's job


def test_winter_and_women_get_boosted_and_repeats_get_pushed_down():
    socks = d("W1", "Thermal Woollen Socks", dept="fashion", cat="accessories", pct=50)
    kurta = d("K1", "Women Rayon Kurta Set", gender="women", pct=50)
    cable = d("C1", "USB Type-C Cable", dept="mobiles-tablets", cat="mobile-accessories", pct=50)
    assert score(socks, [], WHEN) > score(cable, [], WHEN)
    assert score(kurta, [], WHEN) > score(cable, [], WHEN)
    history = [logged(d("L1", "Hard Shell Suitcase", brand="Safari", cat="bags-luggage"), 1)]
    luggage = d("L2", "Trolley Bag Large", brand="Skybags", cat="bags-luggage", pct=70)
    lamp = d("H1", "LED Table Lamp", dept="home-kitchen", cat="lighting", pct=60)
    assert rank([luggage, lamp], history, WHEN)[0][1]["asin"] == "H1"
    assert is_winter_item("Polar Fleece Single Bed Blanket") and not is_winter_item("Pressure Cooker")
    assert not is_winter_item("Microfiber Reversible Single Bed AC Comforter")


def test_theme_labels():
    assert theme(d("A", "Puffer Winter Jacket"), WHEN) == "winter"
    assert theme(d("B", "Anarkali Kurta", gender="women"), WHEN) == "her"
    assert theme(d("C", "Steel Bottle", dept="home-kitchen", cat="storage-containers", source="trending"), WHEN) == "trending"
    assert theme(d("D", "Puffer Winter Jacket"), WHEN.replace(month=6)) == ""
    assert theme(d("E", "Girls Half Saree Langa Voni 5-6 Years", gender="women"), WHEN) == ""


def test_merge_logs_dedupes_and_keeps_order():
    a = logged(d("A", "x"), 3)
    b = logged(d("B", "y"), 1)
    assert [e.asin for e in merge_logs([b, a], [a])] == ["A", "B"]


def test_a_run_spreads_slots_across_products_and_skips_weak_deals():
    from deal_finder.post_queue import run_once
    from tests.conftest import make_deal
    from tests.test_post_queue import MORNING, Poster, Store, doc

    def deal(asin, title, price, original, **extra):
        dd = doc(make_deal(asin, title=title, price=price, original=original))
        dd.update(extra)
        return dd

    pool = [
        deal("B0SHOE0001", "Red Tape Sports Shoes for Men in White Blue", 300, 2000,
             brand="Red", department="fashion", category="footwear"),
        deal("B0SHOE0002", "Red Tape Sports Shoes for Men in Sea Green", 300, 2000,
             brand="Red", department="fashion", category="footwear"),
        deal("B0SHOE0003", "Red Tape Sports Shoes for Men in Black", 300, 2000,
             brand="Red", department="fashion", category="footwear"),
        deal("B0KURTA001", "KLOSIA Women Rayon Anarkali Kurta Set", 500, 1500,
             brand="KLOSIA", department="fashion", category="clothing", gender="women"),
        deal("B0BLANKET1", "Polar Fleece Double Bed Blanket", 600, 1800,
             brand="BSB", department="home-kitchen", category="bedding-bath"),
        deal("B0WEAK0001", "Comfort Fabric Conditioner 2 L", 490, 500,
             brand="Comfort", department="home-kitchen", category="cleaning"),
    ]
    x = Poster("x")
    slots = [MORNING + timedelta(hours=h) for h in (1, 2, 3, 4)]
    out = run_once(Store(pool), {"x": x}, MORNING, slots=slots)
    picked = [a for a, _ in x.sent]
    assert len(picked) == 3 and len(out.skipped_slots) == 1   # 4th slot: only shoe variants / weak left
    assert sum(a.startswith("B0SHOE") for a in picked) == 1
    assert {"B0KURTA001", "B0BLANKET1"} <= set(picked) and "B0WEAK0001" not in picked


def test_trending_non_deal_is_posted_but_at_most_one_in_four():
    from datetime import datetime, timedelta, timezone

    from deal_finder.picker import LogEntry, blocked, is_trend_only, rank

    now = datetime(2026, 12, 4, 10, tzinfo=timezone.utc)
    trend = {"asin": "B0TREND001", "title": "Popular Steel Bottle", "brand": "Milton", "price": 349,
             "discount_pct": 0, "department": "home-kitchen", "category": "dining",
             "trend_list": "Best Sellers in Home & Kitchen", "trend_rank": 2, "trend_at": now - timedelta(hours=5)}
    weak = {**trend, "asin": "B0WEAK0001", "brand": "Other", "title": "Plain Bottle", "trend_list": "", "trend_at": None}
    old = {**trend, "asin": "B0OLD00001", "brand": "Old", "title": "Old Bottle", "trend_at": now - timedelta(days=4)}
    assert is_trend_only(trend, now)
    assert blocked(weak, [], now) == "weak discount"
    assert blocked(old, [], now) == "weak discount"  # trend tag expired
    assert blocked(trend, [], now) is None
    last = LogEntry(asin="B0X", at=now - timedelta(hours=2), brand="x", family="x|y", department="fashion",
                    category="clothing", trend_only=True)
    assert blocked(trend, [last], now) == "trending post too soon"
    deals = [LogEntry(asin=f"B0D{i}", at=now - timedelta(hours=i + 1), brand=f"b{i}", family=f"f{i}",
                      department="fashion", category="clothing") for i in range(3)]
    assert blocked(trend, [last.__class__(**{**last.__dict__, "at": now - timedelta(hours=9)})] + deals[::-1], now) is None
    assert [d["asin"] for _, d in rank([trend, weak], [], now)] == ["B0TREND001"]


def test_every_fourth_slot_goes_to_a_trending_product():
    from datetime import datetime, timedelta, timezone

    from deal_finder.picker import LogEntry, trend_slot

    now = datetime(2026, 12, 4, 10, tzinfo=timezone.utc)
    e = lambda h, tr=False: LogEntry(asin=f"B{h}", at=now - timedelta(hours=h), brand="b", family="f",
                                     department="d", category="c", trending=tr)
    assert trend_slot([], now)
    assert not trend_slot([e(3), e(2, True), e(1)], now)
    assert trend_slot([e(4, True), e(3), e(2), e(1)], now)


def test_product_types_catch_lookalikes_across_brands():
    from deal_finder.picker import product_type

    assert product_type("T2F Boys Cotton Hooded Neck Sweatshirt") == "hoodie"
    assert product_type("Lymio Hoodie for Men|Sweatshirt for Man Stylish") == "hoodie"
    assert product_type("Frendo Remote Control Drift Stunt Car 4WD") == "rc-car"
    assert product_type("VEBETO Remote Control Drift Stunt Car Toy") == "rc-car"
    assert product_type("FAMNEST RC Fighter Jet Plane for Kids") == "rc-plane"
    assert product_type("Sounce 8 Pair / 16 Pcs Controller Thumb Grips") == "thumb-grips"
    assert product_type("HRX Zanzibar Medium Size Haileys Black Polypropylene Hard Shell") == "luggage"
    assert product_type("Watch Box Organizer for Men and Women, 6 Slots") == "watch-box"
    assert product_type("LOUIS DEVIN Rose Gold Plated Mesh Chain Analog Wrist Watch") == "watch"
    assert product_type("Bajaj Majesty Room Heater") == "room-heater"
    assert product_type("Havells Instanio Water Heater 10L") == "geyser"
    assert product_type("Pampers Pants Style Diapers XL") == "diapers"
    assert product_type("Philips Air Fryer HD9200") == "kitchen-appliance"
    assert product_type("Pikkme Flip Cover Leather Finish with Card Wallet") == "phone-case"
    assert product_type("iBELL Luggage Weighing Scale, Portable, 50 KG") == "weighing-scale"
    assert product_type("Comfort Fabric Conditioner 2 L") == ""


def test_same_type_waits_three_days_and_a_category_fills_up_per_day():
    a = d("H1", "T2F Boys Cotton Hooded Neck Sweatshirt", brand="T2F")
    b = d("H2", "Lymio Hoodie for Men", brand="Lymio")
    assert blocked(b, [logged(a, 30)], WHEN) == "hoodie posted in the last 3 days"
    assert blocked(b, [logged(a, 24 * 3 + 1)], WHEN) is None
    # two clothing posts already today (India day of WHEN = 23 Nov), so a third waits
    today = [logged(d("J1", "Puffer Jacket", brand="x"), 2), logged(d("K1", "Women Kurta", brand="y"), 1)]
    assert blocked(d("S1", "Formal Shirt", brand="z"), today, WHEN) == "category full today"
    assert blocked(d("S1", "Formal Shirt", brand="z"), today[:1], WHEN) is None


def test_same_product_waits_two_weeks_unless_it_is_a_new_low():
    from deal_finder.picker import recently_on

    def posted(days, price):
        return {"price": 900, "posted": {"x": {"at": WHEN - timedelta(days=days), "price": price}}}

    assert recently_on(posted(2, 1000), "x", WHEN)          # 10% lower but only 2 days
    assert not recently_on(posted(5, 1000), "x", WHEN)      # 10% lower after 5 days: new low
    assert recently_on(posted(5, 950), "x", WHEN)           # only 5% lower
    assert not recently_on(posted(15, 900), "x", WHEN)      # two weeks on: fine at any price
    assert not recently_on({"price": 900, "posted": {}}, "x", WHEN)


def test_new_products_rank_above_recently_posted_ones():
    fresh = d("N1", "LED Table Lamp", dept="home-kitchen", cat="lighting")
    seen = {**fresh, "asin": "N2", "posted": {"x": {"at": WHEN - timedelta(days=10), "price": 900}}}
    assert score(fresh, [], WHEN) > score(seen, [], WHEN)


def test_one_post_logged_twice_counts_once():
    a = logged(d("A", "Red Tape Shoes"), 6)
    b = logged(d("A", "Red Tape Shoes"), 0)
    later = logged(d("A", "Red Tape Shoes"), -24 * 5)
    assert [e.at for e in merge_logs([a], [b])] == [b.at]
    assert len(merge_logs([a, b, later])) == 2
