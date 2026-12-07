"""Choose which deal goes out in each posting slot.

The old rule (best discount first) filled the feed with colour variants of one shoe, five
suitcases in a row and 2%-off fabric conditioner. This picker scores every fresh deal for
the slot it is filling:

* Hard rules (never posted):
  - discount below MIN_SOCIAL_DISCOUNT (an empty slot beats a weak deal);
  - the same product family (colour / size / pack variants) posted in the last FAMILY_DAYS;
  - the same brand posted in the last BRAND_HOURS;
  - "uncategorised" junk with a weak discount.
* Score = discount, plus boosts for what the audience wants right now (season: winter;
  audience: women's fashion and beauty; trending lists), minus penalties for repeating
  the department / category of the last few posts, so the feed rotates.

History comes from a small post log (Firestore meta/post_log), so it still knows about deals
that have since gone inactive. Picks made earlier in the same run are added to the log in
memory, so one run that fills four slots also spreads them out.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from .captions import short_title
from .models import SOCIAL_DEAL_MIN_PCT

MIN_SOCIAL_DISCOUNT = SOCIAL_DEAL_MIN_PCT  # % off; below this a deal doesn't look like a deal on a feed
TREND_DAYS = 3                # "trending" = seen on an Amazon Best Sellers / Movers list this recently
TREND_EVERY = 4               # at most 1 trending non-deal in any TREND_EVERY consecutive posts
TREND_BASE = 45               # score of a trending non-deal before boosts (deals score by discount)
FAMILY_DAYS = 7               # no colour/size variant of the same product within a week
PRODUCT_DAYS = 14             # the same product again on a channel only after two weeks...
NEW_LOW_DAYS = 4              # ...or after 4 days if it's now a real new low:
NEW_LOW_PCT = 10              #    at least this much cheaper than when we last posted it
TYPE_DAYS = 3                 # one hoodie / RC car / suitcase / heater... in any 3 days, any brand
BRAND_HOURS = 48              # one post per brand every 2 days
BRAND_CATEGORY_DAYS = 7       # the same brand in the same category (HRX luggage) once a week
CATEGORY_PER_DAY = 2          # at most this many posts per category per India day
RECENT_DAYS = 30              # products posted within this many days rank lower than new ones
FRESH_BOOST = 8               # never posted before
RECENT_PENALTY = 15           # posted within RECENT_DAYS (and allowed again, e.g. a new low)
IMAGE_DAYS = 14               # a product photo that looks like one posted this recently is skipped
IMAGE_DISTANCE = 6            # dHash bits that may differ and still count as the same photo
LOG_KEEP = 400                # entries kept in meta/post_log (about four weeks)
SAME_POST_HOURS = 12          # log entries for one product this close together are one post
DIVERSITY_WINDOW = 6          # last N posts checked for repeats

# Winter months in India (Nov–Feb). Matching products get a boost in those months.
WINTER_MONTHS = {11, 12, 1, 2}
WINTER_RX = re.compile(
    r"\b(winter|thermal|woolen|woollen|wool|fleece|sweater|sweatshirt|hoodie|jacket|puffer|"
    r"cardigan|shawl|stole|muffler|beanie|gloves|blanket|quilt|comforter|razai|dohar|"
    r"room heater|heater|geyser|water heater|electric blanket|hot water bag|warmer|"
    r"moisturi[sz]er|body lotion|body milk|lip balm|cold cream|petroleum jelly)\b", re.I)
WOMEN_DEPARTMENTS = {"fashion", "beauty-personal-care"}
NOT_WINTER_RX = re.compile(r"\bac\s+(comforter|blanket|quilt|dohar|duvet)|\bsummer\b|\bcooling\b", re.I)
KIDS_RX = re.compile(r"\b(girls?|kids?|baby|babies|toddler|infant|child|children|\d+\s*-\s*\d+\s*(years?|yrs?)|years?)\b", re.I)

SEASON_BOOST = 18
WOMEN_BOOST = 15
TRENDING_BOOST = 10
SWEET_SPOT_BOOST = 5          # ₹199–₹2,999: impulse-buy range that converts on social
UNCATEGORISED_PENALTY = 20
SAME_CATEGORY_PENALTY = 25    # per post of the same category in the window
SAME_DEPARTMENT_PENALTY = 8   # per post of the same department in the window
BACK_TO_BACK_PENALTY = 30     # same department as the very last post

_VARIANT_WORDS = re.compile(
    r"\b(black|white|blue|navy|red|green|sea green|olive|grey|gray|silver|gold|golden|rose|pink|"
    r"peach|purple|violet|yellow|orange|brown|beige|cream|maroon|wine|teal|multicolou?r|"
    r"small|medium|large|xl|xxl|xs|s|m|l|cabin|check[- ]?in|pack|set|of|combo|size|sizes|"
    r"\d+(\.\d+)?\s?(l|ml|kg|g|gb|tb|cm|mm|inch|inches|feet|ft|pcs|pieces|litre|liter)?)\b", re.I)


def family_key(title: str, brand: str | None = None) -> str:
    """Brand + the first meaningful words of the product name, with colours/sizes removed.
    'HRX Kyoto Medium Size Peach … Suitcase' and '… White …' give the same key."""
    words = re.sub(r"[^a-z0-9 ]+", " ", _VARIANT_WORDS.sub(" ", short_title(title, 80).lower())).split()
    b = (brand or "").lower().strip()
    if b and words[: len(b.split())] == b.split():
        words = words[len(b.split()):]
    stop = {"for", "with", "and", "the", "in", "to", "a", "men", "mens", "women", "womens", "unisex",
            "boys", "girls", "kids", "adults", "adult", "new", "latest", "stylish", "premium"}
    core = [w for w in words if w not in stop][:3]
    return f"{b}|{' '.join(core)}"


# What kind of product it is, whatever the brand: two hoodies from different brands are the same
# type, so they aren't posted within TYPE_DAYS of each other. First match wins (specific first).
PRODUCT_TYPES: list[tuple[str, re.Pattern]] = [(t, re.compile(rx, re.I)) for t, rx in [
    ("diapers", r"\b(diapers?|pants\s*style|baby\s*wipes)\b"),
    ("geyser", r"\b(geyser|water\s*heater|immersion\s*rod)\b"),
    ("phone-case", r"\b(back\s*cover|flip\s*cover|phone\s*case|mobile\s*cover|screen\s*(guard|protector)|tempered\s*glass)\b"),
    ("weighing-scale", r"\b(weighing\s*(scale|machine)|weight\s*machine|kitchen\s*scale)\b"),
    ("thumb-grips", r"thumb\s*grips?|joystick\s*caps?"),
    ("controller", r"\b(game\s*pad|gamepad|controller)\b"),
    ("rc-plane", r"\b(rc|remote\s*control(led)?)\b.*\b(plane|jet|aeroplane|airplane|helicopter|glider)\b"),
    ("drone", r"\bdrones?\b"),
    ("rc-car", r"\b(rc|remote\s*control(led)?)\b.*\b(car|truck|jeep|stunt|drift|monster)\b"),
    ("luggage", r"\b(suitcase|luggage|trolley\s*bag|hard\s*shell|cabin\s*size|check[- ]?in)\b"),
    ("backpack", r"\b(backpack|rucksack|laptop\s*bag|school\s*bag)\b"),
    ("handbag", r"\b(handbag|sling\s*bag|tote\s*bag|clutch|purse)\b"),
    ("wallet", r"\bwallets?\b"),
    ("watch-box", r"\bwatch\s*(box|organi[sz]er|case)\b"),
    ("smartwatch", r"\bsmart\s*watch|smartwatch|fitness\s*band\b"),
    ("watch", r"\b(wrist\s*watch|analog(ue)?\s*watch|watch\s*for\s*(men|women|boys|girls)|watches?)\b"),
    ("earbuds", r"\b(earbuds|tws|airdopes|earphones?|headphones?|neckband|headset)\b"),
    ("speaker", r"\b(bluetooth\s*speaker|speakers?|soundbar)\b"),
    ("power-bank", r"\bpower\s*bank\b"),
    ("charger-cable", r"\b(charger|charging\s*cable|usb\s*cable|type[- ]?c\s*cable|adapter)\b"),
    ("room-heater", r"\b(room\s*heater|heater|blower|halogen)\b"),
    ("blanket", r"\b(blanket|comforter|quilt|dohar|razai|duvet)\b"),
    ("bedsheet", r"\b(bed\s*sheet|bedsheet|pillow\s*cover)\b"),
    ("storage-box", r"\b(storage\s*(box|bin|organi[sz]er)|organi[sz]er\s*box)\b"),
    ("hoodie", r"\b(hoodie|hoody|sweatshirt|hooded)\b"),
    ("jacket", r"\b(jacket|puffer|parka|windcheater|blazer)\b"),
    ("sweater", r"\b(sweater|pullover|cardigan|thermal)\b"),
    ("shawl", r"\b(shawl|stole|muffler|scarf)\b"),
    ("winter-cap-gloves", r"\b(beanie|woollen\s*cap|winter\s*cap|gloves|mittens)\b"),
    ("saree", r"\bsarees?\b"),
    ("kurta", r"\b(kurta|kurti|anarkali|salwar)\b"),
    ("dress", r"\b(dress|gown|maxi)\b"),
    ("jeans", r"\bjeans\b"),
    ("trousers", r"\b(trousers?|chinos|joggers|track\s*pants?|pants?)\b"),
    ("shirt", r"\bshirts?\b"),
    ("t-shirt", r"\b(t[- ]?shirts?|tees?|polo)\b"),
    ("top", r"\b(tops?|tunic|crop)\b"),
    ("nightwear", r"\b(night\s*suit|nightwear|pyjamas?|pajamas?|night\s*dress)\b"),
    ("shoes", r"\b(shoes?|sneakers?|loafers?|boots?|trainers)\b"),
    ("sandals", r"\b(sandals?|slippers?|flip[- ]?flops?|slides|heels)\b"),
    ("jewellery", r"\b(necklace|earrings?|bracelet|bangles?|pendant|jewell?ery|anklet|mangalsutra|ring\s*set)\b"),
    ("sunglasses", r"\b(sunglasses|eyewear)\b"),
    ("perfume", r"\b(perfume|deodorant|body\s*spray|eau\s*de)\b"),
    ("skincare", r"\b(face\s*wash|serum|moisturi[sz]er|sunscreen|face\s*cream|lotion)\b"),
    ("makeup", r"\b(lipstick|kajal|eyeliner|foundation|mascara|nail\s*polish|makeup)\b"),
    ("hair-tool", r"\b(hair\s*(dryer|straightener|curler)|trimmer|shaver|epilator)\b"),
    ("fitness", r"\b(pull[- ]?up\s*bar|dumbbells?|yoga\s*mat|resistance\s*bands?|skipping\s*rope|gym)\b"),
    ("bottle-flask", r"\b(bottle|flask|tumbler|sipper)\b"),
    ("cookware", r"\b(kadai|tawa|pan|cooker|cookware|casserole)\b"),
    ("kitchen-appliance", r"\b(mixer|grinder|air\s*fryer|kettle|toaster|juicer|blender|induction)\b"),
    ("lighting", r"\b(lamp|led\s*lights?|fairy\s*lights?|string\s*lights?|bulb)\b"),
    ("toy-building", r"\b(building\s*blocks|lego|puzzle)\b"),
    ("soft-toy", r"\b(soft\s*toy|teddy|plush)\b"),
]]


def product_type(title: str) -> str:
    """'hoodie', 'rc-car', 'luggage'... or '' when the title matches no known type."""
    for name, rx in PRODUCT_TYPES:
        if rx.search(title or ""):
            return name
    return ""


def ist_day(at: datetime) -> str:
    return (at + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")


def is_winter_item(title: str) -> bool:
    title = title or ""
    return bool(WINTER_RX.search(title)) and not NOT_WINTER_RX.search(title)


def is_for_her(doc: dict) -> bool:
    """Women's fashion/beauty, not girls' or kids' wear (the gender guess counts 'girls' as women)."""
    return (doc.get("gender") == "women" and doc.get("department") in WOMEN_DEPARTMENTS
            and not KIDS_RX.search(doc.get("title", "")))


