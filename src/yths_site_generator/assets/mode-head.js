// In the head, before the browser draws the page: apply the mode that the visitor selected. Thus the page
// does not flash. "mode" is the key of the stored mode: mode.js uses the same key.
try {
  const mode = localStorage.getItem("mode");
  if (mode === "light" || mode === "dark") document.documentElement.dataset.mode = mode;
} catch {}
