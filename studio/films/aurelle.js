// V7 · Expérience immersive plein écran — Aurelle (agence immobilière fictive).
// Chaque texte a sa propre zone : aucune superposition avec le site filmé.
window.FILM = { id: 'aurelle', duration: 20, fps: 30 };
const R1 = snap(2.8), R2 = snap(6.0), R3 = snap(10.0), R4 = snap(14.0), R5 = snap(17.2);
const NIGHT = '#0E1216', GOLD = '#C8AF84', SAND = '#F4F0E8';

const L = $(`<div class="layer" style="background:${NIGHT}"></div>`); stage.appendChild(L);
const hook = $(`<div class="hook" style="top:300px;font:400 84px/1.02 'Italiana';color:${SAND}">Et si vos biens disposaient <span style="color:${GOLD}">d'une vitrine d'exception ?</span></div>`); L.appendChild(hook);
const hookW = words(hook);
const s1 = site('/studio/sites/aurelle/', 1200, 960, 0.84);
const br = browser(s1, { url: 'aurelle-proprietes.be', dark: true, radius: 18 }); css(br, { position: 'absolute', left: '36px', top: '560px', transformOrigin: '50% 30%' }); L.appendChild(br);
const caps = ['Recherche raffinée, en un clic', 'Chaque bien, mis en lumière'].map(txt => { const c = $(`<div class="cap" style="left:64px;top:1440px;background:${GOLD};color:${NIGHT}">${txt}</div>`); L.appendChild(c); return c; });
const cur = cursor();

const LD = $(`<div class="layer" style="background:${SAND}"></div>`); stage.appendChild(LD);
const s2 = site('/studio/sites/aurelle/', 1200, 1250, 0.84);
const br2 = browser(s2, { url: 'aurelle-proprietes.be/villa-calanque', radius: 18 }); css(br2, { position: 'absolute', left: '36px', top: '300px' }); LD.appendChild(br2);
const dcap = $(`<div class="cap" style="left:64px;top:1440px;background:${NIGHT};color:${SAND}">Une galerie qui laisse respirer chaque pièce</div>`); LD.appendChild(dcap);

const LM = $(`<div class="layer" style="background:#151A20"></div>`); stage.appendChild(LM);
const bgm = $(`<img src="/assets/studio/photos/immo_3.jpg" class="abs" style="left:0;top:0;width:1080px;height:1920px;object-fit:cover;filter:brightness(.42)">`); LM.appendChild(bgm);
const s3 = site('/studio/sites/aurelle/', 390, 844, 1.3);
const ph = phone(s3); css(ph, { position: 'absolute', left: '272px', top: '300px' }); LM.appendChild(ph);
const mcap = $(`<div class="cap" style="left:64px;top:1440px;background:${GOLD};color:${NIGHT}">Visite privée réservée sur mobile</div>`); LM.appendChild(mcap);
const tp = tap();

const ec = endCard({ bg: NIGHT, fg: SAND, sub: 'rgba(244,240,232,.62)', concept: 'Concept · Aurelle est une agence fictive, visite simulée.' });
const bar = brandBar(true, 'immobilier de prestige');
const tag = conceptTag('Concept fictif · démonstration', true);

window.renderFrame = (t) => {
  show(L, t < R3 + 0.6);
  if (t < R3 + 0.6) {
    const e = E.out(seg(t, -0.4, 1.0));
    css(br, { opacity: Math.min(1, e * 1.6), transform: `translateY(${(1 - e) * 80}px) scale(${1 + 0.03 * seg(t, 0, R2)})` });
    drive(s1, t, -0.5);
    revealWords(hookW, t, 0.1, 0.07, 0.7);
    css(hook, { opacity: 1 - seg(t, R3 - 0.4, R3) });
    const ys = s1.scrollToEl('#biens', -30);
    s1.scrollTo(E.inOut(seg(t, R2 - 0.2, R2 + 1.4)) * ys);
    if (t > R2) s1.once('rev', () => s1.forceReveal());
    cursorPath(cur, s1, [['#cta-hero', R1 + 1.5], ['#filters button:nth-child(2)', R2 + 2.2]], t, R1 + 0.4, [900, 1500], R3);
    caps.forEach((c, i) => { const a = i ? R2 + 0.4 : R1 + 0.5, b = i ? R3 - 0.3 : R2 - 0.3; const o = E.out(seg(t, a, a + 0.4)) * (1 - seg(t, b, b + 0.3)); css(c, { opacity: o, transform: `translateY(${(1 - o) * 26}px)` }); });
  } else show(cur, false);
  show(LD, t >= R3 && t < R4 + 0.6);
  if (t >= R3) {
    css(LD, { opacity: E.inOut(seg(t, R3, R3 + 0.6)) });
    drive(s2, t, R3);
    s2.scrollTo(s2.scrollToEl('#detail', -40));
    [R3 + 0.9, R3 + 1.9, R3 + 2.9].forEach((at, i) => { if (t >= at) s2.once('g' + i, () => s2.click(`#thumbs button:nth-child(${i + 2})`)); });
    css(dcap, { opacity: E.out(seg(t, R3 + 0.5, R3 + 0.9)) });
  }
  show(LM, t >= R4 && t < R5 + 0.9);
  if (t >= R4) {
    const e = E.out5(seg(t, R4, R4 + 0.8));
    css(LM, { opacity: E.out(seg(t, R4, R4 + 0.4)) });
    css(ph, { transform: `translateY(${(1 - e) * 1100}px)` });
    css(bgm, { transform: `scale(${1.1 - 0.06 * seg(t, R4, R5)})` });
    drive(s3, t, R4);
    s3.scrollTo(s3.scrollToEl('#visit', -560));
    css(mcap, { opacity: E.out(seg(t, R4 + 0.5, R4 + 0.9)) });
    tapPath(tp, s3, [['#days button:nth-child(4)', R4 + 1.3], ['#vgo', R4 + 2.1]], t);
  } else css(tp, { opacity: 0 });
  playEnd(ec, t, R5, 'down');
  show(bar, t < R5); show(tag, t < R5);
};
