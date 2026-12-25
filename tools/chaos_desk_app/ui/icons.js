// Field Desk: one set of line drawings for the buttons and the Settings rows (24 x 24, one line weight, drawn in the
// colour of the button or row).
// Our own fixed table: nothing from a file or from the game is ever put through here. Shapes after Feather / Lucide
// (MIT / ISC). A button carries <span class="ic" data-icon="name"></span>; setIcon swaps one later.
(function () {
  "use strict";
  var PATHS = {
    "play": '<path d="M7 4.5v15l12.5-7.5L7 4.5z" fill="currentColor"/>',
    "hammer": '<path d="m15 12-8.373 8.373a1 1 0 1 1-3-3L12 9"/><path d="m18 15 4-4"/><path d="m21.5 11.5-1.914-1.914A2 2 0 0 1 19 8.172V7l-2.26-2.26a6 6 0 0 0-4.202-1.756L9 2.96l.92.82A6.18 6.18 0 0 1 12 8.4V10l2 2h1.172a2 2 0 0 1 1.414.586L18.5 14.5"/>',
    "again": '<path d="M23 4v6h-6"/><path d="M1 20v-6h6"/><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>',
    "wait": '<path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/>',
    "out": '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><path d="M15 3h6v6"/><path d="M10 14L21 3"/>',
    "library": '<path d="m16 6 4 14"/><path d="M12 6v14"/><path d="M8 8v12"/><path d="M4 4v16"/>',
    "keyboard": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M6 9.5h.01M10 9.5h.01M14 9.5h.01M18 9.5h.01M6 14.5h.01M18 14.5h.01M10 14.5h4"/>',
    "puzzle": '<path d="M15.39 4.39a1 1 0 0 0 1.68-.474 2.5 2.5 0 1 1 3.014 3.015 1 1 0 0 0-.474 1.68l1.683 1.682a2.414 2.414 0 0 1 0 3.414L19.61 15.39a1 1 0 0 1-1.68-.474 2.5 2.5 0 1 0-3.014 3.015 1 1 0 0 1 .474 1.68l-1.683 1.682a2.414 2.414 0 0 1-3.414 0L8.61 19.61a1 1 0 0 0-1.68.474 2.5 2.5 0 1 1-3.014-3.015 1 1 0 0 0 .474-1.68l-1.683-1.682a2.414 2.414 0 0 1 0-3.414L4.39 8.61a1 1 0 0 1 1.68.474 2.5 2.5 0 1 0 3.014-3.015 1 1 0 0 1-.474-1.68l1.683-1.682a2.414 2.414 0 0 1 3.414 0z"/>',
    "box": '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><path d="M3.27 6.96L12 12.01l8.73-5.05M12 22.08V12"/>',
    "down": '<path d="M6 9l6 6 6-6"/>',
    "up": '<path d="M18 15l-6-6-6 6"/>',
    "back": '<path d="M15 5l-7 7 7 7"/>',
    "disk": '<ellipse cx="12" cy="5.5" rx="8" ry="3"/><path d="M4 5.5v13c0 1.7 3.6 3 8 3s8-1.3 8-3v-13"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "folder": '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>',
    "map": '<path d="M1 6v16l7-4 8 4 7-4V2l-7 4-8-4-7 4z"/><path d="M8 2v16M16 6v16"/>',
    "monitor": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "hud": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 15h20M6 17.5h5"/>',
    "wrench": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "picture": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/>',
    "bin": '<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M10 11v6M14 11v6"/>',
    "save": '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><path d="M17 21v-8H7v8M7 3v5h8"/>',
    "sound": '<path d="M11 5L6 9H2v6h4l5 4V5z"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07M19.07 4.93a10 10 0 0 1 0 14.14"/>',
    "mouse": '<rect x="6" y="2" width="12" height="20" rx="6"/><path d="M12 6v4"/>',
    "camera": '<path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/>',
    "film": '<rect x="2" y="2" width="20" height="20" rx="2.2"/><path d="M7 2v20M17 2v20M2 12h20M2 7h5M2 17h5M17 17h5M17 7h5"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "check": '<circle cx="12" cy="12" r="9.5"/><path d="M7.8 12.4l3 3 5.4-6.2"/>',
    "circle": '<circle cx="12" cy="12" r="9.5"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "cross": '<path d="M18 6L6 18M6 6l12 12"/>',
    // our own, for the Settings rows (ROW_ICONS in app.js says which row wears which)
    "dot": '<circle cx="12" cy="12" r="3.5"/>',
    "resize": '<path d="M14.5 3H21v6.5M9.5 21H3v-6.5M21 3l-7 7M3 21l7-7"/>',
    "window": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 9h20M5.5 6.5h.01M9 6.5h.01"/>',
    "chip": '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
    "curve": '<circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="5" r="2.5"/><path d="M5 16.5C5 9 9 5 16.5 5"/>',
    "sliders": '<path d="M4 21v-7M4 10V3M1.5 14h5M12 21v-9M12 8V3M9.5 8h5M20 21v-5M20 12V3M17.5 16h5"/>',
    "shadow-3d": '<path d="M12 1.8l6 3v6.4l-6 3-6-3V4.8zM6 4.8l6 3 6-3M12 7.8v6.4"/><path d="M5.2 16.2C3.2 16.8 2 17.6 2 18.5 2 20.4 6.5 22 12 22s10-1.6 10-3.5c0-.9-1.2-1.7-3.2-2.3"/>',
    "shadow-flat": '<circle cx="12" cy="8.5" r="6"/><ellipse cx="12" cy="19.5" rx="8.5" ry="2.3"/>',
    "cloud": '<path d="M7 19a5 5 0 0 1-.7-9.95A6.2 6.2 0 0 1 18.2 10.6 4.3 4.3 0 0 1 17.6 19z"/>',
    "daylight": '<path d="M12 3v3M4.6 7.1l2.1 2.1M19.4 7.1l-2.1 2.1M7 17a5 5 0 0 1 10 0M2 17h2M20 17h2M2 21h20"/>',
    "shore": '<path d="M2 6h3c4.5 0 5.5 4 6.5 7.5S15 20 22 20"/><path d="M13.5 8.5c1.4-1.2 2.8-1.2 4.2 0s2.9 1.2 4.3 0M16 13.5c1-.9 2-.9 3 0s2 .9 3 0"/>',
    "tree": '<path d="M12 2.5l5 6h-2.5l4 5H16l4 5H4l4-5H5.5l4-5H7zM12 18.5V22"/>',
    "wind": '<path d="M2 8.5h11a3 3 0 1 0-3-3M2 12.5h16.5a3 3 0 1 1-3 3M2 16.5h8a2.6 2.6 0 1 1-2.6 2.6"/>',
    "heat": '<path d="M6 3c-2.2 2.4 2.2 4.6 0 7s2.2 4.6 0 7M12 3c-2.2 2.4 2.2 4.6 0 7s2.2 4.6 0 7M18 3c-2.2 2.4 2.2 4.6 0 7s2.2 4.6 0 7M3 21.5h18"/>',
    "fewer": '<path d="M17.5 4v15M13 15l4.5 4.5L22 15M10.5 11h.01M9 19h.01"/><circle cx="6.5" cy="6" r="2.7"/><circle cx="4.5" cy="14.5" r="1.4"/>',
    "outline": '<rect x="2.5" y="9.5" width="12" height="12" rx="1.5"/><path d="M9.5 6V4.5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H18" stroke-dasharray="2.2 3.8"/>',
    "particles": '<circle cx="7" cy="7.5" r="4"/><circle cx="16.5" cy="16" r="4.5"/><circle cx="17.5" cy="5" r="2"/><circle cx="6" cy="18.5" r="2"/>',
    "texture": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 12l9-9M3.6 20.4L20.4 3.6M12 21l9-9"/>',
    "waves": '<path d="M2 6.5c1.7-1.6 3.3-1.6 5 0s3.3 1.6 5 0 3.3-1.6 5 0 3.3 1.6 5 0M2 12c1.7-1.6 3.3-1.6 5 0s3.3 1.6 5 0 3.3-1.6 5 0 3.3 1.6 5 0M2 17.5c1.7-1.6 3.3-1.6 5 0s3.3 1.6 5 0 3.3-1.6 5 0 3.3 1.6 5 0"/>',
    "breaker": '<path d="M2 20c3.5 0 5-2.5 6-6.5C9 9 11.5 5 16 5c3.3 0 5.5 2.2 5.5 4.7 0 2-1.4 3.3-3 3.3-1.5 0-2.5-1-2.5-2.3M13.2 13c.6 4.5 3.8 7 8.8 7"/>',
    "drop": '<path d="M12 2.5C9 6.5 5.5 10 5.5 15a6.5 6.5 0 0 0 13 0c0-5-3.5-8.5-6.5-12.5z"/><path d="M9 15.2a3 3 0 0 0 2.8 2.8"/>',
    "mountain": '<path d="M2 20L9 5.5l4.5 9 2.5-4L22 20z"/>',
    "fog": '<path d="M6.5 13.5a4.2 4.2 0 0 1-.2-8.3A5.6 5.6 0 0 1 17 6.8a3.4 3.4 0 0 1 .5 6.7M3 17.5h12.5M19.5 17.5H21M4.5 21.5H6M10 21.5h10"/>',
    "burst": '<path d="M12 2l2.2 5.2L19.5 5l-2.2 5.2L22 12l-4.7 1.8 2.2 5.2-5.3-2.2L12 22l-2.2-5.2L4.5 19l2.2-5.2L2 12l4.7-1.8L4.5 5l5.3 2.2z"/>',
    "gauge": '<path d="M4.2 18.5a9.5 9.5 0 1 1 15.6 0M12 13.4l4-4.4"/>',
    "upscale": '<rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M3 10V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-5M12 12l5-5M12.8 7H17v4.2"/>',
    "percent": '<circle cx="6.5" cy="6.5" r="3"/><circle cx="17.5" cy="17.5" r="3"/><path d="M19.5 4.5l-15 15"/>',
    "focus": '<circle cx="12" cy="12" r="3.5"/><path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3"/>',
    "sun": '<circle cx="12" cy="12" r="4.5"/><path d="M12 1.5V4M12 20v2.5M4.6 4.6l1.8 1.8M17.6 17.6l1.8 1.8M1.5 12H4M20 12h2.5M4.6 19.4l1.8-1.8M17.6 6.4l1.8-1.8"/>',
    "leaf": '<path d="M20.5 3.5C21 13 17.5 19 11 19a6.5 6.5 0 0 1-6.5-6.5C4.5 6 11 4 20.5 3.5z"/><path d="M3 21.5C5.5 16 9 12 14 9.5"/>',
    "music": '<path d="M9 18V5.2L21 3v12.8"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="15.8" r="3"/>',
    "bell": '<path d="M18 9A6 6 0 0 0 6 9c0 6-2.5 7.5-2.5 7.5h17S18 15 18 9zM10 20.5a2.3 2.3 0 0 0 4 0"/>',
    "speech": '<path d="M20.5 3.5h-17A1.5 1.5 0 0 0 2 5v11a1.5 1.5 0 0 0 1.5 1.5H7v4l5-4h8.5A1.5 1.5 0 0 0 22 16V5a1.5 1.5 0 0 0-1.5-1.5zM7 8.5h10M7 12.5h6"/>',
    "coin": '<circle cx="12" cy="12" r="9.5"/><path d="M15.2 9c-.5-1-1.7-1.6-3.2-1.6-1.8 0-3.1.8-3.1 2.2 0 3.2 6.4 1.6 6.4 4.8 0 1.4-1.4 2.3-3.3 2.3-1.6 0-2.8-.6-3.3-1.7M12 5.5v13"/>',
    "right-click": '<rect x="6" y="2" width="12" height="20" rx="6"/><path d="M12 2v8.5h6M15 5.8v1.4"/>',
    "mouse-drag": '<rect x="8" y="3" width="8" height="18" rx="4"/><path d="M12 3v6.5h4M4.5 9l-3 3 3 3M19.5 9l3 3-3 3"/>',
    "double-click": '<path d="M10.5 10.5l11 4-4.9 2.1-2.1 4.9zM7.4 13.4a4.3 4.3 0 0 1 6-6M4.7 16.1A8.1 8.1 0 0 1 16.1 4.7"/>',
    "pointer-in": '<rect x="2" y="3" width="20" height="18" rx="2"/><path d="M8 7.5l9 3.4-4 1.7-1.7 4z"/>',
    "speed": '<path d="M4 5l7 7-7 7M13 5l7 7-7 7"/>',
    "edge": '<path d="M21 3v18M3 12h13M10.5 6.5L16 12l-5.5 5.5"/>',
    "anchor": '<circle cx="12" cy="4.7" r="2.7"/><path d="M12 7.4V22M3.5 13a8.5 8.5 0 0 0 17 0M8 11h8"/>',
    "follow": '<circle cx="4.5" cy="4.5" r="2.5"/><path d="M8.3 8.3h.01M11 11h.01M13 13l9 3.3-4 1.7-1.7 4z"/>',
    "swords": '<path d="M3 3l18 18M21 3L3 21M19.5 13L13 19.5M4.5 13l6.5 6.5"/>',
    "clock": '<circle cx="12" cy="12" r="9.5"/><path d="M12 6.5V12l3.8 2.2"/>',
    "stopwatch": '<circle cx="12" cy="14" r="8"/><path d="M12 9.8V14l2.8 1.8M9.5 2h5M12 2v4"/>',
    "shapes": '<path d="M12 2.5l4.8 8H7.2z"/><rect x="3" y="14" width="7.5" height="7.5" rx="1"/><circle cx="17.5" cy="17.7" r="3.9"/>',
    "palette": '<path d="M12 2.5a9.5 9.5 0 0 0 0 19c1.4 0 2.1-1 2.1-2 0-1.6-1.2-1.8-1.2-3.1s1-2.1 2.3-2.1h2.4a3.9 3.9 0 0 0 3.9-3.9c0-4.5-4.3-7.9-9.5-7.9z"/><path d="M6.8 12.5h.01M9 7.8h.01M14.5 7.2h.01"/>',
    "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "crest": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10zM12 2v20M4 11h16"/>',
    "rings": '<circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="5"/><path d="M12 12h.01"/>',
    "alert": '<path d="M12 3l10 17.5H2zM12 9.5v5M12 17.3h.01"/>',
    "siren": '<path d="M6 16.5v-4a6 6 0 0 1 12 0v4M4 21v-2.5a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2V21zM12 1.8v1.4M3.6 4.6l1.1 1.1M20.4 4.6l-1.1 1.1"/>',
    "aide": '<path d="M6.5 14.5V8.8a5.5 5.5 0 0 1 11 0v5.7"/><circle cx="12" cy="9.8" r="2.8"/><path d="M3.5 21.5c.4-3.6 3.6-5.3 8.5-5.3s8.1 1.7 8.5 5.3"/>',
    "star": '<path d="M12 2.5l2.9 6.1 6.6.9-4.8 4.7 1.2 6.6L12 17.6l-5.9 3.2 1.2-6.6-4.8-4.7 6.6-.9z"/>',
    "mic": '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4M8.5 22h7"/>',
    "keycap": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8.5 16.5L12 7.5l3.5 9M9.8 13.7h4.4"/>',
    "corner": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7.5 11.5v5h5"/>',
    "zoom-out": '<circle cx="10.5" cy="10.5" r="7.5"/><path d="M21.5 21.5l-5.6-5.6M7.5 10.5h6"/>',
    "pulse": '<path d="M2 12h4l3-8 5.5 16 3-8H22"/>',
    "diary": '<rect x="5.5" y="2" width="15" height="20" rx="2"/><path d="M3 7h4.5M3 12h4.5M3 17h4.5M11.5 8h5M11.5 12h5"/>',
    "type": '<path d="M4 7V4h16v3M12 4v16M8.5 20h7"/>',
    "tag": '<path d="M3 3h8.5l9.8 9.8-8.5 8.5L3 11.5zM7.7 7.7h.01"/>',
    "medal": '<circle cx="12" cy="8.5" r="6.5"/><path d="M8 14l-1.5 8 5.5-3 5.5 3-1.5-8"/>',
    "text-size": '<path d="M2 19L7.5 5 13 19M4 14.5h7M15 19l3.4-8.5L22 19M16.2 16.3h4.6"/>',
    "patch": '<rect x="1" y="7.5" width="22" height="9" rx="4.5" transform="rotate(-45 12 12)"/><path d="M12 9.6h.01M9.6 12h.01M14.4 12h.01M12 14.4h.01"/>'
  };

  function setIcon(span, name) {
    if (!span || span.getAttribute("data-drawn") === name || !PATHS[name]) return;
    var px = span.getAttribute("data-size") || "17";
    span.innerHTML = '<svg width="' + px + '" height="' + px + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
      + 'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + PATHS[name] + "</svg>";
    span.setAttribute("data-icon", name);
    span.setAttribute("data-drawn", name);
  }

  window.setIcon = setIcon;
  Array.prototype.forEach.call(document.querySelectorAll("[data-icon]"), function (s) { setIcon(s, s.getAttribute("data-icon")); });
})();
