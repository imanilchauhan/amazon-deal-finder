"""Deal payload, JSON schema, price parsing and affiliate-link helpers.

Everything here is pure Python so it can be unit tested without network access.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from urllib.parse import quote

from jsonschema import Draft202012Validator

ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")
ASIN_IN_URL_RE = re.compile(r"/(?:dp|gp/product|gp/aw/d)/([A-Z0-9]{10})(?:[/?#]|$)")
TAG_RE = re.compile(r"^[A-Za-z0-9_-]{3,64}$")

# Below this discount a product is not presented as a deal (trending products can be).
DEAL_MIN_PCT = 20
# Social posts: below this a discount doesn't look like a deal on a feed.
SOCIAL_DEAL_MIN_PCT = 30

DEAL_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Deal",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "asin", "title", "price", "original_price", "discount_pct", "currency",
        "image_url", "url", "marketplace", "scraped_at",
    ],
    "properties": {
        "asin": {"type": "string", "pattern": "^[A-Z0-9]{10}$"},
        "title": {"type": "string", "minLength": 3, "maxLength": 300},
        "price": {"type": "number", "exclusiveMinimum": 0},
        "original_price": {"type": "number", "exclusiveMinimum": 0},
        "discount_pct": {"type": "integer", "minimum": 0, "maximum": 95},
        "currency": {"type": "string", "enum": ["INR", "USD"]},
        "image_url": {"type": "string", "pattern": "^https://"},
        "images": {
            "type": "array",
            "maxItems": 8,
            "items": {"type": "string", "pattern": "^https://"},
        },
        "url": {
            "type": "string",
            "pattern": r"^https://www\.amazon\.(in|com)/dp/[A-Z0-9]{10}/\?tag=[A-Za-z0-9_-]{3,64}$",
        },
        "marketplace": {"type": "string", "enum": ["in", "com"]},
        "scraped_at": {"type": "string", "format": "date-time"},
        # Seen on an Amazon Best Sellers / Movers & Shakers list: which one, and its rank there.
        "trend_list": {"type": "string", "maxLength": 80},
        "trend_rank": {"type": "integer", "minimum": 0, "maximum": 1000},
        # A coupon shown on the product page when we checked, e.g. "₹50" or "5%" ("" = none).
        "coupon": {"type": "string", "maxLength": 20},
        # A promo code added by hand in Firestore (promo_code / promo_text / promo_until).
        "promo_code": {"type": "string", "maxLength": 30},
        "promo_text": {"type": "string", "maxLength": 100},
    },
}

COUPON_RE = re.compile(r"(₹\s?[\d,]+(?:\.\d+)?|\d{1,2}\s?%)")


def parse_coupon(text: str | None) -> str:
    """'Apply ₹50 coupon' -> '₹50'; 'Save 5% with coupon' -> '5%'; anything else -> ''."""
    if not text or "coupon" not in text.lower():
        return ""
    m = COUPON_RE.search(text)
    return re.sub(r"\s", "", m.group(1)) if m else ""

_VALIDATOR = Draft202012Validator(DEAL_SCHEMA)


class InvalidDeal(ValueError):
    pass


@dataclass(frozen=True)
class Deal:
    asin: str
    title: str
    price: float
    original_price: float
    discount_pct: int
    currency: str
    image_url: str
    url: str
    marketplace: str
    scraped_at: str
    images: tuple[str, ...] = ()
    trend_list: str = ""   # e.g. "Best Sellers in Kitchen" when found on an Amazon popularity list
    trend_rank: int = 0    # its position on that list (1 = top)
    coupon: str = ""       # coupon on the product page when checked, e.g. "₹50" or "5%"
    promo_code: str = ""   # set by hand in Firestore, never by the scraper
    promo_text: str = ""

    @property
    def offer_lines(self) -> list[str]:
        """Extra-saving lines for captions: the page coupon, then a promo code."""
        out = []
        if self.coupon:
            out.append(f"🎟 Extra {self.coupon} off with the coupon on the product page (while it lasts)")
        if self.promo_code:
            out.append(f"🏷 Use code {self.promo_code}" + (f": {self.promo_text}" if self.promo_text else ""))
        return out

    def to_dict(self) -> dict:
        d = asdict(self)
        # Only write a gallery when we found one, so a run that missed it keeps the old photos.
        if self.images:
            d["images"] = list(self.images)
        else:
            d.pop("images")
        # Only write the trend when this run saw the product on a list, so a later run that
        # reached it another way keeps the tag (it expires by trend_at, see store.py).
        if not self.trend_list:
            d.pop("trend_list")
            d.pop("trend_rank")
        # The coupon is always written ("" clears an expired one); promo codes are only ever
        # set by hand, so the scraper never writes them.
        d.pop("promo_code")
        d.pop("promo_text")
        return d

    @property
    def trend_only(self) -> bool:
        """On an Amazon popularity list, without a discount worth headlining: post it as
        "trending", never as "% off"."""
        return bool(self.trend_list) and self.discount_pct < SOCIAL_DEAL_MIN_PCT

    def trend_line(self, short: bool = False) -> str:
        """'#3 in Amazon's Best Sellers in Home & Kitchen when we checked' ('#3 in Best Sellers in
        Home & Kitchen' when short), or '' when not trending. Ranks move hourly, hence the hedge."""
        if not self.trend_list:
            return ""
        if short:
            return f"#{self.trend_rank} in {self.trend_list}" if self.trend_rank else self.trend_list
        where = f"Amazon's {self.trend_list}"
        return f"#{self.trend_rank} in {where} when we checked" if self.trend_rank else f"In {where} when we checked"

    @property
    def is_deal(self) -> bool:
        """A real price drop worth calling a deal (the site's minimum)."""
        return self.discount_pct >= DEAL_MIN_PCT

    @property
    def savings(self) -> float:
        return round(self.original_price - self.price, 2)


