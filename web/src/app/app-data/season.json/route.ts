/**
 * Sale seasons for the mobile app. The app picks the one running today (India time) itself,
 * so a season starts and ends on time even between site builds.
 */
import { SEASONS } from "@/data/seasons";

export const dynamic = "force-static";

export async function GET() {
  return Response.json({ version: 1, seasons: SEASONS });
}
