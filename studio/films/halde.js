// V7 · Coulisses de conception + présentation 3D — Atelier Halde (cabinet d'architecture fictif)
window.FILM = { id: 'halde', duration: 20, fps: 30 };
const C1 = snap(3.6), C2 = snap(8.0), C3 = snap(12.2), C4 = snap(15.8);
const PAPER = '#F2F1ED', INK = '#141414', BLUE = '#2448FF';

const L = $(`<div class="layer" style="background:${PAPER}"></div>`); stage.appendChild(L);
const grid = $(`<div class="abs" style="inset:0;background-image:linear-gradient(rgba(36,72,255,.07) 1px,transparent 1px),linear-gradient(90deg,rgba(36,72,255,.07) 1px,transparent 1px);background-size:54px 54px"></div>`); L.appendChild(grid);
const hook = $(`<div class="hook" style="top:310px;font:300 76px/1.02 'Sora';letter-spacing:-.045em;color:${INK}">Coulisses : du premier plan <b style="font-weight:600">au site final d'un architecte.</b></div>`); L.appendChild(hook);
const hookW = words(hook);
const sDesign = site('/studio/sites/halde/', 1440, 900, 0.7);
const sPlan = site('/studio/sites/halde/', 1440, 900, 0.7);
const br = browser(sDesign, { url: 'atelier-halde.be' }); css(br, { position: 'absolute', left: '36px', top: '700px' }); L.appendChild(br);
const planLayer = $(`<div class="abs" style="left:0;top:46px;overflow:hidden"></div>`); planLayer.appendChild(sPlan.box); br.appendChild(planLayer); br.style.position = 'absolute';
const scan = $(`<div class="abs" style="left:0;width:1008px;height:4px;background:${BLUE};box-shadow:0 0 30px 6px rgba(36,72,255,.5);z-index:4"></div>`); br.appendChild(scan);
const caps = ['1 · Le plan : structure et parcours', '2 · Le design : matières et photographies'].map(txt => { const c = $(`<div class="cap" style="left:64px;top:1440px;background:${INK};color:#fff">${txt}</div>`); L.appendChild(c); return c; });

const L3 = $(`<div class="layer" style="background:#E8E7E2"></div>`); stage.appendChild(L3);
const stage3 = $(`<div class="abs" style="left:0;top:0;width:1080px;height:1920px;perspective:2600px"></div>`); L3.appendChild(stage3);
const rig = $(`<div class="abs" style="left:0;top:0;width:1080px;height:1920px;transform-style:preserve-3d"></div>`); stage3.appendChild(rig);
const sD3 = site('/studio/sites/halde/', 1440, 900, 0.62);
const b3 = browser(sD3, { url: 'atelier-halde.be' }); css(b3, { position: 'absolute', left: '40px', top: '470px' }); rig.appendChild(b3);
const sM3 = site('/studio/sites/halde/', 390, 844, 0.95);
const p3 = phone(sM3, { tone: 'light' }); css(p3, { position: 'absolute', left: '640px', top: '700px' }); rig.appendChild(p3);
const cap3 = $(`<div class="cap" style="left:64px;top:1440px;background:${BLUE};color:#fff">3 · Ordinateur et mobile, testés ensemble</div>`); L3.appendChild(cap3);

const L4 = $(`<div class="layer" style="background:${PAPER}"></div>`); stage.appendChild(L4);
const s4 = site('/studio/sites/halde/', 1440, 1100, 0.7);
const b4 = browser(s4, { url: 'atelier-halde.be/contact' }); css(b4, { position: 'absolute', left: '36px', top: '380px' }); L4.appendChild(b4);
const cap4 = $(`<div class="cap" style="left:64px;top:1440px;background:${INK};color:#fff">4 · Un contact en deux clics</div>`); L4.appendChild(cap4);
const cur = cursor();

const ec = endCard({ bg: PAPER, fg: INK, sub: 'rgba(20,20,20,.6)', concept: 'Concept · Atelier Halde est un cabinet fictif, formulaire simulé.' });
const bar = brandBar(false, 'architectes');
const tag = conceptTag('Concept fictif · coulisses');

window.renderFrame = (t) => {
  show(L, t < C2 + 0.6);
  if (t < C2 + 0.6) {
    const e = E.out(seg(t, -0.3, 0.8));
    css(br, { opacity: Math.min(1, e * 1.4), transform: `translateY(${(1 - e) * 80}px)` });
    revealWords(hookW, t, 0.1, 0.06, 0.6);
    if (t < 0.1) sPlan.win.__plan(true);
    drive(sDesign, t, C1 - 0.2); drive(sPlan, t, -2);
    // balayage : le plan devient le site final, de haut en bas
    const w = E.inOut(seg(t, C1, C1 + 2.2));
    css(planLayer, { clipPath: `inset(${w * 100}% 0 0 0)` });
    css(scan, { top: (46 + w * 630) + 'px', opacity: w > 0 && w < 1 ? 1 : 0 });
    caps.forEach((c, i) => { const a = i ? C1 + 0.6 : 0.8, b = i ? C2 : C1; const o = E.out(seg(t, a, a + 0.4)) * (1 - seg(t, b - 0.3, b)); css(c, { opacity: o }); });
  }
  show(L3, t >= C2 && t < C3 + 0.6);
  if (t >= C2) {
    // présentation 3D : orbite lente autour de l'ordinateur et du téléphone
    const e = E.out5(seg(t, C2, C2 + 0.9)), o = seg(t, C2, C3);
    css(L3, { opacity: E.out(seg(t, C2, C2 + 0.4)) });
    css(rig, { transform: `translateZ(${-200 + 120 * e}px) rotateX(${lerp(18, 8, o)}deg) rotateY(${lerp(-26, -10, o)}deg)` });
    css(p3, { transform: `translateZ(220px) translateY(${(1 - e) * 500}px)` });
    drive(sD3, t, C2 - 0.8); drive(sM3, t, C2 - 0.8);
    sD3.scrollTo(E.inOut(seg(t, C2 + 1.0, C3)) * 520); sM3.scrollTo(E.inOut(seg(t, C2 + 1.4, C3)) * 900);
    if (t > C2 + 1) { sD3.once('rev', () => sD3.forceReveal()); sM3.once('rev', () => sM3.forceReveal()); }
    css(cap3, { opacity: E.out(seg(t, C2 + 0.5, C2 + 0.9)) * (1 - seg(t, C3 - 0.3, C3)) });
  }
  show(L4, t >= C3 && t < C4 + 0.7);
  if (t >= C3) {
    css(L4, { clipPath: `inset(${(1 - E.out5(seg(t, C3, C3 + 0.5))) * 100}% 0 0 0)` });
    drive(s4, t, C3 - 1);
    s4.scrollTo(s4.scrollToEl('#contact', -40));
    css(cap4, { opacity: E.out(seg(t, C3 + 0.4, C3 + 0.8)) });
    cursorPath(cur, s4, [['#types i:nth-child(3)', C3 + 1.2], ['#go', C3 + 2.2]], t, C3 + 0.4, [900, 1400], C4);
  } else show(cur, false);
  playEnd(ec, t, C4, 'up');
  show(bar, t < C4); show(tag, t < C4);
};
