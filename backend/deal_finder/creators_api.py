"""Amazon Creators API client (the successor to PA-API 5).

Product data shown on CartCrush should come from Amazon's API (Associates Operating
Agreement 11.3.2), so when credentials are set the scraper reads each product's title,
price, list price and images from GetItems instead of opening its product page.

Auth: OAuth2 client_credentials against the Login with Amazon token endpoint that matches
the credential version shown in Associates Central (3.1 NA, 3.2 EU, 3.3 FE). Credentials
work across marketplaces; the marketplace is chosen per call with the x-marketplace header.

Environment:
  AMAZON_CREATORS_CLIENT_ID, AMAZON_CREATORS_CLIENT_SECRET  (from Associates Central)
  AMAZON_CREATORS_VERSION   credential version, e.g. 3.2 (default 3.2)
  CREATORS_API              auto (default: on when credentials are set) | off

Limits: about 1 request a second and 10 items a call, so calls are spaced and batched.
Any auth or eligibility failure (401/403) turns the client off for the rest of the run and
the scraper falls back to product pages.
"""
from __future__ import annotations

import logging
import os
import time
from typing import Iterable

log = logging.getLogger(__name__)

API_BASE = "https://creatorsapi.amazon/catalog/v1"
TOKEN_ENDPOINTS = {
    "3.1": "https://api.amazon.com/auth/o2/token",
    "3.2": "https://api.amazon.co.uk/auth/o2/token",
    "3.3": "https://api.amazon.co.jp/auth/o2/token",
}
SCOPE = "creatorsapi::default"
BATCH = 10            # GetItems accepts up to 10 item ids per call
MIN_GAP_S = 1.1       # stay under 1 request per second
TOKEN_MARGIN_S = 120  # refresh the token two minutes before it expires
RESOURCES = [
    "itemInfo.title",
    "itemInfo.byLineInfo",
    "images.primary.large",
    "images.variants.large",
    "offersV2.listings.price",
    "offersV2.listings.availability",
    "offersV2.listings.dealDetails",
]


class CreatorsApiError(RuntimeError):
    pass


class CreatorsApiDenied(CreatorsApiError):
    """Credentials rejected or the account is not eligible (e.g. under 10 sales in 30 days)."""


def _get(d: object, *path: str):
    """Walk nested dicts by key, ignoring the case of each key (the docs mix camelCase and
    PascalCase across versions). Lists step into their first element."""
    cur = d
    for key in path:
        if isinstance(cur, list):
            cur = cur[0] if cur else None
        if not isinstance(cur, dict):
            return None
        if key in cur:
            cur = cur[key]
            continue
        low = key.lower()
        cur = next((v for k, v in cur.items() if k.lower() == low), None)
    return cur


def _amount(node: object) -> float | None:
    """A price struct -> its amount: {money:{amount}} (OffersV2) or {amount} / displayAmount."""
    for path in (("money", "amount"), ("amount",)):
        v = _get(node, *path)
        if isinstance(v, (int, float)) and v > 0:
            return float(v)
    return None


def item_to_raw(item: dict) -> dict:
    """One GetItems item -> the raw shape scraper.normalize_product reads (title, price_text,
    mrp_text, image, images). Empty strings where the API had nothing."""
    listing = _get(item, "offersV2", "listings")
    price_node = _get(listing, "price")
    price = _amount(price_node)
    basis = _amount(_get(price_node, "savingBasis"))
    if basis is None:
        # Some responses carry the saving instead of the basis: price + saving = list price.
        saving = _amount(_get(price_node, "savings"))
        basis = round(price + saving, 2) if price and saving else None
    image = _get(item, "images", "primary", "large", "url") or ""
    variants = _get(item, "images", "variants") or []
    gallery = [image] + [u for u in (_get(v, "large", "url") for v in variants if isinstance(v, dict)) if u]
    return {
        "title": _get(item, "itemInfo", "title", "displayValue") or "",
        "brand": _get(item, "itemInfo", "byLineInfo", "brand", "displayValue") or "",
        "price_text": f"{price:.2f}" if price else "",
        "mrp_text": f"{basis:.2f}" if basis and price and basis > price else "",
        "image": image,
        "images": gallery,
        "detail_url": _get(item, "detailPageURL") or "",
    }


