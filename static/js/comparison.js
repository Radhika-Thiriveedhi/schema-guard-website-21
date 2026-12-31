/* Compare schemas page & What-If Migration Simulator */
document.addEventListener("DOMContentLoaded", () => {
  const projectFilter = document.getElementById("compareProjectFilter");
  const baseSelect = document.getElementById("baseSchemaSelect");
  const targetSelect = document.getElementById("targetSchemaSelect");

  if (projectFilter && baseSelect && targetSelect) {
    projectFilter.addEventListener("change", () => {
      const pid = projectFilter.value;
      [baseSelect, targetSelect].forEach((sel) => {
        Array.from(sel.options).forEach((opt) => {
          if (!opt.value) return;
          const optPid = opt.getAttribute("data-project-id");
          opt.hidden = Boolean(pid && optPid !== pid);
        });
      });
    });
  }

  // What-If Simulator form handler (works on /compare and /)
  const whatIfForm = document.getElementById("whatIfSimulatorForm");
  const whatIfOutput = document.getElementById("whatIfResultPanel");
  const whatIfBtn = document.getElementById("runWhatIfBtn");

  if (whatIfForm && whatIfOutput) {
    whatIfForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (whatIfBtn) {
        whatIfBtn.disabled = true;
        whatIfBtn.textContent = "Analyzing...";
      }

      const payload = {
        base_schema_id: document.getElementById("whatIfBaseSchema").value,
        proposed_format: document.getElementById("whatIfFormat").value,
        dialect: document.getElementById("whatIfDialect").value,
        proposed_content: document.getElementById("whatIfProposedContent").value,
      };

      try {
        const res = await fetch("/api/what-if/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!data.ok) {
          whatIfOutput.innerHTML = `<div class="alert alert-danger mb-0">${data.error}</div>`;
          whatIfOutput.classList.remove("d-none");
          return;
        }
        const badgeClass = `sg-badge-${data.risk_level.toLowerCase()}`;
        const breakingHtml = data.breaking_changes.length
          ? data.breaking_changes.map((b) => `<li><strong>${b.title}</strong>: ${b.explanation}</li>`).join("")
          : "<li>No breaking changes detected.</li>";

        whatIfOutput.innerHTML = `
          <div class="sg-card">
            <div class="sg-card-header">
              <span class="sg-card-title">What-If Simulation Result</span>
              <span class="sg-badge ${badgeClass}">${data.risk_level} · ${data.risk_score}/100</span>
            </div>
            <div class="sg-card-body">
              <p class="mb-2">${data.summary}</p>
              <div class="d-flex flex-wrap gap-2 mb-3 small">
                <span class="sg-badge sg-badge-neutral">+${data.counts.added_tables} tables</span>
                <span class="sg-badge sg-badge-critical">-${data.counts.deleted_tables} tables</span>
                <span class="sg-badge sg-badge-neutral">+${data.counts.added_columns} cols</span>
                <span class="sg-badge sg-badge-high">-${data.counts.deleted_columns} cols</span>
                <span class="sg-badge sg-badge-medium">~${data.counts.modified_columns} modified</span>
              </div>
              <h6 class="fw-semibold small text-uppercase text-muted">Breaking Signals</h6>
              <ul class="small mb-3">${breakingHtml}</ul>
              <h6 class="fw-semibold small text-uppercase text-muted">Proposed Forward SQL Preview</h6>
              <pre class="sg-code-block">${escapeHtml(data.forward_sql)}</pre>
            </div>
          </div>`;
        whatIfOutput.classList.remove("d-none");
      } catch (err) {
        whatIfOutput.innerHTML = `<div class="alert alert-danger mb-0">Simulation error: ${err.message}</div>`;
        whatIfOutput.classList.remove("d-none");
      } finally {
        if (whatIfBtn) {
          whatIfBtn.disabled = false;
          whatIfBtn.textContent = "Simulate Migration Impact";
        }
      }
    });
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text || "";
    return div.innerHTML;
  }
});
