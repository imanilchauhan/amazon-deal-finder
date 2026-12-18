"""Playwright scraper for Amazon daily deals.

Two-stage strategy (more robust than parsing the JS-heavy deals grid):
  1. Open the /deals page and collect product ASINs from every /dp/ link.
  2. Open each product page and read title, price, list price (MRP) and image
     with stable product-page selectors.

The DOM extraction runs as JavaScript inside the page (EXTRACT_PRODUCT_JS), and the
result is normalised in pure Python (normalize_product) so it can be unit tested.

The scraper never tries to solve or evade CAPTCHAs. If Amazon serves a robot check,
it stops and returns what it has.
"""
from __future__ import annotations

import logging
import re
import random
import time
from datetime import datetime, timezone
from typing import Iterable

from .models import (
    Deal,
    InvalidDeal,
    affiliate_url,
    clean_title,
    compute_discount_pct,
    extract_asin,
    parse_coupon,
    parse_price,
    validate_deal,
)

log = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)

COLLECT_LINKS_JS = """
() => Array.from(document.querySelectorAll('a[href*="/dp/"], a[href*="/gp/product/"]'))
        .map(a => a.getAttribute('href'))
        .filter(Boolean)
"""

EXTRACT_PRODUCT_JS = """
() => {
  const text = (sel) => {
    const el = document.querySelector(sel);
    return el ? (el.textContent || '').trim() : null;
  };
  const firstText = (sels) => {
    for (const s of sels) { const t = text(s); if (t) return t; }
    return null;
  };
  const img = document.querySelector('#landingImage, #imgBlkFront, #main-image');
  let image = null;
  if (img) {
    image = img.getAttribute('data-old-hires') || null;
    if (!image) {
      const dyn = img.getAttribute('data-a-dynamic-image');
      if (dyn) {
        try {
          const entries = Object.entries(JSON.parse(dyn));
          entries.sort((a, b) => (b[1][0] * b[1][1]) - (a[1][0] * a[1][1]));
          if (entries.length) image = entries[0][0];
        } catch (e) { /* ignore */ }
      }
    }
    if (!image) image = img.getAttribute('src');
  }
  // Gallery: hi-res photos from the page's image data, else the thumbnail strip upsized.
  const gallery = [];
  for (const sc of document.querySelectorAll('script')) {
    const t = sc.textContent || '';
    if (!t.includes('colorImages')) continue;
    for (const m of t.matchAll(/"hiRes":"(https:[^"]+)"/g)) gallery.push(m[1]);
    if (!gallery.length) for (const m of t.matchAll(/"large":"(https:[^"]+)"/g)) gallery.push(m[1]);
    if (gallery.length) break;
  }
  if (!gallery.length) {
    for (const el of document.querySelectorAll('#altImages li.imageThumbnail img, #altImages li.item:not(.videoThumbnail) img')) {
      const src = el.getAttribute('src') || '';
      if (src.startsWith('https://')) gallery.push(src.replace(/\\._[^/]*_\\.(jpg|jpeg|png|webp)$/i, '._AC_SL1200_.$1'));
    }
  }
  return {
    title: text('#productTitle'),
    price_text: firstText([
      '#corePriceDisplay_desktop_feature_div .priceToPay .a-offscreen',
      '#corePrice_feature_div .a-price .a-offscreen',
      '#corePrice_desktop .a-price .a-offscreen',
      '.priceToPay .a-offscreen',
      '#priceblock_dealprice',
      '#priceblock_ourprice',
    ]),
    mrp_text: firstText([
      '#corePriceDisplay_desktop_feature_div .basisPrice .a-offscreen',
      '.basisPrice .a-price.a-text-price .a-offscreen',
      '#corePrice_desktop .a-text-price .a-offscreen',
      '#corePrice_feature_div .a-text-price .a-offscreen',
      '.a-price.a-text-price[data-a-strike="true"] .a-offscreen',
    ]),
    savings_text: firstText([
      '#corePriceDisplay_desktop_feature_div .savingsPercentage',
      '.savingsPercentage',
    ]),
    coupon_text: firstText([
      '#couponText',
      'label[id^="couponText"]',
      '#promoPriceBlockMessage_feature_div label',
      '#promoPriceBlockMessage_feature_div .promoPriceBlockMessage',
      '#vpcButton ~ label',
    ]),
    image: image,
    images: gallery,
    captcha: !!document.querySelector('form[action*="validateCaptcha"]'),
  };
}
"""


