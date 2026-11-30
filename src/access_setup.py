import numpy as np, pandas as pd, geopandas as gpd, time
from shapely.geometry import Point
from blue_model import cds, model, mm
SPACING=0.5*5280
def make_points():
    city=cds[['community','geometry']].reset_index().rename(columns={'index':'ca'})
    x0,y0,x1,y1=city.total_bounds
    xs=np.arange(x0+SPACING/2,x1,SPACING); ys=np.arange(y0+SPACING/2,y1,SPACING)
    P=gpd.GeoDataFrame(geometry=[Point(x,y) for x in xs for y in ys],crs=3435)
    P=gpd.sjoin(P,city,predicate='within')[['geometry','ca']]
    miss=sorted(set(city.ca)-set(P.ca))
    if miss:
        rp=city.set_index('ca').loc[miss].geometry.representative_point()
        P=pd.concat([P,gpd.GeoDataFrame({'ca':miss},geometry=list(rp),crs=3435)],ignore_index=True)
    P=P.reset_index(drop=True); P['x']=P.geometry.x; P['y']=P.geometry.y
    n=P.groupby('ca').size()
    P['pop']=P.ca.map(cds.TOT_POP/n); P['jobs']=P.ca.map(cds.TOTEMPWRK/n)
    return P
def access_from_T(T,P,half_life=30.0):
    beta=np.log(2)/half_life
    a=(P.jobs.values[None,:]*np.exp(-beta*T)).sum(1)/P.jobs.sum()
    j45=(P.jobs.values[None,:]*(T<=45)).sum(1)/P.jobs.sum()
    return a,j45
def to_areas(P,v):
    s=pd.Series(v*P['pop'].values).groupby(P.ca).sum()/P.groupby('ca')['pop'].sum()
    return s.reindex(range(len(cds))).values
