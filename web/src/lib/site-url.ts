// The public address of the site. cartcrush.pages.dev (and preview URLs) only redirect to
// cartcrush.in, so they must never end up in canonical tags, the sitemap or robots.txt: an
// old NEXT_PUBLIC_SITE_URL left in the Cloudflare build settings would otherwise do exactly that.
const PRIMARY = "https://cartcrush.in";

export function siteUrl(raw = process.env.NEXT_PUBLIC_SITE_URL): string {
  const v = (raw || "").trim().replace(/\/$/, "");
  if (!v || /\.pages\.dev$/i.test(v) || !/^https:\/\//.test(v)) return PRIMARY;
  return v;
}
