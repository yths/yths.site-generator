// At the end of the body: the path button, and the slider of the phone layout. The slider shows the title
// of a page while it moves, and opens the page when it stops.
(() => {
  const map = document.querySelector(".mp");
  if (!map) return;

  // The path button opens and closes the map of the site.
  const toggle = map.querySelector(".mp-toggle");
  if (toggle) {
    toggle.addEventListener("click", () => {
      toggle.setAttribute("aria-expanded", String(map.classList.toggle("is-open")));
    });
  }

  const range = map.querySelector(".mp-range");
  const data = map.querySelector(".mp-items");
  const head = map.querySelector(".mp-head");
  if (!range || !data) return;
  // One item for each page of the row: its title, then its address.
  const items = JSON.parse(data.textContent);

  range.addEventListener("input", () => {
    const item = items[range.value - 1];
    if (!item) return;
    range.setAttribute("aria-valuetext", item[0]);
    if (head) {
      head.textContent = head.dataset.name + " · " + range.value + " / " + items.length + " · " + item[0];
    }
  });
  range.addEventListener("change", () => {
    const item = items[range.value - 1];
    if (item) location.href = item[1];
  });
})();
