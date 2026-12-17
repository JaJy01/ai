"use strict";

/* Applica il tema prima del primo disegno senza script inline, così la CSP
   `script-src 'self'` non blocca più l'avvio con il tema sbagliato. */
(function () {
  var skins = {
    dark: ["dark", "", "#191817"],
    light: ["light", "", "#f4f8fa"],
    nuclear: ["dark", "nuclear", "#120f14"],
    midnight: ["dark", "midnight", "#080d1a"],
    sand: ["light", "sand", "#f6f0e6"],
    focus: ["dark", "focus", "#0f1512"],
    search: ["light", "search", "#eef7f6"],
    studio: ["dark", "studio", "#0c1220"],
    mono: ["dark", "mono", "#000000"]
  };
  var stored = "mono";
  try {
    if (!localStorage.getItem("nokk-theme-v2")) {
      localStorage.setItem("nokk-theme", "mono");
      localStorage.setItem("nokk-theme-v2", "1");
    }
    stored = localStorage.getItem("nokk-theme") || "mono";
  } catch (error) {
    /* modalità privata: resta il tema monocromo */
  }
  var picked = skins[stored] || skins.dark;
  document.documentElement.dataset.theme = picked[0];
  if (picked[1]) document.documentElement.dataset.skin = picked[1];
  var meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = picked[2];
})();
