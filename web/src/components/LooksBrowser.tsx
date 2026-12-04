"use client";
/* eslint-disable @next/next/no-img-element -- Amazon product images are linked, not proxied */
import Link from "next/link";
import { useMemo, useState } from "react";
import { istDateTime, money } from "@/lib/format";
import type { ResolvedLook } from "@/lib/looks";
import { LookCard } from "./LookCard";
import s from "./looks.module.css";

const FILTERS = [
  { id: "all", label: "All combos" },
  { id: "him", label: "Shirt + pant (him)" },
  { id: "her", label: "Top + jeans (her)" },
  { id: "cheap", label: "Pair under ₹1,000" },
] as const;
type F = (typeof FILTERS)[number]["id"];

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

/** /looks: demo-style header with filter chips, a grid of combo cards, then each look in detail. */
export function LooksBrowser({ looks }: { looks: ResolvedLook[] }) {
  const [f, setF] = useState<F>("all");
  const shown = useMemo(
    () => looks.filter((l) => f === "all" || (f === "cheap" ? l.who !== "couple" && l.total < 1000 : l.who === f)),
    [looks, f],
  );
  return (
    <>
      <section className={s.hero}>
        <div>
          <span className={s.eyebrow}>Shirt + pant combos</span>
          <h1>Colour combos that always work</h1>
          <p>
            The pairings stylists swear by, white + navy, light blue + beige, black + khaki, with a real shirt and a real pant on
            Amazon for each. Buy the pair or just the piece you&apos;re missing.
          </p>
        </div>
        <div className={s.chips} role="group" aria-label="Filter looks">
          {FILTERS.map((x) => (
            <button key={x.id} type="button" aria-pressed={x.id === f} onClick={() => setF(x.id)}>
              {x.label}
            </button>
          ))}
        </div>
      </section>
      {looks.length === 0 && <p>We&apos;re checking today&apos;s prices for these looks. Back in a few hours.</p>}
      {looks.length > 0 && shown.length === 0 && <p>No look matches that filter today.</p>}
      <div className={s.grid}>
        {shown.map((l) => (
          <LookCard key={l.slug} look={l} />
        ))}
      </div>
      {shown.map((l) => (
        <LookBlock key={l.slug} look={l} />
      ))}
    </>
  );
}
