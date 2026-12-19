// V7 · Film publicitaire cinématographique — site vitrine d'Halcyon (éditeur de logiciel fictif).
// Décor clair et lumineux ; le message est sans ambiguïté : NOCTRA crée le SITE, pas le logiciel.
window.FILM = { id: 'halcyon', duration: 23, fps: 30 };
const H1 = snap(2.0, .35), H2 = snap(6.6), H3 = snap(10.6), H4 = snap(14.4), H5 = snap(18.4);
const AMB = '#FF8A1F', LIGHT = '#EEEBE5', INK = '#111214';

const L = $(`<div class="layer" style="background:linear-gradient(180deg,#F7F5F1 0%,${LIGHT} 60%,#E2DED6 100%)"></div>`); stage.appendChild(L);
const floor = $(`<div class="abs" style="left:-100px;top:1300px;width:1280px;height:420px;background:radial-gradient(closest-side,rgba(0,0,0,.18),transparent)"></div>`); L.appendChild(floor);
const hook = $(`<div class="hook" style="top:310px;font:700 78px/1.0 'Syne';letter-spacing:-.04em;color:${INK}">Votre logiciel mérite un site <span style="color:${AMB}">qui le rend évident.</span></div>`); L.appendChild(hook);
const hookW = words(hook);
const s0 = site('/studio/sites/halcyon/', 1440, 1000, 0.62);
const lap = laptop(s0, { url: 'halcyon.energy' }); css(lap, { position: 'absolute', left: '46px', top: '760px', transformOrigin: '494px 330px' }); L.appendChild(lap);
const sub0 = $(`<div class="abs" style="left:64px;top:600px;width:880px;font:500 34px/1.35 'Jakarta';color:#4b4b48">Nous créons le site vitrine des entreprises tech : clair, rapide, convaincant.</div>`); L.appendChild(sub0);

const L2 = $(`<div class="layer" style="background:${LIGHT}"></div>`); stage.appendChild(L2);
const cam = $(`<div class="abs" style="left:0;top:0;width:1080px;height:1920px;transform-origin:540px 900px"></div>`); L2.appendChild(cam);
const s2 = site('/studio/sites/halcyon/', 1440, 1240, 0.70);
s2.late = { sel: '.app', off: (H2 - 0.9) - H1 - 0.7 };
const br = browser(s2, { url: 'halcyon.energy' }); css(br, { position: 'absolute', left: '36px', top: '320px' }); cam.appendChild(br);
const capA = $(`<div class="cap" style="left:64px;top:1440px;background:${INK};color:#fff">Le produit, démontré dès la page d'accueil</div>`); L2.appendChild(capA);
const capB = $(`<div class="cap" style="left:64px;top:1440px;background:${AMB};color:#1a0e02">Chaque fonctionnalité, comprise en un regard</div>`); L2.appendChild(capB);

const LM = $(`<div class="layer" style="background:#F3F1EC"></div>`); stage.appendChild(LM);
const s3 = site('/studio/sites/halcyon/', 390, 760, 1.42);
const ph = phone(s3, { tone: 'light' }); css(ph, { position: 'absolute', left: '249px', top: '300px' }); LM.appendChild(ph);
const mcap = $(`<div class="cap" style="left:64px;top:1440px;background:${INK};color:#fff">Le même site, impeccable sur mobile</div>`); LM.appendChild(mcap);

const ec = endCard({ bg: '#F4F1EA', fg: INK, sub: 'rgba(17,18,20,.62)', concept: 'Concept · Halcyon est une entreprise fictive. NOCTRA conçoit des sites internet, pas de logiciels.' });
const bar = brandBar(false, 'entreprises tech');
const tag = conceptTag('Concept fictif · site de démonstration');

window.renderFrame = (t) => {
  show(L, t < H1 + 0.5);
  if (t < H1 + 0.5) {
    const e = E.out(seg(t, -0.3, 0.9));
    revealWords(hookW, t, 0.1, 0.06, 0.6);
    const out = seg(t, H1 - 0.15, H1 + 0.2);
    css(hook, { opacity: 1 - out }); css(sub0, { opacity: E.out(seg(t, 0.5, 1.0)) * (1 - out) });
    const dive = E.in(seg(t, H1 - 0.3, H1 + 0.4));
    css(lap, { opacity: Math.min(1, e * 1.3), transform: `translateY(${(1 - e) * 60}px) perspective(1600px) rotateX(${(1 - e) * 14}deg) scale(${1 + dive * 2.2})` });
    drive(s0, t, -0.4);
  }
  show(L2, t >= H1 && t < H4 + 0.4);
  if (t >= H1 && t < H4 + 0.4) {
    const e = E.out5(seg(t, H1, H1 + 0.7));
    css(br, { opacity: e, transform: `scale(${1.2 - 0.2 * e})` });
    drive(s2, t, H1);
    s2.scrollTo(E.inOut(seg(t, H1 + 1.6, H2 - 0.3)) * s2.scrollToEl('#app', -24));
    let f = { z: 1, tx: 0, ty: 0 };
    if (t >= H2 - 0.4) f = focusOn(cam, s2, '.charts', 1.6, E.inOut(seg(t, H2 - 0.4, H2 + 0.6)));
    if (t >= H3) { const a = focusOn(cam, s2, '.charts', 1.6, 1), b = focusOn(cam, s2, '#alert', 2.5, 1), p = E.inOut(seg(t, H3, H3 + 0.8)), d = 1 + 0.06 * seg(t, H3 + 0.8, H4); f = { z: lerp(a.z, b.z, p) * d, tx: lerp(a.tx, b.tx, p) * d, ty: lerp(a.ty, b.ty, p) * d }; }
    css(cam, { transform: `translate(${f.tx}px,${f.ty}px) scale(${f.z})` });
    const ca = E.out(seg(t, H1 + 0.9, H1 + 1.3)) * (1 - seg(t, H3 - 0.3, H3));
    css(capA, { opacity: ca, transform: `translateY(${(1 - ca) * 30}px)` });
    const cb = E.out(seg(t, H3 + 0.5, H3 + 0.9)) * (1 - seg(t, H4 - 0.3, H4));
    css(capB, { opacity: cb, transform: `translateY(${(1 - cb) * 30}px)` });
  }
  show(LM, t >= H4 && t < H5 + 0.9);
  if (t >= H4) {
    const e = E.out5(seg(t, H4, H4 + 0.6));
    css(LM, { clipPath: `inset(0 ${(1 - E.out5(seg(t, H4, H4 + 0.5))) * 100}% 0 0)` });
    css(ph, { transform: `translateY(${(1 - e) * 200}px)` });
    drive(s3, t, H4 - 0.5);
    const ya = s3.scrollToEl('#app', -40);
    s3.scrollTo(E.inOut(seg(t, H4 + 0.4, H4 + 1.7)) * ya + E.inOut(seg(t, H4 + 2.2, H5 - 0.2)) * 520);
    css(mcap, { opacity: E.out(seg(t, H4 + 0.5, H4 + 0.9)) });
  }
  playEnd(ec, t, H5, 'fade');
  show(bar, t < H5); show(tag, t < H5);
};
