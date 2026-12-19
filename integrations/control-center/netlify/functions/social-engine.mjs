// NOCTRA Control Center — module « Instagram & Prospection » (NOCTRA SOCIAL ENGINE)
// À ajouter au projet Netlify du Control Center (AUCUNE modification du site public agencenoctra.com).
//
// GET  /.netlify/functions/social-engine          → flux déchiffré, filtré selon le rôle (admin | kevin)
// POST /.netlify/functions/social-engine          → { prospect, statut, note } : suivi commercial (Netlify Blobs)
//
// Variables d'environnement Netlify (Site settings → Environment variables) :
//   NOCTRA_CRM_KEY   même clé que le Secret GitHub du moteur (32 octets en base64)
//   SOCIAL_FEED_URL  https://raw.githubusercontent.com/koutsiosnathanael-create/noctra-social-engine/main/data/crm/control-center.enc
//
// Rôle : lu depuis l'authentification existante du Control Center. Adapter getRole() à son mécanisme
// (Netlify Identity : context.clientContext.user.app_metadata.roles). Sans utilisateur authentifié → 401.
import nacl from "tweetnacl";
import { getStore } from "@netlify/blobs";

const ROLES = {
  admin: ["prospects", "top3", "taches", "publications", "statistiques", "alertes", "systeme"],
  kevin: ["prospects", "top3", "taches", "publications"],
};
const STATUTS = ["nouveau", "contacte", "relance", "maquette", "gagne", "perdu"];

export function decrypt(b64, keyB64) {
  const raw = Buffer.from(Buffer.from(b64.trim(), "ascii").toString("ascii"), "base64");
  const nonce = raw.subarray(0, 24), box = raw.subarray(24);
  const out = nacl.secretbox.open(new Uint8Array(box), new Uint8Array(nonce), new Uint8Array(Buffer.from(keyB64, "base64")));
  if (!out) throw new Error("flux illisible (clé différente ?)");
  return JSON.parse(Buffer.from(out).toString("utf8"));
}

export function forRole(feed, role) {
  const allowed = ROLES[role] || [];
  return Object.fromEntries(Object.entries(feed).filter(([k]) => k === "genere_le" || allowed.includes(k)));
}

function getRole(context) {
  const roles = context?.clientContext?.user?.app_metadata?.roles || [];
  if (roles.includes("admin")) return "admin";
  if (roles.includes("kevin") || roles.includes("commercial")) return "kevin";
  return null;
}

export default async (req, context) => {
  const role = getRole(context);
  if (!role) return new Response("Non autorisé", { status: 401 });
  const suivi = getStore("social-engine-suivi");
  if (req.method === "POST") {
    const { prospect, statut, note } = await req.json();
    if (!prospect || (statut && !STATUTS.includes(statut))) return new Response("Requête invalide", { status: 400 });
    const prev = (await suivi.get(prospect, { type: "json" })) || { historique: [] };
    prev.statut = statut || prev.statut;
    prev.historique.push({ at: new Date().toISOString(), par: role, statut, note: (note || "").slice(0, 500) });
    await suivi.setJSON(prospect, prev);
    return Response.json({ ok: true, ...prev });
  }
  const r = await fetch(process.env.SOCIAL_FEED_URL, { cache: "no-store" });
  if (!r.ok) return new Response("Flux indisponible", { status: 502 });
  const feed = forRole(decrypt(await r.text(), process.env.NOCTRA_CRM_KEY), role);
  if (feed.prospects) {                     // statuts saisis dans le Control Center (prioritaires sur le flux)
    for (const p of feed.prospects) {
      const s = await suivi.get(p.id, { type: "json" });
      if (s) { p.statut_crm = s.statut || p.statut_crm; p.historique = s.historique; }
    }
  }
  return Response.json(feed, { headers: { "Cache-Control": "no-store" } });
};