class CreatorsApi:
    def __init__(self, client_id: str, client_secret: str, *, partner_tag: str,
                 marketplace_host: str = "www.amazon.in", version: str = "3.2",
                 session=None, clock=time.monotonic, sleep=time.sleep):
        if version not in TOKEN_ENDPOINTS:
            raise CreatorsApiError(f"unknown credential version {version!r}; expected one of {sorted(TOKEN_ENDPOINTS)}")
        if session is None:
            import requests
            session = requests.Session()
        self._id, self._secret = client_id, client_secret
        self.partner_tag, self.marketplace = partner_tag, marketplace_host
        self.version = version
        self._http, self._clock, self._sleep = session, clock, sleep
        self._token: str | None = None
        self._token_until = 0.0
        self._last_call = -1e9
        self.enabled = True

    @classmethod
    def from_env(cls, partner_tag: str, domain: str) -> "CreatorsApi | None":
        mode = os.environ.get("CREATORS_API", "auto").strip().lower()
        cid = os.environ.get("AMAZON_CREATORS_CLIENT_ID", "").strip()
        secret = os.environ.get("AMAZON_CREATORS_CLIENT_SECRET", "").strip()
        if mode in {"0", "off", "false", "no"} or not (cid and secret):
            return None
        version = os.environ.get("AMAZON_CREATORS_VERSION", "3.2").strip() or "3.2"
        return cls(cid, secret, partner_tag=partner_tag, marketplace_host=domain, version=version)

    # --- auth -------------------------------------------------------------------------
    def _access_token(self) -> str:
        if self._token and self._clock() < self._token_until:
            return self._token
        resp = self._http.post(
            TOKEN_ENDPOINTS[self.version],
            json={"grant_type": "client_credentials", "client_id": self._id,
                  "client_secret": self._secret, "scope": SCOPE},
            headers={"Content-Type": "application/json"},
            timeout=30,
        )
        if resp.status_code in (400, 401, 403):
            self.enabled = False
            raise CreatorsApiDenied(f"token request refused ({resp.status_code})")
        if resp.status_code != 200:
            raise CreatorsApiError(f"token request failed ({resp.status_code})")
        body = resp.json()
        self._token = body["access_token"]
        self._token_until = self._clock() + max(60, int(body.get("expires_in", 3600)) - TOKEN_MARGIN_S)
        return self._token

    # --- calls ------------------------------------------------------------------------
    def _post(self, operation: str, payload: dict) -> dict:
        wait = MIN_GAP_S - (self._clock() - self._last_call)
        if wait > 0:
            self._sleep(wait)
        for attempt in range(3):
            self._last_call = self._clock()
            resp = self._http.post(
                f"{API_BASE}/{operation}",
                json={"partnerTag": self.partner_tag, "marketplace": self.marketplace, **payload},
                headers={"Content-Type": "application/json", "x-marketplace": self.marketplace,
                         "Authorization": f"Bearer {self._access_token()}"},
                timeout=30,
            )
            if resp.status_code == 401 and attempt == 0:
                self._token = None  # expired early: fetch a new one and retry once
                continue
            if resp.status_code in (401, 403):
                self.enabled = False
                raise CreatorsApiDenied(f"{operation} refused ({resp.status_code}): {resp.text[:200]}")
            if resp.status_code == 429 and attempt < 2:
                self._sleep(5 * (attempt + 1))  # new accounts get a low rate: back off 5 s, then 10 s
                continue
            if resp.status_code != 200:
                raise CreatorsApiError(f"{operation} failed ({resp.status_code}): {resp.text[:200]}")
            return resp.json()
        raise CreatorsApiError(f"{operation} gave up after retries")

    def get_items(self, asins: Iterable[str]) -> dict[str, dict]:
        """ASIN -> raw product dict (see item_to_raw). ASINs the API can't return are left out,
        so the caller can fall back to the product page for them."""
        out: dict[str, dict] = {}
        ids = list(dict.fromkeys(a for a in asins if a))
        for i in range(0, len(ids), BATCH):
            if not self.enabled:
                break
            try:
                data = self._post("getItems", {"itemIds": ids[i:i + BATCH], "itemIdType": "ASIN",
                                               "resources": RESOURCES})
            except CreatorsApiDenied:
                if out:
                    break  # keep what we have; the rest falls back to product pages
                raise
            except CreatorsApiError as exc:
                if out:
                    log.warning("creators api stopped after %d products: %s", len(out), exc)
                    break
                raise
            items = _get(data, "itemsResult", "items") or _get(data, "items") or []
            for item in items if isinstance(items, list) else []:
                asin = _get(item, "asin")
                if asin:
                    out[asin] = item_to_raw(item)
            errors = _get(data, "errors")
            for err in errors if isinstance(errors, list) else []:
                if isinstance(err, dict):
                    log.info("creators api: %s", str(err.get("message") or err.get("code") or "")[:160])
        return out

    def search_items(self, keywords: str, *, count: int = 10, min_saving_pct: int = 0) -> dict[str, dict]:
        """Keyword search, for discovering products without browsing Amazon's site."""
        payload = {"keywords": keywords, "itemCount": min(max(count, 1), 10), "resources": RESOURCES}
        if min_saving_pct:
            payload["minSavingPercent"] = min_saving_pct
        data = self._post("searchItems", payload)
        items = _get(data, "searchResult", "items") or _get(data, "items") or []
        return {item["asin"]: item_to_raw(item) for item in items if isinstance(item, dict) and item.get("asin")}
