"""Usage: python src/search.py [steps] [seed ...]   (full run: 9 steps, all 7 seeds, about 45 minutes)

Greedy corridor search on the 1-mile arterial grid (Chicago address grid), anchored at existing terminals.
Each step extends the line's free end by 2 grid miles (straight or one turn); pick the step with the largest
reduction in the high-need population-weighted access gap. Uses a 1-mile point grid for speed."""
import numpy as np, pandas as pd, time, json, sys
import access_setup as AS
from scenarios import grid, stn, evaluate, line_miles, cds
from transit_router import Network, travel_time_matrix
from shapely.geometry import Point
AS.SPACING=1.0*5280
from paths import CACHE, DERIVED
P=AS.make_points(); feed=pd.read_pickle(CACHE/'feed_cta_sched.pkl')   # CTA schedule only, as in the paper
net=Network(P,*feed); t=time.time(); T0=travel_time_matrix(net); print('coarse points',len(P),'eval s',round(time.time()-t,1),flush=True)
city=cds.dissolve().geometry.iloc[0].buffer(1500)
def node_xy(n): return grid(n[0]*800, n[1]*800)
def inside(n): return city.contains(Point(node_xy(n)))
SEEDS={'Ashland/63rd':((-8,2),'Ashland/63rd'),'Cottage Grove':((-8,-1),'Cottage Grove'),'Midway':((-7,6),'Midway Airport'),
       '95th/Dan Ryan':((-12,0),'95th/Dan Ryan'),'54th/Cermak':((-3,7),'54th/Cermak'),'Kedzie-Homan':((-1,4),'Kedzie-Homan'),'Cicero-Congress':((-1,6),'Cicero-Congress')}
STEPS=[(0,1),(0,-1),(1,0),(-1,0)]
MAX_STEPS=int(sys.argv[1]) if len(sys.argv)>1 else 9
ONLY=sys.argv[2:]                       # optional subset of seed names, for a quick test run
if ONLY: SEEDS={k:v for k,v in SEEDS.items() if k in ONLY}
DEST=(DERIVED/'search_results.json') if not ONLY and MAX_STEPS==9 else (CACHE/'search_results_partial.json')
out={}
for seed,(n0,sname) in SEEDS.items():
    path=[n0]; best_hist=[]; prev_dir=None
    for step in range(MAX_STEPS):
        cands=[]
        for d1 in STEPS:
            for d2 in STEPS:
                if (d1[0]+d2[0],d1[1]+d2[1])==(0,0): continue
                a=(path[-1][0]+d1[0],path[-1][1]+d1[1]); b=(a[0]+d2[0],a[1]+d2[1])
                if a in path or b in path or not (inside(a) and inside(b)): continue
                cands.append([a,b])
        if not cands: break
        scored=[]
        for c in cands:
            xy=[stn(sname)]+[node_xy(n) for n in path[1:]+c]
            r=evaluate(P,feed,T0,{'cand':xy},reliability={}); scored.append((r['gap_hn'],r['gap_city'],c,line_miles(xy)))  # scheduled service, matching T0
        scored.sort(key=lambda z:-z[0]); g,gc,c,mi=scored[0]
        path+=c; best_hist.append(dict(step=step+1,miles=round(mi,1),gap_hn=round(g,3),gap_city=round(gc,3),end=path[-1]))
        print(f'{seed:15s} step {step+1}: {mi:5.1f} mi  gap_hn -{g:.3f}%  ({g/mi:.3f}%/mi)  end {path[-1]}',flush=True)
    out[seed]=dict(path=path,hist=best_hist)
    json.dump(out,open(DEST,'w'),default=str)
print('SEARCH DONE',flush=True)
