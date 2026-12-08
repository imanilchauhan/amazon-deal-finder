import type { Metadata } from "next";
import { IgFeed } from "./IgFeed";
import s from "./ig.module.css";

export const metadata: Metadata = {
  title: "Deals from our Instagram",
  description: "Every deal we post on Instagram, newest first, with the link to buy it on Amazon.",
  alternates: { canonical: "/ig" },
  robots: { index: false, follow: true },
};

export default function InstagramDeals() {
  return (
    <main className={s.page}>
      <header className={s.hero}>
        <p className={s.kicker}>From @crush_cart_deals</p>
        <h1>The deals from our Instagram</h1>
        <p className={s.lead}>Newest post first. Tap Buy to open it on Amazon.</p>
      </header>
      <IgFeed />
    </main>
  );
}
