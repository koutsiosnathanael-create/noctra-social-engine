// NOCTRA Studio V6 — bibliothèque de mise en scène.
// Chaque film est une page 1080×1920 rendue image par image par engine/studio/render.py :
// le moteur appelle window.renderFrame(t) puis capture l'écran. Les sites de démonstration sont
// de vraies pages HTML chargées dans des iframes ; leur horloge d'animation est pilotée ici
// (temps virtuel), ce qui rend chaque image déterministe.
const W = 1080, H = 1920;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, p) => a + (b - a) * p;
const E = {
  out: p => 1 - Math.pow(1 - p, 3),
  out5: p => 1 - Math.pow(1 - p, 5),
  inOut: p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2,
  expo: p => p === 1 ? 1 : 1 - Math.pow(2, -10 * p),
  in: p => p * p * p,
  lin: p => p,
};
const $ = (html) => { const d = document.createElement('div'); d.innerHTML = html.trim(); return d.firstElementChild; };
const stage = document.getElementById('stage');
let BEATS = window.BEATS || [];
const B = (n) => BEATS.length ? BEATS[Math.min(BEATS.length - 1, Math.max(0, n))] : n * 0.5;
// cale un instant sur le temps fort le plus proche (synchronisation musique / montage)
const snap = (t, tol = 0.3) => { if (!BEATS.length) return t; let best = BEATS[0]; for (const b of BEATS) if (Math.abs(b - t) < Math.abs(best - t)) best = b; return Math.abs(best - t) <= tol ? best : t; };

function css(el, o) { for (const k in o) el.style[k] = o[k]; return el; }
function show(el, on) { el.style.visibility = on ? 'visible' : 'hidden'; }
function within(t, a, b) { return t >= a && t < b; }

// ---------------------------------------------------------------------------------------------
// Site : une vraie page dans une iframe, à une taille de fenêtre réelle (vw × vh), mise à l'échelle.
class Site {
  constructor(url, vw, vh, scale) {
    this.vw = vw; this.vh = vh; this.scale = scale; this.t0 = null; this.fired = new Set();
    this.box = $(`<div class="sitebox" style="width:${vw * scale}px;height:${vh * scale}px;overflow:hidden;position:relative"></div>`);
    this.iframe = $(`<iframe src="${url}" style="width:${vw}px;height:${vh}px;border:0;transform:scale(${scale});transform-origin:0 0;display:block;background:#fff"></iframe>`);
    this.box.appendChild(this.iframe);
    this.ready = new Promise(r => this.iframe.addEventListener('load', () => { setTimeout(r, 400); }));
  }
  get doc() { return this.iframe.contentDocument; }
  get win() { return this.iframe.contentWindow; }
  // horloge virtuelle : toutes les animations CSS/Web de la page suivent le temps du film
  tick(local) {
    const d = this.doc; if (!d) return;
    // late = { sélecteur, décalage } : une partie de la page démarre plus tard (ex. l'application d'un site SaaS)
    const late = this.late;
    for (const a of d.getAnimations()) {
      let l = local;
      if (late && a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest(late.sel)) l = local - late.off;
      if (a.__b === undefined) { a.__b = Math.max(0, l); a.pause(); }
      a.currentTime = Math.max(0, (l - a.__b) * 1000);
    }
    if (this.win.__setTime) this.win.__setTime(late ? local - late.off : local);
  }
  scrollTo(y) { this.win.scrollTo(0, Math.round(y)); }
  scrollToEl(sel, offset = 0) { const el = this.doc.querySelector(sel); return el ? el.getBoundingClientRect().top + this.win.scrollY + offset : 0; }
  // une action (clic…) n'est jouée qu'une fois, au bon instant
  once(key, fn) { if (!this.fired.has(key)) { this.fired.add(key); fn(); } }
  click(sel) { const el = typeof sel === 'string' ? this.doc.querySelector(sel) : sel; if (el) el.click(); }
  // position (dans le film) du centre d'un élément de la page
  point(sel, comp) {
    const el = typeof sel === 'string' ? this.doc.querySelector(sel) : sel; if (!el) return [0, 0];
    const r = el.getBoundingClientRect(), b = this.box.getBoundingClientRect();
    const k = b.width / this.vw;
    return [b.left + (r.left + r.width / 2) * k, b.top + (r.top + r.height / 2) * k];
  }
  forceReveal() { this.doc.querySelectorAll('.reveal').forEach(e => e.classList.add('in')); }
}

