import { dealSlug, shortTitle } from "./format";

export type Deal = {
  asin: string;
  title: string;
  shortTitle: string;
  slug: string;
  price: number;
  originalPrice: number;
  savings: number;
  discountPct: number;
  currency: string;
  imageUrl: string;
  /** Product photos, main one first (at least the main image). */
  images: string[];
  url: string;
  active: boolean;
  /** ISO time the price was last checked */
  checkedAt: string;
  firstSeenAt: string;
  department: string;
  category: string;
  brand: string;
  gender: string;
  xStatus: "posted" | "unposted";
  /** Platforms this deal has gone out on (x, facebook, instagram, whatsapp) */
  postedOn: string[];
  /** Amazon popularity list it was on ("Best Sellers in Home & Kitchen"), if seen there lately */
  trendList: string;
  /** Its rank on that list when we checked (0 = unknown) */
  trendRank: number;
  /** Seen on an Amazon Best Sellers / Movers & Shakers list in the last TREND_DAYS */
  trending: boolean;
  /** Trending, but without a discount big enough to call it a deal: shown as "Trending", not "% off" */
  trendOnly: boolean;
};

/** A product stays "trending" this long after it was last seen on an Amazon popularity list. */
export const TREND_DAYS = 3;
/** Below this discount a product is not presented as a deal (backend models.DEAL_MIN_PCT). */
export const DEAL_MIN_PCT = 20;

/** "#3 in Best Sellers in Home & Kitchen" (short) or "#3 in Amazon's Best Sellers in Home & Kitchen when we checked". */
export function trendText(d: Pick<Deal, "trendList" | "trendRank">, short = false): string {
  if (!d.trendList) return "";
  if (short) return d.trendRank ? `#${d.trendRank} in ${d.trendList}` : d.trendList;
  const where = `Amazon's ${d.trendList}`;
  return d.trendRank ? `#${d.trendRank} in ${where} when we checked` : `In ${where} when we checked`;
}

function gallery(v: unknown, main: string): string[] {
  const list = Array.isArray(v) ? v.filter((x): x is string => typeof x === "string" && x.startsWith("https://")) : [];
  return list.length ? list : main ? [main] : [];
}

function iso(v: unknown): string {
  // duck-typed so it works with both the lite and the full Firestore SDK's Timestamp
  if (v && typeof v === "object" && "toDate" in v && typeof (v as { toDate: unknown }).toDate === "function") {
    return (v as { toDate: () => Date }).toDate().toISOString();
  }
  if (typeof v === "string") return v;
  return "";
}

export function toDeal(asin: string, d: Record<string, unknown>): Deal {
  const title = String(d.title ?? "");
  const price = Number(d.price ?? 0);
  const originalPrice = Number(d.original_price ?? price);
  return {
    asin,
    title,
    shortTitle: shortTitle(title),
    slug: dealSlug(title, asin),
    price,
    originalPrice,
    savings: Math.max(0, Math.round((originalPrice - price) * 100) / 100),
    discountPct: Number(d.discount_pct ?? 0),
    currency: String(d.currency ?? "INR"),
    imageUrl: String(d.image_url ?? ""),
    images: gallery(d.images, String(d.image_url ?? "")),
    url: String(d.url ?? ""),
    active: d.active === true,
    checkedAt: iso(d.updated_at) || iso(d.scraped_at),
    firstSeenAt: iso(d.first_seen_at),
    department: String(d.department ?? "uncategorised"),
    category: String(d.category ?? "uncategorised"),
    brand: String(d.brand ?? ""),
    gender: String(d.gender ?? ""),
    xStatus: d.x_status === "posted" ? "posted" : "unposted",
    postedOn: Object.keys((d.posted as Record<string, unknown>) ?? {}).filter((k) => !k.endsWith("_manual_at")),
    ...trendOf(d, Number(d.discount_pct ?? 0)),
  };
}

function trendOf(d: Record<string, unknown>, discountPct: number) {
  const trendList = String(d.trend_list ?? "");
  const trendRank = Number(d.trend_rank ?? 0) || 0;
  const at = Date.parse(iso(d.trend_at));
  const trending = !!trendList && Number.isFinite(at) && Date.now() - at < TREND_DAYS * 864e5;
  return { trendList: trending ? trendList : "", trendRank: trending ? trendRank : 0, trending, trendOnly: trending && discountPct < DEAL_MIN_PCT };
}
