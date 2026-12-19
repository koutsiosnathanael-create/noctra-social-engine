// V7 · Démonstration de fonctionnalités — Orée (restaurant fictif). Le site reste entièrement dans le cadre.
window.FILM = { id: 'oree', duration: 18, fps: 30 };
const G1 = snap(2.6), G2 = snap(6.2), G3 = snap(9.8), G4 = snap(14.0);
const SAGE = '#3F4A38', BONE = '#F7F3EB';

const L = $(`<div class="layer" style="background:${SAGE}"></div>`); stage.appendChild(L);
const bg = $(`<img src="/assets/studio/photos/gas_2.jpg" class="abs" style="left:0;top:0;width:1080px;height:1920px;object-fit:cover">`); L.appendChild(bg);
const shade = $(`<div class="abs" style="inset:0;background:linear-gradient(180deg,rgba(18,20,16,.88),rgba(18,20,16,.45) 40%,rgba(18,20,16,.2))"></div>`); L.appendChild(shade);
const hook = $(`<div class="hook" style="top:310px;font:500 86px/1.0 'Cormorant Garamond';color:${BONE};letter-spacing:-.01em">Votre restaurant mérite un site <i style="color:#F0C2A4">à la hauteur de votre cuisine.</i></div>`); L.appendChild(hook);
const hookW = words(hook);
// navigateur toujours entièrement visible : 1008 px de large, centré
const s1 = site('/studio/sites/oree/', 1440, 1100, 0.7);
const br = browser(s1, { url: 'oree-namur.be', radius: 20 }); css(br, { position: 'absolute', left: '36px', top: '700px' }); L.appendChild(br);
const cap = $(`<div class="cap" style="left:64px;top:1440px;background:${BONE};color:${SAGE}">Le menu, modifiable en un instant</div>`); L.appendChild(cap);
const cur = cursor();

const LP = $(`<div class="layer" style="background:#2F382A"></div>`); stage.appendChild(LP);
const glow = $(`<img src="/assets/studio/photos/gas_14.jpg" class="abs" style="left:-100px;top:0;width:1280px;height:1920px;object-fit:cover;filter:blur(28px) brightness(.5)">`); LP.appendChild(glow);
const s3 = site('/studio/sites/oree/', 390, 844, 1.3);
const ph = phone(s3); css(ph, { position: 'absolute', left: '272px', top: '300px' }); LP.appendChild(ph);
const tp = tap();
const pcap = $(`<div class="cap" style="left:64px;top:1440px;background:#F0C2A4;color:#2F382A;z-index:61">Réservation en trois gestes</div>`); LP.appendChild(pcap);

const ec = endCard({ bg: SAGE, fg: BONE, sub: 'rgba(247,243,235,.66)', concept: 'Concept · Orée est un restaurant fictif, réservation simulée.' });
const bar = brandBar(true, 'restaurants');
const tag = conceptTag('Concept fictif · démonstration', true);

window.renderFrame = (t) => {
  show(L, t < G3 + 0.5);
  if (t < G3 + 0.5) {
    css(bg, { transform: `scale(${1.14 - 0.08 * seg(t, 0, G2)})`, filter: `blur(${14 * E.inOut(seg(t, G1, G1 + 1))}px) brightness(${1 - 0.5 * E.inOut(seg(t, G1, G1 + 1))})` });
    const e = E.out5(seg(t, -0.2, 0.8));
    const g = E.inOut(seg(t, G1, G1 + 1.0));
    // le navigateur monte et reste dans le cadre (36 → 1044 px)
    css(br, { opacity: Math.min(1, e * 1.5), transform: `translateY(${(1 - e) * 400 - g * 380}px)` });
    revealWords(hookW, t, 0.1, 0.06, 0.6);
    css(hook, { opacity: 1 - seg(t, G1, G1 + 0.4) });
    drive(s1, t, -0.6);
    const yi = s1.scrollToEl('.intro', -40), ym = s1.scrollToEl('#menu', -10);
    let y = E.inOut(seg(t, G1 + 0.5, G1 + 2.2)) * yi;
    if (t > G1 + 2.2) y = lerp(yi, ym, E.inOut(seg(t, G1 + 2.4, G2 + 0.1)));
    s1.scrollTo(y);
    if (t > G1 + 0.6) s1.once('rev', () => s1.forceReveal());
    const cq = E.out(seg(t, G2 + 0.3, G2 + 0.7)) * (1 - seg(t, G3 - 0.3, G3));
    css(cap, { opacity: cq, transform: `translateY(${(1 - cq) * 30}px)` });
    cursorPath(cur, s1, [['#tabs button:nth-child(2)', G2 + 1.1], ['#tabs button:nth-child(3)', G2 + 2.4]], t, G2 + 0.2, [980, 1300], G3);
  } else show(cur, false);
  show(LP, t >= G3 && t < G4 + 0.8);
  if (t >= G3) {
    css(LP, { opacity: E.out(seg(t, G3, G3 + 0.35)) });
    const e = E.out5(seg(t, G3, G3 + 0.7));
    css(ph, { transform: `translateY(${(1 - e) * 120}px) scale(${0.92 + 0.08 * e})` });
    drive(s3, t, G3);
    s3.scrollTo(s3.scrollToEl('#resa', 290));
    const pq = E.out(seg(t, G3 + 0.3, G3 + 0.7)); css(pcap, { opacity: pq });
    tapPath(tp, s3, [['#days .chip:nth-child(5)', G3 + 0.8], ['#pax .chip:nth-child(4)', G3 + 1.35], ['#hours .chip:nth-child(4)', G3 + 1.9], ['#book', G3 + 2.5]], t);
  } else css(tp, { opacity: 0 });
  playEnd(ec, t, G4, 'iris');
  show(bar, t < G4); show(tag, t < G4);
};