// ---------------------------------------------------------------------------------------------
// Habillages : fenêtre de navigateur, ordinateur portable, téléphone, plein cadre.
function browser(site, { url = '', dark = false, radius = 18 } = {}) {
  const w = site.vw * site.scale;
  const el = $(`<div class="browser ${dark ? 'dark' : ''}" style="width:${w}px;border-radius:${radius}px">
    <div class="chrome"><i></i><i></i><i></i><span class="url">${url}</span></div></div>`);
  el.appendChild(site.box);
  return el;
}
function laptop(site, { url = '', tone = 'silver' } = {}) {
  const w = site.vw * site.scale;
  const el = $(`<div class="laptop ${tone}" style="width:${w + 56}px">
     <div class="lid"><div class="cam"></div><div class="screen"><div class="chrome mini"><i></i><i></i><i></i><span class="url">${url}</span></div></div></div>
     <div class="base"><div class="notch"></div></div></div>`);
  el.querySelector('.screen').appendChild(site.box);
  return el;
}
function phone(site, { tone = 'graphite' } = {}) {
  const w = site.vw * site.scale, h = site.vh * site.scale;
  const el = $(`<div class="phone ${tone}" style="width:${w + 28}px;height:${h + 28}px"><div class="glass"></div><div class="island"></div></div>`);
  el.querySelector('.glass').appendChild(site.box);
  return el;
}
function cursor() { const c = $(`<div class="cursor"><svg viewBox="0 0 28 28" width="46" height="46"><path d="M5 3l17 9.5-7.4 1.6 4.4 8.3-3.3 1.7-4.4-8.4L6 21z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg><b></b></div>`); stage.appendChild(c); return c; }
function tap() { const c = $(`<div class="tap"></div>`); stage.appendChild(c); return c; }
function moveCursor(c, x, y, pressed = 0) { css(c, { transform: `translate(${x - 8}px,${y - 6}px)` }); c.querySelector('b').style.opacity = pressed; c.querySelector('b').style.transform = `scale(${0.4 + pressed * 0.9})`; }
function moveTap(c, x, y, p) { css(c, { left: x + 'px', top: y + 'px', opacity: p > 0 && p < 1 ? (1 - p) * 0.9 : 0, transform: `translate(-50%,-50%) scale(${0.5 + p * 1.2})` }); }

// Texte : fragments qui apparaissent mot à mot (vrai texte HTML, aucune typo dans les images)
function words(el) {
  // découpe le texte en mots animables sans casser les balises (italiques, couleurs, retours à la ligne)
  const walk = (node) => {
    for (const n of [...node.childNodes]) {
      if (n.nodeType === 3) {
        const frag = document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(tok => {
          if (!tok) return;
          if (!tok.trim()) { frag.appendChild(document.createTextNode(' ')); return; }
          const w = document.createElement('span'); w.className = 'w';
          const i = document.createElement('span'); i.textContent = tok; w.appendChild(i); frag.appendChild(w);
        });
        n.replaceWith(frag);
      } else if (n.nodeType === 1 && n.tagName !== 'BR') walk(n);
    }
  };
  walk(el);
  return [...el.querySelectorAll('.w > span')];
}
function revealWords(spans, t, start, step = 0.06, dur = 0.7) {
  spans.forEach((s, i) => { const p = E.out(seg(t, start + i * step, start + i * step + dur)); s.style.transform = `translateY(${(1 - p) * 110}%)`; s.style.opacity = p; });
}

// Zones de sécurité Instagram (Reels 1080×1920) : rien d'important hors de ce cadre
const SAFE = { x0: 64, x1: 940, y0: 210, y1: 1600 };

// Bandeau NOCTRA : dès la première image, on comprend que NOCTRA crée des sites internet
function brandBar(dark = false, sector = '') {
  const el = $(`<div class="brandbar ${dark ? 'dark' : ''}"><span class="bw">noctra<i></i></span><span class="bt">Création de sites internet${sector ? ' · ' + sector : ''}</span></div>`);
  stage.appendChild(el); return el;
}
// Mention discrète : concept fictif, fonctionnalités simulées
function conceptTag(text, dark) { const el = $(`<div class="ctag ${dark ? 'dark' : ''}">${text}</div>`); stage.appendChild(el); return el; }

