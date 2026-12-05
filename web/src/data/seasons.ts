/**
 * Sale seasons shown in the app (a banner on Home and a sale screen) while they run.
 * Dates are India time, inclusive. Only one season shows at a time: the first one running.
 */
export type Season = {
  slug: string;
  /** Banner kicker, e.g. "Black Friday". */
  name: string;
  title: string;
  subtitle: string;
  /** YYYY-MM-DD, India time. */
  start: string;
  end: string;
  /** The sale screen lists live deals at this discount or more. */
  minDiscount: number;
  /** Optional buying guide to link from the sale screen. */
  guide?: string;
  /** Page on the website. */
  path: string;
  /** Banner colour. */
  color: string;
};

export const SEASONS: Season[] = [
  {
    slug: "black-friday-2026",
    name: "Black Friday",
    title: "Black Friday deals",
    subtitle: "Every Amazon deal at 40% off or more, re-checked every few hours.",
    start: "2026-11-24",
    end: "2026-12-01",
    minDiscount: 40,
    path: "/black-friday",
    color: "#16181d",
  },
  {
    slug: "christmas-2026",
    name: "Christmas",
    title: "Christmas gift deals",
    subtitle: "Gifts at 40% off or more, plus our guide to great gifts under ₹500.",
    start: "2026-12-02",
    end: "2026-12-25",
    minDiscount: 40,
    guide: "christmas-gifts-under-500",
    path: "/guides/christmas-gifts-under-500",
    color: "#b4232a",
  },
];
