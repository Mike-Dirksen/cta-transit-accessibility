"""Site-styled (light + dark SVG) figures for the follow-up post, 'The Trains That Don't Come'.
Run after build_network.py, final_eval.py, robustness.py and post2_metrics.py. Output: outputs/post2_figures/."""
import numpy as np, pandas as pd, json, re, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from paths import CACHE, DERIVED, RESULTS, OUT
from blue_model import cds, lines, blue_line
from scenarios import evaluate
FIG = OUT / "post2_figures"; FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": ["Inter", "Helvetica Neue", "Helvetica", "Arial", "sans-serif"], "svg.fonttype": "none", "font.size": 10})
T = {"light": dict(bg="#f4efe6", ink="#1f1a16", muted="#6f665c", grid="#ded5c6", axis="#c3b8a5", accent="#800000", warm="#b5782e", blue="#1f5f99",
                   blues=["#e8ebee", "#bccbd9", "#89a7c4", "#5280aa", "#22507f"], reds=["#f1e2dc", "#dfb4a8", "#c47e70", "#9e4138", "#6b1010"]),
     "dark": dict(bg="#141211", ink="#f2ede8", muted="#8d857d", grid="#2a2724", axis="#3a352f", accent="#d05a42", warm="#c8913f", blue="#6aa6dc",
                  blues=["#22262b", "#263c52", "#30608a", "#4f8cc0", "#94c2e8"], reds=["#2a1d1b", "#522824", "#843730", "#bd4f3f", "#ee927b"])}
LINE_COLORS = {"Red": "#C60C30", "Blue": "#00A1DE", "Brown": "#62361B", "Green": "#009B3A", "Orange": "#F9461C", "Pink": "#E27EA6", "Purple": "#522398", "Yellow": "#D8C200"}
b = pd.read_pickle(CACHE / "area_metrics.pkl"); L = json.load(open(DERIVED / "final_candidate_lines.json"))
geo = cds.copy(); geo["geometry"] = geo.geometry.simplify(120); XB = cds.total_bounds
q5 = lambda v: np.quantile(v, [.2, .4, .6, .8])

def save(f, name, th):
    fn = FIG / f"{name}-{th}.svg"; f.savefig(fn, facecolor=f.get_facecolor(), bbox_inches="tight", pad_inches=.08); plt.close(f)
    s = open(fn).read(); s = re.sub(r' d="[^"]*"', lambda m: re.sub(r"-?\d+\.\d{2,}", lambda n: f"{float(n.group(0)):.1f}", m.group(0)), s); open(fn, "w").write(s)
def fig(t, w, h, ncols=1):
    f, axs = plt.subplots(1, ncols, figsize=(w, h)); f.patch.set_facecolor(t["bg"])
    for a in np.atleast_1d(axs): a.set_facecolor(t["bg"])
    return f, axs
def mapax(ax): ax.set_axis_off(); ax.set_aspect("equal"); ax.set_xlim(XB[0] - 1500, XB[2] + 1500); ax.set_ylim(XB[1] - 1000, XB[3] + 1000)
def choro(ax, v, ramp, br, t, lw=.4):
    geo.assign(c=np.digitize(v, br)).plot(column="c", cmap=ListedColormap(ramp), norm=BoundaryNorm(np.arange(-.5, len(ramp) + .5), len(ramp)),
                                          ax=ax, edgecolor=t["bg"], linewidth=lw)
def key(ax, ramp, labels, title, t, x0=.02, y0=.36):
    ax.text(x0, y0, title, transform=ax.transAxes, color=t["ink"], fontsize=8.5, fontweight="bold", va="bottom")
    for i, (c, lb) in enumerate(zip(ramp, labels)):
        y = y0 - .045 * (i + 1)
        ax.add_patch(plt.Rectangle((x0, y), .045, .032, transform=ax.transAxes, color=c, ec=t["axis"], lw=.4, clip_on=False))
        ax.text(x0 + .06, y + .016, lb, transform=ax.transAxes, color=t["muted"], fontsize=8, va="center")
def frame(ax, t):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color(t["axis"]); ax.spines[s].set_linewidth(.75)
    ax.tick_params(colors=t["muted"], length=0, pad=6); ax.grid(True, color=t["grid"], lw=.75); ax.set_axisbelow(True)
    ax.xaxis.label.set_color(t["muted"]); ax.yaxis.label.set_color(t["muted"])

