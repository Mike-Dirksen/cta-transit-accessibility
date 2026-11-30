"""All file locations, relative to the repository root."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"            # CTA stations/lines, CMAP community areas, CTA ridership (committed)
DERIVED = ROOT / "data" / "derived"    # small derived inputs (walksheds, reliability counts, search output) (committed)
EXTERNAL = ROOT / "data" / "external"  # downloaded GTFS feeds (git-ignored; see download_data.py)
CACHE = ROOT / "cache"                 # intermediate pickles / travel-time matrices (git-ignored)
OUT = ROOT / "outputs"                 # figures and interactive HTML (git-ignored)
RESULTS = ROOT / "results"             # result tables (committed)
for _p in (EXTERNAL, CACHE, OUT, RESULTS):
    _p.mkdir(parents=True, exist_ok=True)
