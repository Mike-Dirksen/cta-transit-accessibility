"""Load the GTFS feeds, build the origin/destination point grid, and compute baseline travel-time matrices.

Writes to cache/: feed_cta_sched.pkl, feed_cta_metra.pkl, points.pkl,
T_cta_sched.npy (CTA schedule only), T_cta_metra_rel.npy (CTA + Metra, delivered rail service),
T_cta_metra_norel.npy (CTA + Metra, scheduled rail service)."""
import numpy as np, pandas as pd
from paths import CACHE
from access_setup import make_points
from transit_router import load_feed, Network, travel_time_matrix
from scenarios import REL
P = make_points(); P.to_pickle(CACHE / "points.pkl"); print("points", len(P))
cta = load_feed(include_metra=False); pd.to_pickle(cta, CACHE / "feed_cta_sched.pkl")
both = load_feed(include_metra=True); pd.to_pickle(both, CACHE / "feed_cta_metra.pkl")
for tag, feed, rel in [("cta_sched", cta, {}), ("cta_metra_rel", both, REL), ("cta_metra_norel", both, {})]:
    T = travel_time_matrix(Network(P, *feed, reliability=rel)); np.save(CACHE / f"T_{tag}.npy", T); print("built", tag, flush=True)
