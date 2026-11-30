"""Frequency-based CTA bus + rail router (AM peak), for job-accessibility analysis.

Graph: stop nodes, pattern nodes (one per stop on each distinct stop sequence), and point nodes (a grid of
origin/destination points). Boarding a route at a stop costs half its AM-peak headway at that stop (capped);
riding costs the median scheduled time between consecutive stops; walking (Manhattan, 3 mph) links points to
stops within WALK_MAX_MI and stops to stops within XFER_MAX_MI. Trip time = shortest path, or walking the
whole way if that is faster.
"""
import numpy as np, pandas as pd, geopandas as gpd, pyproj
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import Point
from paths import EXTERNAL
FEED = str(EXTERNAL / "cta_gtfs") + "/"            # run download_data.py first
DATE, DOW = 20261208, "tuesday"           # a regular weekday inside the feed's service period
T0, T1 = 7 * 3600, 9 * 3600               # AM peak window
WALK_MIN_PER_MI = 20.0
WALK_MAX_MI = 0.75                         # longest walk to/from a stop
XFER_MAX_MI = 0.25                         # longest walking transfer between stops
MAX_WAIT = 20.0                            # cap on the expected wait (min)
FT = 5280.0
to3435 = pyproj.Transformer.from_crs(4326, 3435, always_xy=True).transform

def _secs(s):
    h, m, x = s.str.split(":", expand=True).astype(int).T.values
    return h * 3600 + m * 60 + x

METRA = str(EXTERNAL / "metra_gtfs") + "/"
def _load_one(path, prefix):
    rd = lambda f, **k: pd.read_csv(path + f, skipinitialspace=True, **k)
    cal = rd("calendar.txt", dtype=str); cal.columns = [c.strip() for c in cal.columns]
    act = set(cal[(cal[DOW] == "1") & (cal.start_date.astype(int) <= DATE) & (cal.end_date.astype(int) >= DATE)].service_id)
    cd = rd("calendar_dates.txt", dtype=str); cd = cd[cd.date.astype(int) == DATE]
    act |= set(cd[cd.exception_type == "1"].service_id); act -= set(cd[cd.exception_type == "2"].service_id)
    trips = rd("trips.txt", dtype=str, usecols=["route_id", "service_id", "trip_id", "direction_id"])
    trips = trips[trips.service_id.isin(act)]
    st = rd("stop_times.txt", dtype={"trip_id": str, "stop_id": str}, usecols=["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"])
    st = st[st.trip_id.isin(set(trips.trip_id))].copy()
    st["arr"] = _secs(st.arrival_time.str.strip()); st["dep"] = _secs(st.departure_time.str.strip())
    st = st.drop(columns=["arrival_time", "departure_time"]).sort_values(["trip_id", "stop_sequence"])
    st["inwin"] = (st.dep >= T0) & (st.dep < T1)
    win = set(st.loc[st.inwin, "trip_id"])                  # trips in service during the window
    st = st[st.trip_id.isin(win)].merge(trips[["trip_id", "route_id", "direction_id"]], on="trip_id")
    stops = rd("stops.txt", dtype={"stop_id": str, "parent_station": str})
    if "location_type" in stops: stops = stops[stops.location_type.fillna(0).astype(int) == 0]
    xy = np.array([to3435(lo, la) for lo, la in zip(stops.stop_lon, stops.stop_lat)])
    stops = stops.assign(x=xy[:, 0], y=xy[:, 1])[["stop_id", "stop_name", "x", "y"]]
    routes = rd("routes.txt", dtype=str)[["route_id", "route_type", "route_long_name"]]
    for df, cols in ((st, ["trip_id", "stop_id", "route_id"]), (stops, ["stop_id"]), (routes, ["route_id"])):
        for c in cols: df[c] = prefix + df[c].astype(str)
    return st, stops, routes
def load_feed(include_metra=True):
    parts = [_load_one(FEED, "")] + ([_load_one(METRA, "M:")] if include_metra else [])
    return tuple(pd.concat([p[i] for p in parts], ignore_index=True) for i in range(3))

class Network:
    def __init__(self, points, st=None, stops=None, routes=None, reliability=None):
        if st is None: st, stops, routes = load_feed()
        self.reliability = reliability or {}           # route_id -> share of scheduled trips delivered
        self.st, self.stops, self.routes = st, stops, routes
        self.points = points                                    # DataFrame with x, y
        self.extra = []                                         # new lines: list of dicts
    def add_line(self, name, xy, min_per_mi=2.5, headway=7.5):
        """xy: list of (x, y) station coordinates in EPSG:3435, in order. Runs both directions."""
        self.extra.append(dict(name=name, xy=np.asarray(xy, float), mpm=min_per_mi, hw=headway))

