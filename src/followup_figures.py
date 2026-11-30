"""Figures for the follow-up paper ("Beyond the Blue Line") -> outputs/followup_figures/*.png,
plus the site-styled extension map for the revised post -> outputs/post_figures/fig10-network-extensions-{light,dark}.svg.
Run after build_network.py, final_eval.py and robustness.py."""
import numpy as np, pandas as pd, json, re, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from paths import CACHE, DERIVED, RESULTS, OUT
from blue_model import cds, lines, blue_line
from scenarios import evaluate
FIG = OUT / "followup_figures"; FIG.mkdir(parents=True, exist_ok=True)
POST = OUT / "post_figures"; POST.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": ["Helvetica Neue", "Helvetica", "Arial", "sans-serif"], "font.size": 9,
                     "axes.edgecolor": "#888", "axes.labelcolor": "#333", "xtick.color": "#444", "ytick.color": "#444"})
INK = "#1f1a16"; MUTED = "#6f665c"; MAROON = "#800000"; BLUE = "#1f5f99"; AMBER = "#b5782e"; GREY = "#9a9a9a"
b = pd.read_pickle(CACHE / "area_metrics.pkl"); geo = cds.copy(); geo["geometry"] = geo.geometry.simplify(80)
L = json.load(open(DERIVED / "final_candidate_lines.json"))
BLUES = ["#eef2f6", "#c3d3e3", "#8eaecb", "#5683ad", "#22507f"]; REDS = ["#f6ebe7", "#e4bcb1", "#c98373", "#a0453b", "#6b1010"]

def mapax(ax): ax.set_axis_off(); ax.set_aspect("equal")
def choro(ax, v, ramp, br, lw=.35):
    geo.assign(c=np.digitize(v, br)).plot(column="c", cmap=ListedColormap(ramp), norm=BoundaryNorm(np.arange(-.5, len(ramp) + .5), len(ramp)),
                                          ax=ax, edgecolor="white", linewidth=lw)
def legend_boxes(ax, ramp, labels, title, loc=(0.02, 0.04)):
    h = [plt.Rectangle((0, 0), 1, 1, fc=c, ec="#999", lw=.4) for c in ramp]
    lg = ax.legend(h, labels, title=title, loc="lower left", bbox_to_anchor=loc, frameon=False, fontsize=7.5, title_fontsize=8); lg._legend_box.align = "left"
def save(f, n): f.savefig(FIG / f"{n}.png", dpi=220, bbox_inches="tight", facecolor="white"); plt.close(f)
def lab(br, fmt):
    return [(f"< {fmt(br[0])}" if i == 0 else f"≥ {fmt(br[-1])}" if i == len(br) else f"{fmt(br[i-1])}–{fmt(br[i])}") for i in range(len(br) + 1)]
q = lambda v: np.quantile(v, [.2, .4, .6, .8])

# 1 jobs within 45 minutes
f, ax = plt.subplots(figsize=(4.6, 5.6)); mapax(ax); br = [.05, .15, .30, .50]
choro(ax, b.jobs45_rel.values, BLUES, br); lines.plot(ax=ax, color=INK, lw=.7, alpha=.7)
legend_boxes(ax, BLUES, lab(br, lambda x: f"{100*x:.0f}%"), "Share of city jobs\nwithin 45 minutes"); save(f, "fig1_jobs45")

# 2 reliability by line
rel = json.load(open(DERIVED / "mcfadden_rail_reliability.json"))["am_delivered_share"]
cols = {"Red": "#C60C30", "Blue": "#00A1DE", "Brown": "#62361B", "Green": "#009B3A", "Orange": "#F9461C", "Pink": "#E27EA6", "Purple": "#522398", "Yellow": "#D8C200"}
s = pd.Series(rel).sort_values()
f, ax = plt.subplots(figsize=(5.6, 2.8)); ax.barh(s.index, [min(v, 1.0) * 100 for v in s.values], color=[cols[k] for k in s.index], height=.6)
for i, (k, v) in enumerate(s.items()): ax.text(min(v, 1) * 100 + 1, i, f"{100*v:.0f}%", va="center", fontsize=8, color=INK)
ax.axvline(74.9, color=MUTED, ls="--", lw=1); ax.text(75.5, len(s) - .45, "system 75%", fontsize=7.5, color=MUTED)
ax.set_xlim(0, 105); ax.set_xlabel("Scheduled AM-peak (7–9 AM) trains actually run, Oct 26 – Nov 27, 2026")
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
save(f, "fig2_reliability")

# 3 reliability effect on jobs within 45 minutes
d = (b.jobs45_rel - b.jobs45_norel) * 100
f, ax = plt.subplots(figsize=(4.6, 5.6)); mapax(ax); ramp = ["#7a1d1d", "#c0614f", "#e9b8a8", "#f2ede6"]
choro(ax, d.values, ramp, [-6, -3, -1]); lines.plot(ax=ax, color=INK, lw=.7, alpha=.7)
legend_boxes(ax, ramp, ["< −6 pts", "−6 to −3", "−3 to −1", "> −1"], "Change in jobs within\n45 min (percentage pts)"); save(f, "fig3_reliability_effect")

