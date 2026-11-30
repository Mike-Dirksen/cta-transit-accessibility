"""Score every candidate extension on the full model (CTA + Metra, delivered rail service).

Outputs
  data/derived/final_candidate_lines.json   station coordinates of every candidate (EPSG:3435)
  results/final_scenarios.csv              all candidates, new lines at a 7.5-min headway
  results/final_scenarios_fair.csv         headline table, new lines at the system delivery rate (10-min effective headway)
"""
import numpy as np, pandas as pd, json
from paths import CACHE, DERIVED, RESULTS
from scenarios import CANDIDATES, evaluate, line_miles, grid, stn, model

P = pd.read_pickle(CACHE / "points.pkl")
feed = pd.read_pickle(CACHE / "feed_cta_metra.pkl")
T0 = np.load(CACHE / "T_cta_metra_rel.npy")
sr = json.load(open(DERIVED / "search_results.json"))

# search corridors (path[0] is the grid node next to the anchor station, so the station itself is used instead)
anchor = {"Ashland/63rd": "Ashland/63rd", "Kedzie-Homan": "Kedzie-Homan", "Cicero-Congress": "Cicero-Congress",
          "54th/Cermak": "54th/Cermak", "Cottage Grove": "Cottage Grove"}
labels = {"Ashland/63rd": "Search: Ashland/63rd -> 63rd -> Pulaski -> Lawrence",
          "Kedzie-Homan": "Search: Kedzie-Homan -> State -> Cottage Grove -> South Chicago",
          "Cicero-Congress": "Search: Cicero-Congress -> Cicero -> 47th -> South Shore",
          "54th/Cermak": "Search: 54th/Cermak -> 47th -> South Shore",
          "Cottage Grove": "Search: Cottage Grove -> 71st -> Pulaski -> Kedzie-Homan"}
C = dict(CANDIDATES)
for k, lab in labels.items():
    path = [tuple(n) for n in sr[k]["path"]]
    C[lab] = [stn(anchor[k])] + [grid(n[0] * 800, n[1] * 800) for n in path[1:]]
# the crosstown without its West Side leg (start at Roosevelt/State instead of Kedzie-Homan)
kp = [tuple(n) for n in sr["Kedzie-Homan"]["path"]]
C["Lakefront only (crosstown without the West Side leg)"] = [stn("Roosevelt/State")] + [grid(n[0] * 800, n[1] * 800) for n in kp[5:]]
json.dump({k: [list(map(float, p)) for p in v] for k, v in C.items()}, open(DERIVED / "final_candidate_lines.json", "w"))

b = model()
def score(lines, hw):
    r = evaluate(P, feed, T0, lines, new_headway=hw); mi = sum(line_miles(x) for x in lines.values())
    return r, mi

# 1) every single candidate at a 7.5-minute headway
rows = []
for nm, xy in C.items():
    r, mi = score({nm: xy}, 7.5)
    ch = pd.Series(r["A"] / r["A0"] - 1, index=b.community).sort_values(ascending=False)
    rows.append(dict(scenario=nm, miles=round(mi, 1), access_hn=round(r["access_hn"], 2), gap_city=round(r["gap_city"], 2),
                     gap_hn=round(r["gap_hn"], 2), gap_hn_per_mi=round(r["gap_hn"] / mi, 3),
                     top_gains="; ".join(f"{a} +{100*x:.0f}%" for a, x in ch.head(5).items())))
    print("scored", nm, flush=True)
pd.DataFrame(rows).sort_values("gap_hn", ascending=False).to_csv(RESULTS / "final_scenarios.csv", index=False)

# 2) headline table: new lines delivered at the system rate (7.5 min / 0.75 = 10 min)
X = "Search: Kedzie-Homan -> State -> Cottage Grove -> South Chicago"; PU = "Search: Ashland/63rd -> 63rd -> Pulaski -> Lawrence"
headline = {
    "Full ring (crosstown + Pulaski loop)": {"a": C[X], "b": C[PU]},
    "West Side-South Side crosstown (search best)": {"a": C[X]},
    "Loop: 63rd + Pulaski to Lawrence": {"a": C[PU]},
    "Loop: 63rd + Cicero to Jefferson Park": {"a": C["Green to O'Hare loop: 63rd + Cicero to Jefferson Park"]},
    "South Lakefront only (no West Side leg)": {"a": C["Lakefront only (crosstown without the West Side leg)"]},
    "Red Line Extension": {"a": C["Red Line Extension (95th to 130th)"]},
    "Silver Line (Gearhart)": {"a": C["Silver Line (Gearhart, approx.)"]},
}
rows = []
for nm, lines in headline.items():
    r, mi = score(lines, 10.0)
    rows.append(dict(scenario=nm, miles=round(mi, 1), gap_hn=round(r["gap_hn"], 2), per_mi=round(r["gap_hn"] / mi, 3), gap_city=round(r["gap_city"], 2)))
R = pd.DataFrame(rows).sort_values("gap_hn", ascending=False); R.to_csv(RESULTS / "final_scenarios_fair.csv", index=False)
print(R.to_string(index=False))
