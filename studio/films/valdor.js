// V7 · Parcours smartphone puis multi-écrans — Valdor (maison d'hôtes fictive). Univers : hôtellerie.
window.FILM = { id: 'valdor', duration: 20, fps: 30 };
const S1 = snap(3.0), S2 = snap(6.6), S3 = snap(11.4), S4 = snap(16.4);
const LAKE = '#1F3A3D', CREAM = '#F4EFE6', BRASS = '#B8904F';

// Plan 1 : la photo du lac, l'accroche, puis le téléphone qui se redresse
const L = $(`<div class="layer" style="background:${LAKE}"></div>`); stage.appendChild(L);
const bg = $(`<img src="/assets/studio/photos/hot_0.jpg" class="abs" style="left:0;top:0;width:1080px;height:1920px;object-fit:cover;object-position:50% 40%">`); L.appendChild(bg);
const shade = $(`<div class="abs" style="inset:0;background:linear-gradient(180deg,rgba(14,28,30,.9),rgba(14,28,30,.35) 46%,rgba(14,28,30,.75))"></div>`); L.appendChild(shade);
const hook = $(`<div class="hook" style="top:300px;font:400 92px/1.0 'Italiana';color:${CREAM};letter-spacing:.01em">Votre maison d'hôtes est un refuge. <span style="color:#E8C98F">Votre site doit donner envie d'y dormir.</span></div>`); L.appendChild(hook);
const hookW = words(hook);
const stageP = $(`<div class="abs" style="left:0;top:0;width:1080px;height:1920px;perspective:2600px"></div>`); L.appendChild(stageP);
const s1 = site('/studio/sites/valdor/', 390, 844, 1.3);
const ph = phone(s1, { tone: 'light' }); css(ph, { position: 'absolute', left: '272px', top: '300px', transformOrigin: '50% 100%' }); stageP.appendChild(ph);
const caps = ['Les chambres, en un geste', 'Les dates, le séjour : demandé'].map(txt => { const c = $(`<div class="cap" style="left:64px;top:1440px;background:${CREAM};color:${LAKE}">${txt}</div>`); L.appendChild(c); return c; });
const tp = tap();

// Plan 2 : le même site sur ordinateur et sur téléphone
const LM = $(`<div class="layer" style="background:${CREAM}"></div>`); stage.appendChild(LM);
const band = $(`<div class="abs" style="left:0;top:560px;width:1080px;height:860px;background:#E7DDCB"></div>`); LM.appendChild(band);
const s2 = site('/studio/sites/valdor/', 1440, 900, 0.62);
const lap = laptop(s2, { url: 'valdor-maison.be' }); css(lap, { position: 'absolute', left: '40px', top: '620px' }); LM.appendChild(lap);
const s3 = site('/studio/sites/valdor/', 390, 844, 0.62);
const ph2 = phone(s3, { tone: 'graphite' }); css(ph2, { position: 'absolute', left: '772px', top: '800px', boxShadow: '0 40px 80px rgba(0,0,0,.35)' }); LM.appendChild(ph2);
const t2 = $(`<div class="hook" style="top:310px;font:400 84px/1.0 'Italiana';color:${LAKE}">Le même site, <span style="color:${BRASS}">sur tous les écrans.</span></div>`); LM.appendChild(t2);
const t2W = words(t2);
const cap3 = $(`<div class="cap" style="left:64px;top:1440px;background:${LAKE};color:${CREAM}">Ordinateur, tablette, smartphone</div>`); LM.appendChild(cap3);
const cur = cursor();

const ec = endCard({ bg: LAKE, fg: CREAM, accent: BRASS, sub: 'rgba(244,239,230,.68)', concept: 'Concept · Valdor est une maison d’hôtes fictive, demande de séjour simulée.' });
const bar = brandBar(true, 'hôtels & maisons d’hôtes');
const tag = conceptTag('Concept fictif · démonstration', true);

