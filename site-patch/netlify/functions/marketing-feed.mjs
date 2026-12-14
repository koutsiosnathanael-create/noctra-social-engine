// GET /api/marketing/feed?since=ISO — flux ANONYME des demandes pour NOCTRA SOCIAL ENGINE (GitHub Actions).
// Protégé par un jeton (variable Netlify MARKETING_FEED_TOKEN = secret GitHub LEADS_FEED_TOKEN).
import { listEvents } from "./_marketing.mjs";

export default async (req) => {
  const tok = process.env.MARKETING_FEED_TOKEN;
  if (!tok || req.headers.get("authorization") !== `Bearer ${tok}`) return new Response("Unauthorized", { status: 401 });
  const since = new URL(req.url).searchParams.get("since") || "";
  return Response.json(await listEvents(since), { headers: { "cache-control": "no-store" } });
};
export const config = { path: "/api/marketing/feed" };
