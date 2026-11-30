# Follow-up tests (2026-11-30): is the gap over-indexing on race/crime, and would another line help?
Model = port of ~/Untitled.Rmd, crime removed. 77 community areas, CMAP 2020 CDS.

## VIF (five need variables, as the code defines them)
no_vehicle 7.52 | low_income (HH < $25k) 8.44 | ethnic (non-white share) 3.16 | essential 2.96 | transit 2.74
Paper Table 2 (1401 / 139.7 / 16.2 ...) is NOT reproducible from these definitions.
Largest correlations: low_income–ethnic .76, low_income–no_vehicle .74, no_vehicle–transit .73.

## What drives the gap
corr(G, e^N) = 0.96; corr(G, 1-A) = 0.38. 56% of areas have Blue access < 0.1, so (1-A) ≈ 1 there and G is
essentially the need index.
Race: dropping non-white share leaves the top 10 identical (Spearman .98). PCA weights: 9/10 (Spearman .996).
Mobility-only need (no-vehicle + transit): 6/10, and the dense North Side lakefront enters.

## All CTA rail, not just Blue
corr(all-rail access, need) = 0.00 (Blue-only: -0.24). The top Blue-gap areas mostly stay on top, but several
already have a Red/Green station close by: Fuller Park 0.11 mi, W Englewood 0.25, Englewood 0.27,
GGC 0.28, Washington Park 0.28. Median distance to the nearest rail station: 0.29 mi for the top-10 gap areas,
0.77 mi citywide. Truly rail-less high-need areas: Riverdale 4.1 mi, South Chicago 3.9, South Deering 3.5,
South Shore 2.0, Chicago Lawn 1.7, Auburn Gresham 1.7.

## Does rail proximity go with better outcomes? (cross-sectional, HC1 SEs, controls = need components)
Being within 1/2 mi of any rail station, coefficient (p):
- unemployment rate +0.002 (0.86)
- employment/pop -0.002 (0.89)
- mean commute -1.1 min (0.42)
High-need third (n=26), near vs not near rail:
- transit share 37% vs 29% (p<.01)
- unemployment 18.5% vs 17.3% (p=.61)
- commute 39 vs 41 min (p=.28)
Not causal (rail placement is historical; n is small; community areas are coarse).

## Whole-network, travel-time accessibility (prototype; code in src/rail_prototype.py, src/rail_prototype_scenarios.py)
- **Trip time:** walk (Manhattan, 20 min/mi) + 4 min wait + ride along the track (2.5 min/mi, calibrated to the
  CTA schedule: O'Hare→Clark/Lake 47 min, 95th→Howard 59) + walk at the destination; or walk the whole way if faster.
- **Access** = time-weighted share of the city's 1.29M jobs reachable (CMAP TOTEMPWRK), using exp(−β·T) with a
  30-minute half-life. All 144 stations are included, with free transfers.
- **Gap** = e^N·(1 − A/max A).
- **Results:**
  - corr(gap, e^N) falls from .96 to .84, so access now matters; corr(access, need) = +0.12.
  - Only 5/10 of the top-10 gap areas are shared with the Blue-only version. The new top 10 is Riverdale, South Shore,
    Englewood, South Chicago, W Garfield Park, South Deering, Auburn Gresham, W Englewood, Woodlawn, Burnside.
    Fuller Park and Washington Park drop out because of their Red/Green access.
  - A half-life of 20 or 45 min keeps 8 and 9 of the top 10.
- **Silver Line (approx., 19.6 mi, 12 new stations):** population-weighted access +0.3%; gap −0.23% citywide
  (0.01%/mi). The only real gain is Garfield Ridge (+17%); the top-10 gap areas get essentially 0%.
- **Red Line Extension (approx., 4.7 mi, 4 stations):** access +1.0%; gap −1.25% citywide (0.27%/mi), −1.52% for
  the high-need third. Riverdale +442%, Hegewisch +272%, West Pullman +163%, South Deering +93%.
- **Caveats:**
  - No buses.
  - Uniform frequency, and no transfer penalty.
  - Community-area centroids are coarse; jobs are lumped at one point per area.
  - Approximate alignments.

## Bus + rail + Metra router with real rail reliability (src/transit_router.py, scenarios.py, search.py, final_eval.py)
- **Schedule data:** CTA GTFS (Nov 2026 feed) and Metra GTFS, weekday 2026-12-08, 7–9 AM. All trips in service
  during the window are included; waits = half the delivered headway (capped at 20 min); walks are Manhattan at
  3 mph (≤0.75 mi to a stop, ≤0.25 mi for transfers).
- **Points and destinations:** 923 points on a 0.5-mile grid; jobs = CMAP TOTEMPWRK spread across each area's points.
- **Rail reliability** = share of scheduled AM-peak trains actually run, Oct 26 – Nov 27 2026, from Brandon McFadden's
  Rail Reliability Tracker (Peak Period page): Blue .615, Brown .565, Green .829, Orange .758, Pink .871,
  Purple .89, Red .88, Yellow .818 (system 74.9%).
- **Baseline:** jobs within 45 min, citywide median 21% of the city's jobs; Riverdale 0.4%, South Deering 0.9%,
  South Chicago 4%.
- **Greedy corridor search** (1-mile arterial grid, 2-mile steps, 7 seeds, ~18 mi each): the best seed was
  Kedzie-Homan → east along ~800S → State → 32nd → Cottage Grove → 55th → Stony Island → 72nd → South Chicago.
- **Results, new lines at 75% delivery (10-min headway), high-need gap reduction:**

  | Scenario | Miles | Gap reduction | Per mile |
  |---|---|---|---|
  | Full ring (crosstown + Pulaski loop) | 36.6 | 3.18% | 0.087 |
  | Crosstown | 18.1 | 1.83% | 0.101 |
  | Pulaski loop (63rd → Pulaski → Lawrence) | 18.5 | 1.37% | 0.074 |
  | Cicero loop (user's) | 18.6 | 1.18% | 0.064 |
  | Lakefront only, without the West Side leg | 14.0 | 0.84% | 0.060 |
  | Red Line Extension | 4.7 | 0.41% | 0.086 |
  | Silver Line | 19.6 | 0.12% | 0.006 |

- **Caveats:** idealized grid alignments; no construction cost (miles is only a proxy); fixed land use; no Pace;
  Metra fares ignored; reliability from one month of data; greedy search ≠ global optimum.
