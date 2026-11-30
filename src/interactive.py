import sys, json, numpy as np, pandas as pd
from blue_model import *
from paths import OUT as _OUT, RESULTS, ROOT
OUT=str(_OUT/'interactive'); import os; os.makedirs(OUT,exist_ok=True)
base=model(); g=cds[['geometry']].copy(); g['geometry']=g.geometry.simplify(150)
x0,y0,x1,y1=g.total_bounds; W=300; sc=W/(x1-x0); H=(y1-y0)*sc
def path(geom):
    polys=[geom] if geom.geom_type=='Polygon' else list(geom.geoms); d=[]
    for pg in polys:
        for ring in [pg.exterior]+list(pg.interiors):
            c=np.asarray(ring.coords); d.append('M'+'L'.join(f'{(x-x0)*sc:.1f},{(y1-y)*sc:.1f}' for x,y in c)+'Z')
    return ''.join(d)
def line_path(gs):
    d=[]
    for geom in gs:
        for ls in ([geom] if geom.geom_type=='LineString' else list(geom.geoms)):
            c=np.asarray(ls.coords); d.append('M'+'L'.join(f'{(x-x0)*sc:.1f},{(y1-y)*sc:.1f}' for x,y in c[:,:2]))
    return ''.join(d)
BR={'A':[.065,.207,.469,.700],'N':[.168,.324,.513,.695],'G':json.load(open(RESULTS/'numbers.json'))['breaks']['G']}
cls=lambda v,k:int(np.digitize(v,BR[k],right=True))
rank=base.G.rank(ascending=False).astype(int)
areas=[dict(n=r.community,A=round(r.A,3),N=round(r.N,3),G=round(r.G,3),r=int(rank[i]),c=[cls(r.A,'A'),cls(r.N,'N'),cls(r.G,'G')],d=path(g.geometry[i])) for i,r in base.iterrows()]
blue_d=line_path(blue_line.geometry)
html=open(ROOT/'src'/'templates'/'three_maps.tpl.html').read().replace('__DATA__',json.dumps(dict(w=W,h=round(H,1),areas=areas,blue=blue_d,br=BR)))
open(OUT+'/three-maps.html','w').write(html); print('ok',len(html)//1024,'KB')