def is_trending(doc: dict, when: datetime) -> bool:
    """On an Amazon popularity list within TREND_DAYS (see scraper.trend_label)."""
    at = doc.get("trend_at")
    if isinstance(at, str):
        try:
            at = datetime.fromisoformat(at.replace("Z", "+00:00"))
        except ValueError:
            return False
    return bool(doc.get("trend_list")) and isinstance(at, datetime) and when - at < timedelta(days=TREND_DAYS)


def is_trend_only(doc: dict, when: datetime) -> bool:
    """Trending, but without a discount big enough to post as a deal."""
    return is_trending(doc, when) and (doc.get("discount_pct") or 0) < MIN_SOCIAL_DISCOUNT


def theme(doc: dict, when: datetime) -> str:
    """One label for the card and caption: 'winter', 'her', 'trending' or ''."""
    if is_trend_only(doc, when):
        return "trending"  # not a deal, so never "WINTER DEAL" / "TODAY'S DEAL"
    if when.month in WINTER_MONTHS and is_winter_item(doc.get("title", "")):
        return "winter"
    if is_for_her(doc):
        return "her"
    if doc.get("source") == "trending" or is_trending(doc, when):
        return "trending"
    return ""


@dataclass
class LogEntry:
    asin: str
    at: datetime
    brand: str
    family: str
    department: str
    category: str
    trend_only: bool = False
    trending: bool = False
    ptype: str = ""   # product_type(): hoodie, rc-car, luggage...
    ihash: str = ""   # dHash of the product photo (hex), for the look-alike check

    @classmethod
    def from_doc(cls, doc: dict, at: datetime, ihash: str = "") -> "LogEntry":
        brand = str(doc.get("brand") or "").strip()
        return cls(asin=doc.get("asin", ""), at=at, brand=brand.lower(),
                   family=family_key(doc.get("title", ""), brand),
                   department=str(doc.get("department") or "uncategorised"),
                   category=str(doc.get("category") or "uncategorised"),
                   trend_only=is_trend_only(doc, at), trending=is_trending(doc, at),
                   ptype=product_type(doc.get("title", "")), ihash=ihash)

    def to_dict(self) -> dict:
        return {"asin": self.asin, "at": self.at, "brand": self.brand, "family": self.family,
                "department": self.department, "category": self.category, "trend_only": self.trend_only,
                "trending": self.trending, "ptype": self.ptype, "ihash": self.ihash}

    @classmethod
    def from_dict(cls, d: dict) -> "LogEntry":
        return cls(asin=d.get("asin", ""), at=d["at"], brand=d.get("brand", ""), family=d.get("family", ""),
                   department=d.get("department", ""), category=d.get("category", ""),
                   trend_only=bool(d.get("trend_only")), trending=bool(d.get("trending")),
                   ptype=d.get("ptype", ""), ihash=d.get("ihash", ""))


