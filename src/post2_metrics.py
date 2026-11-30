"""Extra metrics for the follow-up post:
  * job-access curves (share of city jobs within t minutes, t = 15..90) for the full network and rail + Metra only
  * restored scheduled rail service scored on the same high-need gap objective as the extensions
Outputs: results/access_curves.csv, results/restored_service.json"""
import numpy as np, pandas as pd, json
from paths import CACHE, RESULTS
from transit_router import Network, travel_time_matrix
from access_setup import access_from_T, to_areas
from scenarios import REL, model
P = pd.read_pickle(CACHE / "points.pkl"); st, stops, routes = pd.read_pickle(CACHE / "feed_cta_metra.pkl")
T_full = np.load(CACHE / "T_cta_metra_rel.npy"); T_norel = np.load(CACHE / "T_cta_metra_norel.npy")
rail_routes = set(routes[routes.route_type.astype(str).isin(["1", "2"])].route_id)      # CTA rail + Metra
st_r = st[st.route_id.isin(rail_routes)]
T_rail = travel_time_matrix(Network(P, st_r, stops, routes, reliability=REL)); np.save(CACHE / "T_rail_metra_rel.npy", T_rail)
b = model(); pop = b["pop"].values; hn = b.N.values >= np.quantile(b.N, 2 / 3)
jobs = P.jobs.values; ppop = P["pop"].values; area = P.ca.values
hn_pts = np.isin(area, np.where(hn)[0])
rows = []
for t in range(15, 95, 5):
    for name, T in [("Bus + rail + Metra", T_full), ("Rail + Metra only", T_rail)]:
        share = (jobs[None, :] * (T <= t)).sum(1) / jobs.sum()
        rows.append(dict(minutes=t, network=name, city=round(float((share * ppop).sum() / ppop.sum()), 4),
                         high_need=round(float((share[hn_pts] * ppop[hn_pts]).sum() / ppop[hn_pts].sum()), 4)))
pd.DataFrame(rows).to_csv(RESULTS / "access_curves.csv", index=False)
# restored scheduled service on the same objective (REF = baseline max access, as for extensions)
n = b.n_raw.values
a0, _ = access_from_T(T_full, P); A0 = to_areas(P, a0); REF = A0.max()
a1, _ = access_from_T(T_norel, P); A1 = to_areas(P, a1)
g0 = (1 - A0 / REF) * np.exp(n); g1 = (1 - A1 / REF) * np.exp(n)
pw = lambda v, m: (v[m] * pop[m]).sum() / pop[m].sum(); allm = np.ones(len(b), bool)
out = dict(gap_hn_reduction_pct=round(float(100 * (1 - pw(g1, hn) / pw(g0, hn))), 2), gap_city_reduction_pct=round(float(100 * (1 - pw(g1, allm) / pw(g0, allm))), 2),
           access_hn_gain_pct=round(float(100 * (pw(A1, hn) / pw(A0, hn) - 1)), 2), access_city_gain_pct=round(float(100 * (pw(A1, allm) / pw(A0, allm) - 1)), 2))
json.dump(out, open(RESULTS / "restored_service.json", "w"), indent=1); print(out)
print(pd.DataFrame(rows).query("minutes in (30,45,60)").to_string(index=False))
