# Plot discrete cohort densities from the initial FLA factorial restart.
rows <- read.csv("projects/fla/logs/reports/FLA_initial_patch_sizes.csv")
woody <- subset(rows, pft != 5)
cols <- c("6" = "#28704B", "8" = "#235589", "9" = "#AA591C")
treatments <- c(C = "Control", F = "Fertilization", I = "Irrigation",
                FI = "Fertilization + irrigation")
blocks <- sort(unique(woody$block))
target <- "projects/fla/logs/reports/FLA_initial_patch_sizes.png"
png(target, width = 1680, height = 1220, res = 150)
layout(rbind(matrix(1:16, ncol = 4, byrow = TRUE), rep(17, 4)),
       heights = c(1, 1, 1, 1, 0.30))
par(mar = c(2.1, 2.8, 2.4, 0.5), oma = c(1, 2.4, 3.8, 0.5))
for (block in blocks) {
  for (treatment in names(treatments)) {
    # Index outside subset evaluation to distinguish the loop value from a column.
    patch <- woody[woody$block == block & woody$treatment == treatment, ]
    site <- tools::toTitleCase(patch$site[1])
    plot(patch$dbh_cm, patch$plants_per_ha, type = "n", xlim = c(0, 30),
         ylim = c(0, 260), xlab = "", ylab = "", xaxt = "n", yaxt = "n")
    abline(h = c(50, 100, 150, 200, 250), col = "grey90")
    axis(1, at = seq(0, 30, 10), cex.axis = .8)
    axis(2, at = seq(0, 250, 50), las = 1, cex.axis = .72)
    colour <- cols[as.character(patch$pft)]
    segments(patch$dbh_cm, 0, patch$dbh_cm, patch$plants_per_ha, col = colour, lwd = 2.5)
    points(patch$dbh_cm, patch$plants_per_ha, col = colour, pch = 16, cex = .85)
    title(paste0(site, " B", block, " | ", treatments[treatment]), cex.main = 0.76)
  }
}
par(mar = c(.4, 0, .4, 0))
plot.new()
legend("center", legend = c("Scots pine", "Norway spruce", "Birch"),
       col = unname(cols), lwd = 2.5, pch = 16, horiz = TRUE, bty = "n")
mtext("FLA pretreatment woody cohort size distributions", side = 3, outer = TRUE,
      line = 2.2, cex = 1.28, font = 2)
mtext("Synthetic initial state, 1 January 1991. Understory is listed separately in the CSV.",
      side = 3, outer = TRUE, line = .8, cex = .82)
mtext("Diameter at breast height (cm)", side = 1, outer = TRUE, line = 0)
mtext("Stems per hectare of patch", side = 2, outer = TRUE, line = 1, cex = .95)
invisible(dev.off())
cat(target, "\n")
