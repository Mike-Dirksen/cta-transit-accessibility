"""Figures for 'As the Crow Flies'. Scores = port of ~/Untitled.Rmd, crime adjustment removed."""
import sys, json
from blue_model import *
from scipy import stats
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon as MPoly
from matplotlib.colors import ListedColormap, BoundaryNorm
from shapely.geometry import LineString, Point
from paths import OUT as _OUT, RAW, DERIVED, RESULTS
from blue_model import jenks
OUT=str(_OUT/'post_figures'); import os; os.makedirs(OUT,exist_ok=True); os.makedirs(_OUT/'interactive',exist_ok=True)
T={'light':dict(bg='#f4efe6',ink='#1f1a16',muted='#6f665c',grid='#ded5c6',axis='#c3b8a5',edge='#f4efe6',accent='#800000',warm='#b5782e',blue='#1f5f99',
     ramps={'A':['#e8ebee','#bccbd9','#89a7c4','#5280aa','#22507f'],'N':['#f1e7d6','#e5c896','#d3a35c','#b07a30','#7a5118'],'G':['#f1e2dc','#dfb4a8','#c47e70','#9e4138','#6b1010']}),
   'dark':dict(bg='#141211',ink='#f2ede8',muted='#8d857d',grid='#2a2724',axis='#3a352f',edge='#141211',accent='#d05a42',warm='#c8913f',blue='#6aa6dc',
     ramps={'A':['#22262b','#263c52','#30608a','#4f8cc0','#94c2e8'],'N':['#28211a','#4d3a20','#7f5c29','#b58838','#e6bd6c'],'G':['#2a1d1b','#522824','#843730','#bd4f3f','#ee927b']})}
BR={'A':[.065,.207,.469,.700],'N':[.168,.324,.513,.695]}
plt.rcParams.update({'font.family':['Inter','Helvetica Neue','Helvetica','Arial','sans-serif'],'svg.fonttype':'none','font.size':10})
base=model(); geo=cds.copy(); geo['geometry']=geo.geometry.simplify(120)
BR['G']=[round(x,3) for x in jenks(base.G)[:4]]
city=geo.dissolve().geometry.iloc[0]
def save(fig,name,th):
    fn=f'{OUT}/{name}-{th}.svg'; fig.savefig(fn,facecolor=fig.get_facecolor(),bbox_inches='tight',pad_inches=.08); plt.close(fig)
    import re as _re; t=open(fn).read()
    rnd=lambda m:_re.sub(r'-?\d+\.\d{2,}',lambda n:f'{float(n.group(0)):.1f}',m.group(0))
    t=_re.sub(r' d="[^"]*"',rnd,t)  # path data only, 0.1px precision
    open(fn,'w').write(t)
def mapax(ax,t):
    ax.set_facecolor(t['bg']); ax.set_axis_off(); ax.set_aspect('equal')
def choro(ax,v,key,t,lw=.35):
    cm=ListedColormap(t['ramps'][key]); nb=BoundaryNorm([-1]+BR[key]+[2],5)
    geo.assign(v=v.values).plot(column='v',cmap=cm,norm=nb,ax=ax,edgecolor=t['edge'],linewidth=lw)
def blueline(ax,t,stations=True):
    blue_line.plot(ax=ax,color=t['blue'],linewidth=1.6,zorder=4)
    if stations: ax.scatter(blue.geometry.x,blue.geometry.y,s=7,color=t['bg'],edgecolor=t['blue'],linewidth=.9,zorder=5)
def legend_classes(ax,key,t,title,x0=.66,y0=.95):
    br=[0]+BR[key]+[1]; ax.text(x0,y0,title,transform=ax.transAxes,color=t['ink'],fontsize=9,fontweight='bold',va='top')
    for i in range(5):
        y=y0-.07-i*.055
        ax.add_patch(plt.Rectangle((x0,y-.03),.05,.035,transform=ax.transAxes,color=t['ramps'][key][i],ec=t['axis'],lw=.4,clip_on=False))
        ax.text(x0+.07,y-.012,f'{br[i]:.2f}–{br[i+1]:.2f}',transform=ax.transAxes,color=t['muted'],fontsize=8,va='center')
