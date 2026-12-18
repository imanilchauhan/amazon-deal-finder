import pytest

from deal_finder import creators_api as ca
from deal_finder.scraper import normalize_product, prefetch_from_api


class Resp:
    def __init__(self, status, body=None, text=""):
        self.status_code, self._body, self.text = status, body or {}, text

    def json(self):
        return self._body


class FakeHttp:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def post(self, url, json=None, headers=None, timeout=None):
        self.calls.append((url, json, headers))
        return self.replies.pop(0)


def item(asin, price=749.0, basis=4999.0):
    return {
        "asin": asin,
        "detailPageURL": f"https://www.amazon.in/dp/{asin}?tag=cartcrush004-21",
        "itemInfo": {"title": {"displayValue": "Lymio Jacket for men"},
                     "byLineInfo": {"brand": {"displayValue": "Lymio"}}},
        "images": {"primary": {"large": {"url": "https://m.media-amazon.com/images/I/a.jpg"}},
                   "variants": [{"large": {"url": "https://m.media-amazon.com/images/I/b.jpg"}}]},
        "offersV2": {"listings": [{"price": {"money": {"amount": price, "currency": "INR"},
                                             "savingBasis": {"money": {"amount": basis}}}}]},
    }


TOKEN = Resp(200, {"access_token": "tok", "expires_in": 3600})


def make(replies, version="3.2"):
    http = FakeHttp(replies)
    t = [0.0]
    api = ca.CreatorsApi("id", "secret", partner_tag="cartcrush004-21", version=version,
                         session=http, clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s))
    return api, http


def test_item_to_raw_reads_offers_v2():
    raw = ca.item_to_raw(item("B0X"))
    assert raw["title"] == "Lymio Jacket for men"
    assert raw["price_text"] == "749.00" and raw["mrp_text"] == "4999.00"
    assert raw["images"] == ["https://m.media-amazon.com/images/I/a.jpg", "https://m.media-amazon.com/images/I/b.jpg"]
    assert raw["brand"] == "Lymio"


def test_item_to_raw_pascal_case_and_savings_only():
    it = {"ASIN": "B1", "ItemInfo": {"Title": {"DisplayValue": "T"}},
          "OffersV2": {"Listings": [{"Price": {"Money": {"Amount": 500}, "Savings": {"Money": {"Amount": 250}}}}]}}
    raw = ca.item_to_raw(it)
    assert raw["price_text"] == "500.00" and raw["mrp_text"] == "750.00"


def test_no_offer_means_no_price():
    raw = ca.item_to_raw({"asin": "B1", "itemInfo": {"title": {"displayValue": "T"}}})
    assert raw["price_text"] == "" and raw["mrp_text"] == ""


def test_get_items_batches_and_sends_headers():
    asins = [f"B{i:09d}" for i in range(12)]
    api, http = make([TOKEN,
                      Resp(200, {"itemsResult": {"items": [item(a) for a in asins[:10]]}}),
                      Resp(200, {"itemsResult": {"items": [item(a) for a in asins[10:]]}})])
    got = api.get_items(asins)
    assert len(got) == 12
    assert http.calls[0][0] == "https://api.amazon.co.uk/auth/o2/token"
    assert http.calls[0][1]["scope"] == "creatorsapi::default"
    url, body, headers = http.calls[1]
    assert url.endswith("/catalog/v1/getItems")
    assert body["itemIds"] == asins[:10] and body["partnerTag"] == "cartcrush004-21"
    assert headers["x-marketplace"] == "www.amazon.in" and headers["Authorization"] == "Bearer tok"
    assert len(http.calls) == 3  # token fetched once


def test_version_picks_token_endpoint():
    api, http = make([TOKEN, Resp(200, {"itemsResult": {"items": []}})], version="3.3")
    api.get_items(["B1"])
    assert http.calls[0][0] == "https://api.amazon.co.jp/auth/o2/token"


def test_denied_turns_client_off():
    api, _ = make([TOKEN, Resp(403, text="not eligible")])
    with pytest.raises(ca.CreatorsApiDenied):
        api.get_items(["B1"])
    assert api.enabled is False


def test_prefetch_falls_back_to_pages_on_denial():
    api, _ = make([TOKEN, Resp(403, text="not eligible")])
    assert prefetch_from_api(api, ["B1"]) == {}
    assert prefetch_from_api(None, ["B1"]) == {}


def test_partial_results_kept_when_later_batch_throttled():
    asins = [f"B{i:09d}" for i in range(12)]
    api, _ = make([TOKEN, Resp(200, {"itemsResult": {"items": [item(a) for a in asins[:10]]}}),
                   Resp(429), Resp(429), Resp(429)])
    assert len(api.get_items(asins)) == 10


def test_429_retries():
    api, http = make([TOKEN, Resp(429), Resp(200, {"itemsResult": {"items": [item("B1")]}})])
    assert "B1" in api.get_items(["B1"])


def test_expired_token_refetched_once():
    api, http = make([TOKEN, Resp(401), TOKEN, Resp(200, {"itemsResult": {"items": [item("B1")]}})])
    assert "B1" in api.get_items(["B1"])


def test_api_raw_becomes_valid_deal():
    raw = ca.item_to_raw(item("B0HB46WX9V"))
    deal = normalize_product(raw, asin="B0HB46WX9V", marketplace="in", domain="www.amazon.in",
                             currency="INR", tag="cartcrush004-21", min_discount_pct=20)
    assert deal and deal.price == 749.0 and deal.original_price == 4999.0 and deal.discount_pct == 85
    assert len(deal.images) == 2


def test_from_env(monkeypatch):
    monkeypatch.delenv("AMAZON_CREATORS_CLIENT_ID", raising=False)
    assert ca.CreatorsApi.from_env("t", "www.amazon.in") is None
    monkeypatch.setenv("AMAZON_CREATORS_CLIENT_ID", "id")
    monkeypatch.setenv("AMAZON_CREATORS_CLIENT_SECRET", "s")
    monkeypatch.setenv("AMAZON_CREATORS_VERSION", "3.3")
    api = ca.CreatorsApi.from_env("t", "www.amazon.in")
    assert api and api.version == "3.3"
    monkeypatch.setenv("CREATORS_API", "off")
    assert ca.CreatorsApi.from_env("t", "www.amazon.in") is None
