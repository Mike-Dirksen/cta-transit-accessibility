"""Whole-network, travel-time accessibility (prototype).
Cost of a trip i -> j (minutes) = min( walk i->j ,  walk i->s + wait + ride s->t along track + walk t->j ).
Access_i = sum_j jobs_j * exp(-beta * T_ij)   (Hansen 1959 gravity form; beta from a half-weight time)."""
import numpy as np, pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from blue_model import cds, stations, lines, pts, mm, need_raw, Z
FT_MI=5280
WALK_MIN_PER_MI=20.0   # 3 mph
RIDE_MIN_PER_MI=2.5    # calibrated: O'Hare->Clark/Lake ~45 min, 95th->Howard ~60 min
WAIT_MIN=4.0           # half of a typical ~8 min headway
def track_graph(lns, snap_ft=300):
    ends=[]; segs=[]
    for g in lns.geometry:
        c=np.asarray(g.coords)[:,:2]; segs.append((c[0],c[-1],g.length)); ends+= [c[0],c[-1]]
    E=np.array(ends); key=np.round(E/snap_ft).astype(int)
    # cluster endpoints that fall within snap distance
    ids=-np.ones(len(E),int); nid=0
    for k in range(len(E)):
        if ids[k]>=0: continue
        d=np.hypot(*(E-E[k]).T); grp=(d<snap_ft)&(ids<0); ids[grp]=nid; nid+=1
    nodes=np.array([E[ids==n].mean(0) for n in range(nid)])
    r,c,w=[],[],[]
    for k,(a,b,L) in enumerate(segs):
        u,v=ids[2*k],ids[2*k+1]; r+=[u,v]; c+=[v,u]; w+=[L,L]
    G=coo_matrix((w,(r,c)),shape=(nid,nid)).tocsr()
    return nodes,G
def station_ride_minutes(st, lns):
    nodes,G=track_graph(lns)
    sx=np.c_[st.geometry.x,st.geometry.y]
    near=np.argmin(np.hypot(sx[:,None,0]-nodes[None,:,0],sx[:,None,1]-nodes[None,:,1]),1)
    snapd=np.hypot(*(sx-nodes[near]).T)
    D=dijkstra(G,indices=np.unique(near))
    idx={n:i for i,n in enumerate(np.unique(near))}
    trackft=D[[idx[n] for n in near]][:,near]
    R=trackft/FT_MI*RIDE_MIN_PER_MI+WAIT_MIN; np.fill_diagonal(R,0.0)
    return R, snapd
def manhattan_mi(ax,ay,bx,by): return (np.abs(ax[:,None]-bx[None,:])+np.abs(ay[:,None]-by[None,:]))/FT_MI
def travel_times(st=None, lns=None):
    st=stations if st is None else st; lns=lines if lns is None else lns
    R,_=station_ride_minutes(st,lns)
    px,py=pts.x.values,pts.y.values; sx,sy=st.geometry.x.values,st.geometry.y.values
    W=manhattan_mi(px,py,sx,sy)*WALK_MIN_PER_MI                     # area -> station
    direct=manhattan_mi(px,py,px,py)*WALK_MIN_PER_MI
    area_mi2=cds.geometry.area.values/FT_MI**2
    np.fill_diagonal(direct, 0.5*np.sqrt(area_mi2/np.pi)*WALK_MIN_PER_MI)  # intrazonal: half the equivalent radius
    R=np.where(np.isfinite(R),R,1e4)
    M=(W[:,:,None]+R[None,:,:]).min(1)                                # best time to reach each exit station
    via=(M[:,:,None]+W.T[None,:,:]).min(1)                            # then walk to destination
    return np.minimum(direct,via), direct
def access(T, half_life=30.0):
    beta=np.log(2)/half_life; jobs=cds.TOTEMPWRK.values
    return (jobs[None,:]*np.exp(-beta*T)).sum(1)/jobs.sum()       # time-weighted share of the city's jobs
