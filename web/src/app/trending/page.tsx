import type { Metadata } from "next";
import { DealGrid } from "@/components/DealGrid";
import { JsonLd } from "@/components/SiteChrome";
import { getActiveProducts, lastChecked } from "@/lib/deals";
import { istDateTime } from "@/lib/format";
import { PRICE_DISCLAIMER, SITE } from "@/lib/site";
import { withoutVariants } from "@/lib/variants";
import s from "../page.module.css";

export const metadata: Metadata = {
  title: "Trending on Amazon India Today – Best Sellers People Are Buying",
  description:
    "What India is buying on Amazon right now: top products from Amazon's Best Sellers lists, checked every few hours, with today's price and discount.",
  alternates: { canonical: "/trending" },
  openGraph: { url: "/trending" },
};

export default async function TrendingPage() {
  const products = await getActiveProducts();
  const trending = withoutVariants(products.filter((d) => d.trending)).sort(
    (a, b) => (a.trendRank || 99) - (b.trendRank || 99) || b.discountPct - a.discountPct,
  );
  const checked = lastChecked(trending);
  return (
    <main>
      <JsonLd
        data={{
          "@context": "https://schema.org",
          "@type": "ItemList",
          name: "Trending on Amazon India",
          numberOfItems: trending.length,
          itemListElement: trending.map((d, i) => ({ "@type": "ListItem", position: i + 1, url: `${SITE.url}/deals/${d.slug}`, name: d.shortTitle })),
        }}
      />
      <section className={s.hero}>
        <h1>📈 Trending on Amazon right now</h1>
        <p className={s.lead}>
          {trending.length} products India is buying today, from Amazon&apos;s Best Sellers lists. Some are discounted, some
          aren&apos;t: these are simply what people are ordering. Best rank first.
          {checked && <> Last checked {istDateTime(checked)}.</>}
        </p>
      </section>
      {trending.length ? <DealGrid deals={trending} /> : <p className={s.lead}>We&apos;re checking Amazon&apos;s lists. Back in a few hours.</p>}
      <p className={s.note}>#ad · As an Amazon Associate we earn from qualifying purchases. {PRICE_DISCLAIMER}</p>
    </main>
  );
}
