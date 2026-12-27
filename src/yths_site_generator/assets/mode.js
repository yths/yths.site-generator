// At the end of the body: show the mode button and connect it.
(() => {
  const root = document.documentElement;
  const button = document.getElementById("mode-toggle");
  const system = matchMedia("(prefers-color-scheme: dark)");
  // The button shows the mode that it selects: its text in the page names the dark mode, and its
  // attribute data-light names the light mode.
  const labels = [button.textContent, button.dataset.light];
  const dark = () => (root.dataset.mode ? root.dataset.mode === "dark" : system.matches);

  const show = () => {
    button.textContent = labels[+dark()];
    // The theme colour of the browser follows the mode.
    const colour = getComputedStyle(root).getPropertyValue("--background").trim();
    for (const meta of document.querySelectorAll("meta[name=theme-color]")) meta.content = colour;
  };

  button.addEventListener("click", () => {
    const mode = dark() ? "light" : "dark";
    // A selection equal to the system mode removes the stored mode: the page follows the system again.
    if ((mode === "dark") === system.matches) delete root.dataset.mode;
    else root.dataset.mode = mode;
    // "mode" is the key of the stored mode: mode-head.js uses the same key.
    try {
      if (root.dataset.mode) localStorage.setItem("mode", mode);
      else localStorage.removeItem("mode");
    } catch {}
    show();
  });
  system.addEventListener("change", show);
  show();
  button.hidden = false;
})();
