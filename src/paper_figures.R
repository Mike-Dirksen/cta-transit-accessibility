# Figures for the revised original paper, drawn with the paper's own tmap/corrplot/ggplot styling:
# crime-free access-gap map, gap with all CTA lines, need-variable correlation matrix, walkshed vs ridership.
# Also writes the VIF table. Run from the repository root: Rscript src/paper_figures.R
suppressPackageStartupMessages({library(sf); library(tidyverse); library(tmap); library(corrplot)})
D <- "data/raw/"; OUT <- "outputs/paper_figures"; WR <- "results/walksheds-vs-ridership-2024.csv"
dir.create(OUT, recursive = TRUE, showWarnings = FALSE)
lambda <- 0.8
zscore <- function(x) as.numeric(scale(as.numeric(x)))
minmax <- function(x) (x - min(x, na.rm=TRUE)) / (max(x, na.rm=TRUE) - min(x, na.rm=TRUE))
clip <- function(x, lower=-3, upper=3) pmax(pmin(x, upper), lower)
safe_divide <- function(x, y) ifelse(is.na(y) | y == 0, NA_real_, as.numeric(x)/as.numeric(y))
cds <- st_read(file.path(D,"Chi_CCA"), quiet=TRUE) |> st_make_valid() |> st_transform(3435)
stations <- st_read(file.path(D,"CTA_RailStations"), quiet=TRUE) |> st_transform(3435)
cta_lines <- st_read(file.path(D,"CTA_RailLines"), quiet=TRUE) |> st_transform(3435)
blue_stations <- stations |> filter(str_detect(LINES,"Blue")); blue_line <- cta_lines |> filter(str_detect(LINES,"Blue"))
pts <- st_point_on_surface(cds)
dist_miles <- matrix(as.numeric(st_distance(pts, blue_stations)), nrow=nrow(pts)) / 5280
cds$raw_access_scaled <- minmax(rowSums(exp(-lambda*dist_miles)))
ess <- c("Health Care","Retail Trade","Accommodation and Food Service","Transportation","Manufacturing","Public Administration","Utilities","Construction","Wholesale Trade")
cd0 <- st_drop_geometry(cds)
cds$essential_workers <- rowSums(sapply(1:5, function(k) { t <- cd0[[paste0("RESNAICS",k,"T")]]; c <- as.numeric(cd0[[paste0("RESNAICS",k,"C")]]); ifelse(!is.na(t) & t %in% ess & !is.na(c), c, 0) }))
cds <- cds |> mutate(
  essential_worker_share = safe_divide(essential_workers, TEMPRES),
  no_vehicle_share = safe_divide(NO_VEH, TOT_HH), transit_commute_share = safe_divide(TRANSIT, TOT_COMM),
  low_income_share = safe_divide(INCLT25K, TOT_HH), ethnic_share = safe_divide(BLACK+HISP+ASIAN+OTHER, TOT_POP))
need_vars <- c("no_vehicle_share","transit_commute_share","low_income_share","ethnic_share","essential_worker_share")
Z <- sapply(need_vars, function(v) replace_na(zscore(cds[[v]]), 0))
cds$demographic_need <- clip(rowMeans(Z)); cds$demographic_need_scaled <- minmax(cds$demographic_need)
cds$equitable_access_gap_scaled <- minmax((1 - cds$raw_access_scaled) * exp(cds$demographic_need))
cat("top gap:", paste(cds$community[order(-cds$equitable_access_gap_scaled)][1:5], collapse=", "), "\n")
df <- st_drop_geometry(cds)[, need_vars]
vifs <- sapply(need_vars, function(v) { r2 <- summary(lm(reformulate(setdiff(need_vars, v), v), data=df))$r.squared; 1/(1-r2) })
print(round(vifs, 2)); write.csv(data.frame(variable=need_vars, VIF=round(vifs,2)), "results/vif_need.csv", row.names=FALSE)
cm <- cor(df); colnames(cm) <- rownames(cm) <- c("No Vehicle","Transit Commute","Income < $25k","Non-White Share","Essential Workers")
png(file.path(OUT,"corr_need_v2.png"), width=1800, height=1500, res=220, type="quartz")
corrplot(cm, method="color", type="upper", col=colorRampPalette(c("#2166AC","#F7F7F7","#B2182B"))(200),
  addCoef.col="black", number.cex=0.9, tl.col="black", tl.cex=1.0, tl.srt=30, diag=FALSE, mar=c(0,0,2,0),
  title="Correlation Structure of Need-Index Variables"); invisible(dev.off())
