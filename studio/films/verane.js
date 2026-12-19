// V7 · Montage éditorial de luxe — Maison Vérane (marque fictive) · NOCTRA crée le site d'une marque de mode
window.FILM = { id: 'verane', duration: 18, fps: 30 };
const T1 = snap(4.0), T2 = snap(7.9), T3 = snap(11.8), T4 = snap(15.0);
const IV = '#F2EEE6', INK = '#0F0E0C', OX = '#6A1F1C';

const L1 = $(`<div class="layer" style="background:${IV}"></div>`); stage.appendChild(L1);
const h1 = $(`<div class="hook" style="top:310px;font:400 86px/0.98 'Instrument Serif';letter-spacing:-.02em;color:${INK}">Création de sites internet <i style="color:${OX}">pour les marques de mode.</i></div>`); L1.appendChild(h1);
const hw = words(h1);
const s1 = site('/studio/sites/verane/', 1440, 900, 0.7);
const b1 = browser(s1, { url: 'maison-verane.be' }); css(b1, { position: 'absolute', left: '36px', top: '660px' }); L1.appendChild(b1);

const L2 = $(`<div class="layer" style="background:${INK}"></div>`); stage.appendChild(L2);
const cam = $(`<div class="abs" style="left:0;top:0;width:1080px;height:1920px;transform-origin:540px 900px"></div>`); L2.appendChild(cam);
const s2 = site('/studio/sites/verane/', 1440, 1440, 0.72);
const b2 = browser(s2, { url: 'maison-verane.be/collection' }); css(b2, { position: 'absolute', left: '22px', top: '320px' }); cam.appendChild(b2);
const c2 = $(`<div class="cap" style="left:64px;top:1440px;background:${IV};color:${INK}">Un lookbook qui met la collection en scène</div>`); L2.appendChild(c2);
const c3 = $(`<div class="cap" style="left:64px;top:1440px;background:${OX};color:${IV}">Prise de rendez-vous d'essayage intégrée</div>`); L2.appendChild(c3);
const cur = cursor();

const L3 = $(`<div class="layer" style="background:#E7E0D3"></div>`); stage.appendChild(L3);
const plate = $(`<div class="abs" style="left:560px;top:300px;width:520px;height:1300px;background:${OX}"></div>`); L3.appendChild(plate);
const s3 = site('/studio/sites/verane/', 390, 844, 1.52);
const p3 = phone(s3); css(p3, { position: 'absolute', left: '452px', top: '300px' }); L3.appendChild(p3);
const t3 = $(`<div class="abs" style="left:64px;top:620px;width:340px;font:400 96px/0.94 'Instrument Serif';color:${INK}">Pensé<br>pour le<br><i style="color:${OX}">mobile.</i></div>`); L3.appendChild(t3);
const t3w = words(t3);
const t3s = $(`<div class="abs" style="left:66px;top:1000px;width:320px;font:500 32px/1.35 'Jakarta';color:#4a463f">Lookbook, fiches et rendez-vous, du bout du pouce.</div>`); L3.appendChild(t3s);

const ec = endCard({ bg: INK, fg: IV, sub: 'rgba(242,238,230,.62)', concept: 'Concept · Maison Vérane est une marque fictive, fonctionnalités simulées.' });
const bar = brandBar(false, 'mode');
const tag = conceptTag('Concept fictif · démonstration');

window.renderFrame = (t) => {
  show(L1, t < T1);
  if (t < T1) {
    const p = E.out(seg(t, -0.3, 0.7));
    css(b1, { opacity: Math.min(1, p * 1.4), transform: `translateY(${(1 - p) * 90}px)` });
    revealWords(hw, t, 0.1, 0.06, 0.6);
    drive(s1, t, -0.7);
    s1.scrollTo(E.inOut(seg(t, 2.4, 3.9)) * 120);
  }
  show(L2, t >= T1 && t < T3);
  if (t >= T1 && t < T3) {
    const ent = E.out5(seg(t, T1, T1 + 0.55));
    css(b2, { opacity: ent, transform: `scale(${lerp(0.92, 1, ent)})` });
    drive(s2, t, T1);
    const yCol = s2.scrollToEl('#collection', -20), yProd = s2.scrollToEl('#produit', -10);
    let y = E.inOut(seg(t, T1 + 0.2, T1 + 2.0)) * yCol;
    if (t >= T2 - 0.6) y = lerp(yCol, yProd, E.inOut(seg(t, T2 - 0.6, T2 + 0.3)));
    s2.scrollTo(y);
    if (t > T1 + 0.4) s2.once('rev', () => s2.forceReveal());
    // grand plan sur la fiche pièce : les interactions se lisent sur téléphone
    let f = { z: 1, tx: 0, ty: 0 };
    if (t >= T2 + 0.2) f = focusOn(cam, s2, '#produit .info', 1.42, E.inOut(seg(t, T2 + 0.2, T2 + 1.0)), 540, 900);
    css(cam, { transform: `translate(${f.tx}px,${f.ty}px) scale(${f.z})` });
    const cp = E.out(seg(t, T1 + 0.6, T1 + 1.1)) * (1 - seg(t, T2 - 0.5, T2 - 0.2));
    css(c2, { opacity: cp, transform: `translateY(${(1 - cp) * 30}px)` });
    const cq = E.out(seg(t, T2 + 0.4, T2 + 0.9));
    css(c3, { opacity: cq, transform: `translateY(${(1 - cq) * 30}px)` });
    cursorPath(cur, s2, [['#sw button:nth-child(2)', T2 + 1.4], ['#sizes button:nth-child(2)', T2 + 2.2], ['#book', T2 + 3.1]], t, T2 + 0.9, [800, 1300], T3);
  } else show(cur, false);
  show(L3, t >= T3 && t < T4 + 0.7);
  if (t >= T3) {
    const e = E.out5(seg(t, T3, T3 + 0.7));
    css(p3, { transform: `translateY(${(1 - e) * 900}px)` });
    css(plate, { transform: `scaleY(${E.out(seg(t, T3, T3 + 0.6))})`, transformOrigin: '50% 100%' });
    revealWords(t3w, t, T3 + 0.25, 0.08, 0.7);
    css(t3s, { opacity: E.out(seg(t, T3 + 0.8, T3 + 1.3)) });
    drive(s3, t, T3);
    if (t > T3 + 0.8) s3.once('rev', () => s3.forceReveal());
    const yc = s3.scrollToEl('#collection', -60);
    s3.scrollTo(E.inOut(seg(t, T3 + 1.0, T4 - 0.3)) * (yc + 500));
  }
  playEnd(ec, t, T4, 'up');
  show(bar, t < T4); css(bar, { opacity: E.out(seg(t, -0.2, 0.3)) });
  show(tag, t < T4);
};
