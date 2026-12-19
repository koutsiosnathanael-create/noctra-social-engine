// V7 · Présentation de l'offre NOCTRA — « Découvrez votre futur site avant de vous engager »
// Mur 3D de vrais sites conçus en démonstration, puis les trois étapes de la maquette offerte.
window.FILM = { id: 'noctra', duration: 20, fps: 30 };
const N1 = snap(4.0), N2 = snap(8.0), N3 = snap(12.0), N4 = snap(15.8);
const BLACK = '#08090B', WHITE = '#F5F5F2', BLUE = '#2F7BFF';

const L = $(`<div class="layer" style="background:${BLACK}"></div>`); stage.appendChild(L);
const wallBox = $(`<div class="abs" style="left:0;top:0;width:1080px;height:1920px;perspective:1800px;overflow:hidden"></div>`); L.appendChild(wallBox);
const wall = $(`<div class="abs" style="left:-420px;top:-200px;width:1920px;transform-style:preserve-3d;display:grid;grid-template-columns:repeat(3,620px);gap:30px"></div>`); wallBox.appendChild(wall);
const slugs = ['verane', 'oree', 'aurelle', 'seve', 'arden', 'halde', 'halcyon', 'ferrand', 'verane'];
const tiles = slugs.map((s, i) => { const st = site(`/studio/sites/${s}/`, 1440, 1000, 0.43); const b = browser(st, { url: '', radius: 14 }); wall.appendChild(b); return st; });
const veil = $(`<div class="abs" style="inset:0;background:radial-gradient(ellipse at 50% 35%,rgba(8,9,11,.35),rgba(8,9,11,.92) 70%)"></div>`); L.appendChild(veil);
const hook = $(`<div class="hook" style="top:330px;font:800 98px/0.98 'Jakarta';letter-spacing:-.05em;color:${WHITE}">Découvrez votre futur site <span style="color:${BLUE}">avant de vous engager.</span></div>`); L.appendChild(hook);
const hookW = words(hook);
const subh = $(`<div class="abs" style="left:64px;top:800px;width:860px;font:500 40px/1.3 'Jakarta';color:rgba(245,245,242,.78)">Chaque site ci-derrière est une démonstration conçue par NOCTRA.</div>`); L.appendChild(subh);

function stepCard(n, title, body) { return $(`<div class="abs" style="left:64px;top:300px;width:952px;z-index:45"><div style="font:800 34px 'Jakarta';color:${BLUE};letter-spacing:.1em">ÉTAPE ${n}</div><div style="font:800 76px/1.0 'Jakarta';letter-spacing:-.045em;color:${WHITE};margin-top:14px">${title}</div><div style="font:500 36px/1.35 'Jakarta';color:rgba(245,245,242,.72);margin-top:22px;width:860px">${body}</div></div>`); }
const L2 = $(`<div class="layer" style="background:${BLACK}"></div>`); stage.appendChild(L2);
const st1 = stepCard(1, 'Vous nous parlez de votre activité.', 'Un message ou un appel suffit : votre métier, vos clients, vos envies.'); L2.appendChild(st1);
const chat = $(`<div class="abs" style="left:64px;top:880px;width:952px;display:flex;flex-direction:column;gap:22px"></div>`); L2.appendChild(chat);
const bub = (txt, me) => { const b = $(`<div style="align-self:${me ? 'flex-end' : 'flex-start'};max-width:720px;background:${me ? BLUE : '#1C1E23'};color:${WHITE};font:500 36px/1.35 'Jakarta';padding:24px 30px;border-radius:30px ${me ? '30px 8px' : '30px 30px 8px'} 30px">${txt}</div>`); chat.appendChild(b); return b; };
const m1 = bub('Bonjour, je tiens un institut de soins à Namur. Mon site ne me ressemble plus.', false);
const m2 = bub('Avec plaisir ! Nous préparons votre maquette, offerte et sans engagement.', true);
const st2 = stepCard(2, 'Nous concevons votre maquette.', 'Un vrai site, à votre image, sur ordinateur et sur mobile.'); L2.appendChild(st2);
const showBox = $(`<div class="abs" style="left:36px;top:800px;width:1008px;height:676px"></div>`); L2.appendChild(showBox);
const show3 = ['seve', 'arden', 'oree'].map(s => { const st = site(`/studio/sites/${s}/`, 1440, 900, 0.7); const b = browser(st, { url: '' }); css(b, { position: 'absolute', left: '0', top: '0' }); showBox.appendChild(b); return [st, b]; });
const st3 = stepCard(3, 'Vous décidez. Sans engagement.', 'La maquette vous plaît ? On construit votre site. Sinon, vous ne nous devez rien.'); L2.appendChild(st3);
const sP = site('/studio/sites/seve/', 390, 844, 0.98);
const ph = phone(sP); css(ph, { position: 'absolute', left: '334px', top: '760px' }); L2.appendChild(ph);

const ec = endCard({ bg: '#0D1B3D', fg: WHITE, sub: 'rgba(245,245,242,.7)', accent: '#6EA8FF', concept: 'Les sites présentés sont des concepts de démonstration, entreprises fictives.' });
const bar = brandBar(true);

window.renderFrame = (t) => {
  show(L, t < N1 + 0.6);
  if (t < N1 + 0.6) {
    const d = t * 22;
    css(wall, { transform: `rotateX(48deg) rotateZ(-22deg) translateY(${-d}px) translateZ(-120px)` });
    tiles.forEach((s, i) => { drive(s, t, -1 - i * 0.2); s.scrollTo(((t * 40 + i * 260) % 900)); });
    revealWords(hookW, t, 0.1, 0.06, 0.6);
    css(subh, { opacity: E.out(seg(t, 1.2, 1.7)) });
    css(L, { opacity: 1 - seg(t, N1, N1 + 0.5) });
  }
  show(L2, t >= N1 && t < N4 + 0.7);
  if (t >= N1) {
    css(L2, { opacity: E.out(seg(t, N1, N1 + 0.4)) });
    const a = (x, y) => E.out(seg(t, x, x + 0.4)) * (1 - seg(t, y - 0.3, y));
    css(st1, { opacity: a(N1 + 0.1, N2) }); css(chat, { opacity: 1 - seg(t, N2 - 0.3, N2) });
    css(m1, { opacity: E.out(seg(t, N1 + 0.8, N1 + 1.2)), transform: `translateY(${(1 - E.out(seg(t, N1 + 0.8, N1 + 1.2))) * 30}px)` });
    css(m2, { opacity: E.out(seg(t, N1 + 2.0, N1 + 2.4)), transform: `translateY(${(1 - E.out(seg(t, N1 + 2.0, N1 + 2.4))) * 30}px)` });
    css(st2, { opacity: a(N2 + 0.1, N3) }); css(showBox, { opacity: a(N2 + 0.2, N3) });
    show3.forEach(([st, b], i) => { const at = N2 + 0.3 + i * 1.25; css(b, { opacity: i === 0 ? 1 : E.inOut(seg(t, at, at + 0.4)) }); drive(st, t, at - 1.2); });
    css(st3, { opacity: a(N3 + 0.1, N4 + 0.3) });
    const pe = E.out5(seg(t, N3 + 0.2, N3 + 0.9)); css(ph, { opacity: pe, transform: `translateY(${(1 - pe) * 300}px)` });
    drive(sP, t, N3 - 0.6); sP.scrollTo(E.inOut(seg(t, N3 + 1.2, N4)) * 700); if (t > N3 + 1.2) sP.once('rev', () => sP.forceReveal());
  }
  playEnd(ec, t, N4, 'up');
  show(bar, t < N4);
};
