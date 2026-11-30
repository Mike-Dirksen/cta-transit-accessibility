"""Robustness of the extension ranking (decay half-life; delivered vs scheduled rail service),
plus per-area baseline metrics used by the figures.
Outputs: results/robustness.csv, cache/area_metrics.pkl"""
import numpy as np, pandas as pd, json
from paths import CACHE, DERIVED, RESULTS
from scenarios import evaluate, line_miles, model
from access_setup import access_from_T, to_areas
P = pd.read_pickle(CACHE / "points.pkl"); feed = pd.read_pickle(CACHE / "feed_cta_metra.pkl")
T_rel = np.load(CACHE / "T_cta_metra_rel.npy"); T_norel = np.load(CACHE / "T_cta_metra_norel.npy")
L = json.load(open(DERIVED / "final_candidate_lines.json"))
S = {"Crosstown": {"a": L["Search: Kedzie-Homan -> State -> Cottage Grove -> South Chicago"]},
     "Pulaski loop": {"a": L["Search: Ashland/63rd -> 63rd -> Pulaski -> Lawrence"]},
     "Cicero loop": {"a": L["Green to O'Hare loop: 63rd + Cicero to Jefferson Park"]},
     "Red Line Extension": {"a": L["Red Line Extension (95th to 130th)"]},
     "Silver Line": {"a": L["Silver Line (Gearhart, approx.)"]}}
variants = {"baseline (30-min half-life, reliability on)": dict(T0=T_rel, hl=30, rel=None),
            "20-min half-life": dict(T0=T_rel, hl=20, rel=None), "45-min half-life": dict(T0=T_rel, hl=45, rel=None),
            "scheduled service (no reliability adjustment)": dict(T0=T_norel, hl=30, rel={})}
rows = []
for vn, v in variants.items():
    for sn, lines in S.items():
        mi = sum(line_miles(x) for x in lines.values())
        r = evaluate(P, feed, v["T0"], lines, half_life=v["hl"], reliability=v["rel"], new_headway=10.0)
        rows.append(dict(variant=vn, scenario=sn, miles=round(mi, 1), gap_hn=round(r["gap_hn"], 2), per_mi=round(r["gap_hn"] / mi, 3)))
    print("done", vn, flush=True)
R = pd.DataFrame(rows); R.to_csv(RESULTS / "robustness.csv", index=False)
print(R.pivot(index="scenario", columns="variant", values="per_mi").round(3).to_string())
b = model(); n = b.n_raw.values
for tag, T in [("rel", T_rel), ("norel", T_norel)]:
    a, j = access_from_T(T, P); b[f"A_{tag}"] = to_areas(P, a); b[f"jobs45_{tag}"] = to_areas(P, j)
g = (1 - b.A_rel / b.A_rel.max()) * np.exp(n); b["G_net"] = (g - g.min()) / (g.max() - g.min())
b.to_pickle(CACHE / "area_metrics.pkl")
b[["community", "pop", "N", "G", "A_rel", "jobs45_rel", "jobs45_norel", "G_net"]].round(4).to_csv(RESULTS / "network_area_metrics.csv", index=False)