# Extra ASIN sources for large (festive) runs: Amazon.in category bestseller / movers pages.
# Every candidate still has to pass the product-page discount check, so only real deals are kept.
CATEGORY_SLUGS = [
    # Weighted to who actually buys: Tier 2/3 value shoppers (85% of festive orders were under ₹1,000),
    # beauty and personal care, fashion, footwear, kitchen and home, everyday gadgets and small appliances.
    "beauty", "hpc", "apparel", "shoes", "kitchen", "home-improvement", "electronics", "jewelry",
    "grocery", "appliances", "watches", "luggage", "toys", "sports", "baby", "office", "computers",
    "furniture", "lawn-garden", "books", "automotive", "pet-supplies", "musical-instruments",
    "videogames", "industrial",
]
# Amazon list pages per category; new releases add products the best-seller lists don't show yet.
LIST_KINDS = ("movers-and-shakers", "bestsellers", "new-releases")
# Lists that mean "people are buying this a lot": products found there are tagged as trending
# and kept even without a discount (new releases are new, not proven sellers).
TREND_KINDS = {"bestsellers": "Best Sellers", "movers-and-shakers": "Movers & Shakers"}
SLUG_NAMES = {
    "beauty": "Beauty", "hpc": "Health & Personal Care", "apparel": "Clothing", "shoes": "Shoes",
    "kitchen": "Home & Kitchen", "home-improvement": "Home Improvement", "electronics": "Electronics",
    "jewelry": "Jewellery", "grocery": "Grocery", "appliances": "Appliances", "watches": "Watches",
    "luggage": "Bags & Luggage", "toys": "Toys & Games", "sports": "Sports & Fitness", "baby": "Baby",
    "office": "Office Products", "computers": "Computers", "furniture": "Furniture",
    "lawn-garden": "Garden", "books": "Books", "automotive": "Car & Motorbike",
    "pet-supplies": "Pet Supplies", "musical-instruments": "Musical Instruments",
    "videogames": "Video Games", "industrial": "Industrial",
}
# amazon.in has no Best Sellers list under these slugs (checked 4 Dec 2026: empty page).
NO_BESTSELLER_PAGE = {"appliances", "furniture", "lawn-garden"}
TREND_TOP = 30                 # only the top of each list counts as trending
TREND_SHARE = 4                # at most 1 in 4 products of a run may be a trending non-deal


def trend_label(url: str) -> str | None:
    """'Best Sellers in Home & Kitchen' for an Amazon list page URL, else None."""
    m = re.search(r"/gp/(bestsellers|movers-and-shakers)(?:/([a-z-]+))?", url)
    if not m:
        return None
    kind = TREND_KINDS[m.group(1)]
    name = SLUG_NAMES.get(m.group(2) or "", "")
    return f"{kind} in {name}" if name else kind


def trend_page(when: datetime) -> str:
    """One Best Sellers list per small run, rotating through the categories every 15 minutes.
    (Amazon.in's Movers & Shakers pages are often empty, so small runs use Best Sellers only;
    bulk runs still read both.)"""
    turn = when.timetuple().tm_yday * 96 + when.hour * 4 + when.minute // 15
    slugs = [s for s in CATEGORY_SLUGS if s not in NO_BESTSELLER_PAGE]
    return f"/gp/bestsellers/{slugs[turn % len(slugs)]}"
BULK_RUN_THRESHOLD = 30


def interleave(lists: list[list[str]], limit: int) -> list[str]:
    """Round-robin across sources so one busy category cannot crowd out the others; unique, capped."""
    seen: dict[str, None] = {}
    depth = 0
    while len(seen) < limit and any(depth < len(x) for x in lists):
        for x in lists:
            if depth < len(x) and x[depth] not in seen:
                seen[x[depth]] = None
                if len(seen) >= limit:
                    break
        depth += 1
    return list(seen)