def frame(ax,t):
    ax.set_facecolor(t['bg'])
    for s in ('top','right'): ax.spines[s].set_visible(False)
    for s in ('left','bottom'): ax.spines[s].set_color(t['axis']); ax.spines[s].set_linewidth(.75)
    ax.tick_params(colors=t['muted'],length=0,pad=6); ax.grid(True,color=t['grid'],lw=.75); ax.set_axisbelow(True)
    ax.xaxis.label.set_color(t['muted']); ax.yaxis.label.set_color(t['muted'])

# ---- Silver Line (approximate; traced from proposal platform-sign grid addresses) ----
import pyproj
to3435=pyproj.Transformer.from_crs(4326,3435,always_xy=True).transform
def grid(n_s,e_w):  # Chicago grid: 800 address units = 1 mile from State & Madison
    lat=41.88194+(n_s/800)/69.05; lon=-87.62778-(e_w/800)/51.5; return to3435(lon,lat)
oh=blue[blue.LONGNAME=="O'Hare Airport"].geometry.iloc[0]
SILVER=[('O\'Hare',(oh.x,oh.y)),('Balmoral',grid(5400,10000)),('Lawrence',grid(4800,9800)),('Irving Park',grid(4200,9500)),('Belmont',grid(3200,9300)),
 ('Fullerton',grid(2400,9100)),('North/1st',to3435(-87.8565,41.9100)),('Lake',grid(500,7800)),('Madison',grid(-1,7800)),('Forest Park',grid(-700,7650)),
 ('Harlem',grid(-700,7200)),('Oak Park',grid(-900,6800)),('Austin',grid(-1000,6000)),('Roosevelt',grid(-1200,4600)),('Cicero',grid(-2200,4800)),
 ('31st',grid(-3100,4600)),('47th',grid(-4700,4600)),('Archer',grid(-5200,4600)),('Midway',grid(-5900,4600))]
silver_line=LineString([p for _,p in SILVER])
sil_st=gpd.GeoDataFrame({'LONGNAME':[n for n,_ in SILVER]},geometry=[Point(p) for _,p in SILVER],crs=3435)
new=sil_st[~sil_st.LONGNAME.isin(["O'Hare",'Forest Park','Harlem','Oak Park','Austin'])]  # those already have Blue stops nearby
both=pd.concat([blue[['LONGNAME','geometry']],new])
# scenario: same normalisation as baseline so scores are comparable
rawb=raw_access(); rawS=raw_access(st=both)
A_S=((rawS-rawb.min())/(rawb.max()-rawb.min())).clip(0,1)
gapS=(1-A_S)*np.exp(base.n_raw)
pw=lambda g:(g*base['pop']).sum()/base['pop'].sum()
red=1-pw(gapS)/pw(base.gap_raw)
miles_total=silver_line.length/5280; miles_city=silver_line.intersection(city).length/5280
hn=base.N>=base.N.median()
pwh=lambda g:(g[hn]*base['pop'][hn]).sum()/base['pop'][hn].sum()
SCEN=dict(reduction_highneed_pct=round(float(100*(1-pwh(gapS)/pwh(base.gap_raw))),1),reduction_pct=round(float(100*red),1),miles_total=round(miles_total,1),miles_in_city=round(miles_city,1),new_stations=len(new),
          per_mile_pct=round(float(100*red/miles_total),2))
chg=(base.gap_raw-gapS)/base.gap_raw; print(base.assign(chg=chg).nlargest(8,'chg')[['community','G','chg']].round(3))
print('silver',SCEN)

WALK=gpd.read_file(DERIVED/'walksheds.geojson').to_crs(3435)
SCEN['walkshed_mean_sqmi']=round(float(WALK.area_sqmi.mean()),3); SCEN['walkshed_share_of_circle_pct']=round(float(100*WALK.area_sqmi.mean()/(3.14159265*.25)),1)
SCEN['walkshed_min']=[WALK.loc[WALK.area_sqmi.idxmin(),'station'],round(float(WALK.area_sqmi.min()),3)]; SCEN['walkshed_max']=[WALK.loc[WALK.area_sqmi.idxmax(),'station'],round(float(WALK.area_sqmi.max()),3)]
rid=pd.read_csv(RAW/'cta_monthly_station_ridership_20260301.csv',thousands=',')
rid=rid[rid.month_beginning.str.endswith('/2024')].groupby('stationame').monthtotal.sum()
def _nm(n):
    n=n.replace('-Congress','-Forest Park'); return {'Kedzie-Homan':'Kedzie-Homan-Forest Park','Illinois Medical District':'Medical Center'}.get(n,n)
