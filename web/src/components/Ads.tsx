"use client";

import { useEffect, useRef } from "react";
import { ADSENSE_CLIENT, AD_SLOTS, adsEnabled } from "@/lib/ads";
import s from "./ads.module.css";

declare global {
  interface Window {
    adsbygoogle?: unknown[];
  }
}

/** The AdSense code now sits in the root layout's <head> (as AdSense verification expects). Kept as a
 * no-op so the pages that render it still build. */
export function AdsScript() {
  return null;
}

/** One labelled ad unit, kept apart from the Amazon buttons so it can't be mistaken for a deal. */
export function AdSlot({ kind = "display" }: { kind?: keyof typeof AD_SLOTS }) {
  const slot = AD_SLOTS[kind];
  const pushed = useRef(false);
  useEffect(() => {
    if (!adsEnabled() || !slot || pushed.current) return;
    pushed.current = true;
    try {
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    } catch {
      // An ad blocker or a slow script only costs the ad.
    }
  }, [slot]);
  if (!adsEnabled() || !slot) return null;
  return (
    <aside className={s.ad} aria-label="Advertisement">
      <span className={s.label}>Advertisement</span>
      <ins
        className="adsbygoogle"
        style={{ display: "block" }}
        data-ad-client={ADSENSE_CLIENT}
        data-ad-slot={slot}
        {...(kind === "article"
          ? { "data-ad-layout": "in-article", "data-ad-format": "fluid" }
          : { "data-ad-format": "auto", "data-full-width-responsive": "true" })}
      />
    </aside>
  );
}
