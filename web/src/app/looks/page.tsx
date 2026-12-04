import type { Metadata } from "next";
import { LooksBrowser } from "@/components/LooksBrowser";
import s from "@/components/looks.module.css";
import { getActiveProducts } from "@/lib/deals";
import { resolveLooks } from "@/lib/looks";
import { PRICE_DISCLAIMER } from "@/lib/site";

export const metadata: Metadata = {
  title: "Shirt + Pant Combos: Colour Combinations That Always Work",
  description:
    "Shirt and pant colour combinations for men and women, white + navy, light blue + beige, black + khaki, with real products on Amazon India for each and the price for both.",
  alternates: { canonical: "/looks" },
};

export default async function LooksPage() {
  const looks = resolveLooks(await getActiveProducts());
  return (
    <main className={s.page}>
      <LooksBrowser looks={looks} />
      <p className={s.asof}>
        #ad · As an Amazon Associate we earn from qualifying purchases. {PRICE_DISCLAIMER}
      </p>
    </main>
  );
}
