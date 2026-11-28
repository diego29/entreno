// Menú tipo píldora: la selección roja se desliza a la pestaña activa y sigue su ancho mientras cambia.
(function () {
  const nav = document.querySelector(".tabs > div"); if (!nav) return;
  const bar = nav.parentElement; if (nav.querySelectorAll(".tab").length > 3) bar.classList.add("many");
  const lens = document.createElement("i"); lens.className = "lens"; lens.setAttribute("aria-hidden", "true"); nav.prepend(lens);
  let first = true;
  const place = () => {
    const on = nav.querySelector(".tab.on");
    if (!on || !on.offsetWidth) { lens.style.opacity = 0; return; }
    if (first) { lens.style.transition = "none"; }
    lens.style.opacity = 1; lens.style.width = on.offsetWidth + "px"; lens.style.transform = `translateX(${on.offsetLeft}px)`;
    if (first) { void lens.offsetWidth; lens.style.transition = ""; first = false; }
  };
  new MutationObserver(place).observe(nav, { subtree: true, attributes: true, attributeFilter: ["class"] });
  if (window.ResizeObserver) { const ro = new ResizeObserver(place); nav.querySelectorAll(".tab").forEach(t => ro.observe(t)); }
  addEventListener("resize", place); document.fonts?.ready?.then(place); place();
})();
