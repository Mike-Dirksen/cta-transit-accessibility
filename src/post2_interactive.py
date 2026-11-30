"""Interactive widgets for the follow-up post -> outputs/post2_interactive/*.html
  headway.html  delivered-service headway calculator
  table.html    extension comparison, sortable by total or per-mile gap reduction
  search.html   step-through of the greedy corridor search from Kedzie-Homan"""
import json, numpy as np, pandas as pd
from paths import OUT, DERIVED, RESULTS, CACHE
from blue_model import cds, lines
from scenarios import grid, stn
D = OUT / "post2_interactive"; D.mkdir(parents=True, exist_ok=True)
VARS = """:root{--bg:#f4efe6;--ink:#1f1a16;--muted:#6f665c;--line:#ded5c6;--axis:#c3b8a5;--accent:#800000;--warm:#b5782e;--blue:#1f5f99;--soft:#ece5d9;
--g0:#f1e2dc;--g1:#dfb4a8;--g2:#c47e70;--g3:#9e4138;--g4:#6b1010}
[data-theme=dark]{--bg:#141211;--ink:#f2ede8;--muted:#8d857d;--line:#2a2724;--axis:#3a352f;--accent:#d05a42;--warm:#c8913f;--blue:#6aa6dc;--soft:#1c1a18;
--g0:#2a1d1b;--g1:#522824;--g2:#843730;--g3:#bd4f3f;--g4:#ee927b}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,system-ui,sans-serif}
.tt{position:fixed;top:1rem;right:1rem}"""
TOGGLE = '<button class="tt" onclick="var d=document.documentElement;d.dataset.theme=d.dataset.theme==\'dark\'?\'light\':\'dark\'">Toggle theme (preview only)</button>'
def page(title, css, body, js):
    return f'<!doctype html><html lang="en" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{VARS}\n{css}</style></head><body>{TOGGLE}\n{body}\n<script>{js}</script></body></html>'

# 1 headway calculator ---------------------------------------------------------
rel = json.load(open(DERIVED / "mcfadden_rail_reliability.json"))["am_delivered_share"]
css = """.hw{max-width:40rem;margin:1.5rem auto;padding:0 1rem}
.hw-row{display:grid;grid-template-columns:11rem 1fr 4.5rem;align-items:center;gap:.75rem;margin:.55rem 0}
.hw-row input{accent-color:var(--accent);width:100%}.hw-row output{font-variant-numeric:tabular-nums;font-weight:600;text-align:right}
.hw-presets{display:flex;flex-wrap:wrap;gap:.4rem;margin:.5rem 0 1rem}.hw-presets button{font:inherit;font-size:.85rem;background:none;color:var(--ink);border:1px solid var(--axis);border-radius:999px;padding:.1rem .7rem;cursor:pointer}
.hw-presets button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--bg)}
.hw-out{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;border-top:1px solid var(--line);padding-top:.7rem}
.hw-out div{color:var(--muted);font-size:.85rem}.hw-out strong{display:block;color:var(--ink);font-size:1.5rem;font-variant-numeric:tabular-nums}
.hw svg{width:100%;height:auto;display:block;margin-top:.9rem}.hw .tick{stroke:var(--axis)}.hw .lbl{fill:var(--muted);font-size:10px}
.hw .train{fill:var(--accent)}.hw .ghost{fill:none;stroke:var(--axis);stroke-dasharray:2 2}.hw-note{color:var(--muted);font-size:.8rem;margin-top:.3rem}"""
body = """<figure class="hw" id="headway-calc">
 <div class="hw-row"><label for="hw-h">Scheduled headway</label><input id="hw-h" type="range" min="5" max="20" step="0.5" value="10"><output id="hw-ho">10 min</output></div>
 <div class="hw-row"><label for="hw-d">Trains that actually run</label><input id="hw-d" type="range" min="25" max="100" step="0.5" value="61.5"><output id="hw-do">61.5%</output></div>
 <div class="hw-presets" role="group" aria-label="Line presets">PRESETS</div>
 <div class="hw-out" aria-live="polite"><div>Effective headway<strong id="hw-eff"></strong></div><div>Expected wait<strong id="hw-wait"></strong></div></div>
 <svg viewBox="0 0 600 70" role="img" aria-label="Illustrative hour of service: scheduled trains versus the trains that run"></svg>
 <div class="hw-note">An illustrative hour: outlined markers are scheduled trains, filled markers are the ones that run if missing trains are spread evenly. Waits are capped at 20 minutes, as in the model.</div>
</figure>"""
presets = [("Brown", round(100 * rel["Brown"], 1)), ("Blue", round(100 * rel["Blue"], 1)), ("System", 74.9), ("Red", round(100 * rel["Red"], 1)), ("Perfect", 100)]
body = body.replace("PRESETS", "".join(f'<button type="button" data-v="{v}" aria-pressed="false">{n} {v:g}%</button>' for n, v in presets))
js = """(function(){const r=document.getElementById('headway-calc'),h=r.querySelector('#hw-h'),d=r.querySelector('#hw-d'),svg=r.querySelector('svg'),NS='http://www.w3.org/2000/svg';
const el=(n,a)=>{const e=document.createElementNS(NS,n);for(const k in a)e.setAttribute(k,a[k]);svg.appendChild(e);return e};
function draw(){const H=+h.value,f=+d.value/100,He=H/f,W=Math.min(He/2,20);
 r.querySelector('#hw-ho').textContent=H+' min';r.querySelector('#hw-do').textContent=(+d.value).toFixed(1)+'%';
 r.querySelector('#hw-eff').textContent=He.toFixed(2)+' min';r.querySelector('#hw-wait').textContent=W.toFixed(2)+' min';
 r.querySelectorAll('.hw-presets button').forEach(b=>b.setAttribute('aria-pressed',Math.abs(+b.dataset.v-+d.value)<0.05));
 svg.innerHTML='';const X=t=>20+560*t/60;el('line',{class:'tick',x1:X(0),x2:X(60),y1:40,y2:40});
 for(let m=0;m<=60;m+=15){el('line',{class:'tick',x1:X(m),x2:X(m),y1:36,y2:44});const t=el('text',{class:'lbl',x:X(m),y:62,'text-anchor':'middle'});t.textContent=m+' min'}
 for(let t=0;t<=60.001;t+=H)el('circle',{class:'ghost',cx:X(t),cy:24,r:5});
 for(let t=0;t<=60.001;t+=He)el('circle',{class:'train',cx:X(t),cy:24,r:5})}
[h,d].forEach(x=>x.addEventListener('input',draw));r.querySelectorAll('.hw-presets button').forEach(b=>b.addEventListener('click',()=>{d.value=b.dataset.v;draw()}));draw()})();"""
open(D / "headway.html", "w").write(page("Headway calculator", css, body, js))

