"use client";
/* eslint-disable @next/next/no-img-element -- Amazon product images are linked, not proxied */
import Link from "next/link";
import { useEffect, useState } from "react";
import { CATALOG_URL } from "@/lib/catalog-url";
import { type Deal, toDeal } from "@/lib/deal-model";
import { istDateTime, money } from "@/lib/format";
import s from "./ig.module.css";

/** How far back the page goes, and how many posts it shows at most. */
const DAYS = 7;
const MAX = 60;
/** Amazon rule: a price may be shown for at most 24 hours after we checked it. */
const PRICE_HOURS = 24;

type Post = { deal: Deal; due: number };
type Raw = Record<string, unknown> & { posted?: Record<string, { at?: string; due?: string }> };

/** Instagram posts that have already gone live, newest first. */
export function igPosts(deals: Record<string, Raw>, now: number): Post[] {
  const out: Post[] = [];
  for (const [asin, d] of Object.entries(deals)) {
    const ig = d.posted?.instagram;
    const due = Date.parse(ig?.due || ig?.at || "");
    if (!Number.isFinite(due) || due > now || now - due > DAYS * 864e5) continue;
    out.push({ deal: toDeal(asin, d), due });
  }
  return out.sort((a, b) => b.due - a.due).slice(0, MAX);
}

function dayLabel(t: number, now: number): string {
  const day = (x: number) => new Date(x + 5.5 * 36e5).toISOString().slice(0, 10);
  if (day(t) === day(now)) return "Today";
  if (day(t) === day(now - 864e5)) return "Yesterday";
  return new Date(t).toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "short", timeZone: "Asia/Kolkata" });
}

function postTime(t: number): string {
  return new Date(t).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" });
}

export function IgFeed() {
  const [posts, setPosts] = useState<Post[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [now, setNow] = useState(0);

  useEffect(() => {
    let live = true;
    const t = Date.now();
    fetch(CATALOG_URL, { cache: "no-store" })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((snap: { deals?: Record<string, Raw> }) => {
        if (!live) return;
        setNow(t);
        setPosts(igPosts(snap.deals ?? {}, t));
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, []);

  if (failed) {
    return (
      <p className={s.empty}>
        Couldn&apos;t load our Instagram deals right now. <Link href="/deals">See today&apos;s deals →</Link>
      </p>
    );
  }
  if (!posts) {
    return (
      <ol className={s.list} aria-busy="true">
        {[0, 1, 2].map((i) => (
          <li key={i} className={`${s.item} ${s.skeleton}`} />
        ))}
      </ol>
    );
  }
  if (!posts.length) {
    return (
      <p className={s.empty}>
        No Instagram posts in the last week. <Link href="/deals">See today&apos;s deals →</Link>
      </p>
    );
  }

  const days = posts.map((p) => dayLabel(p.due, now));
  return (
    <>
      <ol className={s.list}>
        {posts.map(({ deal, due }, i) => {
          const head = i === 0 || days[i] !== days[i - 1] ? days[i] : "";
          const checked = Date.parse(deal.checkedAt);
          const fresh = deal.active && Number.isFinite(checked) && now - checked < PRICE_HOURS * 36e5;
          return (
            <li key={deal.asin} className={s.group}>
              {head && <h2 className={s.day}>{head}</h2>}
              <article className={`${s.item} ${i === 0 ? s.latest : ""}`}>
                <img src={deal.imageUrl} alt="" width={96} height={96} loading={i < 4 ? "eager" : "lazy"} />
                <div className={s.body}>
                  <p className={s.meta}>
                    {i === 0 && <span className={s.newest}>Latest post</span>}
                    Posted {postTime(due)}
                  </p>
                  <h3 className={s.title}>{deal.shortTitle}</h3>
                  {fresh ? (
                    <p className={s.price}>
                      <strong>{money(deal.price, deal.currency)}</strong>
                      {deal.originalPrice > deal.price && <s>{money(deal.originalPrice, deal.currency)}</s>}
                      {deal.discountPct > 0 && <span className={s.off}>{deal.discountPct}% off</span>}
                      <span className={s.asof}>as of {istDateTime(deal.checkedAt)}</span>
                    </p>
                  ) : (
                    <p className={s.asof}>{deal.active ? "Check today's price on Amazon" : "This deal has ended"}</p>
                  )}
                  {deal.active ? (
                    <a className={s.buy} href={deal.url} target="_blank" rel="sponsored nofollow noopener">
                      Buy on Amazon →
                    </a>
                  ) : (
                    <Link className={s.more} href="/deals">
                      See today&apos;s deals →
                    </Link>
                  )}
                </div>
              </article>
            </li>
          );
        })}
      </ol>
      <p className={s.note}>
        #ad As an Amazon Associate we earn from qualifying purchases. Prices and availability change fast on Amazon;
        the price on Amazon at the time of purchase applies.
      </p>
    </>
  );
}
