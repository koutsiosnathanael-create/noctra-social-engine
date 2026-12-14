// Répondeur Instagram NOCTRA — répond UNIQUEMENT aux messages reçus (jamais de prospection sortante).
// Qualifie la demande en 5 questions, puis transmet un résumé à Kevin sur Telegram.
// Se présente comme « assistant automatique » ; « humain » à tout moment = arrêt et passage à l'équipe.
// Si vous répondez vous-même dans la conversation, l'assistant se tait pour ce contact pendant 7 jours.
//
// Variables Netlify : IG_APP_SECRET, IG_WEBHOOK_VERIFY_TOKEN, IG_USER_ID, DM_BOT_ENABLED=true,
// (jeton : coffre « ig/token » alimenté par le moteur, sinon IG_ACCESS_TOKEN), TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_IDS.
import crypto from "node:crypto";
import { getStore } from "@netlify/blobs";
import { notifyKevin } from "./_marketing.mjs";

const STEPS = [
  { key: "activite", ask: "Pour gagner du temps, quelle est votre activité ?" },
  { key: "ville", ask: "Merci ! Dans quelle ville ou région travaillez-vous ?" },
  { key: "site", ask: "Avez-vous déjà un site internet ? Si oui, envoyez-nous son adresse (sinon, répondez « non »)." },
  { key: "objectif", ask: "Quel est votre objectif principal : plus d'appels, plus de demandes de devis, une meilleure image… ?" },
  { key: "contact", ask: "Parfait. À quel numéro de téléphone ou adresse e-mail pouvons-nous vous joindre pour votre maquette gratuite ?" },
];
const HELLO = "Bonjour et merci pour votre message 👋 Ici l'assistant automatique de NOCTRA : je prends quelques informations, puis un membre de l'équipe vous répond personnellement. (Écrivez « humain » à tout moment pour parler directement à l'équipe.)";
const DONE = "Merci beaucoup ! Kevin, de l'équipe NOCTRA, vous contacte très vite pour préparer votre maquette personnalisée, gratuite et sans engagement.";
const HANDOFF = "Bien noté : un membre de l'équipe NOCTRA vous répond personnellement dès que possible.";
const CONTACT_RE = /(\+?\d[\d .\/-]{7,}\d)|([^\s@]+@[^\s@]+\.[a-z]{2,})/i;

