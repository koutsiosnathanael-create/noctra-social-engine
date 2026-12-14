// POST /api/marketing/pause {"paused": true|false} — bouton d'arrêt d'urgence de l'admin NOCTRA.
// Écrit la variable GitHub PUBLISHING_PAUSED, lue par le moteur avant CHAQUE publication.
// Sécurité : clé admin (ADMIN_MARKETING_KEY) + jeton GitHub limité à ce dépôt, droit « Variables » seulement.
export default async (req) => {
  if (req.method !== "POST") return new Response("Method Not Allowed", { status: 405 });
  const key = process.env.ADMIN_MARKETING_KEY;
  if (!key || req.headers.get("x-admin-key") !== key) return new Response("Unauthorized", { status: 401 });
  const { paused } = await req.json().catch(() => ({}));
  const repo = process.env.SOCIAL_ENGINE_REPO, gh = process.env.SOCIAL_ENGINE_GH_TOKEN;
  if (!repo || !gh) return Response.json({ ok: false, error: "Dépôt GitHub non configuré" }, { status: 500 });
  const headers = { authorization: `Bearer ${gh}`, accept: "application/vnd.github+json", "content-type": "application/json" };
  const value = paused ? "true" : "false";
  let r = await fetch(`https://api.github.com/repos/${repo}/actions/variables/PUBLISHING_PAUSED`,
    { method: "PATCH", headers, body: JSON.stringify({ name: "PUBLISHING_PAUSED", value }) });
  if (r.status === 404) r = await fetch(`https://api.github.com/repos/${repo}/actions/variables`,
    { method: "POST", headers, body: JSON.stringify({ name: "PUBLISHING_PAUSED", value }) });
  return Response.json({ ok: r.ok, paused: !!paused }, { status: r.ok ? 200 : 502 });
};
export const config = { path: "/api/marketing/pause" };
