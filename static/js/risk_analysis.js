/* Interactive safety checklist progress tracking */
document.addEventListener("DOMContentLoaded", () => {
  const checkboxes = document.querySelectorAll(".safety-checklist-toggle");
  const progressText = document.getElementById("checklistProgressText");
  if (!checkboxes.length || !progressText) return;

  function updateProgress() {
    const total = checkboxes.length;
    const done = Array.from(checkboxes).filter((c) => c.checked).length;
    progressText.textContent = `${done} of ${total} pre-flight gates verified`;
  }

  checkboxes.forEach((cb) => cb.addEventListener("change", updateProgress));
  updateProgress();
});
