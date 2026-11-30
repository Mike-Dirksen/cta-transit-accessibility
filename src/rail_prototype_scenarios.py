from rail_prototype import *
from paths import CACHE
from blue_model import model, mm
import geopandas as gpd, pyproj
from shapely.geometry import LineString, Point
b=model(); n=b.n_raw; pop=b['pop']
T,direct=travel_times(); A=access(T); b['A_net']=A; REF=A.max()
gap=lambda Acc:(1-Acc/REF)*np.exp(n.values); b['G_net']=mm(pd.Series(gap(A)))
b.to_pickle(CACHE/'rail_prototype_areas.pkl')
to3435=pyproj.Transformer.from_crs(4326,3435,always_xy=True).transform
def P(name): g=stations[stations.LONGNAME==name].geometry.iloc[0]; return (g.x,g.y)
def grid(ns,ew): return to3435(-87.62778-(ew/800)/51.5, 41.88194+(ns/800)/69.05)
silver=[("O'Hare Airport",P("O'Hare Airport")),('Balmoral',grid(5400,10000)),('Lawrence',grid(4800,9800)),('Irving Park S',grid(4200,9500)),('Belmont S',grid(3200,9300)),
 ('Fullerton S',grid(2400,9100)),('North/1st',to3435(-87.8565,41.91)),('Lake S',grid(500,7800)),('Madison S',grid(-1,7800)),('Forest Park',P('Forest Park')),
 ('Austin-Congress',P('Austin-Congress')),('Roosevelt S',grid(-1200,4600)),('Cicero S',grid(-2200,4800)),('31st S',grid(-3100,4600)),('47th S',grid(-4700,4600)),('Archer S',grid(-5200,4600)),('Midway Airport',P('Midway Airport'))]
rle=[('95th/Dan Ryan',P('95th/Dan Ryan')),('103rd',to3435(-87.6330,41.7070)),('111th',to3435(-87.6290,41.6925)),('Michigan',to3435(-87.6215,41.6830)),('130th',to3435(-87.6080,41.6595))]
hn=(b.N>=b.N.quantile(2/3)).values; allm=np.ones(len(b),bool)
pw=lambda v,m:(v[m]*pop.values[m]).sum()/pop.values[m].sum()
res={}
for seq,label in [(silver,'Silver Line (approx.)'),(rle,'Red Line Extension (approx.)')]:
    segs=[LineString([seq[k][1],seq[k+1][1]]) for k in range(len(seq)-1)]
    newl=pd.concat([lines,gpd.GeoDataFrame({'LINES':[label]*len(segs)},geometry=segs,crs=3435)],ignore_index=True)
    news=[(x,p) for x,p in seq if x not in stations.LONGNAME.values]
    newst=pd.concat([stations,gpd.GeoDataFrame({'LONGNAME':[x for x,_ in news]},geometry=[Point(p) for _,p in news],crs=3435)],ignore_index=True)
    Ts,_=travel_times(newst,newl); As=access(Ts); gs=gap(As); g0=gap(A)
    miles=sum(s.length for s in segs)/5280
    gc=100*(1-pw(gs,allm)/pw(g0,allm)); gh=100*(1-pw(gs,hn)/pw(g0,hn))
    print(f'\n{label}: {miles:.1f} mi, {len(news)} new stations')
    print(f'  pop-weighted access: city +{100*(pw(As,allm)/pw(A,allm)-1):.1f}%   high-need third +{100*(pw(As,hn)/pw(A,hn)-1):.1f}%')
    print(f'  pop-weighted gap: city -{gc:.2f}% ({gc/miles:.2f}%/mi)   high-need third -{gh:.2f}% ({gh/miles:.2f}%/mi)')
    ch=pd.Series(As/A-1,index=b.community).sort_values(ascending=False); print('  biggest access gains:',', '.join(f'{k} +{100*v:.0f}%' for k,v in ch.head(6).items()))
    top=b.nlargest(10,'G_net').community; print('  top-10 gap areas:',', '.join(f'{k} +{100*ch[k]:.0f}%' for k in top))
    res[label]=As
pd.to_pickle(res,CACHE/'rail_prototype_scenarios.pkl')
