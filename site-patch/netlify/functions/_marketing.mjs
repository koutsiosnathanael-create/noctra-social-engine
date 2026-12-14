// NOCTRA — module marketing commun aux fonctions du site (Netlify, offre gratuite).
// - onLead() : à appeler UNE fois dans la fonction existante qui reçoit les demandes (maquette, devis, contact).
//   1) enregistre un événement ANONYME (date, type, origine UTM) pour le tableau de bord ;
//   2) prévient Kevin immédiatement sur Telegram (gratuit), avec les coordonnées pour rappeler.
// Les coordonnées ne sont jamais stockées par ce module : elles restent là où le site les range déjà.
import { getStore } from "@netlify/blobs";

const STORE = "noctra-marketing";
const ALLOWED_UTM = ["utm_source", "utm_medium", "utm_campaign", "utm_content"];

export function cleanUtm(utm = {}) {
  const out = {};
  for (const k of ALLOWED_UTM) {
    if (typeof utm[k] === "string" && utm[k]) out[k] = utm[k].toLowerCase().replace(/[^a-z0-9_-]/g, "-").slice(0, 80);
  }
  return out;
}

export function leadMessage(lead, type, utm) {
  const esc = (s) => String(s ?? "").replace(/[<>&]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;" })[c]).slice(0, 300);
  const origin = utm.utm_source ? `${utm.utm_source}${utm.utm_content ? " · " + utm.utm_content : ""}` : "site (direct)";
  return [
    `<b>🔵 Nouvelle demande ${type === "maquette" ? "de maquette" : type === "devis" ? "de devis" : "de contact"}</b>`,
    lead.name && `👤 ${esc(lead.name)}`,
    lead.company && `🏢 ${esc(lead.company)}`,
    lead.phone && `📞 ${esc(lead.phone)}`,
    lead.email && `✉️ ${esc(lead.email)}`,
    lead.activity && `🔧 ${esc(lead.activity)}`,
    `📍 Origine : ${esc(origin)}`,
    `À rappeler rapidement.`,
  ].filter(Boolean).join("\n");
}

export async function notifyKevin(text, fetchImpl = fetch) {
  const token = process.env.TELEGRAM_BOT_TOKEN, chats = (process.env.TELEGRAM_CHAT_IDS || "").split(",").filter(Boolean);
  if (!token || !chats.length) return { sent: 0, reason: "Telegram non configuré" };
  let sent = 0;
  for (const chat_id of chats) {
    try {
      const r = await fetchImpl(`https://api.telegram.org/bot${token}/sendMessage`, {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ chat_id: chat_id.trim(), text, parse_mode: "HTML", disable_web_page_preview: true }),
      });
      if (r.ok) sent++;
    } catch { /* une notification ratée ne bloque jamais l'enregistrement de la demande */ }
  }
  return { sent };
}

export async function onLead(lead, { type = "maquette", utm = {} } = {}, deps = {}) {
  const store = deps.store || getStore(STORE);
  const event = { at: new Date().toISOString(), type, ...cleanUtm(utm) };
  try { await store.setJSON(`events/${event.at}-${Math.random().toString(36).slice(2, 8)}`, event); } catch { /* idem */ }
  const notif = await notifyKevin(leadMessage(lead, type, cleanUtm(utm)), deps.fetch);
  return { event, notif };
}

export async function listEvents(since = "", deps = {}) {
  const store = deps.store || getStore(STORE);
  const { blobs } = await store.list({ prefix: "events/" });
  const keys = blobs.map((b) => b.key).filter((k) => k.slice(7) > since).sort().slice(-2000);
  return Promise.all(keys.map((k) => store.get(k, { type: "json" })));
}
