// Tests hors ligne du module marketing (node site-patch/test_marketing.mjs)
import assert from "node:assert";
const mem = new Map();
const store = { setJSON: async (k, v) => mem.set(k, v), list: async () => ({ blobs: [...mem.keys()].map((key) => ({ key })) }), get: async (k) => mem.get(k) };
import fs from "node:fs";
if (!fs.existsSync("./node_modules/@netlify/blobs")) {  // @netlify/blobs n'existe que sur Netlify : simulé ici
  fs.mkdirSync("./node_modules/@netlify/blobs", { recursive: true });
  fs.writeFileSync("./node_modules/@netlify/blobs/package.json", '{"name":"@netlify/blobs","type":"module","main":"index.js"}');
  fs.writeFileSync("./node_modules/@netlify/blobs/index.js", "export const getStore=()=>{throw new Error('stub')}");
}
const { onLead, listEvents, cleanUtm } = await import("./netlify/functions/_marketing.mjs");
let calls = [];
process.env.TELEGRAM_BOT_TOKEN = "TEST"; process.env.TELEGRAM_CHAT_IDS = "111,222";
const fakeFetch = async (url, o) => { calls.push({ url, body: JSON.parse(o.body) }); return { ok: true }; };
const r = await onLead({ name: "Jean <b>Test</b>", phone: "0470 00 00 00", email: "j@test.be", company: "Test SRL" },
  { type: "maquette", utm: { utm_source: "facebook", utm_content: "sx-garage-devis#c", evil: "x" } }, { store, fetch: fakeFetch });
assert.equal(r.notif.sent, 2, "Kevin et Nathanael notifiés");
assert.ok(calls[0].body.text.includes("0470 00 00 00") && calls[0].body.text.includes("&lt;b&gt;"), "message échappé avec téléphone");
const ev = await listEvents("", { store });
assert.equal(ev.length, 1); assert.deepEqual(Object.keys(ev[0]).sort(), ["at", "type", "utm_content", "utm_source"]);
assert.ok(!JSON.stringify(ev).includes("0470"), "aucune donnée personnelle dans le flux");
assert.equal(cleanUtm({ utm_content: "Sx Garage#C" }).utm_content, "sx-garage-c");
delete process.env.TELEGRAM_BOT_TOKEN;
const r2 = await onLead({ name: "A" }, { type: "devis" }, { store, fetch: fakeFetch });
assert.equal(r2.notif.sent, 0, "sans Telegram : la demande est quand même enregistrée");
assert.equal((await listEvents("", { store })).length, 2);
console.log("site-patch : 7 vérifications OK");

// ---- Répondeur Instagram
const crypto = await import("node:crypto");
const { handleText, verifySignature, qualify } = await import("./netlify/functions/instagram-webhook.mjs");
const sec = "appsecret", body = '{"x":1}';
const sig = "sha256=" + crypto.createHmac("sha256", sec).update(body).digest("hex");
assert.ok(verifySignature(body, sig, sec) && !verifySignature(body, sig, "autre"), "signature Meta vérifiée");
const dm = new Map(), st2 = { get: async (k) => dm.get(k), setJSON: async (k, v) => dm.set(k, v) };
const sent = [], notes = [];
const go = (text, sender = "42") => handleText({ sender, text, store: st2, send: async (to, t) => sent.push(t), notify: async (t) => notes.push(t) });
assert.equal((await go("Bonjour, je voudrais un site")).action, "hello");
assert.ok(sent[0].includes("assistant automatique") && !/\bIA\b|intelligence artificielle/i.test(sent.join(" ")), "automatisme annoncé, pas de mention IA");
await go("Menuisier"); await go("Liège"); await go("non"); await go("Plus de demandes de devis");
assert.equal((await go("pas maintenant")).action, "retry", "contact invalide redemandé une fois");
const fin = await go("0470 12 34 56");
assert.equal(fin.action, "qualified"); assert.ok(notes[0].includes("0470 12 34 56") && notes[0].includes("🔥"), "Kevin reçoit le prospect qualifié");
assert.equal((await go("encore un message")).action, "done-already", "jamais de relance automatique");
assert.equal((await go("humain", "77")).action, "handoff");
assert.equal(qualify({ contact: "x" }), "❄️ froid");
console.log("répondeur Instagram : 8 vérifications OK");