# Searches for what the audience wants and the general deals page under-supplies: women's
# fashion and beauty all year, winter wear and home in Nov–Feb. Each run adds one of each, in
# rotation, so even small 8-product runs keep these shelves stocked. Every result still has to
# pass the product-page discount check.
WOMEN_SEARCHES = [
    "women kurta set", "women saree", "women handbag", "women earrings jewellery set",
    "women western dress", "women sandals flats", "women ethnic wear dupatta", "makeup kit women",
    "women nightwear", "women watches", "women sling bag", "women leggings",
]
WINTER_SEARCHES = [
    "women winter jacket", "women sweatshirt hoodie", "thermal wear women", "women shawl stole",
    "women cardigan sweater", "men winter jacket", "men sweatshirt hoodie", "thermal wear men",
    "kids winter wear", "fleece blanket double bed", "room heater", "woollen socks gloves cap",
]
WINTER_MONTHS = {11, 12, 1, 2}


def focus_searches(when: datetime) -> list[str]:
    """This run's audience/season searches (rotates every 15 minutes)."""
    turn = (when.timetuple().tm_yday * 96 + when.hour * 4 + when.minute // 15)
    out = [WOMEN_SEARCHES[turn % len(WOMEN_SEARCHES)]]
    if when.month in WINTER_MONTHS:
        out.append(WINTER_SEARCHES[turn % len(WINTER_SEARCHES)])
    return out


def search_url(domain: str, query: str) -> str:
    from urllib.parse import quote_plus

    return f"https://{domain}/s?k={quote_plus(query)}"


def source_urls(domain: str, max_products: int, when: datetime | None = None) -> list[str]:
    when = when or datetime.now(timezone.utc)
    urls = [f"https://{domain}/deals"]
    urls += [search_url(domain, q) for q in focus_searches(when)]
    if max_products > BULK_RUN_THRESHOLD:
        for kind in LIST_KINDS:
            urls += [f"https://{domain}/gp/{kind}/{slug}" for slug in CATEGORY_SLUGS]
    else:
        urls.append(f"https://{domain}{trend_page(when)}")  # small runs: one popularity list
    return urls


class CaptchaEncountered(RuntimeError):
    pass


def collect_asins(hrefs: Iterable[str], limit: int) -> list[str]:
    """Unique ASINs in page order."""
    seen: dict[str, None] = {}
    for href in hrefs:
        asin = extract_asin(href or "")
        if asin and asin not in seen:
            seen[asin] = None
            if len(seen) >= limit:
                break
    return list(seen)


MAX_IMAGES = 6
_AMAZON_IMG = re.compile(r"^https://(m\.media-amazon\.com|images-[a-z]+\.ssl-images-amazon\.com)/images/I/")
_MEASUREMENT = re.compile(r"/images/W/[^/]+/images/I/")
_IMG_ID = re.compile(r"/images/I/([A-Za-z0-9+%-]+)")


def gallery_images(raw: object, main: str) -> list[str]:
    """Up to MAX_IMAGES distinct Amazon product photos, main image first. Empty if none extra."""
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for url in [main, *raw]:
        if not isinstance(url, str):
            continue
        url = _MEASUREMENT.sub("/images/I/", url.strip())
        if not _AMAZON_IMG.match(url):
            continue
        m = _IMG_ID.search(url)
        key = m.group(1) if m else url
        if key in seen:
            continue
        seen.add(key)
        out.append(url)
        if len(out) >= MAX_IMAGES:
            break
    return out if len(out) > 1 else []


def normalize_product(
    raw: dict,
    *,
    asin: str,
    marketplace: str,
    domain: str,
    currency: str,
    tag: str,
    min_discount_pct: int,
    now: datetime | None = None,
    trend: tuple[str, int] | None = None,
) -> Deal | None:
    """Turn raw DOM text into a validated Deal, or None if it is not a qualifying deal.
    `trend` (list label, rank): the product is on an Amazon popularity list, so it is kept
    even without a discount and tagged as trending."""
    if trend:
        min_discount_pct = 0
    title = clean_title(raw.get("title") or "")
    price = parse_price(raw.get("price_text"))
    original = parse_price(raw.get("mrp_text"))
    image = (raw.get("image") or "").strip()

    if not title or price is None or not image.startswith("https://"):
        log.info("skip %s: missing title/price/image", asin)
        return None

    if original is None and raw.get("savings_text"):
        # e.g. "-45%": back-compute the list price from the shown saving.
        pct = parse_price((raw.get("savings_text") or "").replace("-", ""))
        if pct and 0 < pct < 95:
            original = round(price / (1 - pct / 100), 2)

    if original is None or original <= price:
        if min_discount_pct > 0:
            log.info("skip %s: no discount", asin)
            return None
        original = price  # collection pick at full price: shown without a discount

    discount = compute_discount_pct(price, original)
    if discount < min_discount_pct:
        log.info("skip %s: discount %s%% below threshold", asin, discount)
        return None

    images = gallery_images(raw.get("images"), image)
    payload = {
        "asin": asin,
        "title": title,
        "price": price,
        "original_price": original,
        "discount_pct": discount,
        "currency": currency,
        "image_url": image,
        **({"images": images} if images else {}),
        "url": affiliate_url(asin, tag, domain),
        "marketplace": marketplace,
        "scraped_at": (now or datetime.now(timezone.utc)).replace(microsecond=0).isoformat(),
        "coupon": parse_coupon(raw.get("coupon_text")),
        **({"trend_list": trend[0][:80], "trend_rank": min(int(trend[1]), 1000)} if trend else {}),
    }
    try:
        return validate_deal(payload)
    except InvalidDeal as exc:
        log.warning("skip %s: schema validation failed: %s", asin, exc)
        return None


def prefetch_from_api(api, asins: list[str]) -> dict[str, dict]:
    """Product details for `asins` from the Creators API, or {} when there is no API, it is
    off, or it fails (the run then reads product pages as before)."""
    if api is None or not getattr(api, "enabled", False) or not asins:
        return {}
    from .creators_api import CreatorsApiError

    try:
        got = api.get_items(asins)
    except CreatorsApiError as exc:
        log.warning("creators api unavailable, reading product pages instead: %s", exc)
        return {}
    log.info("creators api: %d of %d products", len(got), len(asins))
    return got


def _polite_pause(min_s: float = 2.0, max_s: float = 5.0) -> None:
    time.sleep(random.uniform(min_s, max_s))


def scrape_deals(
    *,
    marketplace: str,
    domain: str,
    currency: str,
    tag: str,
    max_products: int,
    min_discount_pct: int,
    headless: bool = True,
    asins: list[str] | None = None,
    extra_asins: list[str] | None = None,
    full_price_asins: list[str] | None = None,
    api=None,
) -> list[Deal]:
    """Launch headless Chromium, collect deal ASINs, extract product details.

    `asins`: scrape exactly these products and skip discovery (the trending list).
    `extra_asins`: products to re-check first on a normal run (stale trending items).
    Both accept any real discount (>= 1%): they were chosen because they sell, not
    because of the size of the drop.
    `full_price_asins`: hand-picked collection products, re-checked first and kept even
    at full price (no discount required).
    `api`: a creators_api.CreatorsApi; when set, product details come from GetItems and a
    product page is opened only for ASINs the API did not return."""
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright

    deals: list[Deal] = []
    locale = "en-IN" if marketplace == "in" else "en-US"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent=USER_AGENT,
            locale=locale,
            viewport={"width": 1366, "height": 900},
        )
        # Skip fonts/media to save bandwidth; keep images metadata (we only read attributes).
        context.route(
            "**/*",
            lambda route: route.abort()
            if route.request.resource_type in {"media", "font"}
            else route.continue_(),
        )
        page = context.new_page()
        page.set_default_timeout(30_000)
        try:
            wanted = max_products * 2  # extra: many candidates fail the discount check
            explicit = list(asins or [])
            # Explicit lists still browse like a shopper first: going straight to /dp pages
            # from a fresh session is what trips Amazon's robot check.
            sources = [f"https://{domain}/deals", f"https://{domain}/gp/bestsellers"] if explicit else source_urls(domain, max_products)
            per_source: list[list[str]] = []
            trends: dict[str, tuple[str, int]] = {}  # ASIN -> (list label, best rank)
            for url in sources:
                try:
                    page.goto(url, wait_until="domcontentloaded")
                except PlaywrightError as exc:
                    log.warning("source %s failed: %s", url, str(exc).splitlines()[0])
                    continue
                try:
                    _raise_if_captcha(page)
                except CaptchaEncountered:
                    log.warning("robot check on %s; using the %d sources collected so far", url, len(per_source))
                    break
                for _ in range(max(4, min(max_products // 6, 25)) if url.endswith("/deals") else 3):
                    page.mouse.wheel(0, 2500)
                    page.wait_for_timeout(1200)
                found = collect_asins(page.evaluate(COLLECT_LINKS_JS), 1000)
                label = trend_label(url)
                if label:
                    for rank_, a in enumerate(found[:TREND_TOP], start=1):
                        if a not in trends or rank_ < trends[a][1]:
                            trends[a] = (label, rank_)
                per_source.append(found)
                if not url.endswith("/deals"):
                    _polite_pause()
            full_price = [a for a in (full_price_asins or []) if a not in explicit]
            pinned = explicit or list(dict.fromkeys(full_price + list(extra_asins or [])))
            discovered = [a for a in interleave(per_source, wanted) if a not in pinned]
            queue = pinned + discovered
            log.info("collected %d candidate ASINs (%d pinned)", len(queue), len(pinned))
            limit = len(explicit) if explicit else max_products + len(pinned)
            trend_cap = max(2, max_products // TREND_SHARE)
            trend_only = 0
            log.info("%d trending candidates from popularity lists", len(trends))
            from_api = prefetch_from_api(api, queue[: limit * 2 + len(pinned)])

            for asin in queue:
                if len(deals) >= limit:
                    break
                if asin in from_api:
                    deal = normalize_product(
                        from_api[asin],
                        asin=asin,
                        marketplace=marketplace,
                        domain=domain,
                        currency=currency,
                        tag=tag,
                        min_discount_pct=0 if asin in full_price else (1 if asin in pinned else min_discount_pct),
                        trend=trends.get(asin),
                    )
                    if deal and deal.trend_list and deal.discount_pct < min_discount_pct and asin not in pinned:
                        if trend_only >= trend_cap:
                            continue
                        trend_only += 1
                    if deal:
                        deals.append(deal)
                    continue
                _polite_pause()
                try:
                    page.goto(f"https://{domain}/dp/{asin}", wait_until="domcontentloaded")
                    page.wait_for_selector("#productTitle", timeout=15_000)
                except PlaywrightTimeout:
                    _raise_if_captcha(page)
                    log.info("skip %s: product page timed out", asin)
                    continue
                except PlaywrightError as exc:  # DNS/TLS/connection reset on one product
                    log.warning("skip %s: navigation failed: %s", asin, str(exc).splitlines()[0])
                    continue
                raw = page.evaluate(EXTRACT_PRODUCT_JS)
                if raw.get("captcha"):
                    raise CaptchaEncountered(f"robot check on /dp/{asin}")
                deal = normalize_product(
                    raw,
                    asin=asin,
                    marketplace=marketplace,
                    domain=domain,
                    currency=currency,
                    tag=tag,
                    min_discount_pct=0 if asin in full_price else (1 if asin in pinned else min_discount_pct),
                    trend=trends.get(asin),
                )
                if deal and deal.trend_list and deal.discount_pct < min_discount_pct and asin not in pinned:
                    # Trending but not a deal: keep only a share of the run so deals stay the main feed.
                    if trend_only >= trend_cap:
                        log.info("skip %s: trending, no deal, the run's trending share is full", asin)
                        continue
                    trend_only += 1
                if deal:
                    deals.append(deal)
        except CaptchaEncountered as exc:
            log.warning("Amazon served a robot check, stopping early: %s", exc)
        except PlaywrightError as exc:
            # Deals page unreachable: keep what we have; main() emits a ::warning:: for 0 deals.
            log.error("deals page failed: %s", str(exc).splitlines()[0])
        finally:
            context.close()
            browser.close()
    return deals


def _raise_if_captcha(page) -> None:
    if page.query_selector('form[action*="validateCaptcha"]') is not None:
        raise CaptchaEncountered(page.url)
