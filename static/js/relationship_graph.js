/* Cytoscape.js interactive ER & migration impact graph (Zero Blue palette) */
document.addEventListener("DOMContentLoaded", async () => {
  const cyContainer = document.getElementById("cy-container");
  if (!cyContainer || typeof cytoscape === "undefined") return;

  const schemaId = cyContainer.getAttribute("data-schema-id");
  const comparisonId = cyContainer.getAttribute("data-comparison-id");
  const endpoint = comparisonId
    ? `/api/graph/comparison/${comparisonId}`
    : `/api/graph/schema/${schemaId}`;

  const inspectorEl = document.getElementById("graphInspectorBody");
  const layoutSelect = document.getElementById("graphLayoutSelect");
  const searchInput = document.getElementById("graphNodeSearch");
  const fitBtn = document.getElementById("graphFitBtn");
  const exportPngBtn = document.getElementById("graphExportPngBtn");

  let cy = null;

  try {
    const res = await fetch(endpoint);
    const payload = await res.json();
    if (payload.error) {
      cyContainer.innerHTML = `<div class="p-4 text-muted">${payload.error}</div>`;
      return;
    }

    const elements = [...(payload.elements.nodes || []), ...(payload.elements.edges || [])];

    cy = cytoscape({
      container: cyContainer,
      elements,
      style: [
        {
          selector: "node",
          style: {
            "background-color": "#FFFFFF",
            "border-width": 2,
            "border-color": "#1B6B4E",
            label: "data(label)",
            color: "#1C1D1A",
            "font-family": "IBM Plex Sans, sans-serif",
            "font-size": 12,
            "font-weight": 600,
            "text-valign": "center",
            "text-halign": "center",
            shape: "round-rectangle",
            width: "label",
            height: 38,
            padding: "14px",
          },
        },
        {
          selector: 'node[status = "added"]',
          style: {
            "background-color": "#ECFDF5",
            "border-color": "#1B6B4E",
            "border-width": 2.5,
          },
        },
        {
          selector: 'node[status = "modified"]',
          style: {
            "background-color": "#FEF8EC",
            "border-color": "#B45309",
            "border-width": 2.5,
          },
        },
        {
          selector: 'node[status = "deleted"], node[status = "orphaned_target"]',
          style: {
            "background-color": "#FEF3F2",
            "border-color": "#B42318",
            "border-style": "dashed",
            "border-width": 2.5,
          },
        },
        {
          selector: "edge",
          style: {
            width: 2,
            "line-color": "#6B675E",
            "target-arrow-color": "#6B675E",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
            "control-point-step-size": 44,
            label: "data(label)",
            "edge-text-rotation": "autorotate",
            "text-margin-y": -9,
            "font-size": 9.5,
            "font-family": "IBM Plex Mono, monospace",
            color: "#525048",
            "text-background-color": "#FBFAF7",
            "text-background-opacity": 0.92,
            "text-background-padding": "2px",
          },
        },
        {
          selector: 'edge[status = "added"]',
          style: {
            "line-color": "#1B6B4E",
            "target-arrow-color": "#1B6B4E",
            width: 2.6,
          },
        },
        {
          selector: 'edge[status = "removed"], edge[status = "orphaned"]',
          style: {
            "line-color": "#B42318",
            "target-arrow-color": "#B42318",
            "line-style": "dashed",
            width: 2.6,
          },
        },
        {
          selector: "node:selected",
          style: {
            "border-color": "#1C1D1A",
            "border-width": 3,
          },
        },
        {
          selector: ".dimmed",
          style: { opacity: 0.2 },
        },
      ],
      layout: { name: "breadthfirst", directed: true, padding: 42, spacingFactor: 1.85 },
    });

    cy.on("tap", "node", (evt) => {
      const d = evt.target.data();
      cy.elements().removeClass("dimmed");
      const neighborhood = evt.target.closedNeighborhood();
      cy.elements().not(neighborhood).addClass("dimmed");

      if (inspectorEl) {
        const colsHtml = (d.columns_preview || [])
          .map(
            (c) =>
              `<li class="d-flex justify-content-between py-1 border-bottom">
                <span class="mono small">${c.pk ? "🔑 " : ""}${c.name}</span>
                <span class="text-muted mono small">${c.type}</span>
              </li>`
          )
          .join("");
        inspectorEl.innerHTML = `
          <div class="mb-2 d-flex justify-content-between align-items-center">
            <strong class="mono">${d.label}</strong>
            <span class="sg-badge sg-badge-neutral">${d.status.toUpperCase()}</span>
          </div>
          <div class="small text-muted mb-2">
            Columns: <strong>${d.column_count}</strong> · PK: <code class="mono">${d.primary_key}</code><br>
            Inbound FKs: <strong>${d.fan_in}</strong> · Outbound FKs: <strong>${d.fan_out}</strong> · Blast Radius: <strong>${d.blast_radius_count}</strong>
          </div>
          <ul class="list-unstyled mb-0">${colsHtml || "<li class='text-muted small'>No column preview</li>"}</ul>`;
      }
    });

    cy.on("tap", (evt) => {
      if (evt.target === cy) {
        cy.elements().removeClass("dimmed");
      }
    });

    if (layoutSelect) {
      layoutSelect.addEventListener("change", () => {
        const name = layoutSelect.value;
        cy.layout({ name, directed: true, padding: 42, spacingFactor: 1.85, animate: true }).run();
      });
    }

    if (fitBtn) {
      fitBtn.addEventListener("click", () => cy.fit(undefined, 36));
    }

    if (searchInput) {
      searchInput.addEventListener("input", () => {
        const q = searchInput.value.trim().toLowerCase();
        cy.elements().removeClass("dimmed");
        if (!q) return;
        const matched = cy.nodes().filter((n) => (n.data("label") || "").toLowerCase().includes(q));
        cy.elements().not(matched.closedNeighborhood()).addClass("dimmed");
      });
    }

    if (exportPngBtn) {
      exportPngBtn.addEventListener("click", () => {
        const pngData = cy.png({ bg: "#FBFAF7", full: true, scale: 2 });
        const link = document.createElement("a");
        link.href = pngData;
        link.download = "schemaguard-relationship-graph.png";
        link.click();
      });
    }
  } catch (err) {
    console.error("Cytoscape graph init failed:", err);
  }
});
