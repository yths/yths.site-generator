// At the end of the body: give the height of the navigation that stays at the top to the style, as the
// custom property --mp-height. Keep it correct when the navigation or the window changes its size.
(() => {
  const header = document.querySelector("body>header");
  const root = document.documentElement;
  if (!header) return;

  const measure = () => {
    // An open map on a phone scrolls in itself, and a navigation that does not stay covers nothing.
    const covers = getComputedStyle(header).position === "sticky" && !header.querySelector(".mp.is-open");
    root.style.setProperty("--mp-height", (covers ? header.offsetHeight : 0) + "px");
  };
  measure();
  if ("ResizeObserver" in window) new ResizeObserver(measure).observe(header);
  addEventListener("resize", measure);

  // A page that opens at a target shows the target below the navigation.
  const target = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (target) target.scrollIntoView();
})();
