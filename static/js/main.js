/* SchemaGuard shared interactive utilities */
document.addEventListener("DOMContentLoaded", () => {
  // Mobile sidebar toggle
  const toggleBtn = document.getElementById("sidebarToggleBtn");
  const sidebar = document.getElementById("sgSidebar");
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }

  // Copy-to-clipboard triggers
  document.querySelectorAll("[data-copy-target]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const targetId = btn.getAttribute("data-copy-target");
      const targetEl = document.getElementById(targetId);
      if (!targetEl) return;
      const text = targetEl.innerText || targetEl.textContent || "";
      try {
        await navigator.clipboard.writeText(text);
        const orig = btn.innerHTML;
        btn.innerHTML = "Copied!";
        setTimeout(() => {
          btn.innerHTML = orig;
        }, 1600);
      } catch (_err) {
        const range = document.createRange();
        range.selectNodeContents(targetEl);
        const sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
      }
    });
  });

  // Delete confirmation guard
  document.querySelectorAll("[data-confirm]").forEach((el) => {
    el.addEventListener("submit", (evt) => {
      const msg = el.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(msg)) {
        evt.preventDefault();
      }
    });
  });
});
