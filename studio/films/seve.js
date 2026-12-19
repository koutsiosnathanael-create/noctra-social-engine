// V7 · Avant/après en carte 3D + parcours client sur smartphone — Sève (institut fictif)
window.FILM = { id: 'seve', duration: 20, fps: 30 };
const S1 = snap(3.0), S2 = snap(5.6), S3 = snap(9.0), S4 = snap(15.6);
const MILK = '#F6F1EA', OLIVE = '#4A4A33', CLAY = '#A86A4F';

const L = $(`<div class="layer" style="background:${MILK}"></div>`); stage.appendChild(L);
const hook = $(`<div class="hook" style="top:310px;font:400 88px/0.98 'EB Garamond';color:#25231C">Vos soins sont raffinés. <i style="color:${CLAY}">Votre site devrait l'être aussi.</i></div>`); L.appendChild(hook);
const hookW = words(hook);
const scene = $(`<div class="abs" style="left:36px;top:700px;width:1008px;height:650px;perspective:2400px"></div>`); L.appendChild(scene);
const card = $(`<div style="position:relative;width:100%;height:100%;transform-style:preserve-3d"></div>`); scene.appendChild(card);
const sOld = site('/studio/sites/seve-avant/', 1280, 760, 0.7875);
const sNew = site('/studio/sites/seve/', 1280, 760, 0.7875);
const front = browser(sOld, { url: 'institut-seve.be' }); css(front, { position: 'absolute', inset: '0', backfaceVisibility: 'hidden' }); card.appendChild(front);
const back = browser(sNew, { url: 'seve-institut.be' }); css(back, { position: 'absolute', inset: '0', backfaceVisibility: 'hidden', transform: 'rotateY(180deg)' }); card.appendChild(back);
const chipA = $(`<div class="cap" style="left:64px;top:1440px;background:#fff;color:#25231C;font-size:36px;padding:16px 26px;box-shadow:0 10px 30px rgba(0,0,0,.08)">Avant : un site daté, sans réservation</div>`); L.appendChild(chipA);
const chipB = $(`<div class="cap" style="left:64px;top:1440px;background:${OLIVE};color:${MILK};font-size:36px;padding:16px 26px">Après : un site qui donne envie de réserver</div>`); L.appendChild(chipB);

const LP = $(`<div class="layer" style="background:#E9DFD1"></div>`); stage.appendChild(LP);
const arch = $(`<div class="abs" style="left:150px;top:260px;width:780px;height:1300px;border-radius:390px 390px 30px 30px;background:${OLIVE}"></div>`); LP.appendChild(arch);
const s3 = site('/studio/sites/seve/', 390, 844, 1.3);
const ph = phone(s3, { tone: 'light' }); css(ph, { position: 'absolute', left: '272px', top: '300px' }); LP.appendChild(ph);
const steps = ['1 · Choisir son soin', '2 · Choisir son créneau', '3 · Confirmer en un geste'].map(txt => { const c = $(`<div class="cap" style="left:64px;top:1440px;background:${CLAY};color:#fff">${txt}</div>`); LP.appendChild(c); return c; });
const tp = tap();

const ec = endCard({ bg: OLIVE, fg: MILK, sub: 'rgba(246,241,234,.7)', concept: 'Concept · Sève est un institut fictif, réservation simulée.' });
const bar = brandBar(false, 'beauté & bien-être');
const tag = conceptTag('Concept fictif · démonstration');

window.renderFrame = (t) => {
  show(L, t < S3 + 0.6);
  if (t < S3 + 0.6) {
    const e = E.out(seg(t, -0.3, 0.8));
    revealWords(hookW, t, 0.1, 0.06, 0.6);
    css(hook, { opacity: 1 - seg(t, S2 + 1.2, S2 + 1.6) });
    // retournement 3D de la carte : l'ancien site au recto, le nouveau au verso
    const f = E.inOut(seg(t, S1, S1 + 1.3));
    css(card, { transform: `translateY(${(1 - e) * 90}px) rotateY(${f * 180}deg) rotateX(${Math.sin(f * Math.PI) * 8}deg) scale(${1 - Math.sin(f * Math.PI) * 0.12})` });
    css(scene, { opacity: Math.min(1, e * 1.4) });
    drive(sOld, t, 0);
    if (t >= S1) drive(sNew, t, S1 + 0.4);
    sNew.scrollTo(E.inOut(seg(t, S2 + 0.6, S3 - 0.3)) * sNew.scrollToEl('#soins', -30));
    if (t > S2 + 0.6) sNew.once('rev', () => sNew.forceReveal());
    css(chipA, { opacity: E.out(seg(t, 0.6, 1.0)) * (1 - seg(t, S1, S1 + 0.3)) });
    css(chipB, { opacity: E.out(seg(t, S1 + 1.3, S1 + 1.7)) * (1 - seg(t, S3 - 0.3, S3)) });
    css(scene, { transform: `translateY(${-300 * E.inOut(seg(t, S2 + 1.2, S2 + 2.0))}px)` });
  }
  show(LP, t >= S3 && t < S4 + 0.8);
  if (t >= S3) {
    const e = E.out5(seg(t, S3, S3 + 0.7));
    css(LP, { clipPath: `inset(${(1 - E.out5(seg(t, S3, S3 + 0.5))) * 100}% 0 0 0)` });
    css(ph, { transform: `translateY(${(1 - e) * 600}px)` });
    css(arch, { transform: `scaleY(${E.out(seg(t, S3, S3 + 0.7))})`, transformOrigin: '50% 100%' });
    drive(s3, t, S3 - 0.5);
    // parcours : accueil → bouton → formulaire de réservation
    const yr = s3.scrollToEl('#resa', 230);
    s3.scrollTo(E.inOut(seg(t, S3 + 1.2, S3 + 2.0)) * yr);
    tapPath(tp, s3, [['#cta', S3 + 0.9], ['#r1 .c:nth-child(2)', S3 + 2.6], ['#r2 .c:nth-child(3)', S3 + 3.6], ['#r3 .c:nth-child(3)', S3 + 4.2], ['#go', S3 + 5.0]], t);
    const w = [[S3 + 2.2, S3 + 3.3], [S3 + 3.3, S3 + 4.6], [S3 + 4.6, S4]];
    steps.forEach((c, i) => { const o = E.out(seg(t, w[i][0], w[i][0] + 0.3)) * (1 - seg(t, w[i][1] - 0.2, w[i][1])); css(c, { opacity: o, transform: `translateY(${(1 - o) * 24}px)` }); });
  } else css(tp, { opacity: 0 });
  playEnd(ec, t, S4, 'up');
  show(bar, t < S4); show(tag, t < S4);
};