// Signature commerciale NOCTRA (fin de chaque film) : texte constant, fond propre à chaque film
function endCard({ bg = '#0A0A0C', fg = '#F5F5F2', accent = '#2F7BFF', sub = 'rgba(245,245,242,.62)', concept }) {
  const el = $(`<div class="endcard" style="background:${bg};color:${fg}">
    <div><div class="wordmark">noctra<i style="background:${accent}"></i></div><div class="ec-k" style="color:${sub}">Création de sites internet premium</div></div>
    <div class="ec-mid"><div class="ec-l1">Découvrez votre futur site avant de vous engager.</div>
      <div class="ec-pill" style="border-color:${sub}">Maquette offerte, sans engagement</div></div>
    <div><div class="ec-url">agencenoctra.com</div><div class="ec-bio" style="color:${sub}">Lien en bio · ou écrivez « MAQUETTE » en message privé</div>
    <div class="ec-c" style="color:${sub}">${concept}</div></div></div>`);
  stage.appendChild(el); return el;
}
function playEnd(ec, t, T, mode = 'up') {
  const ep = E.out5(seg(t, T, T + 0.7)); show(ec, t >= T);
  if (mode === 'up') css(ec, { clipPath: `inset(${(1 - ep) * 100}% 0 0 0)` });
  else if (mode === 'iris') css(ec, { clipPath: `circle(${ep * 120}% at 50% 50%)` });
  else if (mode === 'fade') css(ec, { opacity: ep });
  else if (mode === 'down') css(ec, { clipPath: `inset(0 0 ${(1 - ep) * 100}% 0)` });
  else if (mode === 'left') css(ec, { clipPath: `inset(0 0 0 ${(1 - ep) * 100}%)` });
  [...ec.querySelectorAll('.wordmark,.ec-k,.ec-l1,.ec-pill,.ec-url,.ec-bio,.ec-c')].forEach((el, i) => { const p = E.out(seg(t, T + 0.25 + i * 0.1, T + 0.9 + i * 0.1)); css(el, { opacity: p, transform: `translateY(${(1 - p) * 34}px)` }); });
}

// ---------------------------------------------------------------------------------------------
const SITES = [];
function site(url, vw, vh, scale) { const s = new Site(url, vw, vh, scale); SITES.push(s); return s; }
// Fenêtre d'activité d'un site : son horloge démarre au début de son plan
function drive(s, t, from) { if (t >= from) s.tick(t - from); }
// légère poussée continue de chaque plan (« respiration » caméra) : l'image n'est jamais figée
function breathe(t) {
  document.querySelectorAll('#stage > .layer').forEach(l => {
    const on = l.style.visibility !== 'hidden';
    if (!on) { l.__t0 = undefined; return; }
    if (l.__t0 === undefined) l.__t0 = t;
    l.style.transformOrigin = '50% 45%';
    const u = t - l.__t0;
    l.style.transform = `translateX(${5 * Math.sin(u * 2 * Math.PI / 9)}px) scale(${1 + 0.01 * (1 - Math.cos(u * 2 * Math.PI / 12))})`;
  });
}
window.prepare = async () => {
  const rf = window.renderFrame; if (rf && !rf.__b) { window.renderFrame = (t) => { rf(t); breathe(t); }; window.renderFrame.__b = 1; }
  await document.fonts.ready;
  await Promise.all(SITES.map(s => s.ready));
  for (const s of SITES) { await s.doc.fonts.ready; s.tick(0); }
  await new Promise(r => setTimeout(r, 300));
  return true;
};

// Parcours du curseur : [[sélecteur, instant du clic], …] — déplacement, appui visible, clic réel dans la page
function cursorPath(cur, s, steps, t, start, from = [900, 1400], end = Infinity) {
  const on = t > start && t < end; show(cur, on); if (!on) return;
  let x = from[0], y = from[1], pr = 0, prev = from;
  steps.forEach(([sel, at], i) => {
    const to = s.point(sel); const st = i ? steps[i - 1][1] + 0.12 : start; const m = E.inOut(seg(t, st, at - 0.08));
    if (t >= st) { x = lerp(prev[0], to[0], m); y = lerp(prev[1], to[1], m); }
    if (Math.abs(t - at) < 0.12) pr = 1 - Math.abs(t - at) / 0.12;
    if (t >= at) s.once('cur' + i + sel, () => s.click(sel));
    prev = to;
  });
  moveCursor(cur, x, y, pr);
}
// Gestes au doigt sur mobile
function tapPath(tp, s, taps, t) {
  let shown = false;
  taps.forEach(([sel, at], i) => { if (t >= at - 0.05 && t < at + 0.5) { const [x, y] = s.point(sel); moveTap(tp, x, y, seg(t, at - 0.05, at + 0.5)); shown = true; } if (t >= at) s.once('tap' + i + sel, () => s.click(sel)); });
  if (!shown) css(tp, { opacity: 0 });
}
// Zoom caméra sur un élément de page (points mesurés une fois, hors transformation)
function focusOn(camEl, s, sel, z, p, cx = 540, cy = 900) {
  camEl.__fp = camEl.__fp || {};
  if (!camEl.__fp[sel]) { const keep = camEl.style.transform; camEl.style.transform = 'none'; camEl.__fp[sel] = s.point(sel); camEl.style.transform = keep; }
  const [x, y] = camEl.__fp[sel];
  return { z: lerp(1, z, p), tx: lerp(0, (cx - x) * z - (cx - x), p) + lerp(0, (cx - x), p), ty: lerp(0, (cy - y) * z - (cy - y), p) + lerp(0, (cy - y), p) };
}
