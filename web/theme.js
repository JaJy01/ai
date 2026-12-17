"use strict";

/* Un solo posto per i temi: chat, hub e globo leggono e scrivono qui.
   `data-theme` resta la modalità (chiaro/scuro) per le regole esistenti,
   `data-skin` è il tema scelto quando non è uno dei due di base. */

(function () {
  const KEY = "nokk-theme";
  const THEMES = [
    { id: "dark", label: "Notturno", mode: "dark", color: "#191817" },
    { id: "light", label: "Chiaro", mode: "light", color: "#f4f8fa" },
    { id: "nuclear", label: "Nucleare", mode: "dark", color: "#120f14" },
    { id: "midnight", label: "Mezzanotte", mode: "dark", color: "#080d1a" },
    { id: "sand", label: "Sabbia", mode: "light", color: "#f6f0e6" },
    { id: "focus", label: "Fuoco", mode: "dark", color: "#0f1512", note: "Barra a icone" },
    { id: "search", label: "Ricerca", mode: "light", color: "#eef7f6", note: "Composer in alto" },
    { id: "studio", label: "Studio", mode: "dark", color: "#0c1220", note: "Menu a destra" },
    { id: "mono", label: "Monocromo", mode: "dark", color: "#000000", note: "Solo bianco e nero" },
  ];

  function find(id) {
    return THEMES.find((theme) => theme.id === id) || THEMES.find((theme) => theme.id === "mono") || THEMES[0];
  }

  function stored() {
    try {
      return localStorage.getItem(KEY) || "mono";
    } catch {
      return "mono";
    }
  }

  function current() {
    const skin = document.documentElement.dataset.skin;
    if (skin) return find(skin);
    const mode = document.documentElement.dataset.theme;
    return find(mode === "light" ? "light" : "dark");
  }

  function apply(id) {
    const theme = find(id);
    const root = document.documentElement;
    root.dataset.theme = theme.mode;
    if (theme.id === theme.mode) delete root.dataset.skin;
    else root.dataset.skin = theme.id;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = theme.color;
    try {
      localStorage.setItem(KEY, theme.id);
    } catch {
      /* private mode: the theme lasts for the session */
    }
    document.dispatchEvent(new CustomEvent("nokk:theme", { detail: theme }));
    return theme;
  }

  window.nokkTheme = { THEMES, apply, current, stored, find };
})();
