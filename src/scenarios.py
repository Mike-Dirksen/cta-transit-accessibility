import numpy as np, pandas as pd, geopandas as gpd, pyproj
from blue_model import cds, model, mm, stations
from access_setup import access_from_T, to_areas
from transit_router import Network, travel_time_matrix
import json as _json
from paths import DERIVED
_R=_json.load(open(DERIVED/'mcfadden_rail_reliability.json'))['factor_capped']
REL={{'Blue':'Blue','Brown':'Brn','Green':'G','Orange':'Org','Pink':'Pink','Purple':'P','Red':'Red','Yellow':'Y'}[k]:v for k,v in _R.items()}
tf=pyproj.Transformer.from_crs(4326,3435,always_xy=True).transform
def grid(ns,ew):   # Chicago address grid: +ns north, +ew west; 800 = 1 mile
    return tf(-87.62778-(ew/800)/51.5, 41.88194+(ns/800)/69.05)
def stn(name): g=stations[stations.LONGNAME==name].geometry.iloc[0]; return (g.x,g.y)
CANDIDATES={
 'Silver Line (Gearhart, approx.)':[stn("O'Hare Airport"),grid(5400,10000),grid(4800,9800),grid(4200,9500),grid(3200,9300),grid(2400,9100),tf(-87.8565,41.91),
     grid(500,7800),grid(-1,7800),stn('Forest Park'),stn('Austin-Congress'),grid(-1200,4600),grid(-2200,4800),grid(-3100,4600),grid(-4700,4600),grid(-5200,4600),stn('Midway Airport')],
 'Red Line Extension (95th to 130th)':[stn('95th/Dan Ryan'),tf(-87.6330,41.7070),tf(-87.6290,41.6925),tf(-87.6215,41.6830),tf(-87.6080,41.6595)],
 'Green to O\'Hare loop: 63rd + Cicero to Jefferson Park':[stn('Ashland/63rd'),grid(-6300,2400),grid(-6300,3200),grid(-6300,4000),stn('Midway Airport'),grid(-5500,4800),grid(-4700,4800),grid(-3900,4800),grid(-3100,4800),
     grid(-2200,4800),grid(-1600,4800),grid(-1200,4800),stn('Cicero-Congress'),stn('Cicero-Lake'),grid(800,4800),grid(1600,4800),grid(2400,4800),grid(3200,4800),grid(4000,4800),stn('Jefferson Park')],
 'Green to O\'Hare loop, continuing to O\'Hare':None,   # filled below
 'Green East: Cottage Grove to South Chicago':[stn('Cottage Grove'),grid(-6300,-1400),grid(-6700,-1600),grid(-7100,-2000),grid(-7500,-2400),grid(-7900,-2600),grid(-8300,-2800),grid(-8700,-3000)],
 '79th St crosstown (South Shore to Ford City)':[grid(-7900,-2600),grid(-7900,-2000),grid(-7900,-1400),grid(-7900,-800),stn('79th'),grid(-7900,800),grid(-7900,1600),grid(-7900,2400),grid(-7900,3200),grid(-7900,4000),grid(-7600,4800)],
 'Orange to Ford City':[stn('Midway Airport'),grid(-6700,4800),grid(-7200,4800),grid(-7600,4800)],
}
CANDIDATES['Green to O\'Hare loop, continuing to O\'Hare']=CANDIDATES['Green to O\'Hare loop: 63rd + Cicero to Jefferson Park']+[grid(5400,6400),grid(5700,8000),grid(5900,8800),stn("O'Hare Airport")]
def line_miles(xy): xy=np.asarray(xy); return float(np.hypot(*np.diff(xy,axis=0).T).sum()/5280)
def evaluate(P,feed,T0,lines_xy,half_life=30.0,reliability=None,new_headway=7.5):
    b=model(); n=b.n_raw.values; pop=b['pop'].values
    a0,_=access_from_T(T0,P,half_life); A0=to_areas(P,a0); REF=A0.max()
    net=Network(P,*feed,reliability=REL if reliability is None else reliability)
    for nm,xy in lines_xy.items(): net.add_line(nm,xy,headway=new_headway)
    T=travel_time_matrix(net); a,j=access_from_T(T,P,half_life); A=to_areas(P,a)
    g0=(1-A0/REF)*np.exp(n); g=(1-A/REF)*np.exp(n)
    hn=b.N.values>=np.quantile(b.N,2/3)
    pw=lambda v,m:(v[m]*pop[m]).sum()/pop[m].sum(); allm=np.ones(len(b),bool)
    return dict(access_city=100*(pw(A,allm)/pw(A0,allm)-1),access_hn=100*(pw(A,hn)/pw(A0,hn)-1),
                gap_city=100*(1-pw(g,allm)/pw(g0,allm)),gap_hn=100*(1-pw(g,hn)/pw(g0,hn)),A=A,A0=A0,T=T)