export function verifySignature(raw, header, secret) {
  if (!header || !secret) return false;
  const expected = "sha256=" + crypto.createHmac("sha256", secret).update(raw).digest("hex");
  const a = Buffer.from(header), b = Buffer.from(expected);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

export function qualify(c) {
  let s = 0;
  if (c.contact && CONTACT_RE.test(c.contact)) s += 2;
  if (c.objectif && c.objectif.length > 3) s += 1;
  if (c.site && !/^non\b/i.test(c.site)) s += 1;        // site existant = refonte possible
  if (/li[eè]ge|namur|bruxelles|wallonie|belgique|charleroi|mons|verviers|huy|seraing|flémalle|flemalle/i.test(c.ville || "")) s += 1;
  return s >= 4 ? "🔥 chaud" : s >= 2 ? "🌤 tiède" : "❄️ froid";
}

export async function handleText({ sender, text, store, send, notify, now = Date.now() }) {
  const key = `dm/${sender}`;
  const conv = (await store.get(key, { type: "json" })) || { step: -1, answers: {}, created: now };
  if (conv.mutedUntil && conv.mutedUntil > now) return { action: "muted" };
  if (conv.done) return { action: "done-already" };
  const t = (text || "").trim().slice(0, 500);
  if (/^(humain|conseiller|stop|arr[eê]t)\b/i.test(t)) {
    conv.done = true;
    await store.setJSON(key, conv);
    await send(sender, HANDOFF);
    await notify(`<b>📩 Instagram : un contact demande à parler à l'équipe</b>\nRéponses : ${JSON.stringify(conv.answers).slice(0, 600)}`);
    return { action: "handoff" };
  }
  if (conv.step === -1) {
    conv.step = 0;
    await store.setJSON(key, conv);
    await send(sender, HELLO);
    await send(sender, STEPS[0].ask);
    return { action: "hello" };
  }
  const step = STEPS[conv.step];
  if (step.key === "contact" && !CONTACT_RE.test(t) && !conv.retried) {
    conv.retried = true;
    await store.setJSON(key, conv);
    await send(sender, "Je n'ai pas reconnu de numéro ou d'e-mail : pouvez-vous le réécrire ?");
    return { action: "retry" };
  }
  conv.answers[step.key] = t;
  conv.step += 1;
  if (conv.step >= STEPS.length) {
    conv.done = true;
    await store.setJSON(key, conv);
    await send(sender, DONE);
    const a = conv.answers;
    await notify([
      `<b>📸 Prospect Instagram qualifié — ${qualify(a)}</b>`,
      `🔧 Activité : ${esc(a.activite)}`, `📍 Ville : ${esc(a.ville)}`, `🌐 Site : ${esc(a.site)}`,
      `🎯 Objectif : ${esc(a.objectif)}`, `📞 Contact : ${esc(a.contact)}`,
      `Source : messages Instagram · à rappeler pour la maquette gratuite.`,
    ].join("\n"));
    return { action: "qualified", answers: a };
  }
  await store.setJSON(key, conv);
  await send(sender, STEPS[conv.step].ask);
  return { action: "asked", step: conv.step };
}

const esc = (s) => String(s ?? "—").replace(/[<>&]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;" })[c]).slice(0, 200);

async function sendMessage(store, recipient, text) {
  const token = (await store.get("ig/token", { type: "text" }).catch(() => null)) || process.env.IG_ACCESS_TOKEN;
  const v = process.env.IG_API_VERSION || "v23.0";
  const r = await fetch(`https://graph.instagram.com/${v}/${process.env.IG_USER_ID || "me"}/messages`, {
    method: "POST", headers: { "content-type": "application/json", authorization: `Bearer ${token}` },
    body: JSON.stringify({ recipient: { id: recipient }, message: { text } }),
  });
  if (!r.ok) console.error("Envoi Instagram refusé", r.status, (await r.text()).slice(0, 300));
}

export default async (req) => {
  const url = new URL(req.url);
  if (req.method === "GET") {   // vérification de l'abonnement webhook par Meta
    const ok = url.searchParams.get("hub.mode") === "subscribe" &&
      url.searchParams.get("hub.verify_token") === process.env.IG_WEBHOOK_VERIFY_TOKEN;
    return ok ? new Response(url.searchParams.get("hub.challenge")) : new Response("Forbidden", { status: 403 });
  }
  const raw = await req.text();
  if (!verifySignature(raw, req.headers.get("x-hub-signature-256"), process.env.IG_APP_SECRET)) {
    return new Response("Bad signature", { status: 401 });
  }
  if (process.env.DM_BOT_ENABLED !== "true") return new Response("ok");
  const store = getStore("noctra-marketing");
  const body = JSON.parse(raw || "{}");
  const own = String(process.env.IG_USER_ID || "");
  for (const entry of body.entry || []) {
    for (const ev of entry.messaging || []) {
      const msg = ev.message;
      if (!msg) continue;
      if (msg.is_echo) {   // vous avez répondu vous-même : l'assistant se tait 7 jours pour ce contact
        const key = `dm/${ev.recipient?.id}`;
        const conv = (await store.get(key, { type: "json" })) || { step: -1, answers: {} };
        conv.mutedUntil = Date.now() + 7 * 864e5;
        await store.setJSON(key, conv);
        continue;
      }
      if (String(ev.sender?.id) === own || !msg.text) continue;
      await handleText({ sender: ev.sender.id, text: msg.text, store,
        send: (to, text) => sendMessage(store, to, text), notify: (t) => notifyKevin(t) });
    }
  }
  return new Response("ok");
};
export const config = { path: "/api/instagram/webhook" };
