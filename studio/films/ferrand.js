// V7 · Avant/après interactif — Maison Ferrand (boulangerie fictive)
// Le curseur fait glisser un comparateur sur l'ordinateur : l'ancien site (daté mais crédible) laisse place au
// nouveau sur la montée musicale. Puis commande en ligne réelle, puis comparatif mobile.
window.FILM = { id: 'ferrand', duration: 20, fps: 30 };
const A1 = 2.6, A2 = snap(6.0), A3 = snap(9.6), A4 = snap(13.2), A5 = snap(16.4);
const CREAM = '#F6EFE3', CRUST = '#6E3517';

const L = $(`<div class="layer" style="background:${CREAM}"></div>`); stage.appendChild(L);
const hook = $(`<div class="hook" style="top:310px;font:500 84px/1.0 'Fraunces';letter-spacing:-.03em;color:#231812">Voici comment nous moderniserions <i style="color:${CRUST}">le site de votre commerce.</i></div>`); L.appendChild(hook);
const hookW = words(hook);
const stageBox = $(`<div class="abs" style="left:0;top:0;width:1080px;height:1920px;perspective:2200px"></div>`); L.appendChild(stageBox);
const sOld = site('/studio/sites/ferrand-avant/', 1280, 800, 0.72);
const sNew = site('/studio/sites/ferrand/', 1280, 800, 0.72);
const lap = laptop(sOld, { url: 'boulangerie-ferrand.be' }); css(lap, { position: 'absolute', left: '51px', top: '720px', transformOrigin: '50% 60%' }); stageBox.appendChild(lap);
const scr = lap.querySelector('.screen'); scr.style.position = 'relative';
const overNew = $(`<div class="abs" style="left:0;top:30px;overflow:hidden"></div>`); overNew.appendChild(sNew.box); scr.appendChild(overNew);
const handle = $(`<div class="abs" style="top:30px;width:4px;height:576px;background:#fff;box-shadow:0 0 0 1px rgba(0,0,0,.15),0 0 24px rgba(0,0,0,.25);z-index:5"><div style="position:absolute;top:50%;left:50%;width:64px;height:64px;margin:-32px 0 0 -32px;border-radius:50%;background:#fff;box-shadow:0 8px 24px rgba(0,0,0,.25);display:grid;place-items:center;font:700 26px 'Jakarta';color:#231812">⟷</div></div>`); scr.appendChild(handle);
const urlEl = lap.querySelector('.url');
const chipA = $(`<div class="cap" style="left:64px;top:1440px;background:#fff;color:#231812;font-size:36px;padding:16px 26px;box-shadow:0 10px 30px rgba(0,0,0,.1)">Avant : commandes par téléphone uniquement</div>`); L.appendChild(chipA);
const chipB = $(`<div class="cap" style="left:64px;top:1440px;background:${CRUST};color:#FBF7F0;font-size:36px;padding:16px 26px">Après : commande en ligne, retrait sans attente</div>`); L.appendChild(chipB);
const cur = cursor();

const LM = $(`<div class="layer" style="background:#EFE4D2"></div>`); stage.appendChild(LM);
const mOld = site('/studio/sites/ferrand-avant/', 980, 2120, 0.36);
const mNew = site('/studio/sites/ferrand/', 390, 844, 0.905);
const phA = phone(mOld, { tone: 'light' }); css(phA, { position: 'absolute', left: '110px', top: '520px' }); LM.appendChild(phA);
const phB = phone(mNew); css(phB, { position: 'absolute', left: '590px', top: '520px' }); LM.appendChild(phB);
const lA = $(`<div class="cap" style="left:110px;top:400px;background:#fff;color:#231812;font-size:30px;padding:12px 22px">Avant</div>`); LM.appendChild(lA);
const lB = $(`<div class="cap" style="left:590px;top:400px;background:${CRUST};color:#fff;font-size:30px;padding:12px 22px">Après</div>`); LM.appendChild(lB);
const mt = $(`<div class="abs" style="left:110px;top:1340px;width:860px;font:500 66px/1 'Fraunces';letter-spacing:-.025em;color:#231812">Enfin lisible <i style="color:${CRUST}">sur mobile.</i></div>`); LM.appendChild(mt);
const mtW = words(mt);

const ec = endCard({ bg: CRUST, fg: '#FBF7F0', sub: 'rgba(251,247,240,.72)', concept: 'Concept · Maison Ferrand est une boulangerie fictive, commande simulée.' });
const bar = brandBar(false, 'refonte');
const tag = conceptTag('Concept fictif · démonstration');

