/* Migration preview dialect switching helper */
document.addEventListener("DOMContentLoaded", () => {
  const dialectPicker = document.getElementById("migrationDialectSwitch");
  if (dialectPicker) {
    dialectPicker.addEventListener("change", () => {
      const url = new URL(window.location.href);
      url.searchParams.set("dialect", dialectPicker.value);
      window.location.href = url.toString();
    });
  }
});