def schema_errors(payload: dict) -> list[str]:
    """Return human-readable schema errors, plus cross-field business rules."""
    errors = [
        f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
        for e in sorted(_VALIDATOR.iter_errors(payload), key=lambda e: list(e.absolute_path))
    ]
    if errors:
        return errors
    if payload["price"] > payload["original_price"]:
        errors.append("price must not be above original_price")
    elif payload["price"] == payload["original_price"]:
        # Full-price products are allowed (collections), but then there is no discount to claim.
        if payload["discount_pct"] != 0:
            errors.append("discount_pct must be 0 when price equals original_price")
    else:
        expected = compute_discount_pct(payload["price"], payload["original_price"])
        if abs(expected - payload["discount_pct"]) > 1:
            errors.append(f"discount_pct {payload['discount_pct']} does not match prices (expected {expected})")
    if f"/dp/{payload['asin']}/" not in payload["url"]:
        errors.append("url does not point at this ASIN")
    return errors


def validate_deal(payload: dict) -> Deal:
    errors = schema_errors(payload)
    if errors:
        raise InvalidDeal("; ".join(errors))
    return Deal(**{**payload, "images": tuple(payload.get("images") or ())})


def parse_price(text: str | None) -> float | None:
    """Parse '₹1,299.00', '$1,299.99', '1.299,00 €' style strings. Returns None if unparseable."""
    if not text:
        return None
    cleaned = re.sub(r"[^\d.,]", "", text.strip())
    if not cleaned or not re.search(r"\d", cleaned):
        return None
    # Decide decimal separator: the last of ',' or '.' followed by exactly 1-2 digits.
    m = re.search(r"[.,](\d{1,2})$", cleaned)
    if m:
        integer_part = re.sub(r"[.,]", "", cleaned[: m.start()])
        number = f"{integer_part}.{m.group(1)}"
    else:
        number = re.sub(r"[.,]", "", cleaned)
    try:
        value = Decimal(number)
    except InvalidOperation:
        return None
    if value <= 0:
        return None
    return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def compute_discount_pct(price: float, original_price: float) -> int:
    if original_price <= 0 or price <= 0 or price >= original_price:
        return 0
    pct = (Decimal(str(original_price)) - Decimal(str(price))) / Decimal(str(original_price)) * 100
    return int(pct.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def extract_asin(url_or_path: str) -> str | None:
    m = ASIN_IN_URL_RE.search(url_or_path or "")
    return m.group(1) if m else None


def affiliate_url(asin: str, tag: str, domain: str) -> str:
    """Canonical, minimal affiliate link: https://www.amazon.in/dp/ASIN/?tag=yourtag-21"""
    if not ASIN_RE.match(asin):
        raise ValueError(f"invalid ASIN {asin!r}")
    if not TAG_RE.match(tag):
        raise ValueError(f"invalid associate tag {tag!r}")
    return f"https://{domain}/dp/{asin}/?tag={quote(tag)}"


def clean_title(title: str, max_len: int = 300) -> str:
    title = re.sub(r"\s+", " ", title or "").strip()
    return title[:max_len].rstrip()