# 2 sortable extension table ---------------------------------------------------
fair = pd.read_csv(RESULTS / "final_scenarios_fair.csv")
nm = {"Full ring (crosstown + Pulaski loop)": "Crosstown + Pulaski loop", "West Side-South Side crosstown (search best)": "West Side–South Side crosstown",
      "Loop: 63rd + Pulaski to Lawrence": "63rd–Pulaski loop", "Loop: 63rd + Cicero to Jefferson Park": "63rd–Cicero loop",
      "South Lakefront only (no West Side leg)": "Lakefront only (no West Side leg)", "Red Line Extension": "Red Line Extension", "Silver Line (Gearhart)": "Silver Line (approx.)"}
rows = [dict(n=nm[r.scenario], mi=float(r.miles), g=float(r.gap_hn), pm=float(r.per_mi)) for r in fair.itertuples() if "Cicero" not in r.scenario]
rs = json.load(open(RESULTS / "restored_service.json"))
css = """.xt{max-width:44rem;margin:1.5rem auto;padding:0 1rem}.xt-ctl{display:flex;gap:.4rem;margin-bottom:.6rem;align-items:center;flex-wrap:wrap}
.xt-ctl span{color:var(--muted);font-size:.85rem;margin-right:.3rem}.xt-ctl button{font:inherit;font-size:.85rem;background:none;color:var(--ink);border:1px solid var(--axis);border-radius:999px;padding:.1rem .75rem;cursor:pointer}
.xt-ctl button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--bg)}
.xt table{width:100%;border-collapse:collapse;font-size:.92rem}.xt th{text-align:left;color:var(--muted);font-weight:500;border-bottom:1px solid var(--axis);padding:.35rem .4rem}
.xt td{padding:.42rem .4rem;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}.xt td.num,.xt th.num{text-align:right}
.xt .bar{position:relative;height:.5rem;background:var(--soft);border-radius:2px;min-width:5rem}.xt .bar i{position:absolute;left:0;top:0;bottom:0;background:var(--accent);border-radius:2px}
.xt tr.ref td{color:var(--muted);font-style:italic}.xt-note{color:var(--muted);font-size:.8rem;margin-top:.5rem}"""
body = """<figure class="xt" id="extension-table"><div class="xt-ctl" role="group" aria-label="Sort by"><span>Sort by</span><button type="button" data-k="g" aria-pressed="true">Total gap cut</button><button type="button" data-k="pm" aria-pressed="false">Cut per mile</button></div>
<table><thead><tr><th>Option</th><th class="num">Miles</th><th class="num">Gap cut</th><th class="num">Per mile</th><th aria-hidden="true"></th></tr></thead><tbody></tbody></table>
<div class="xt-note">Cut in the population-weighted access gap for the highest-need third of community areas. New lines assume a 10-minute effective headway; miles stand in for cost.</div></figure>"""
js = ("(function(){const R=" + json.dumps(rows) + ",REF=" + json.dumps(dict(n="Run the trains already scheduled", g=rs["gap_hn_reduction_pct"])) + ";"
      """const root=document.getElementById('extension-table'),tb=root.querySelector('tbody');let key='g';
function draw(){const rows=[...R].sort((a,b)=>b[key]-a[key]);const mx=Math.max(...R.map(r=>r[key]));
 tb.innerHTML=rows.map(r=>`<tr><td>${r.n}</td><td class="num">${r.mi.toFixed(1)}</td><td class="num">${r.g.toFixed(2)}%</td><td class="num">${r.pm.toFixed(3)}%</td><td><div class="bar"><i style="width:${(100*r[key]/mx).toFixed(1)}%"></i></div></td></tr>`).join('')
 +`<tr class="ref"><td>${REF.n} (for comparison)</td><td class="num">—</td><td class="num">${REF.g.toFixed(2)}%</td><td class="num">—</td><td></td></tr>`;
 root.querySelectorAll('.xt-ctl button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.k===key))}
root.querySelectorAll('.xt-ctl button').forEach(b=>b.addEventListener('click',()=>{key=b.dataset.k;draw()}));draw()})();""")
open(D / "table.html", "w").write(page("Extension comparison", css, body, js))

