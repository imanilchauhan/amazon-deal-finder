/* eslint-disable @next/next/no-img-element -- Amazon product images are linked, not proxied */
import type { Metadata } from "next";
import Link from "next/link";
import c from "@/components/content.module.css";
import s from "@/components/looks.module.css";
import { getActiveProducts } from "@/lib/deals";
import { istDateTime, money } from "@/lib/format";
import { resolveLooks, type ResolvedLook } from "@/lib/looks";
import { PRICE_DISCLAIMER } from "@/lib/site";

export const metadata: Metadata = {
  title: "Shirt + Pant Combos: Colour Combinations That Always Work",
  description:
    "Shirt and pant colour combinations for men and women, white + navy, light blue + beige, black + khaki, with real products on Amazon India for each and the price for both.",
  alternates: { canonical: "/looks" },
};

const GROUPS = [
  { who: "him", title: "For him: shirt + pant" },
  { who: "her", title: "For her: top + jeans" },
  { who: "couple", title: "His & hers" },
] as const;

function LookBlock({ look }: { look: ResolvedLook }) {
  return (
    <section id={look.slug} className={s.look} aria-labelledby={`${look.slug}-h`}>
      <div className={s.shots}>
        {look.pieces.map((p, i) => (
          <a key={p.deal.asin} className={s.shot} href={p.deal.url} target="_blank" rel="sponsored nofollow noopener" aria-label={`${p.role}: ${p.deal.shortTitle} on Amazon`}>
            <img src={p.deal.imageUrl} alt={p.deal.shortTitle} loading="lazy" decoding="async" />
            {i < look.pieces.length - 1 && <span className={s.plus} aria-hidden="true">+</span>}
          </a>
        ))}
      </div>
      <div className={s.info}>
        <div className={s.meta}>
          <span className={s.swatches} aria-hidden="true">
            {look.palette.map((col) => (
              <span key={col} style={{ background: col }} />
            ))}
          </span>
          <span>{look.occasion}</span>
        </div>
        <h2 id={`${look.slug}-h`}>{look.name}</h2>
        <p>{look.why}</p>
        <ol className={s.tips}>
          {look.tips.map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ol>
        <div className={s.pieces}>
          {look.pieces.map((p) => (
            <div key={p.deal.asin} className={s.piece}>
              <img src={p.deal.imageUrl} alt="" loading="lazy" />
              <div>
                <small>{p.role}</small>
                <Link className={s.t} href={`/deals/${p.deal.slug}`}>
                  {p.deal.shortTitle}
                </Link>
                <span>
                  <b>{money(p.deal.price, p.deal.currency)}</b>
                  {p.deal.discountPct > 0 && ` · ${p.deal.discountPct}% off`}
                </span>
              </div>
              <a className={s.buy} href={p.deal.url} target="_blank" rel="sponsored nofollow noopener">
                Buy on Amazon
              </a>
            </div>
          ))}
        </div>
        <p className={s.total}>
          {look.pieces.length === 2 ? "Both" : "All"} for <b>{money(look.total)}</b>
          {look.save > 0 && <span className={s.save}> · save {money(look.save)}</span>}
        </p>
        {look.checkedAt && <p className={s.asof}>Prices as of {istDateTime(look.checkedAt)} IST. Sold separately.</p>}
      </div>
    </section>
  );
}

export default async function LooksPage() {
  const looks = resolveLooks(await getActiveProducts());
  return (
    <main>
      <article className={c.article}>
        <h1>Shirt + pant combos that always work</h1>
        <p>
          The colour pairings stylists swear by, each with a real shirt and a real pant (or top and jeans) on Amazon India. Buy the
          pair, or just the piece you&apos;re missing. We re-check every price every few hours.
        </p>
      </article>
      <div className={s.page}>
        {looks.length === 0 && <p>We&apos;re checking today&apos;s prices for these looks. Back in a few hours.</p>}
        {GROUPS.map((g) => {
          const list = looks.filter((l) => l.who === g.who);
          if (!list.length) return null;
          return (
            <div key={g.who} style={{ display: "flex", flexDirection: "column", gap: 20 }}>
              <h2 className={s.groupHead}>{g.title}</h2>
              {list.map((l) => (
                <LookBlock key={l.slug} look={l} />
              ))}
            </div>
          );
        })}
        <p className={s.asof}>
          #ad · As an Amazon Associate we earn from qualifying purchases. {PRICE_DISCLAIMER}
        </p>
      </div>
    </main>
  );
}
