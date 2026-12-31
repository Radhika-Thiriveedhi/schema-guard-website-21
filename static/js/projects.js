/* Project details version evolution chart */
document.addEventListener("DOMContentLoaded", () => {
  const chartEl = document.getElementById("projectEvolutionChart");
  if (!chartEl || typeof Chart === "undefined") return;

  const raw = chartEl.getAttribute("data-evolution");
  if (!raw) return;
  const evolution = JSON.parse(raw);
  if (!evolution.length) return;

  new Chart(chartEl, {
    type: "line",
    data: {
      labels: evolution.map((e) => e.version_label),
      datasets: [
        {
          label: "Tables",
          data: evolution.map((e) => e.table_count),
          borderColor: "#1B6B4E",
          backgroundColor: "rgba(27, 107, 78, 0.14)",
          fill: true,
          tension: 0.25,
        },
        {
          label: "Columns",
          data: evolution.map((e) => e.column_count),
          borderColor: "#B45309",
          backgroundColor: "rgba(180, 83, 9, 0.10)",
          fill: false,
          tension: 0.25,
        },
        {
          label: "Relationships",
          data: evolution.map((e) => e.relationship_count),
          borderColor: "#44403C",
          borderDash: [4, 4],
          fill: false,
          tension: 0.25,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#E8E5DD" } },
        x: { grid: { display: false } },
      },
    },
  });
});