def build_graph(net):
    """Assemble the sparse graph. Node layout: existing stops | new stations | pattern nodes | points."""
    st, stops = net.st, net.stops
    sid = {s: i for i, s in enumerate(stops.stop_id)}
    S = len(stops)
    seq = st.groupby("trip_id").stop_id.apply(tuple)
    meta = st.groupby("trip_id")[["route_id", "direction_id"]].first()
    tp = pd.DataFrame({"seq": seq}).join(meta)
    tp["pat"] = tp.groupby(["route_id", "direction_id", "seq"]).ngroup()
    nb = st[st.inwin].groupby(["route_id", "direction_id", "stop_id"]).size()   # departures inside the window
    rel = nb.index.get_level_values(0).map(lambda r: net.reliability.get(r, 1.0)).astype(float)
    nb = (nb * rel).to_dict()                          # delivered (not scheduled) departures
    st2 = st.merge(tp[["pat"]], left_on="trip_id", right_index=True)
    st2["hop"] = st2.groupby("trip_id").arr.shift(-1) - st2.dep
    hop = st2.groupby(["pat", "stop_sequence"]).hop.median().to_dict()
    rep = tp.reset_index().groupby("pat").trip_id.first()
    seqnums = st2[st2.trip_id.isin(set(rep))].groupby("trip_id").stop_sequence.apply(list).to_dict()
    # node layout: [0,S) existing stops | [S, S+E) new stations | then pattern nodes | then points
    E = sum(len(L["xy"]) for L in net.extra)
    nid = S + E
    rows, cols, w = [], [], []
    for pat, g in tp.groupby("pat"):
        r, d, sq = g.route_id.iloc[0], g.direction_id.iloc[0], g.seq.iloc[0]
        sn = seqnums[rep[pat]]
        base = nid; nid += len(sq)
        for k, s in enumerate(sq):
            n = base + k; si = sid[s]
            hw = (T1 - T0) / 60.0 / max(nb.get((r, d, s), 1), 1)
            rows += [si, n]; cols += [n, si]; w += [min(hw / 2, MAX_WAIT), 0.0]
            if k + 1 < len(sq):
                h = hop.get((pat, sn[k]), np.nan)
                rows.append(n); cols.append(n + 1); w.append(max(h / 60.0, 0.1) if h == h else 1.0)
    ex = S; new_xy = []
    for L in net.extra:
        xy = L["xy"]; m = len(xy); idx = list(range(ex, ex + m)); ex += m; new_xy += list(map(tuple, xy))
        for order in (list(range(m)), list(range(m - 1, -1, -1))):
            base = nid; nid += m
            for k, j in enumerate(order):
                n = base + k
                rows += [idx[j], n]; cols += [n, idx[j]]; w += [L["hw"] / 2, 0.0]
                if k + 1 < m:
                    rows.append(n); cols.append(n + 1); w.append(np.hypot(*(xy[j] - xy[order[k + 1]])) / FT * L["mpm"])
    allx = np.r_[stops.x.values, [p[0] for p in new_xy]]; ally = np.r_[stops.y.values, [p[1] for p in new_xy]]
    # walking transfers between stops (incl. new stations)
    from scipy.spatial import cKDTree
    tr = cKDTree(np.c_[allx, ally])
    for a, b in tr.query_pairs(XFER_MAX_MI * FT):
        dmi = (abs(allx[a] - allx[b]) + abs(ally[a] - ally[b])) / FT
        if dmi <= XFER_MAX_MI * 1.3:
            t = dmi * WALK_MIN_PER_MI; rows += [a, b]; cols += [b, a]; w += [t, t]
    # points
    px, py = net.points.x.values, net.points.y.values; P = len(px)
    pbase = nid; nid += P
    for i, nb_ in enumerate(tr.query_ball_point(np.c_[px, py], WALK_MAX_MI * FT)):
        for s in nb_:
            dmi = (abs(px[i] - allx[s]) + abs(py[i] - ally[s])) / FT
            if dmi <= WALK_MAX_MI * 1.15:
                t = dmi * WALK_MIN_PER_MI; rows += [pbase + i, s]; cols += [s, pbase + i]; w += [t, t]
    G = coo_matrix((np.asarray(w) + 1e-6, (rows, cols)), shape=(nid, nid)).tocsr()
    return G, pbase, P

def travel_time_matrix(net, limit=150.0, chunk=150):
    G, pbase, P = build_graph(net)
    px, py = net.points.x.values, net.points.y.values
    T = np.empty((P, P))
    for a in range(0, P, chunk):
        idx = np.arange(pbase + a, pbase + min(a + chunk, P))
        D = dijkstra(G, indices=idx, limit=limit)
        T[a:a + len(idx)] = D[:, pbase:pbase + P]
    walk = (np.abs(px[:, None] - px[None, :]) + np.abs(py[:, None] - py[None, :])) / FT * WALK_MIN_PER_MI
    T = np.minimum(T, walk)
    return T
