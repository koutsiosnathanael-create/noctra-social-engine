// V7 · Conseils professionnels — « 3 détails qui transforment un visiteur en rendez-vous » (garage fictif Arden)
window.FILM = { id: 'arden', duration: 20, fps: 30 };
const D1 = snap(4.0), D2 = snap(8.0), D3 = snap(12.0), D4 = snap(16.0);
const BG = '#0D0E10', RED = '#E2231A', TXT = '#F1F0EC';

const L = $(`<div class="layer" style="background:${BG}"></div>`); stage.appendChild(L);
const hook = $(`<div class="hook" style="top:310px;font:400 74px/0.98 'Archivo Black';text-transform:uppercase;letter-spacing:-.01em;color:${TXT}">Garages : 3 détails qui font <span style="color:${RED}">prendre rendez-vous.</span></div>`); L.appendChild(hook);
const hookW = words(hook);
const cam = $(`<div class="abs" style="left:0;top:0;width:1080px;height:1920px;transform-origin:540px 900px"></div>`); L.appendChild(cam);
const s1 = site('/studio/sites/arden/', 1440, 1000, 0.7);
const br = browser(s1, { url: 'arden-automobiles.be', dark: true }); css(br, { position: 'absolute', left: '36px', top: '560px' }); cam.appendChild(br);
const ring = $(`<div class="abs" style="z-index:30;border:5px solid ${RED};border-radius:14px;box-shadow:0 0 0 9999px rgba(0,0,0,.35);opacity:0"></div>`); L.appendChild(ring);
function tip(n, txt) { const el = $(`<div class="abs" style="left:64px;top:1370px;width:880px;display:flex;gap:26px;align-items:center;z-index:41"><div style="font:400 120px/1 'Archivo Black';color:${RED}">${n}</div><div style="font:700 44px/1.12 'Jakarta';color:${TXT};letter-spacing:-.02em">${txt}</div></div>`); L.appendChild(el); return el; }
const tips = [tip('01', 'Un bouton de rendez-vous visible dès l\'arrivée'), tip('02', 'Des véhicules filtrables en un geste')];
const cur = cursor();

const LM = $(`<div class="layer" style="background:#16181B"></div>`); stage.appendChild(LM);
const s3 = site('/studio/sites/arden/', 390, 844, 1.3);
const ph = phone(s3); css(ph, { position: 'absolute', left: '272px', top: '220px' }); LM.appendChild(ph);
const tip3 = $(`<div class="abs" style="left:64px;top:1380px;width:880px;display:flex;gap:26px;align-items:center;z-index:41"><div style="font:400 120px/1 'Archivo Black';color:${RED}">03</div><div style="font:700 44px/1.12 'Jakarta';color:${TXT};letter-spacing:-.02em">Un formulaire court, pensé pour le mobile</div></div>`); LM.appendChild(tip3);
const tp = tap();

const ec = endCard({ bg: BG, fg: TXT, sub: 'rgba(241,240,236,.62)', concept: 'Concept · Arden est un garage fictif, formulaire simulé.' });
const bar = brandBar(true, 'garages & automobile');
const tag = conceptTag('Concept fictif · conseils', true); css(tag, { top: '1560px' });

function ringOn(sel, p) { if (p <= 0) { css(ring, { opacity: 0 }); return; } const el = s1.doc.querySelector(sel); const r = el.getBoundingClientRect(), b = s1.box.getBoundingClientRect(), k = b.width / s1.vw; css(ring, { left: (b.left + r.left * k - 10) + 'px', top: (b.top + r.top * k - 10) + 'px', width: (r.width * k + 20) + 'px', height: (r.height * k + 20) + 'px', opacity: p }); }

window.renderFrame = (t) => {
  show(L, t < D3 + 0.5);
  if (t < D3 + 0.5) {
    const e = E.out(seg(t, -0.3, 0.8));
    css(br, { opacity: Math.min(1, e * 1.4), transform: `translateY(${(1 - e) * 80}px)` });
    revealWords(hookW, t, 0.1, 0.06, 0.6);
    css(hook, { opacity: 1 - seg(t, D1 - 0.2, D1 + 0.2) });
    drive(s1, t, -0.6);
    // 01 : zoom sur le bouton de rendez-vous
    let f = { z: 1, tx: 0, ty: 0 };
    if (t >= D1 && t < D2) f = focusOn(cam, s1, '.hero .c', 1.3, E.inOut(seg(t, D1, D1 + 0.7)) * (1 - E.inOut(seg(t, D2 - 0.5, D2))));
    css(cam, { transform: `translate(${f.tx}px,${f.ty}px) scale(${f.z})` });
    ringOn('#cta', t >= D1 + 0.6 && t < D2 - 0.5 ? E.out(seg(t, D1 + 0.6, D1 + 0.9)) : 0);
    // 02 : catalogue et filtres
    if (t >= D2 - 0.4) { s1.scrollTo(E.inOut(seg(t, D2 - 0.4, D2 + 0.6)) * s1.scrollToEl('#vehicules', -20)); s1.once('rev', () => s1.forceReveal()); }
    if (t >= D2 + 0.3) cursorPath(cur, s1, [['#filters button:nth-child(3)', D2 + 1.4], ['#filters button:nth-child(2)', D2 + 2.6]], t, D2 + 0.3, [900, 1500], D3); else show(cur, false);
    tips.forEach((el, i) => { const a = i ? D2 + 0.2 : D1 + 0.3, b = i ? D3 : D2; const o = E.out(seg(t, a, a + 0.4)) * (1 - seg(t, b - 0.3, b)); css(el, { opacity: o, transform: `translateX(${(1 - o) * -40}px)` }); });
  } else { show(cur, false); css(ring, { opacity: 0 }); }
  show(LM, t >= D3 && t < D4 + 0.8);
  if (t >= D3) {
    const e = E.out5(seg(t, D3, D3 + 0.6));
    css(LM, { clipPath: `inset(0 0 0 ${(1 - E.out5(seg(t, D3, D3 + 0.5))) * 100}%)` });
    css(ph, { transform: `translateY(${(1 - e) * 300}px)` });
    drive(s3, t, D3);
    s3.scrollTo(s3.scrollToEl('#atelier', 220));
    css(tip3, { opacity: E.out(seg(t, D3 + 0.3, D3 + 0.7)) });
    tapPath(tp, s3, [['#o1 span:nth-child(2)', D3 + 1.0], ['#o2 span:nth-child(3)', D3 + 1.8], ['#send', D3 + 2.6]], t);
  } else css(tp, { opacity: 0 });
  playEnd(ec, t, D4, 'left');
  show(bar, t < D4); show(tag, t < D4);
};
