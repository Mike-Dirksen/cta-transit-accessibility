"""Blue Line accessibility, need index and access gap: a port of the original R analysis
(Untitled.Rmd, sections 3 and 5-9) with the crime adjustment removed."""
import geopandas as gpd, pandas as pd, numpy as np
from paths import RAW
D=str(RAW)+"/"
cds=gpd.read_file(D+'Chi_CCA/Chicago_2020_sdoh.shp').set_crs(4326,allow_override=True)
cds['geometry']=cds.geometry.make_valid(); cds=cds.to_crs(3435)
stations=gpd.read_file(D+'CTA_RailStations/CTA_RailStations.shp').to_crs(3435)
lines=gpd.read_file(D+'CTA_RailLines/CTA_RailLines.shp').to_crs(3435)
blue=stations[stations.LINES.str.contains('Blue')]
blue_line=lines[lines.LINES.str.contains('Blue')]
pts=cds.geometry.representative_point()
mm=lambda x:(x-x.min())/(x.max()-x.min())
z=lambda x:(x-x.mean())/x.std(ddof=1)
def dist_miles(st=None,metric='E'):
    st=blue if st is None else st
    dx=pts.x.values[:,None]-st.geometry.x.values[None,:]; dy=pts.y.values[:,None]-st.geometry.y.values[None,:]
    return (np.hypot(dx,dy) if metric=='E' else np.abs(dx)+np.abs(dy))/5280
def raw_access(lam=0.8,st=None,metric='E'): return pd.Series(np.exp(-lam*dist_miles(st,metric)).sum(1),index=cds.index)
ESS=["Health Care","Retail Trade","Accommodation and Food Service","Transportation","Manufacturing","Public Administration","Utilities","Construction","Wholesale Trade"]
ess=sum(np.where(cds[f'RESNAICS{k}T'].isin(ESS),cds[f'RESNAICS{k}C'].fillna(0),0) for k in range(1,6))
V=pd.DataFrame({'no_vehicle':cds.NO_VEH/cds.TOT_HH,'transit':cds.TRANSIT/cds.TOT_COMM,'low_income':cds.INCLT25K/cds.TOT_HH,
  'ethnic':(cds.BLACK+cds.HISP+cds.ASIAN+cds.OTHER)/cds.TOT_POP,'essential':ess/cds.TEMPRES.replace(0,np.nan)})
Z=V.apply(z).fillna(0)
def need_raw(w=None):
    w=np.ones(5) if w is None else np.asarray(w,float)
    return ((Z*w).sum(1)/w.sum()).clip(-3,3)
def model(lam=0.8,w=None,st=None,metric='E'):
    A=mm(raw_access(lam,st,metric)); n=need_raw(w); N=mm(n)
    gap=(1-A)*np.exp(n)
    return pd.DataFrame({'community':cds.community.str.title().replace({'Ohare':"O'Hare",'Mckinley Park':'McKinley Park'}),'pop':cds.TOT_POP,'A':A,'N':N,'n_raw':n,'gap_raw':gap,'G':mm(gap)})


def jenks(v,k=5):
    """Fisher-Jenks natural breaks (upper bounds of each class)."""
    x=np.sort(np.asarray(v,float)); n=len(x)
    cs=np.r_[0,np.cumsum(x)]; cs2=np.r_[0,np.cumsum(x*x)]
    ssd=lambda i,j:(cs2[j]-cs2[i])-(cs[j]-cs[i])**2/(j-i)
    D_=np.full((k+1,n+1),1e18); B=np.zeros((k+1,n+1),int); D_[0,0]=0
    for c in range(1,k+1):
        for j in range(c,n+1):
            for i in range(c-1,j):
                v2=D_[c-1,i]+ssd(i,j)
                if v2<D_[c,j]: D_[c,j]=v2;B[c,j]=i
    br=[];j=n
    for c in range(k,0,-1): br.append(x[j-1]); j=B[c,j]
    return np.round(br[::-1],3)
