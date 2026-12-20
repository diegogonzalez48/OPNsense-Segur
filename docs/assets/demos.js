// Converteix cada <div class="demo" data-demo="nom"> en un reproductor.
// Sense JavaScript, o si alguna cosa falla, queda la transcripció en text que hi ha a sota.
(function () {
  "use strict";
  const base = new URL("../demos/", document.currentScript.src);

  function munta(caixa) {
    const demo = caixa.dataset.demo;
    if (caixa.dataset.muntada || !/^[a-z0-9-]+$/.test(demo)) return;
    caixa.dataset.muntada = "1";
    AsciinemaPlayer.create(new URL(`${demo}.cast`, base).href, caixa, {
      preload: true, idleTimeLimit: 2, poster: "npt:0:06",
      theme: "asciinema", fit: "width", terminalFontFamily: "ui-monospace, 'DejaVu Sans Mono', Menlo, Consolas, monospace",
    });
  }

  const totes = () => document.querySelectorAll(".demo[data-demo]").forEach(munta);
  // Amb navigation.instant les pàgines canvien sense recarregar: document$ avisa a cada canvi.
  if (window.document$) window.document$.subscribe(totes);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", totes);
  else totes();
})();
