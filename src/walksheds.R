# Re-run of the walkshed section of "PBL Analysis.Rmd": 0.5-mile (575 s on foot) network walksheds
# around every Blue Line station, convex hull per station, as in the original.
suppressPackageStartupMessages({library(sf); library(dplyr); library(dodgr); library(osmdata)})
D <- "data/raw/"   # run from the repository root: Rscript src/walksheds.R
out <- "data/derived/walksheds.geojson"
st <- st_read(file.path(D, "CTA_RailStations/CTA_RailStations.shp"), quiet = TRUE) |>
  filter(grepl("Blue", LINES)) |> st_transform(4326)
xy <- st_coordinates(st)
bb <- c(min(xy[,1]) - .02, min(xy[,2]) - .02, max(xy[,1]) + .02, max(xy[,2]) + .02)
dir.create("cache", showWarnings = FALSE); cache <- "cache/osm_sc.rds"   # ~30 MB OpenStreetMap download, about 4 minutes
if (file.exists(cache)) net <- readRDS(cache) else {
  message("downloading OSM street network (SC format)...")
  net <- opq(bbox = bb, timeout = 300) |> add_osm_feature(key = "highway") |> osmdata_sc()
  saveRDS(net, cache)
}
message("weighting for walking...")
network_walk <- weight_streetnet(net, wt_profile = "foot")
v <- dodgr_vertices(network_walk)
from <- v$id[match_points_to_verts(v, xy)]
message("isochrones...")
iso <- dodgr_isochrones(network_walk, from = from, tlim = 575)
lookup <- data.frame(from = from, station = st$LONGNAME)
hulls <- iso |> st_as_sf(coords = c("x", "y"), crs = 4326) |>
  group_by(from) |> summarise(geometry = st_union(geometry), .groups = "drop") |>
  st_convex_hull() |> left_join(lookup, by = "from") |>
  st_transform(3435) |> mutate(area_sqmi = as.numeric(st_area(geometry)) / 27878400) |> st_transform(4326)
st_write(hulls, out, delete_dsn = TRUE, quiet = TRUE)
message("done: ", nrow(hulls), " walksheds; mean area ", round(mean(hulls$area_sqmi), 3), " sq mi")