def log_from_docs(docs: list[dict]) -> list[LogEntry]:
    """Rebuild a log from the deals' own `posted` stamps (first run, or when the log is missing)."""
    out = []
    for d in docs:
        at = last_posted(d)
        if at:
            out.append(LogEntry.from_doc(d, at))
    return sorted(out, key=lambda e: e.at)


def merge_logs(*logs: list[LogEntry]) -> list[LogEntry]:
    """One entry per post. The same product logged twice within SAME_POST_HOURS (when it was
    booked, from its `posted` stamp, and when it went out, from the slot) is a single post: keep
    the later entry, and keep the type and photo hash if either copy has them."""
    out: list[LogEntry] = []
    last: dict[str, LogEntry] = {}
    for e in sorted((e for log in logs for e in log), key=lambda e: e.at):
        prev = last.get(e.asin)
        if prev is not None and e.at - prev.at < timedelta(hours=SAME_POST_HOURS):
            e = LogEntry(**{**prev.__dict__, **{k: v for k, v in e.__dict__.items() if v not in ("", None)}})
            out[out.index(prev)] = e
        else:
            out.append(e)
        last[e.asin] = e
    return out[-LOG_KEEP:]


def blocked(doc: dict, history: list[LogEntry], when: datetime) -> str | None:
    """Why this deal can't go out in this slot, or None."""
    if is_trend_only(doc, when):
        recent = [e for e in history if e.at <= when][-(TREND_EVERY - 1):]
        if any(e.trend_only for e in recent):
            return "trending post too soon"
    elif (doc.get("discount_pct") or 0) < MIN_SOCIAL_DISCOUNT:
        return "weak discount"
    brand = str(doc.get("brand") or "").strip().lower()
    fam = family_key(doc.get("title", ""), doc.get("brand"))
    ptype = product_type(doc.get("title", ""))
    cat = str(doc.get("category") or "uncategorised")
    day = ist_day(when)
    same_cat_today = 0
    for e in history:
        if e.at > when:
            continue
        age = when - e.at
        if e.asin == doc.get("asin"):
            continue  # the deal's own earlier posts: per-channel repeats are handled by the queue
        if e.family == fam and age < timedelta(days=FAMILY_DAYS):
            return "variant posted this week"
        if ptype and e.ptype == ptype and age < timedelta(days=TYPE_DAYS):
            return f"{ptype} posted in the last {TYPE_DAYS} days"
        if brand and e.brand == brand:
            if age < timedelta(hours=BRAND_HOURS):
                return "brand posted in the last 2 days"
            if e.category == cat and age < timedelta(days=BRAND_CATEGORY_DAYS):
                return "brand posted in this category this week"
        if cat != "uncategorised" and e.category == cat and ist_day(e.at) == day:
            same_cat_today += 1
    if same_cat_today >= CATEGORY_PER_DAY:
        return "category full today"
    return None


