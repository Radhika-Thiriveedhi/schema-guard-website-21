/* Schema structure interactive search filter */
document.addEventListener("DOMContentLoaded", () => {
  const filterInput = document.getElementById("structureFilterInput");
  const tableRows = document.querySelectorAll("#structureMatrixTable tbody tr");
  if (!filterInput || !tableRows.length) return;

  filterInput.addEventListener("input", () => {
    const q = filterInput.value.trim().toLowerCase();
    tableRows.forEach((tr) => {
      const text = tr.textContent.toLowerCase();
      tr.style.display = text.includes(q) ? "" : "none";
    });
  });
});
