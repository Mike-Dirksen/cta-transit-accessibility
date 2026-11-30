"""Download the public GTFS schedule feeds used by the network model into data/external/."""
import urllib.request, zipfile, io
from paths import EXTERNAL
FEEDS = {
    "cta_gtfs": "https://www.transitchicago.com/downloads/sch_data/google_transit.zip",
    "metra_gtfs": "https://schedules.metrarail.com/gtfs/schedule.zip",
}
for name, url in FEEDS.items():
    dest = EXTERNAL / name
    print(f"downloading {name} ...", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research script)"})  # some servers reject urllib's default agent
    with urllib.request.urlopen(req, timeout=300) as r:
        zipfile.ZipFile(io.BytesIO(r.read())).extractall(dest)
    print(f"  -> {dest}")
print("Note: transit_router.py routes a weekday (DATE) inside the feed's service period. If you download a newer\n"
      "feed, set DATE in transit_router.py to a regular weekday covered by its calendar.txt.")