# 4 gap: Blue-only vs network
f, axs = plt.subplots(1, 2, figsize=(7.4, 5.0)); xb = cds.total_bounds
for ax, v, t in zip(axs, [b.G.values, b.G_net.values], ["Blue Line only (original paper)", "Whole network: bus + rail + Metra"]):
    mapax(ax); choro(ax, v, REDS, q(v)); ax.set_xlim(xb[0] - 1000, xb[2] + 1000); ax.set_ylim(xb[1] - 1000, xb[3] + 1000)
    (blue_line if "Blue" in t else lines).plot(ax=ax, color=BLUE if "Blue" in t else INK, lw=1 if "Blue" in t else .6, alpha=.8)
    ax.set_title(t, fontsize=9.5, color=INK)
legend_boxes(axs[0], REDS, ["lowest fifth", "", "middle", "", "highest fifth"], "Access gap"); save(f, "fig4_gap_compare")

# 5 candidate lines
sty = [("Search: Kedzie-Homan -> State -> Cottage Grove -> South Chicago", BLUE, "-", "Crosstown (search result)"),
       ("Search: Ashland/63rd -> 63rd -> Pulaski -> Lawrence", AMBER, "-", "Pulaski loop (search result)"),
       ("Green to O'Hare loop: 63rd + Cicero to Jefferson Park", "#c9a227", ":", "Cicero loop"),
       ("Red Line Extension (95th to 130th)", INK, "-", "Red Line Extension"),
       ("79th St crosstown (South Shore to Ford City)", "#6a8f3a", "-.", "79th St crosstown"),
       ("Silver Line (Gearhart, approx.)", GREY, "--", "Silver Line (Gearhart 2024)")]
f, ax = plt.subplots(figsize=(5.6, 6.6)); mapax(ax); v = b.G_net.values; choro(ax, v, REDS, q(v)); lines.plot(ax=ax, color="#777", lw=.6)
for k, c, ls, lb in sty:
    xy = np.array(L[k]); ax.plot(xy[:, 0], xy[:, 1], color=c, ls=ls, lw=2.4, label=lb, zorder=5); ax.scatter(xy[:, 0], xy[:, 1], s=9, color="white", edgecolor=c, lw=.8, zorder=6)
ax.set_xlim(xb[0] - 4000, xb[2] + 1500); ax.legend(loc="lower left", frameon=False, fontsize=7.5); save(f, "fig5_candidates")

# 6 total reduction vs miles
fair = pd.read_csv(RESULTS / "final_scenarios_fair.csv")
f, ax = plt.subplots(figsize=(5.8, 3.8))
for slope in (0.025, 0.05, 0.1):
    xs = np.linspace(0, 40, 10); ax.plot(xs, slope * xs, color="#ddd", lw=.8, zorder=0)
    xt = min(39, 3.4 / slope); ax.text(xt, slope * xt, f"{slope:.3f}%/mi", fontsize=7, color="#999", ha="right", va="bottom")
nm = {"Full ring (crosstown + Pulaski loop)": "Crosstown + Pulaski loop", "West Side-South Side crosstown (search best)": "Crosstown",
      "Loop: 63rd + Pulaski to Lawrence": "Pulaski loop", "Loop: 63rd + Cicero to Jefferson Park": "Cicero loop",
      "South Lakefront only (no West Side leg)": "Lakefront only", "Red Line Extension": "Red Line Ext.", "Silver Line (Gearhart)": "Silver Line"}
for _, r in fair.iterrows():
    ax.scatter(r.miles, r.gap_hn, s=36, color=MAROON if "rosstown" in r.scenario else BLUE, zorder=3)
    ax.annotate(nm[r.scenario], (r.miles, r.gap_hn), xytext=(5, 3), textcoords="offset points", fontsize=7.5, color=INK)
ax.set_xlabel("Miles of new line"); ax.set_ylabel("Reduction in high-need\naccess gap (%)"); ax.set_xlim(0, 40); ax.set_ylim(0, 3.6)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
save(f, "fig6_scenarios")

# 7 access gains from crosstown + Pulaski loop
P = pd.read_pickle(CACHE / "points.pkl"); feed = pd.read_pickle(CACHE / "feed_cta_metra.pkl"); T0 = np.load(CACHE / "T_cta_metra_rel.npy")
ring = {"a": L["Search: Kedzie-Homan -> State -> Cottage Grove -> South Chicago"], "b": L["Search: Ashland/63rd -> 63rd -> Pulaski -> Lawrence"]}
r = evaluate(P, feed, T0, ring, new_headway=10.0); g = 100 * (r["A"] / r["A0"] - 1)
f, ax = plt.subplots(figsize=(4.8, 5.8)); mapax(ax); ramp = ["#f4f1ec", "#d7e3ef", "#97b8d5", "#4f82b0", "#1f4f7f"]
choro(ax, g, ramp, [1, 3, 6, 10]); lines.plot(ax=ax, color="#777", lw=.5)
for k in ring.values(): xy = np.array(k); ax.plot(xy[:, 0], xy[:, 1], color=MAROON, lw=2, zorder=5)
legend_boxes(ax, ramp, ["< 1%", "1–3%", "3–6%", "6–10%", "≥ 10%"], "Gain in job access"); save(f, "fig7_ring_gains")
pd.DataFrame({"community": b.community, "gain_pct": np.round(g, 2)}).sort_values("gain_pct", ascending=False).to_csv(RESULTS / "ring_gains.csv", index=False)

