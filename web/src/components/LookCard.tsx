/* eslint-disable @next/next/no-img-element -- Amazon product images are linked, not proxied */
import Link from "next/link";
import { money } from "@/lib/format";
import type { ResolvedLook } from "@/lib/looks";
import s from "./looks.module.css";

const WHO = { him: "For him", her: "For her", couple: "His & hers" } as const;

/** A combo card: the pieces side by side with a "+", colours, and the price for all of them. */
export function LookCard({ look }: { look: ResolvedLook }) {
  return (
    <article className={s.card} data-who={look.who}>
      <Link href={`/looks#${look.slug}`} className={s.shots} aria-label={`${look.name}: see the look`}>
        {look.pieces.map((p, i) => (
          <span key={p.deal.asin} className={s.shot}>
            <img src={p.deal.imageUrl} alt={p.deal.shortTitle} loading="lazy" decoding="async" />
            {i < look.pieces.length - 1 && <span className={s.plus} aria-hidden="true">+</span>}
          </span>
        ))}
        <span className={s.who}>{WHO[look.who]}</span>
      </Link>
      <div className={s.meta}>
        <span className={s.swatches} aria-hidden="true">
          {look.palette.map((c) => (
            <span key={c} style={{ background: c }} />
          ))}
        </span>
        <span>{look.occasion}</span>
      </div>
      <h3 className={s.name}>
        <Link href={`/looks#${look.slug}`}>{look.name}</Link>
      </h3>
      <p className={s.price}>
        {look.pieces.length === 2 ? "Both" : "All"} for <b>{money(look.total)}</b>
        {look.save > 0 && (
          <>
            {" "}
            <s>{money(look.mrp)}</s> <span className={s.save}>· save {money(look.save)}</span>
          </>
        )}
      </p>
    </article>
  );
}
