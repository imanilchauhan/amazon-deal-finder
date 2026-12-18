from datetime import datetime, timedelta, timezone

import pytest

from deal_finder.captions import build_facebook_post, build_instagram_post, build_tweet
from deal_finder.models import parse_coupon
from deal_finder.post_queue import doc_to_deal
from deal_finder.promo import promo_fields
from deal_finder.scraper import normalize_product
from tests.conftest import make_deal


@pytest.mark.parametrize("text,want", [
    ("Apply ₹50 coupon", "₹50"),
    ("Save 5% with coupon", "5%"),
    ("Apply ₹1,200 coupon Terms", "₹1,200"),
    ("Apply 10 % coupon", "10%"),
    ("Save extra with bank offers", ""),
    ("", ""),
    (None, ""),
])
def test_parse_coupon(text, want):
    assert parse_coupon(text) == want


def raw(coupon=None):
    return {"title": "XYXX Quilted Puffer Jacket For Men", "price_text": "₹3,999", "mrp_text": "₹5,999",
            "image": "https://m.media-amazon.com/images/I/a.jpg", "coupon_text": coupon}


def test_scraper_keeps_coupon_and_clears_it_when_gone():
    kw = dict(asin="B0HRK7NGPV", marketplace="in", domain="www.amazon.in", currency="INR",
              tag="cartcrush004-21", min_discount_pct=20)
    with_c = normalize_product(raw("Apply ₹200 coupon"), **kw)
    assert with_c.coupon == "₹200" and with_c.to_dict()["coupon"] == "₹200"
    without = normalize_product(raw(), **kw)
    assert without.to_dict()["coupon"] == ""          # written empty, so an old coupon is cleared
    assert "promo_code" not in without.to_dict()      # promo codes are never written by the scraper


def doc(**extra):
    d = make_deal("B0HRK7NGPV", title="XYXX Quilted Puffer Jacket For Men")
    return {**d.to_dict(), "asin": d.asin, **extra}


def test_captions_show_coupon_and_live_promo_code():
    deal = doc_to_deal(doc(coupon="₹200", promo_code="WINTER15", promo_text="15% off jackets",
                           promo_until=datetime.now(timezone.utc) + timedelta(days=2)))
    for text in (build_facebook_post(deal), build_instagram_post(deal)):
        assert "Extra ₹200 off with the coupon" in text
        assert "Use code WINTER15: 15% off jackets" in text
    tweet = build_tweet(deal)
    assert "+₹200 coupon" in tweet and "Code WINTER15" in tweet


def test_expired_promo_code_is_not_posted():
    deal = doc_to_deal(doc(promo_code="OLD10", promo_until=datetime.now(timezone.utc) - timedelta(hours=1)))
    assert deal.promo_code == "" and "OLD10" not in build_instagram_post(deal)


def test_promo_fields_validate():
    f = promo_fields("winter15", "15% off", "2026-12-25")
    assert f["promo_code"] == "WINTER15"
    assert f["promo_until"] == datetime(2026, 12, 25, 18, 30, tzinfo=timezone.utc)  # end of 25 Dec IST
    with pytest.raises(ValueError):
        promo_fields("bad code!", "", None)