WR=pd.DataFrame({'stationname':WALK.station.map(_nm),'area_sqmi':WALK.area_sqmi})
WR['total_rides']=WR.stationname.map(rid); assert WR.total_rides.notna().all(), WR[WR.total_rides.isna()]
_r=stats.linregress(WR.area_sqmi,WR.total_rides); SCEN['walk_vs_rides']=dict(n=len(WR),r2=round(_r.rvalue**2,3),p=round(_r.pvalue,3))
WR.to_csv(RESULTS/'walksheds-vs-ridership-2024.csv',index=False)
print('walk',SCEN)
for th,t in T.items():
    # 1. concept: euclid vs manhattan
    fig,axs=plt.subplots(1,2,figsize=(7.2,3.4)); fig.patch.set_facecolor(t['bg'])
    for ax,kind in zip(axs,['Euclidean','Manhattan']):
        ax.set_facecolor(t['bg']); ax.set_xlim(-1.35,1.35); ax.set_ylim(-1.35,1.35); ax.set_aspect('equal')
        for v in np.arange(-1.25,1.3,.25): ax.axvline(v,color=t['grid'],lw=.7,zorder=0); ax.axhline(v,color=t['grid'],lw=.7,zorder=0)
        ax.set_xticks([]); ax.set_yticks([]); [s.set_visible(False) for s in ax.spines.values()]
        shape=Circle((0,0),1) if kind=='Euclidean' else MPoly([(1,0),(0,1),(-1,0),(0,-1)])
        shape.set(facecolor=t['ramps']['A'][1],edgecolor=t['blue'],lw=1.4,alpha=.9); ax.add_patch(shape)
        px,py=.5,.75
        if kind=='Euclidean': ax.plot([0,.6],[0,.8],color=t['warm'],lw=1.8,ls=(0,(3,2)))
        else: ax.plot([0,.25,.25,.5],[0,0,.5,.5],color=t['warm'],lw=1.8,ls=(0,(3,2)))
        ax.scatter([0],[0],s=60,color=t['blue'],zorder=5,edgecolor=t['bg'],lw=1.5)
        ax.scatter([.6 if kind=='Euclidean' else .5],[.8 if kind=='Euclidean' else .5],s=45,color=t['warm'],zorder=5,edgecolor=t['bg'],lw=1.5)
        ax.set_title(f'{kind}: everything within ½ mile',color=t['ink'],fontsize=10,pad=6)
        ax.text(0,-1.27,'$d=\\sqrt{\\Delta x^2+\\Delta y^2}$' if kind=='Euclidean' else '$d=|\\Delta x|+|\\Delta y|$',ha='center',color=t['muted'],fontsize=9)
    save(fig,'fig1-crow-vs-grid',th)

    # 2. actual catchments on the map: circles vs diamonds
    fig,axs=plt.subplots(1,3,figsize=(10,5.2)); fig.patch.set_facecolor(t['bg'])
    r=0.5*5280
    for ax,kind in zip(axs,['Straight line (Euclidean)','Street grid (Manhattan)','Actual walking network']):
        mapax(ax,t); geo.plot(ax=ax,color=t['ramps']['A'][0],edgecolor=t['axis'],lw=.3)
        if kind.startswith('Actual'):
            WALK.plot(ax=ax,facecolor=t['ramps']['A'][2],edgecolor=t['blue'],lw=.6,alpha=.55,zorder=3)
        else:
          for p in blue.geometry:
            sh=Circle((p.x,p.y),r) if kind.startswith('Straight') else MPoly([(p.x+r,p.y),(p.x,p.y+r),(p.x-r,p.y),(p.x,p.y-r)])
            sh.set(facecolor=t['ramps']['A'][2],edgecolor=t['blue'],lw=.6,alpha=.55,zorder=3); ax.add_patch(sh)
        blueline(ax,t); zb=blue[blue.LONGNAME.isin(["Jefferson Park","Montrose-O'Hare","Irving Park-O'Hare","Addison-O'Hare","Belmont-O'Hare","Logan Square"])].total_bounds
        ax.set_xlim(zb[0]-4500,zb[2]+4500); ax.set_ylim(zb[1]-3500,zb[3]+3500)
        ax.set_title(kind,color=t['ink'],fontsize=10)
        if kind.startswith('Straight'):
            for nm,lab in [("Jefferson Park","Jefferson Park"),("Irving Park-O'Hare","Irving Park"),("Logan Square","Logan Square")]:
                pt=blue[blue.LONGNAME==nm].geometry.iloc[0]; ax.annotate(lab,(pt.x,pt.y),xytext=(-8,0),textcoords='offset points',ha='right',va='center',fontsize=7.5,color=t['ink'],zorder=8)
    save(fig,'fig2-catchments',th)

    # 3. decay static fallback
    fig,ax=plt.subplots(figsize=(6.4,3.4)); fig.patch.set_facecolor(t['bg']); frame(ax,t)
    d=np.linspace(0,4,200)
    for lam,ls,c,lab in [(0.4,(0,(4,2)),t['muted'],'λ = 0.4'),(0.8,'-',t['accent'],'λ = 0.8 (used)'),(1.6,(0,(1,1.5)),t['warm'],'λ = 1.6')]:
        ax.plot(d,np.exp(-lam*d),ls=ls,color=c,lw=1.8,label=lab)
    ax.set_xlabel('Distance to station (miles)'); ax.set_ylabel('Contribution to access'); ax.set_ylim(0,1.05); ax.set_xlim(0,4)
    leg=ax.legend(frameon=False); [x.set_color(t['ink']) for x in leg.get_texts()]
    save(fig,'fig3-decay',th)

    # 4. the three maps
    fig,axs=plt.subplots(1,3,figsize=(10.5,5.6)); fig.patch.set_facecolor(t['bg'])
    for ax,key,title in zip(axs,'ANG',['Raw access','Transit need','Access gap']):
        mapax(ax,t); choro(ax,base[key],key,t); blueline(ax,t,stations=False); ax.set_title(title,color=t['ink'],fontsize=11)
        legend_classes(ax,key,t,'',x0=.0,y0=.34)
    save(fig,'fig4-three-maps',th)

    # 5. access vs need scatter
    fig,ax=plt.subplots(figsize=(6.6,4.6)); fig.patch.set_facecolor(t['bg']); frame(ax,t)
    ax.axvline(base.A.median(),color=t['axis'],lw=1,ls=(0,(3,2))); ax.axhline(base.N.median(),color=t['axis'],lw=1,ls=(0,(3,2)))
    top=base.nlargest(6,'G')
    ax.scatter(base.A,base.N,s=34,color=t['ramps']['A'][3],edgecolor=t['bg'],lw=1.2,zorder=3)
    ax.scatter(top.A,top.N,s=40,color=t['accent'],edgecolor=t['bg'],lw=1.2,zorder=4)
    lab=pd.concat([top.head(4),base.nlargest(3,'A'),base[base.community.isin(['West Garfield Park','Austin','Humboldt Park'])]]).drop_duplicates('community')
    offs={'Riverdale':(6,-3),'Englewood':(8,-10),'Fuller Park':(8,2),'Washington Park':(6,0),'South Shore':(8,1),'Greater Grand Crossing':(8,-10),'Loop':(-6,4),'Near West Side':(-6,-12),'West Town':(-8,6),'West Garfield Park':(6,4),'Austin':(6,-4),'Humboldt Park':(6,4),'Logan Square':(6,-8)}
    for _,rw in lab.iterrows():
        dx,dy=offs.get(rw.community,(6,0)); ax.annotate(rw.community,(rw.A,rw.N),xytext=(dx,dy),textcoords='offset points',fontsize=8,color=t['ink'],ha='left' if dx>0 else 'right')
    ax.text(.01,1.02,'High need, low access',transform=ax.transAxes,color=t['accent'],fontsize=8.5,fontweight='bold')
    ax.text(.99,1.02,'High need, high access',transform=ax.transAxes,color=t['muted'],fontsize=8.5,ha='right')
    ax.set_xlabel('Raw Blue Line access (0–1)'); ax.set_ylabel('Transit need (0–1)'); ax.set_xlim(-.03,1.05); ax.set_ylim(-.03,1.05)
    save(fig,'fig5-access-vs-need',th)

    # 6. ranked top 10
    tt=base.nlargest(10,'G').iloc[::-1]
    fig,ax=plt.subplots(figsize=(6.4,3.8)); fig.patch.set_facecolor(t['bg']); frame(ax,t); ax.grid(axis='y',visible=False)
    ax.barh(tt.community,tt.G,color=t['accent'],height=.62)
    for i,v in enumerate(tt.G): ax.text(v+.012,i,f'{v:.2f}',va='center',fontsize=8.5,color=t['ink'])
    ax.tick_params(axis='y',colors=t['ink']); ax.set_xlim(0,1.1); ax.set_xlabel('Access gap (0–1)')
    save(fig,'fig6-top-gaps',th)

    # 7. lambda sensitivity
    fig,axs=plt.subplots(1,3,figsize=(9.6,5.0)); fig.patch.set_facecolor(t['bg'])
    for ax,lam in zip(axs,[0.4,0.8,1.6]):
        mapax(ax,t); choro(ax,model(lam).G,'G',t,lw=.3); blueline(ax,t,stations=False)
        ax.set_title(f'λ = {lam}'+(' (baseline)' if lam==0.8 else ''),color=t['ink'],fontsize=10.5)
    save(fig,'fig7-lambda-sensitivity',th)

    # 8. walkshed vs ridership
    m=WR; rr=stats.linregress(m.area_sqmi,m.total_rides/1e6)
    fig,ax=plt.subplots(figsize=(6.4,4.0)); fig.patch.set_facecolor(t['bg']); frame(ax,t)
    xs=np.linspace(0,m.area_sqmi.max()*1.05,10); ax.plot(xs,rr.intercept+rr.slope*xs,color=t['muted'],lw=1.4,ls=(0,(4,2)))
    ax.scatter(m.area_sqmi,m.total_rides/1e6,s=38,color=t['blue'],edgecolor=t['bg'],lw=1.2,zorder=3)
    for nm in ["O'Hare Airport",'Clark/Lake','Washington/Dearborn','Rosemont','Jefferson Park','Medical Center']:
        rw=m[m.stationname==nm].iloc[0]; ax.annotate(nm.replace("-O'Hare",''),(rw.area_sqmi,rw.total_rides/1e6),xytext=(6,2),textcoords='offset points',fontsize=8,color=t['ink'])
    ax.text(0,1.04,f'R² = {rr.rvalue**2:.3f}   p = {rr.pvalue:.2f}   n = {len(m)}',transform=ax.transAxes,ha='left',fontsize=8.5,color=t['muted'])
    ax.set_xlabel('Network walkshed area within ½ mile (sq mi)'); ax.set_ylabel('2024 rides (millions)'); ax.set_ylim(0,None)
    save(fig,'fig8-walkshed-vs-ridership',th)

    # 9. silver line on the gap map
    fig,ax=plt.subplots(figsize=(5.6,6.6)); fig.patch.set_facecolor(t['bg']); mapax(ax,t)
    choro(ax,base.G,'G',t); other=lines[~lines.LINES.str.contains('Blue')]
    other.plot(ax=ax,color=t['muted'],lw=.9,alpha=.8,zorder=3); blueline(ax,t,stations=False)
    xs_,ys_=silver_line.xy; ax.plot(xs_,ys_,color=t['ink'],lw=2.2,ls=(0,(4,2)),zorder=6)
    ax.scatter(new.geometry.x,new.geometry.y,s=14,color=t['bg'],edgecolor=t['ink'],lw=1,zorder=7)
    xb=geo.total_bounds; ax.set_xlim(min(xb[0],silver_line.bounds[0])-3000,xb[2]+1000); ax.set_ylim(xb[1]-1000,xb[3]+1000)
    from matplotlib.lines import Line2D
    h=[Line2D([],[],color=t['blue'],lw=1.6,label='Blue Line'),Line2D([],[],color=t['muted'],lw=.9,label='Other CTA lines'),Line2D([],[],color=t['ink'],lw=2,ls=(0,(4,2)),label='Proposed Silver Line (approx.)')]
    leg=ax.legend(handles=h,loc='lower left',frameon=False,fontsize=8); [x.set_color(t['ink']) for x in leg.get_texts()]
    legend_classes(ax,'G',t,'Access gap',x0=.72,y0=.99)
    save(fig,'fig9-silver-line',th)

# data for interactive figures
geo4326=geo.to_crs(4326)
out=base[['community','A','N','G']].round(3).assign(geometry=geo.geometry)
gpd.GeoDataFrame(out,crs=3435).to_file(_OUT/'interactive'/'community-scores.geojson',driver='GeoJSON')
base.assign(rank=base.G.rank(ascending=False).astype(int)).sort_values('G',ascending=False)[['rank','community','A','N','G']].round(3).to_csv(RESULTS/'community-scores.csv',index=False)
json.dump(dict(SCEN,breaks=BR),open(RESULTS/'numbers.json','w'),indent=1)
print('done')
