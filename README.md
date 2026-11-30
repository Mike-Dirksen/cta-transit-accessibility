# CTA Transit Accessibility

Code and data behind two related studies of transit accessibility in Chicago:

1. **Spatial Accessibility and Transit Efficiency: An Analysis of the CTA Blue Line in Chicago** (Dirksen, 2026; revised November 2026). Distance-decay access to Blue Line stations, a transit-need index, and a need-weighted access gap for Chicago's 77 community areas. Write-up: [*How to Overthink a Train Ride*](https://mike-dirksen.github.io/research/blue-line-accessibility/). [Paper PDF](https://github.com/Mike-Dirksen/Mike-Dirksen.github.io/releases/download/blue-line-paper/Dirksen-2026-CTA-Blue-Line.pdf).
2. **Beyond the Blue Line: Network Accessibility, Service Reliability, and Screening Rail Extensions in Chicago** (Dirksen, 2026, follow-up). Peak-hour job accessibility on the whole network (every CTA bus and rail route plus Metra), rail waits adjusted for the share of scheduled trains that actually run, and a screening of candidate rail extensions. Write-up: [*A Train of Thought (Continued...)*](https://mike-dirksen.github.io/research/trains-that-dont-come/). [Paper PDF](https://github.com/Mike-Dirksen/Mike-Dirksen.github.io/releases/download/network-paper/Dirksen-2026-Beyond-the-Blue-Line.pdf).

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./run_all.sh                 # about 10 minutes; add RUN_SEARCH=1 to rerun the 45-minute corridor search
```

R (with `sf`, `tidyverse`, `tmap`, `corrplot`, `dodgr`, `osmdata`) is only needed for `src/paper_figures.R` and `src/walksheds.R`.

## Pipeline

| Step | Script | Produces |
|---|---|---|
| 1 | `src/download_data.py` | CTA and Metra GTFS feeds in `data/external/` |
| 2 | `src/post_figures.py` | Blue Line analysis figures, `results/community-scores.csv`, `results/numbers.json` |
| 3 | `src/interactive.py` | Linked access / need / gap map (`outputs/interactive/three-maps.html`) |
| 4 | `src/build_network.py` | Origin–destination grid and baseline travel-time matrices in `cache/` |
| 5 | `src/search.py` (optional) | Greedy corridor search, `data/derived/search_results.json` |
| 6 | `src/final_eval.py` | Scores for every candidate extension: `results/final_scenarios*.csv` |
| 7 | `src/robustness.py` | Sensitivity checks: `results/robustness.csv`, `results/network_area_metrics.csv` |
| 8 | `src/followup_figures.py` | Follow-up paper figures and the revised post's extension map |
| 8b | `src/post2_metrics.py`, `post2_figures.py`, `post2_interactive.py` | Follow-up post: job-access curves, restored-service comparison, site figures, interactive widgets |
| 9 | `src/paper_figures.R` | Revised original-paper figures and `results/vif_need.csv` |
| — | `src/walksheds.R` | Half-mile network walksheds (OpenStreetMap; ~4 min download) → `data/derived/walksheds.geojson` |

Supporting modules: `paths.py` (all file locations), `blue_model.py` (Blue Line access, need index, gap), `transit_router.py` (frequency-based bus + rail router), `access_setup.py` (grid points and job accessibility), `scenarios.py` (candidate lines and scoring). `rail_prototype.py` and `rail_prototype_scenarios.py` are the earlier rail-only network prototype, kept for reference.

## Method in brief

- **Blue Line study:** access $A_i=\sum_s e^{-\lambda d_{is}}$ with $\lambda = 0.8$ per mile from a point inside each community area. The need index is the average of five z-scores: no-vehicle households, transit commuters, households under \$25k, people-of-color share, and essential workers. The gap is $G_i = e^{N_i}(1-A_i)$. Crime is not used.
- **Network study:**
  - **Travel times:** weekday 7–9 AM. Waits are half the headway at each stop, capped at 20 min. Riders walk on the street grid at 3 mph.
  - **Accessibility:** $A_i=\sum_j E_j e^{-\beta T_{ij}}/\sum_j E_j$ with a 30-minute half-life, plus the share of jobs reachable within 45 min.
  - **Delivered rail service:** each rail line's headway is divided by the share of scheduled AM-peak trains it actually ran.
  - **New lines:** 2.5 min per mile, with a 10-minute effective headway.

## Data and attribution

| Data | Source | Location |
|---|---|---|
| CTA rail stations and lines | City of Chicago Data Portal | `data/raw/CTA_RailStations`, `data/raw/CTA_RailLines` |
| Community areas with demographics and jobs | CMAP Community Data Snapshots (2020) | `data/raw/Chi_CCA` |
| Monthly station ridership | City of Chicago Data Portal (CTA) | `data/raw/cta_monthly_station_ridership_20260301.csv` |
| Bus and rail schedules | [CTA GTFS](https://www.transitchicago.com/developers/gtfs/) | downloaded by `download_data.py` |
| Commuter rail schedules | [Metra GTFS](https://metra.com/developers) | downloaded by `download_data.py` |
| Delivered vs scheduled AM-peak trains | **Brandon McFadden, [CTA Rail Reliability Tracker](https://brandonmcfadden.com/cta-reliability)** (credit: Brandon McFadden/Commuters Take Action) | `data/derived/mcfadden_*.json` |
| Silver Line alignment | Katherine Gearhart (2024), proposal to the State of Illinois; approximated from its platform-sign addresses | `src/scenarios.py` |
| Street network for walksheds | © OpenStreetMap contributors (ODbL) | downloaded by `walksheds.R` |

The reliability counts were read from the Peak Period page of McFadden's public Power BI report for the weeks of October 26 to November 23, 2026 (Thanksgiving excluded). Please credit him if you reuse them.

## Reproducibility notes

- **Feed dates.** GTFS feeds change. `transit_router.py` routes Tuesday, December 8, 2026 (`DATE`), which is inside the November 2026 feeds. If you download a newer feed, set `DATE` to a regular weekday in its `calendar.txt`; results will shift slightly with the schedule.
- **Saved search results.** The committed `data/derived/search_results.json` came from a run that kept only trips *starting* in the 7–9 AM window. The router now keeps every trip *in service* during the window, which mainly adds inbound Metra trains. Rerunning the search gives very similar but not identical step values.
- **Screening, not planning.** Miles of new line stand in for cost; land use, ridership, bus reliability, Pace, fares, and transfer penalties are not modeled. See the follow-up paper's discussion of limitations.

## Citation

Dirksen, M. (2026). *Spatial Accessibility and Transit Efficiency: An Analysis of the CTA Blue Line in Chicago.* University of Chicago, SSI: Spatial Analysis III.

Dirksen, M. (2026). *Beyond the Blue Line: Network Accessibility, Service Reliability, and Screening Rail Extensions in Chicago.* Follow-up paper.

## License

Code: MIT (see `LICENSE`). Data in `data/` keeps the terms of its original sources listed above.