window.renderFrame = (t) => {
  show(L, t < S3 + 0.6);
  if (t < S3 + 0.6) {
    css(bg, { transform: `scale(${1.12 - 0.07 * seg(t, 0, S1 + 1)})`, filter: `blur(${16 * E.inOut(seg(t, S1, S1 + 0.9))}px) brightness(${1 - 0.45 * E.inOut(seg(t, S1, S1 + 0.9))})` });
    revealWords(hookW, t, 0.1, 0.07, 0.6);
    css(hook, { opacity: 1 - seg(t, S1 - 0.1, S1 + 0.3) });
    // le téléphone monte couché puis se redresse face caméra
    const up = E.out5(seg(t, 0.4, 1.6)), rot = E.inOut(seg(t, S1 - 0.2, S1 + 0.8));
    css(ph, { opacity: Math.min(1, up * 1.6), transform: `translateY(${(1 - up) * 700 + (1 - rot) * 520}px) rotateX(${(1 - rot) * 58}deg) scale(${0.86 + 0.14 * rot})` });
    drive(s1, t, 0.2);
    const yr = s1.scrollToEl('#rooms', 0), ys = s1.scrollToEl('#stay', 290);
    let y = 0;
    if (t > S1 + 0.6) y = E.inOut(seg(t, S1 + 0.6, S2 - 0.4)) * yr;
    if (t > S2 + 1.4) y = lerp(yr, ys, E.inOut(seg(t, S2 + 1.4, S2 + 2.4)));
    s1.scrollTo(y);
    if (t > S1 + 0.6) s1.once('rev', () => s1.forceReveal());
    tapPath(tp, s1, [['#sel button:nth-child(2)', S2 - 0.1], ['#sel button:nth-child(3)', S2 + 0.8],
                     ['.day[data-d="12"]', S2 + 2.9], ['.day[data-d="15"]', S2 + 3.4], ['#go', S2 + 4.0]], t);
    const w = [[S1 + 0.9, S2 + 1.3], [S2 + 2.5, S3]];
    caps.forEach((c, i) => { const o = E.out(seg(t, w[i][0], w[i][0] + 0.3)) * (1 - seg(t, w[i][1] - 0.25, w[i][1])); css(c, { opacity: o, transform: `translateY(${(1 - o) * 24}px)` }); });
  } else css(tp, { opacity: 0 });
  show(LM, t >= S3 && t < S4 + 0.8);
  if (t >= S3) {
    css(LM, { clipPath: `circle(${E.out5(seg(t, S3, S3 + 0.7)) * 130}% at 50% 60%)` });
    const e = E.out5(seg(t, S3 + 0.1, S3 + 0.9)), f = E.out5(seg(t, S3 + 0.4, S3 + 1.2));
    css(lap, { transform: `translateX(${(1 - e) * -260}px)`, opacity: e });
    css(ph2, { transform: `translateY(${(1 - f) * 380}px) rotate(${(1 - f) * 6}deg)`, opacity: f });
    revealWords(t2W, t, S3 + 0.3, 0.06, 0.6);
    drive(s2, t, S3); drive(s3, t, S3);
    s2.scrollTo(s2.scrollToEl('#rooms', -10)); s2.once('rev2', () => s2.forceReveal());
    s3.scrollTo(E.inOut(seg(t, S3 + 1.4, S4 - 0.6)) * s3.scrollToEl('#rooms', 0)); if (t > S3 + 1.4) s3.once('rev3', () => s3.forceReveal());
    cursorPath(cur, s2, [['#sel button:nth-child(2)', S3 + 2.0], ['#sel button:nth-child(1)', S3 + 3.4]], t, S3 + 1.0, [700, 1400], S4);
    const cq = E.out(seg(t, S3 + 1.2, S3 + 1.6)) * (1 - seg(t, S4 - 0.3, S4)); css(cap3, { opacity: cq, transform: `translateY(${(1 - cq) * 24}px)` });
  } else show(cur, false);
  playEnd(ec, t, S4, 'fade');
  show(bar, t < S4); show(tag, t < S4);
};
