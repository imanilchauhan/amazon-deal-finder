/**
 * Outfit combos ("Looks") for the mobile app. Pieces are listed by ASIN; the app looks them up
 * in catalog.json and only shows a look when every piece has a live price.
 */
import { LOOKS } from "@/data/looks";

export const dynamic = "force-static";

export async function GET() {
  return Response.json({ version: 1, looks: LOOKS });
}