tmap_mode("plot")
gap_map <- tm_shape(cds) + tm_polygons("equitable_access_gap_scaled", style="jenks", n=5, palette="YlOrRd", title="Access Gap") +
  tm_borders(col="white", lwd=0.4) + tm_shape(blue_line) + tm_lines(col="#08519C", lwd=3, alpha=0.75) +
  tm_shape(blue_stations) + tm_dots(col="#08306B", size=0.06) + tm_layout(frame=TRUE, legend.outside=TRUE)
png(file.path(OUT,"access_gap_v2.png"), width=1600, height=1200, res=200, type="quartz"); print(gap_map); invisible(dev.off())
grp <- function(l) case_when(str_detect(l,"Blue")~"Blue",str_detect(l,"Red")~"Red",str_detect(l,"Green")~"Green",str_detect(l,"Brown")~"Brown",
  str_detect(l,"Purple")~"Purple",str_detect(l,"Pink")~"Pink",str_detect(l,"Orange")~"Orange",str_detect(l,"Yellow")~"Yellow",TRUE~"Other")
cta_lines_all <- cta_lines |> mutate(line_group = grp(LINES))
pal <- c(Blue="#0072CE",Red="#C60C30",Green="#009B3A",Brown="#62361B",Purple="#522398",Pink="#E27EA6",Orange="#F9461C",Yellow="#F9E300",Other="gray50")
all_map <- tm_shape(cds) + tm_polygons("equitable_access_gap_scaled", style="jenks", n=5, palette="Reds", title="Access Gap") +
  tm_borders(col="white", lwd=0.35) + tm_shape(cta_lines_all) + tm_lines(col="line_group", palette=pal, lwd=2.2, title.col="CTA Line") +
  tm_layout(frame=TRUE, legend.outside=TRUE)
png(file.path(OUT,"all_lines_v2.png"), width=1600, height=1200, res=200, type="quartz"); print(all_map); invisible(dev.off())
w <- read.csv(WR); m <- lm(total_rides ~ area_sqmi, data=w); s <- summary(m)
lab <- sprintf("R² = %.3f, p = %.2f, n = %d", s$r.squared, coef(s)[2,4], nrow(w))
g <- ggplot(w, aes(area_sqmi, total_rides)) + geom_point(color="#2e6b8a", alpha=.75, size=2.6) +
  geom_smooth(method="lm", formula=y~x, color="#8b1a1a", fill="grey80", alpha=.3) +
  geom_text(data=subset(w, stationname %in% c("O'Hare Airport","Clark/Lake","Washington/Dearborn","Rosemont")), aes(label=stationname), size=3, hjust=-0.1, vjust=-0.4) +
  scale_y_continuous(labels=scales::comma) + annotate("text", x=Inf, y=Inf, label=lab, hjust=1.05, vjust=1.6, size=3.6) +
  labs(title="Network Walkshed Area vs. Annual Ridership", x="Walkshed Area within 0.5 mi (sq miles)", y="Total Rides (2024)") +
  theme_minimal(base_size=13) + theme(plot.title=element_text(face="bold"), panel.grid.minor=element_blank())
ggsave(file.path(OUT,"walkshed_ridership_v2.png"), g, width=7, height=4.8, dpi=220)
cat(lab, "\n")