# 3 greedy search stepper ------------------------------------------------------
b = pd.read_pickle(CACHE / "area_metrics.pkl"); v = b.G_net.values; br = np.quantile(v, [.2, .4, .6, .8]); cls = np.digitize(v, br)
g = cds[["geometry"]].copy(); g["geometry"] = g.geometry.simplify(200)
x0, y0, x1, y1 = g.total_bounds; W = 300; sc = W / (x1 - x0); H = (y1 - y0) * sc
P = lambda x, y: (round((x - x0) * sc, 1), round((y1 - y) * sc, 1))
def path(geom):
    polys = [geom] if geom.geom_type == "Polygon" else list(geom.geoms); out = []
    for pg in polys:
        c = np.asarray(pg.exterior.coords); out.append("M" + "L".join("%.1f,%.1f" % P(x, y) for x, y in c) + "Z")
    return "".join(out)
def lpath(gs):
    out = []
    for geom in gs:
        for ls in ([geom] if geom.geom_type == "LineString" else list(geom.geoms)):
            c = np.asarray(ls.coords); out.append("M" + "L".join("%.1f,%.1f" % P(x, y) for x, y in c[:, :2]))
    return "".join(out)
sr = json.load(open(DERIVED / "search_results.json"))["Kedzie-Homan"]
pts = [stn("Kedzie-Homan")] + [grid(n[0] * 800, n[1] * 800) for n in sr["path"][1:]]
steps = [dict(step=h["step"], miles=h["miles"], gap=h["gap_hn"]) for h in sr["hist"]]
data = dict(w=W, h=round(H, 1), areas=[dict(d=path(g.geometry[i]), c=int(cls[i])) for i in range(len(g))], cta=lpath(lines.geometry),
            pts=[P(x, y) for x, y in pts], steps=steps)