// position du comparateur (0 = tout l'ancien site, 1 = tout le nouveau)
function wipeAt(t) {
  if (t < A1 + 0.6) return 0;
  if (t < A2 - 0.4) return 0.38 * E.inOut(seg(t, A1 + 0.6, A2 - 1.4)) - 0.16 * E.inOut(seg(t, A2 - 1.4, A2 - 0.5));
  return lerp(0.22, 1, E.inOut(seg(t, A2 - 0.4, A2 + 0.5)));
}

window.renderFrame = (t) => {
  show(L, t < A4 + 0.5);
  const e0 = E.out(seg(t, -0.3, 0.6));
  revealWords(hookW, t, 0.1, 0.06, 0.6);
  css(hook, { opacity: 1 - seg(t, A3 - 0.4, A3) });
  // le portable se lève puis pivote en 3D pendant la transformation
  const tilt = E.inOut(seg(t, A2 - 0.2, A2 + 1.0)) * (1 - E.inOut(seg(t, A2 + 1.6, A2 + 2.6)));
  css(lap, { opacity: Math.min(1, e0 * 1.5), transform: `translateY(${(1 - e0) * 80 - 260 * E.inOut(seg(t, A3 - 0.6, A3 + 0.2))}px) rotateY(${-14 * tilt}deg) rotateX(${6 * tilt}deg) scale(${1 + 0.05 * tilt})` });
  drive(sOld, t, 0);
  if (t >= A1) drive(sNew, t, A2 - 0.4);
  const w = wipeAt(t);
  const pxw = 1280 * 0.72;
  css(overNew, { clipPath: `inset(0 ${(1 - w) * 100}% 0 0)` });
  css(handle, { left: (w * pxw - 2) + 'px', opacity: t > A1 + 0.3 && t < A2 + 0.9 ? 1 : 0 });
  urlEl.textContent = w > 0.5 ? 'maison-ferrand.be' : 'boulangerie-ferrand.be';
  // le curseur saisit la poignée du comparateur, puis passe à la commande
  const r = handle.getBoundingClientRect();
  const hx = r.left + r.width / 2, hy = r.top + r.height / 2;
  if (t > A1 + 0.1 && t < A2 + 0.8) {
    show(cur, true);
    const m = E.inOut(seg(t, A1 + 0.1, A1 + 0.6));
    moveCursor(cur, lerp(980, hx, m), lerp(1400, hy, m), t > A1 + 0.5 && t < A2 + 0.6 ? 0.6 : 0);
  } else if (t >= A3 - 0.2 && t < A4) {
    cursorPath(cur, sNew, [['.item:nth-child(3) .step button:nth-child(3)', A3 + 0.8], ['.item:nth-child(3) .step button:nth-child(3)', A3 + 1.2], ['.slots span:nth-child(1)', A3 + 1.9], ['#go', A3 + 2.7]], t, A3 + 0.1, [900, 1300], A4);
  } else show(cur, false);
  if (t >= A3 - 0.7) { sNew.scrollTo(E.inOut(seg(t, A3 - 0.7, A3 + 0.2)) * sNew.scrollToEl('#commande', 10)); if (t > A3 - 0.3) sNew.once('rev', () => sNew.forceReveal()); }
  css(chipA, { opacity: E.out(seg(t, A1, A1 + 0.4)) * (1 - seg(t, A2 - 0.5, A2 - 0.2)) });
  css(chipB, { opacity: E.out(seg(t, A2 + 0.6, A2 + 1.0)) * (1 - seg(t, A4 - 0.3, A4)) });
  show(LM, t >= A4 && t < A5 + 0.7);
  if (t >= A4) {
    const ea = E.out5(seg(t, A4, A4 + 0.6)), eb = E.out5(seg(t, A4 + 0.15, A4 + 0.75));
    css(LM, { clipPath: `inset(${(1 - E.out5(seg(t, A4, A4 + 0.5))) * 100}% 0 0 0)` });
    css(phA, { transform: `translateY(${(1 - ea) * 700}px)` }); css(phB, { transform: `translateY(${(1 - eb) * 700}px)` });
    css(lA, { opacity: ea }); css(lB, { opacity: eb });
    drive(mOld, t, A4); drive(mNew, t, A4 - 0.8);
    mNew.scrollTo(E.inOut(seg(t, A4 + 1.0, A5 - 0.2)) * 1500);
    if (t > A4 + 1.2) mNew.once('rev', () => mNew.forceReveal());
    revealWords(mtW, t, A4 + 0.6, 0.08, 0.7);
  }
  playEnd(ec, t, A5, 'iris');
  show(bar, t < A5); show(tag, t < A5);
};