# 8 robustness
R = pd.read_csv(RESULTS / "robustness.csv"); order = ["Crosstown", "Red Line Extension", "Pulaski loop", "Cicero loop", "Silver Line"]
vmap = {"baseline (30-min half-life, reliability on)": ("Baseline", "o", INK), "20-min half-life": ("20-min half-life", "v", BLUE),
        "45-min half-life": ("45-min half-life", "^", AMBER), "scheduled service (no reliability adjustment)": ("Scheduled service", "s", GREY)}
f, ax = plt.subplots(figsize=(5.8, 3.0))
for i, (vn, (lb, mk, c)) in enumerate(vmap.items()):
    sub = R[R.variant == vn].set_index("scenario").loc[order]
    ax.scatter(sub.per_mi, np.arange(len(order)) + (i - 1.5) * .13, marker=mk, color=c, s=26, label=lb, zorder=3)
ax.set_yticks(range(len(order))); ax.set_yticklabels(order); ax.invert_yaxis(); ax.set_xlabel("High-need gap reduction per mile (%)")
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(frameon=False, fontsize=7.5, loc="lower right"); ax.grid(axis="x", color="#eee"); save(f, "fig8_robustness")

# site-styled extension map for the revised post (light + dark SVG)
plt.rcParams.update({"font.family": ["Inter", "Helvetica Neue", "Helvetica", "Arial", "sans-serif"], "svg.fonttype": "none", "font.size": 10})
T = {"light": dict(bg="#f4efe6", ink="#1f1a16", muted="#6f665c", ramp=["#f1e2dc", "#dfb4a8", "#c47e70", "#9e4138", "#6b1010"], a="#1f5f99", b="#b5782e", c="#1f1a16", d="#8d857d"),
     "dark": dict(bg="#141211", ink="#f2ede8", muted="#8d857d", ramp=["#2a1d1b", "#522824", "#843730", "#bd4f3f", "#ee927b"], a="#6aa6dc", b="#e6bd6c", c="#f2ede8", d="#8d857d")}
geo2 = cds.copy(); geo2["geometry"] = geo2.geometry.simplify(120); v = b.G_net.values; br = q(v)
for th, t in T.items():
    f, ax = plt.subplots(figsize=(5.6, 6.8)); f.patch.set_facecolor(t["bg"]); ax.set_facecolor(t["bg"]); mapax(ax)
    geo2.assign(c=np.digitize(v, br)).plot(column="c", cmap=ListedColormap(t["ramp"]), norm=BoundaryNorm(np.arange(-.5, 5.5), 5), ax=ax, edgecolor=t["bg"], linewidth=.4)
    lines.plot(ax=ax, color=t["muted"], lw=.8, alpha=.8)
    for k, c, ls, lb in [("Search: Kedzie-Homan -> State -> Cottage Grove -> South Chicago", t["a"], "-", "West Side–South Side crosstown"),
                         ("Search: Ashland/63rd -> 63rd -> Pulaski -> Lawrence", t["b"], "-", "63rd–Pulaski loop"),
                         ("Red Line Extension (95th to 130th)", t["c"], "-", "Red Line Extension"),
                         ("Silver Line (Gearhart, approx.)", t["d"], (0, (4, 2)), "Silver Line (approx.)")]:
        xy = np.array(L[k]); ax.plot(xy[:, 0], xy[:, 1], color=c, ls=ls, lw=2.6, label=lb, zorder=5, solid_capstyle="round")
        ax.scatter(xy[:, 0], xy[:, 1], s=10, color=t["bg"], edgecolor=c, lw=.9, zorder=6)
    ax.set_xlim(xb[0] - 4000, xb[2] + 1500); ax.set_ylim(xb[1] - 1000, xb[3] + 1000)
    lg = ax.legend(loc="lower left", frameon=False, fontsize=8.5); [x.set_color(t["ink"]) for x in lg.get_texts()]
    fn = POST / f"fig10-network-extensions-{th}.svg"; f.savefig(fn, facecolor=t["bg"], bbox_inches="tight", pad_inches=.08); plt.close(f)
    s = open(fn).read(); s = re.sub(r' d="[^"]*"', lambda m: re.sub(r"-?\d+\.\d{2,}", lambda n: f"{float(n.group(0)):.1f}", m.group(0)), s); open(fn, "w").write(s)
print("follow-up figures ->", FIG)
