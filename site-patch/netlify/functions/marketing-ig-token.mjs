// POST /api/marketing/ig-token {"token": "..."} — coffre du jeton Instagram pour le répondeur.
// Appelé par le moteur après chaque renouvellement (jeton de 60 jours). Protégé par MARKETING_FEED_TOKEN.
import { getStore } from "@netlify/blobs";

export default async (req) => {
  const tok = process.env.MARKETING_FEED_TOKEN;
  if (req.method !== "POST" || !tok || req.headers.get("authorization") !== `Bearer ${tok}`) {
    return new Response("Unauthorized", { status: 401 });
  }
  const { token } = await req.json().catch(() => ({}));
  if (typeof token !== "string" || token.length < 40) return Response.json({ ok: false }, { status: 400 });
  await getStore("noctra-marketing").set("ig/token", token);
  return Response.json({ ok: true });
};
export const config = { path: "/api/marketing/ig-token" };
