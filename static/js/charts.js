/* Chart.js shared color palette & chart helpers (Zero Blue) */
window.SchemaGuardCharts = {
  palette: {
    forest: "#1B6B4E",
    olive: "#4D7C0F",
    amber: "#B45309",
    terracotta: "#C2410C",
    crimson: "#B42318",
    graphite: "#44403C",
    sand: "#A8A29E",
    grid: "#E8E5DD",
    ink: "#525048",
  },

  renderDoughnut(canvasId, labels, values, colors) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === "undefined") return null;
    return new Chart(ctx, {
      type: "doughnut",
      data: {
        labels,
        datasets: [
          {
            data: values,
            backgroundColor: colors,
            borderColor: "#FFFFFF",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "62%",
        plugins: {
          legend: {
            position: "bottom",
            labels: {
              color: this.palette.ink,
              boxWidth: 12,
              font: { family: "IBM Plex Sans", size: 12 },
            },
          },
        },
      },
    });
  },

  renderBar(canvasId, labels, values, colors, horizontal = false) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === "undefined") return null;
    return new Chart(ctx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Count",
            data: values,
            backgroundColor: colors,
            borderRadius: 5,
            maxBarThickness: 36,
          },
        ],
      },
      options: {
        indexAxis: horizontal ? "y" : "x",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: {
            beginAtZero: true,
            grid: { color: this.palette.grid },
            ticks: { color: this.palette.ink, precision: 0 },
          },
          y: {
            beginAtZero: true,
            grid: { display: !horizontal, color: this.palette.grid },
            ticks: { color: this.palette.ink, precision: 0 },
          },
        },
      },
    });
  },
};