css = """.gs{max-width:40rem;margin:1.5rem auto;padding:0 1rem}.gs-wrap{display:grid;grid-template-columns:minmax(0,1fr) 13rem;gap:1rem;align-items:start}
.gs svg{width:100%;height:auto;display:block}.gs path.ca{stroke:var(--bg);stroke-width:.5}.gs path.cta{fill:none;stroke:var(--muted);stroke-width:.8;opacity:.8}
.gs path.route,.gs path.casing{fill:none;stroke-linecap:round;stroke-linejoin:round}.gs path.casing{stroke:var(--bg);stroke-width:6}.gs path.route{stroke:var(--blue);stroke-width:3}.gs path.new{stroke:var(--warm);stroke-width:3.4}
.gs-key{display:flex;gap:.9rem;font-size:.78rem;color:var(--muted);margin:.4rem 0 .2rem}.gs-key i{display:inline-block;width:1.4rem;height:.22rem;border-radius:2px;vertical-align:middle;margin-right:.35rem}
.gs circle{fill:var(--bg);stroke:var(--blue);stroke-width:1.2}.gs-side{font-size:.9rem}.gs-side strong{display:block;font-size:1.6rem;font-variant-numeric:tabular-nums}
.gs-side .muted{color:var(--muted);font-size:.82rem}.gs-ctl{display:flex;gap:.5rem;align-items:center;margin:.6rem 0}.gs-ctl input{flex:1;accent-color:var(--accent)}
.gs button{font:inherit;font-size:.85rem;background:none;color:var(--ink);border:1px solid var(--axis);border-radius:.3rem;padding:.1rem .6rem;cursor:pointer}
.gs-spark{width:100%;height:auto;margin-top:.6rem}.gs-spark .ax{stroke:var(--axis)}.gs-spark path{fill:none;stroke:var(--accent);stroke-width:2}.gs-spark circle{fill:var(--accent);stroke:none}
@media (max-width:560px){.gs-wrap{grid-template-columns:1fr}}"""
body = """<figure class="gs" id="search-steps"><div class="gs-wrap"><svg role="img" aria-label="Map of Chicago showing the corridor grown by the search, two grid miles per step"></svg>
<div class="gs-side" aria-live="polite"><div class="gs-key"><span><i style="background:var(--blue)"></i>Line so far</span><span><i style="background:var(--warm)"></i>Latest step</span></div><div class="muted">Step</div><strong id="gs-step"></strong><div class="muted">Line length</div><strong id="gs-mi"></strong>
<div class="muted">Cut in the high-need gap</div><strong id="gs-gap"></strong><svg class="gs-spark" viewBox="0 0 200 70" aria-hidden="true"></svg>
<div class="muted">Search model: one-mile grid, CTA schedule. The final corridor is re-scored on the full model (1.83%).</div></div></div>
<div class="gs-ctl"><button type="button" id="gs-play">Play</button><input id="gs-s" type="range" min="1" max="9" step="1" value="1" aria-label="Search step"></div></figure>"""
js = ("(function(){const D=" + json.dumps(data) + ";" + """
const root=document.getElementById('search-steps'),svg=root.querySelector('svg'),sp=root.querySelector('.gs-spark'),s=root.querySelector('#gs-s'),NS='http://www.w3.org/2000/svg';
svg.setAttribute('viewBox','0 0 '+D.w+' '+D.h);const mk=(p,n,a)=>{const e=document.createElementNS(NS,n);for(const k in a)e.setAttribute(k,a[k]);p.appendChild(e);return e};
D.areas.forEach(a=>mk(svg,'path',{d:a.d,class:'ca',style:'fill:var(--g'+a.c+')'}));mk(svg,'path',{d:D.cta,class:'cta'});
const casing=mk(svg,'path',{class:'casing'}),route=mk(svg,'path',{class:'route'}),fresh=mk(svg,'path',{class:'route new'}),dots=mk(svg,'g',{});
const seg=(a,b)=>'M'+D.pts.slice(a,b+1).map(p=>p.join(',')).join('L');
const maxg=Math.max(...D.steps.map(x=>x.gap)),SX=i=>10+180*i/8,SY=g=>60-50*g/maxg;
function draw(){const k=+s.value,n=2*k;casing.setAttribute('d',seg(0,n));route.setAttribute('d',seg(0,n-2));fresh.setAttribute('d',seg(n-2,n));dots.innerHTML='';
 D.pts.slice(0,n+1).forEach(p=>mk(dots,'circle',{cx:p[0],cy:p[1],r:2.2}));const st=D.steps[k-1];
 root.querySelector('#gs-step').textContent=k+' of 9';root.querySelector('#gs-mi').textContent=st.miles.toFixed(1)+' mi';root.querySelector('#gs-gap').textContent=st.gap.toFixed(2)+'%';
 sp.innerHTML='';mk(sp,'line',{class:'ax',x1:10,x2:190,y1:60,y2:60});mk(sp,'path',{d:'M'+D.steps.slice(0,k).map((x,i)=>SX(i)+','+SY(x.gap)).join('L')});mk(sp,'circle',{cx:SX(k-1),cy:SY(st.gap),r:3})}
let timer=null;root.querySelector('#gs-play').addEventListener('click',e=>{if(timer){clearInterval(timer);timer=null;e.target.textContent='Play';return}
 if(+s.value>=9)s.value=1;e.target.textContent='Pause';draw();timer=setInterval(()=>{if(+s.value>=9){clearInterval(timer);timer=null;e.target.textContent='Play';return}s.value=+s.value+1;draw()},900)});
s.addEventListener('input',draw);draw()})();""")
open(D / "search.html", "w").write(page("Corridor search", css, body, js))
print("interactive ->", D)
