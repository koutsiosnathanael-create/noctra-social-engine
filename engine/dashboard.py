"""Tableau de bord marketing : docs/dashboard/data.json (agrégats, aucune donnée personnelle)
+ docs/dashboard/index.html (page autonome, aussi intégrable dans l'admin NOCTRA)."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from .optimizer import compute_weights, score
from .pause import is_paused

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "dashboard"


def _num(m, k):
    v = (m or {}).get(k, 0)
    return v if isinstance(v, (int, float)) else 0


def data(cfg, st, d: date) -> dict:
    dry = cfg["publishing"]["dry_run"]
    pub = [p for p in st.get("published", []) if p.get("kind", "post") == "post"]
    sims = [p for p in st.get("simulations", []) if p.get("kind", "post") == "post"]
    acc = st.get("account_daily") or {}
    series = []
    for i in range(29, -1, -1):
        day = (d - timedelta(days=i)).isoformat()
        ps = [p for p in pub if p["date"] == day]
        a = acc.get(day, {})
        series.append({"date": day, "posts": len(ps), "leads": sum(p.get("leads", 0) for p in ps),
                       "profile": a.get("profile_views", 0) or sum(_num(p.get("metrics"), "profile_visits") for p in ps),
                       "views": sum(_num(p.get("metrics"), "views") for p in ps)})
    by_fmt = defaultdict(lambda: {"posts": 0, "views": 0, "shares": 0, "saved": 0, "leads": 0, "score": 0.0})
    for p in pub:
        if (d - date.fromisoformat(p["date"])).days < 30:
            b = by_fmt[p["format"]]
            b["posts"] += 1
            for k in ("views", "shares", "saved"):
                b[k] += _num(p.get("metrics"), k)
            b["leads"] += p.get("leads", 0)
            b["score"] += score(p)
    recent = sorted(pub + (sims if dry else []), key=lambda p: p["date"], reverse=True)[:30]
    last30 = [v for k, v in acc.items() if k > (d - timedelta(days=30)).isoformat()]
    return {
        "generated": d.isoformat(), "mode": "simulation" if dry else "production", "paused": is_paused(),
        "kpis": {"leads_30d": sum(s["leads"] for s in series),
                 "profile_30d": sum(a.get("profile_views", 0) for a in last30) or sum(s["profile"] for s in series),
                 "clicks_30d": sum(a.get("website_clicks", a.get("profile_links_taps", 0)) for a in last30),
                 "views_30d": sum(s["views"] for s in series), "posts_30d": sum(s["posts"] for s in series)},
        "series": series, "formats": dict(by_fmt),
        "recent": [{"date": p["date"], "format": p["format"], "title": p["title"], "slot": p.get("slot"),
                    "views": _num(p.get("metrics"), "views"), "shares": _num(p.get("metrics"), "shares"),
                    "saved": _num(p.get("metrics"), "saved"), "profile": _num(p.get("metrics"), "profile_visits"),
                    "leads": p.get("leads", 0), "simulation": bool(p.get("dry_run"))} for p in recent],
        "weights": compute_weights(st, cfg)["formats"],
        "veille": {k: (st.get("veille") or {}).get(k) for k in ("date", "keywords", "competitor_keywords", "approved_total")},
        "token": {k: (st.get("token") or {}).get(k) for k in ("refreshed_at", "expires_in_days")},
        "alerts": [a["msg"] for a in st.get("alerts", [])[-8:]],
    }


def build(cfg, st, d: date) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "data.json").write_text(json.dumps(data(cfg, st, d), ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "index.html").write_text(HTML, encoding="utf-8")
    return OUT


HTML = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>NOCTRA — Marketing</title>
<style>
:root{--n:#0A0A0C;--g:#1C1C1F;--t:#A7A9AE;--p:#F5F5F2;--b:#2F7BFF;--l:#2A2A2E}
*{box-sizing:border-box}body{margin:0;background:var(--n);color:var(--p);font:15px/1.5 Inter,system-ui,-apple-system,Segoe UI,sans-serif}
.w{max-width:1120px;margin:0 auto;padding:32px 20px 60px}header{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.logo{font-weight:600;font-size:22px;letter-spacing:-.02em}.logo i{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--b);margin-left:2px}
.pill{border:1px solid var(--l);border-radius:99px;padding:5px 12px;color:var(--t);font-size:13px}.pill.on{border-color:var(--b);color:var(--p)}.pill.off{border-color:#c44;color:#f99}
.k{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:28px 0}.c{background:var(--g);border:1px solid var(--l);border-radius:16px;padding:18px}
.c small{color:var(--t);display:block}.c b{font-size:30px;font-weight:600;letter-spacing:-.02em}
h2{font-size:15px;color:var(--t);font-weight:500;margin:28px 0 10px}svg{width:100%;height:180px;display:block}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:9px 8px;border-bottom:1px solid var(--l);text-align:left}th{color:var(--t);font-weight:500}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}.muted{color:var(--t)}.al{border-left:3px solid var(--b);padding:8px 12px;background:var(--g);border-radius:8px;margin:6px 0}
@media(max-width:760px){.k{grid-template-columns:1fr 1fr}.g2{grid-template-columns:1fr}td:nth-child(4),th:nth-child(4){display:none}}
</style></head><body><div class="w">
<header><div class="logo">noctra<i></i> <span class="muted" style="font-weight:400">· marketing Instagram</span></div><div id="st"></div></header>
<div class="k" id="k"></div>
<div class="c"><h2 style="margin-top:0">30 derniers jours — demandes de maquette (bleu) et visites du profil (gris)</h2><svg id="ch" viewBox="0 0 600 180" preserveAspectRatio="none"></svg></div>
<div class="g2"><div class="c"><h2 style="margin-top:0">Par format (30 j)</h2><table id="pl"></table></div>
<div class="c"><h2 style="margin-top:0">Veille</h2><div id="ve" class="muted"></div></div></div>
<h2>Alertes</h2><div id="al"></div>
<h2>Dernières publications</h2><div class="c"><table id="re"></table></div>
<p class="muted" style="margin-top:24px;font-size:13px">Agrégats sans données personnelles. Mis à jour automatiquement chaque jour.</p>
</div><script>
const N={reel:'Reel',carousel:'Carrousel',demo:'Démo avant/après',single:'Visuel'},E=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const src=(document.currentScript&&document.currentScript.dataset.src)||new URLSearchParams(location.search).get('src')||'data.json';
fetch(src,{cache:'no-store'}).then(r=>r.json()).then(d=>{
 document.getElementById('st').innerHTML=`<span class="pill ${d.paused?'off':'on'}">${d.paused?'⏸ En pause':'● Actif'}</span> <span class="pill">${d.mode==='simulation'?'Simulation':'Production'}</span> <span class="pill">MAJ ${E(d.generated)}</span>`;
 const k=d.kpis;document.getElementById('k').innerHTML=[['Demandes de maquette',k.leads_30d],['Visites du profil',k.profile_30d],['Clics vers le site',k.clicks_30d],['Vues',k.views_30d]].map(([a,b])=>`<div class="c"><small>${a}</small><b>${b}</b></div>`).join('');
 const s=d.series,mx=Math.max(1,...s.map(x=>Math.max(x.leads*5,x.profile))),X=i=>i*600/(s.length-1),Y=v=>170-v/mx*155;
 const line=(f,c,w)=>`<polyline fill="none" stroke="${c}" stroke-width="${w}" points="${s.map((x,i)=>X(i)+','+Y(f(x))).join(' ')}"/>`;
 document.getElementById('ch').innerHTML=line(x=>x.profile,'#A7A9AE',1.5)+line(x=>x.leads*5,'#2F7BFF',2.5);
 document.getElementById('pl').innerHTML='<tr><th>Format</th><th>Posts</th><th>Vues</th><th>Partages</th><th>Maquettes</th></tr>'+Object.entries(d.formats).map(([p,v])=>`<tr><td>${N[p]||E(p)}</td><td>${v.posts}</td><td>${v.views}</td><td>${v.shares}</td><td>${v.leads}</td></tr>`).join('')||'<tr><td class="muted">Pas encore de données réelles</td></tr>';
 const v=d.veille||{};document.getElementById('ve').innerHTML=`<p>Mots-clés : ${(v.keywords||[]).slice(0,8).map(x=>E(x[0])).join(', ')||'—'}</p><p>Concurrents : ${(v.competitor_keywords||[]).slice(0,8).map(x=>E(x[0])).join(', ')||'—'}</p><p>Sujets générés validés : ${v.approved_total??0}</p><p>Jeton Instagram renouvelé : ${E((d.token||{}).refreshed_at||'—')}</p>`;
 document.getElementById('al').innerHTML=(d.alerts||[]).map(a=>`<div class="al">${E(a)}</div>`).join('')||'<p class="muted">Aucune alerte.</p>';
 document.getElementById('re').innerHTML='<tr><th>Date</th><th>Format</th><th>Sujet</th><th>Vues</th><th>Partages</th><th>Enreg.</th><th>Maquettes</th></tr>'+d.recent.map(p=>`<tr><td>${E(p.date)} <span class=muted>${E(p.slot||'')}</span></td><td>${N[p.format]||E(p.format)}${p.simulation?' <span class=muted>(simu)</span>':''}</td><td>${E(p.title)}</td><td>${p.views}</td><td>${p.shares}</td><td>${p.saved}</td><td>${p.leads}</td></tr>`).join('');
}).catch(()=>{document.getElementById('k').innerHTML='<p class="muted">Données indisponibles.</p>'});
</script></body></html>
"""