def recently_on(doc: dict, platform: str, when: datetime) -> bool:
    """Too soon to post this product on this channel again: within NEW_LOW_DAYS always, and
    within PRODUCT_DAYS unless the price is now NEW_LOW_PCT below what we posted."""
    stamp = (doc.get("posted") or {}).get(platform)
    if not isinstance(stamp, dict) or not stamp.get("at"):
        return False
    age = when - stamp["at"]
    if age < timedelta(days=NEW_LOW_DAYS):
        return True
    if age >= timedelta(days=PRODUCT_DAYS):
        return False
    last = stamp.get("price")
    return not (last and (doc.get("price") or 0) <= last * (1 - NEW_LOW_PCT / 100))


def last_posted(doc: dict) -> datetime | None:
    stamps = [v.get("at") for v in (doc.get("posted") or {}).values() if isinstance(v, dict) and v.get("at")]
    return max(stamps) if stamps else None


def score(doc: dict, history: list[LogEntry], when: datetime) -> float:
    if is_trend_only(doc, when):
        rank_ = int(doc.get("trend_rank") or 0)
        s = TREND_BASE + (10 if 0 < rank_ <= 10 else 0)  # top-10 sellers first
    else:
        s = float(doc.get("discount_pct") or 0)
        if is_trending(doc, when):
            s += TRENDING_BOOST  # a real deal on something people are buying a lot
    title = doc.get("title", "")
    if when.month in WINTER_MONTHS and is_winter_item(title):
        s += SEASON_BOOST
    if is_for_her(doc):
        s += WOMEN_BOOST
    if doc.get("source") == "trending":
        s += TRENDING_BOOST
    if 199 <= (doc.get("price") or 0) <= 2999:
        s += SWEET_SPOT_BOOST
    dept = str(doc.get("department") or "uncategorised")
    cat = str(doc.get("category") or "uncategorised")
    if dept == "uncategorised":
        s -= UNCATEGORISED_PENALTY
    seen = last_posted(doc)
    if seen is None:
        s += FRESH_BOOST
    elif when - seen < timedelta(days=RECENT_DAYS):
        s -= RECENT_PENALTY
    window = [e for e in history if e.at <= when][-DIVERSITY_WINDOW:]
    s -= SAME_CATEGORY_PENALTY * sum(e.category == cat for e in window)
    s -= SAME_DEPARTMENT_PENALTY * sum(e.department == dept for e in window)
    if window and window[-1].department == dept:
        s -= BACK_TO_BACK_PENALTY
    return s


def trend_slot(history: list[LogEntry], when: datetime) -> bool:
    """True when none of the last TREND_EVERY - 1 posts was a trending product: this slot is
    kept for one, so trending products go out about once in every TREND_EVERY posts."""
    recent = [e for e in history if e.at <= when][-(TREND_EVERY - 1):]
    return not any(e.trending for e in recent)


def rank(docs: list[dict], history: list[LogEntry], when: datetime) -> list[tuple[float, dict]]:
    """Eligible deals for `when`, best first."""
    out = []
    for d in docs:
        if blocked(d, history, when):
            continue
        out.append((score(d, history, when), d))
    out.sort(key=lambda x: -x[0])
    return out
