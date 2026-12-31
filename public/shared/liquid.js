// Menú tipo píldora: la selección roja se desliza a la pestaña activa y sigue su ancho mientras cambia.
// v97: también sigue a las pestañas que se agregan después (barra de coach), para que la píldora quede centrada.
(function () {
  const nav = document.querySelector(".tabs > div"); if (!nav) return;
  const bar = nav.parentElement;
  const lens = document.createElement("i"); lens.className = "lens"; lens.setAttribute("aria-hidden", "true"); nav.prepend(lens);
  let first = true;
  const place = () => {
    bar.classList.toggle("many", nav.querySelectorAll(".tab").length > 3);
    const on = nav.querySelector(".tab.on");
    if (!on || !on.offsetWidth) { lens.style.opacity = 0; return; }
    if (first) { lens.style.transition = "none"; }
    lens.style.opacity = 1; lens.style.width = on.offsetWidth + "px"; lens.style.transform = `translateX(${on.offsetLeft}px)`;
    if (first) { void lens.offsetWidth; lens.style.transition = ""; first = false; }
  };
  const ro = window.ResizeObserver ? new ResizeObserver(place) : null;
  const watch = () => { if (ro) nav.querySelectorAll(".tab").forEach(t => ro.observe(t)); };
  new MutationObserver(() => { watch(); place(); }).observe(nav, { subtree: true, childList: true, attributes: true, attributeFilter: ["class"] });
  watch();
  addEventListener("resize", place); document.fonts?.ready?.then(place); place();
})();

// El visor cede espacio primero. Si no basta, ajustar el registro completo.
(() => {
  const player = document.getElementById('player');
  if (!player) return;
  let frame;
  function fit() {
    const panel = player.querySelector(':scope > .session');
    if (!panel || !panel.clientHeight) return;
    panel.style.removeProperty('zoom');
    for (let i = 0; i < 3; i++) {
      const ratio = Math.min(panel.clientHeight / panel.scrollHeight, panel.clientWidth / panel.scrollWidth);
      if (ratio >= 1) break;
      panel.style.zoom = (Number(panel.style.zoom) || 1) * ratio * .99;
    }
  }
  function schedule() {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(fit);
  }
  new MutationObserver(schedule).observe(player, {childList:true, subtree:true, attributes:true, attributeFilter:['open','hidden']});
  new ResizeObserver(schedule).observe(player);
  document.fonts.ready.then(schedule);
  schedule();
})();