P = pd.read_pickle(CACHE / "points.pkl"); feed = pd.read_pickle(CACHE / "feed_cta_metra.pkl"); T0 = np.load(CACHE / "T_cta_metra_rel.npy")
ring = {"a": L["Search: Kedzie-Homan -> State -> Cottage Grove -> South Chicago"], "b": L["Search: Ashland/63rd -> 63rd -> Pulaski -> Lawrence"]}
r = evaluate(P, feed, T0, ring, new_headway=10.0); ring_gain = 100 * (r["A"] / r["A0"] - 1)
rel = json.load(open(DERIVED / "mcfadden_rail_reliability.json"))["am_delivered_share"]
fair = pd.read_csv(RESULTS / "final_scenarios_fair.csv"); rob = pd.read_csv(RESULTS / "robustness.csv"); curves = pd.read_csv(RESULTS / "access_curves.csv")

for th, t in T.items():
    # 1 jobs within 45 minutes
    f, ax = fig(t, 5.2, 6.4); mapax(ax); br = [.05, .15, .30, .50]
    choro(ax, b.jobs45_rel.values, t["blues"], br, t); lines.plot(ax=ax, color=t["muted"], lw=.8, alpha=.9)
    key(ax, t["blues"], ["under 5%", "5–15%", "15–30%", "30–50%", "50% or more"], "Jobs within 45 min", t); save(f, "f1-jobs45", th)
    # 2 delivered service by line
    s = pd.Series(rel).sort_values()
    f, ax = fig(t, 6.4, 3.3); frame(ax, t); ax.grid(axis="y", visible=False)
    ax.barh(s.index, [min(v, 1) * 100 for v in s.values], color=[LINE_COLORS[k] for k in s.index], height=.62)
    for i, (k, v) in enumerate(s.items()): ax.text(min(v, 1) * 100 + 1.2, i, f"{100*v:.0f}%", va="center", fontsize=8.5, color=t["ink"])
    ax.axvline(74.9, color=t["muted"], ls=(0, (3, 2)), lw=1); ax.text(75.6, len(s) - .4, "system 75%", fontsize=8, color=t["muted"])
    ax.tick_params(axis="y", colors=t["ink"]); ax.set_xlim(0, 105); ax.set_xlabel("Share of scheduled 7–9 AM trains that ran (%)"); save(f, "f2-reliability", th)
    # 3 reliability effect
    d = (b.jobs45_rel - b.jobs45_norel).values * 100; ramp = [t["reds"][4], t["reds"][3], t["reds"][2], t["reds"][0]]
    f, ax = fig(t, 5.2, 6.4); mapax(ax); choro(ax, d, ramp, [-6, -3, -1], t); lines.plot(ax=ax, color=t["muted"], lw=.8, alpha=.9)
    key(ax, ramp, ["down 6+ points", "down 3–6", "down 1–3", "less than 1"], "Change in jobs within 45 min", t); save(f, "f3-reliability-effect", th)
    # 4 gap compare
    f, axs = fig(t, 8.4, 5.4, 2)
    for ax, v, ttl in zip(axs, [b.G.values, b.G_net.values], ["Blue Line only (first post)", "Whole network (this post)"]):
        mapax(ax); choro(ax, v, t["reds"], q5(v), t)
        (blue_line if "Blue" in ttl else lines).plot(ax=ax, color=t["blue"] if "Blue" in ttl else t["muted"], lw=1.4 if "Blue" in ttl else .8)
        ax.set_title(ttl, color=t["ink"], fontsize=10.5)
    key(axs[0], t["reds"], ["lowest fifth", "", "middle fifth", "", "highest fifth"], "Access gap", t); save(f, "f4-gap-compare", th)
    # 5 candidates
    f, ax = fig(t, 5.6, 6.8); mapax(ax); ax.set_xlim(XB[0] - 4000, XB[2] + 1500); v = b.G_net.values
    choro(ax, v, t["reds"], q5(v), t); lines.plot(ax=ax, color=t["muted"], lw=.8, alpha=.8)
    for k, c, ls, lb in [("Search: Kedzie-Homan -> State -> Cottage Grove -> South Chicago", t["blue"], "-", "West Side–South Side crosstown"),
                         ("Search: Ashland/63rd -> 63rd -> Pulaski -> Lawrence", t["warm"], "-", "63rd–Pulaski loop"),
                         ("Green to O'Hare loop: 63rd + Cicero to Jefferson Park", t["warm"], (0, (1, 1.5)), "63rd–Cicero loop"),
                         ("Red Line Extension (95th to 130th)", t["ink"], "-", "Red Line Extension"),
                         ("Silver Line (Gearhart, approx.)", t["muted"], (0, (4, 2)), "Silver Line (approx.)")]:
        xy = np.array(L[k]); ax.plot(xy[:, 0], xy[:, 1], color=c, ls=ls, lw=2.6, label=lb, zorder=5, solid_capstyle="round")
        ax.scatter(xy[:, 0], xy[:, 1], s=10, color=t["bg"], edgecolor=c, lw=.9, zorder=6)
    lg = ax.legend(loc="lower left", frameon=False, fontsize=8.5); [x.set_color(t["ink"]) for x in lg.get_texts()]; save(f, "f5-candidates", th)
    # 6 total vs miles
    f, ax = fig(t, 6.4, 4.0); frame(ax, t)
    for slope in (0.025, 0.05, 0.1):
        xs = np.linspace(0, 40, 10); ax.plot(xs, slope * xs, color=t["grid"], lw=1, zorder=0)
        xt = min(39, 3.4 / slope); ax.text(xt, slope * xt + .05, f"{slope:.3f}% per mile", fontsize=7.5, color=t["muted"], ha="right")
    nm = {"Full ring (crosstown + Pulaski loop)": "Crosstown + Pulaski loop", "West Side-South Side crosstown (search best)": "Crosstown",
          "Loop: 63rd + Pulaski to Lawrence": "Pulaski loop", "Loop: 63rd + Cicero to Jefferson Park": "Cicero loop",
          "South Lakefront only (no West Side leg)": "Lakefront only", "Red Line Extension": "Red Line Extension", "Silver Line (Gearhart)": "Silver Line"}
    offs = {"Pulaski loop": (6, 4), "Cicero loop": (6, -9), "Lakefront only": (6, -4), "Red Line Extension": (6, 3)}
    for _, rr in fair.iterrows():
        lab = nm[rr.scenario]; ax.scatter(rr.miles, rr.gap_hn, s=42, color=t["accent"] if "rosstown" in lab else t["blue"], edgecolor=t["bg"], lw=1.2, zorder=3)
        dx, dy = offs.get(lab, (6, 2)); ax.annotate(lab, (rr.miles, rr.gap_hn), xytext=(dx, dy), textcoords="offset points", fontsize=8, color=t["ink"])
    ax.set_xlim(0, 42); ax.set_ylim(0, 3.6); ax.set_xlabel("Miles of new line"); ax.set_ylabel("Cut in the high-need access gap (%)"); save(f, "f6-scenarios", th)
    # 7 ring gains
    ramp = [t["bg"]] + t["blues"][1:]
    f, ax = fig(t, 5.2, 6.4); mapax(ax); choro(ax, ring_gain, ramp, [1, 3, 6, 10], t); lines.plot(ax=ax, color=t["muted"], lw=.7, alpha=.8)
    for k in ring.values(): xy = np.array(k); ax.plot(xy[:, 0], xy[:, 1], color=t["accent"], lw=2.4, zorder=5)
    key(ax, ramp, ["under 1%", "1–3%", "3–6%", "6–10%", "10% or more"], "Gain in job access", t); save(f, "f7-ring-gains", th)
    # 8 robustness
    order = ["Crosstown", "Red Line Extension", "Pulaski loop", "Cicero loop", "Silver Line"]
    vmap = [("baseline (30-min half-life, reliability on)", "Baseline", "o", t["ink"]), ("20-min half-life", "20-min half-life", "v", t["blue"]),
            ("45-min half-life", "45-min half-life", "^", t["warm"]), ("scheduled service (no reliability adjustment)", "Scheduled service", "s", t["muted"])]
    f, ax = fig(t, 6.4, 3.4); frame(ax, t); ax.grid(axis="y", visible=False)
    for i, (vn, lb, mk, c) in enumerate(vmap):
        sub = rob[rob.variant == vn].set_index("scenario").loc[order]
        ax.scatter(sub.per_mi, np.arange(len(order)) + (i - 1.5) * .14, marker=mk, color=c, s=34, label=lb, zorder=3, edgecolor=t["bg"], lw=.8)
    ax.set_yticks(range(len(order))); ax.set_yticklabels(order); ax.tick_params(axis="y", colors=t["ink"]); ax.invert_yaxis()
    ax.set_xlabel("Cut in the high-need gap per mile (%)"); lg = ax.legend(frameon=False, fontsize=8, loc="lower right"); [x.set_color(t["ink"]) for x in lg.get_texts()]
    save(f, "f8-robustness", th)
    # 9 job-access curves: what buses add
    f, ax = fig(t, 6.4, 3.8); frame(ax, t)
    for netw, c in [("Bus + rail + Metra", t["accent"]), ("Rail + Metra only", t["blue"])]:
        for grp, ls, lbl in [("city", "-", "all residents"), ("high_need", (0, (3, 2)), "high-need third")]:
            d_ = curves[curves.network == netw]; ax.plot(d_.minutes, 100 * d_[grp], color=c, ls=ls, lw=2, label=f"{netw}, {lbl}")
    ax.set_xlabel("Minutes"); ax.set_ylabel("Share of city jobs reachable (%)"); ax.set_xlim(15, 90); ax.set_ylim(0, None)
    lg = ax.legend(frameon=False, fontsize=8, loc="upper left"); [x.set_color(t["ink"]) for x in lg.get_texts()]; save(f, "f9-access-curves", th)
print("post figures ->", FIG)
