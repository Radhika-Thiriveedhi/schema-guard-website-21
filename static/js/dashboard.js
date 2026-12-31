/* Dashboard charts loader */
document.addEventListener("DOMContentLoaded", async () => {
  const riskCanvas = document.getElementById("riskDistributionChart");
  if (!riskCanvas || typeof window.SchemaGuardCharts === "undefined") return;

  try {
    const res = await fetch("/api/dashboard/charts");
    const data = await res.json();
    const p = window.SchemaGuardCharts.palette;

    window.SchemaGuardCharts.renderDoughnut(
      "riskDistributionChart",
      data.risk_distribution.labels,
      data.risk_distribution.values,
      [p.crimson, p.terracotta, p.amber, p.forest]
    );

    window.SchemaGuardCharts.renderBar(
      "changeBreakdownChart",
      data.change_breakdown.labels,
      data.change_breakdown.values,
      [p.forest, p.crimson, p.olive, p.terracotta, p.amber, p.graphite],
      true
    );

    if (document.getElementById("recentScoresChart")) {
      const scoreLabels = data.recent_scores.map((s) => s.label);
      const scoreVals = data.recent_scores.map((s) => s.score);
      const scoreColors = data.recent_scores.map((s) => {
        if (s.level === "CRITICAL") return p.crimson;
        if (s.level === "HIGH") return p.terracotta;
        if (s.level === "MEDIUM") return p.amber;
        return p.forest;
      });
      window.SchemaGuardCharts.renderBar("recentScoresChart", scoreLabels, scoreVals, scoreColors, false);
    }
  } catch (err) {
    console.error("Failed to load dashboard charts:", err);
  }
});
