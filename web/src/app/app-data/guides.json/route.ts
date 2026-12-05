/**
 * Buying guides for the mobile app: the advice text plus the ASINs of the live deals that match,
 * worked out with the site from the same product cache. The app looks the ASINs up in catalog.json.
 */
import { GUIDES, matchesGuide } from "@/data/guides";
import { getDeals, lastChecked } from "@/lib/deals";

export const dynamic = "force-static";

export async function GET() {
  const deals = await getDeals();
  const guides = GUIDES.map((g) => ({
    slug: g.slug,
    title: g.h1,
    description: g.description,
    reviewed: g.reviewed,
    intro: g.intro,
    sections: g.sections,
    faq: g.faq,
    dealsHeading: g.dealsHeading,
    asins: deals.filter((d) => matchesGuide(d, g.match)).map((d) => d.asin),
  }));
  return Response.json({ version: 1, checked: lastChecked(deals), guides });
}
