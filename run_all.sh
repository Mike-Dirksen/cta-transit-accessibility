#!/usr/bin/env bash
# Reproduce every result and figure. Run from the repository root.
set -euo pipefail
PY=${PYTHON:-python3}
$PY src/download_data.py          # CTA + Metra GTFS -> data/external/
$PY src/post_figures.py           # Blue Line analysis: post figures + results/community-scores.csv
$PY src/interactive.py            # linked three-map HTML
$PY src/build_network.py          # baseline travel-time matrices -> cache/
if [[ "${RUN_SEARCH:-0}" == "1" ]]; then
  $PY src/search.py               # greedy corridor search (~45 min) -> data/derived/search_results.json
fi
$PY src/final_eval.py             # score all candidate extensions -> results/
$PY src/robustness.py             # sensitivity checks -> results/robustness.csv
$PY src/followup_figures.py       # follow-up paper figures + revised-post map -> outputs/
$PY src/post2_metrics.py          # job-access curves, restored-service comparison -> results/
$PY src/post2_figures.py          # follow-up post figures (light/dark SVG) -> outputs/post2_figures/
$PY src/post2_interactive.py      # headway calculator, extension table, search step-through -> outputs/
if command -v Rscript >/dev/null; then
  Rscript src/paper_figures.R     # original paper's figures (tmap/corrplot/ggplot) + results/vif_need.csv
fi
echo "Done. Figures in outputs/, tables in results/."
