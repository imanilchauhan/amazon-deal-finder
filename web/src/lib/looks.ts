import { LOOKS, type Look } from "@/data/looks";
import type { Deal } from "./deal-model";

export type LookPiece = { role: string; deal: Deal };
export type ResolvedLook = Look & { pieces: LookPiece[]; total: number; mrp: number; save: number; checkedAt: string };

/** Looks whose every piece has a live price (prices older than 24 hours are never shown). */
export function resolveLooks(products: Deal[]): ResolvedLook[] {
  const byAsin = new Map(products.map((d) => [d.asin, d]));
  const out: ResolvedLook[] = [];
  for (const l of LOOKS) {
    const pieces = l.items.map((i) => ({ role: i.role, deal: byAsin.get(i.asin) }));
    if (pieces.some((p) => !p.deal || !p.deal.imageUrl || !(p.deal.price > 0))) continue;
    const ok = pieces as LookPiece[];
    const total = ok.reduce((s, p) => s + p.deal.price, 0);
    const mrp = ok.reduce((s, p) => s + Math.max(p.deal.originalPrice || 0, p.deal.price), 0);
    const checkedAt = ok.map((p) => p.deal.checkedAt).filter(Boolean).sort()[0] ?? "";
    out.push({ ...l, pieces: ok, total, mrp, save: Math.max(0, mrp - total), checkedAt });
  }
  return out;
}
