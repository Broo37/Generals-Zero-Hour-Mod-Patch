// Chaos Desk: draws one state object and sends every click to Python (tools/chaos_desk_app/app.py).
// Opened with ?state=normal (or pending, busy, refused) it draws sample.js instead: that is for looking at the page in
// a browser. Without that it waits for Python, however long the bridge takes.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var state = null;
  var timer = null;
  var sample = /[?&]state=/.test(location.search);

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function size(bytes) {
    if (bytes >= 1073741824) return (bytes / 1073741824).toFixed(1) + " GB";
    if (bytes >= 1048576) return Math.round(bytes / 1048576) + " MB";
    return Math.max(1, Math.round(bytes / 1024)) + " KB";
  }

  function day(seconds) {
    var d = new Date(seconds * 1000);
    return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
  }

  function lever(on, locked, label, onchange) {
    var b = el("button", "lever" + (locked ? " locked" : ""));
    b.type = "button";
    b.setAttribute("role", "switch");
    b.setAttribute("aria-checked", on ? "true" : "false");
    b.setAttribute("aria-label", label);
    b.disabled = !!locked || state.busy;
    b.addEventListener("click", function () { onchange(!on); });
    return b;
  }

  function switchRow(on, locked, name, note, tag, onchange) {
    var li = el("li", on ? "" : "off");
    li.appendChild(lever(on, locked, name, onchange));
    li.appendChild(el("span", "name", name));
    li.appendChild(el("span", "tag", tag || ""));
    if (note) li.appendChild(el("span", "note", note));
    return li;
  }

  function draw(next) {
    state = next;
    var b = state.build || {};
    $("build").innerHTML = "";
    if (b.commit) {
      $("build").appendChild(document.createTextNode("Our build "));
      $("build").appendChild(el("b", "", b.commit.slice(0, 7)));
      if (b.ref) $("build").appendChild(document.createTextNode(" from " + b.ref));
    } else {
      $("build").textContent = "Our build is not staged";
    }

    $("message").hidden = !state.message;
    $("message-text").textContent = state.message || "";

    var mods = $("mods"), ours = $("mods-ours"), anyOurs = false;
    mods.innerHTML = "";
    ours.innerHTML = "";
    state.mods.forEach(function (m) {
      anyOurs = anyOurs || !!m.ours;
      var li = el("li"), btn = el("button", "", m.name);
      btn.type = "button";
      btn.disabled = state.busy;
      if (m.name === state.mod) btn.setAttribute("aria-current", "true");
      btn.addEventListener("click", function () { call("pick_mod", m.name); });
      li.appendChild(btn);
      (m.ours ? ours : mods).appendChild(li);
    });

    $("mods-ours-head").hidden = !anyOurs;
    ours.hidden = !anyOurs;

    var d = state.details, plain = state.mod === state.zero_hour;
    $("mod-name").textContent = state.mod;
    $("mod-facts").textContent = plain
      ? "The game as Vanguard ships it, with no mod."
      : d.archives
        ? d.archives + (d.archives === 1 ? " archive, " : " archives, ") + size(d.bytes) + ", built " + day(d.built)
        : "No archives in this folder yet.";
    $("open-mod").disabled = plain;

    $("chaos-only").hidden = !state.is_chaos;
    $("pending").hidden = !state.pending || state.busy;
    var apply = $("apply");
    apply.className = "apply" + (state.busy ? " busy" : state.pending ? " ready" : "");
    apply.textContent = state.busy ? "Building..." : "Build";
    apply.disabled = state.busy || !state.pending;            // nothing to build: Play is the button
    apply.hidden = !state.is_chaos;
    $("again").hidden = state.pending || state.busy;          // the same build once more, e.g. after an add-on's files changed
    $("again").disabled = state.busy;

    var addons = $("addons");
    addons.innerHTML = "";
    // the pick-one groups first, each under its own line, then everything that goes together
    (state.groups || []).concat([""]).forEach(function (group) {
      var members = state.addons.filter(function (a) { return (a.group || "") === group; });
      if (!members.length) return;
      addons.appendChild(el("li", "head", group ? group + ": one at a time" : "On together"));
      members.forEach(function (a) {
        addons.appendChild(switchRow(a.on, (!a.ready || a.needs_build) && !a.on, a.name, a.note,
          !a.ready ? "not installed" : a.needs_build ? "needs a newer game build" : "",
          function (on) { call("toggle_addon", a.name, on); }));
      });
    });

    var log = $("log");
    log.hidden = !(state.log && state.log.length);
    log.textContent = (state.log || []).join("\n");
    if (state.busy) log.scrollTop = log.scrollHeight;

    $("contents").hidden = plain;
    var rows = $("rows");
    rows.innerHTML = "";
    if (!d.rows.length) rows.appendChild(el("li")).appendChild(el("span", "empty", "Nothing here."));
    d.rows.forEach(function (r) {
      var li = el("li");
      li.appendChild(el("span", "group", r.group));
      li.appendChild(el("span", "name", r.name));
      li.appendChild(el("span", "count", r.archives > 1 ? r.archives + " archives" : ""));
      if (r.note) li.appendChild(el("span", "note", r.note));
      rows.appendChild(li);
    });

    var patches = $("patches");
    patches.innerHTML = "";
    state.patches.forEach(function (p) {
      patches.appendChild(switchRow(p.on, p.required || p.missing, p.label, p.label !== p.file ? p.file : "",
        p.required ? "required" : p.missing ? "not in this copy" : "",
        function (on) { call("set_patch", p.file, on); }));
    });

    var h = state.hud || { icons: false, bar: "old", picture: false };
    var hud = $("hud");
    hud.innerHTML = "";
    hud.appendChild(switchRow(h.icons, false, "Pictures instead of words",
      "Income, power, cash and XP wear a small picture, and the figures sit in the middle of their boxes.", "",
      function (on) { call("set_hud", "icons", on); }));
    hud.appendChild(switchRow(!!h.theme, false, "Faction colours",
      "The bar wears your faction's colour (USA blue, China red, GLA green), and the row ends with the crest, your general's badge and name.", "",
      function (on) { call("set_hud", "theme", on); }));
    var bar = $("hud-bar");
    bar.innerHTML = "";
    bar.appendChild(el("span", "name", "Power bar"));
    [["old", "Old bar"], ["usage", "Usage bar"], ["off", "No bar"]].forEach(function (c) {
      var btn = el("button", "", c[1]);
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", h.bar === c[0] ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { call("set_hud", "bar", c[0]); });
      bar.appendChild(btn);
    });
    var barName = { old: "the old bar", usage: "the usage bar", off: "no bar" }[h.bar] || "the old bar";
    $("hud-example").src = "examples/row-" + (h.icons ? "icons" : "words") + "-" + (barName === "no bar" ? "off" : h.bar === "usage" ? "usage" : "old") + ".png";
    $("hud-example").alt = "Example of the row with " + (h.icons ? "pictures" : "words") + " and " + barName;
    $("hud-example-note").textContent = "Example with " + (h.icons ? "pictures" : "words") + " and " + barName + " (a drawing, not your game)";
    $("picture-state").textContent = h.picture ? "chosen" : "none";
    $("picture-choose").disabled = state.busy;
    $("picture-remove").disabled = state.busy || !h.picture;

    var rings = $("rings");
    rings.innerHTML = "";
    rings.appendChild(switchRow(state.rings !== false, false, "Range rings",
      "Rings when you select a defense or place one. Holding Caps Lock shows all your defenses either way.", "",
      function (on) { call("set_rings", on); }));
    var k = state.strikes || { on: true, seconds: 60, choices: [] };
    rings.appendChild(switchRow(k.on, false, "Strike warnings",
      "A box and a siren before an enemy superweapon is ready, and a red ring where an enemy power lands.", "",
      function (on) { call("set_strikes", "on", on); }));
    rings.appendChild(switchRow(k.attacks !== false, false, "Attack alerts",
      "Every fight over your things is told, also a second one elsewhere, with an arrow on the screen's edge. Space twice goes to the fight before.", "",
      function (on) { call("set_strikes", "attacks", on); }));
    var early = $("strike-seconds");
    early.innerHTML = "";
    early.appendChild(el("span", "name", "Early warning"));
    k.choices.forEach(function (s) {
      var btn = el("button", "", s + " s");
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", k.seconds === s ? "true" : "false");
      btn.disabled = state.busy || !k.on;
      btn.addEventListener("click", function () { call("set_strikes", "seconds", s); });
      early.appendChild(btn);
    });
    var hk = state.hotkeys || { on: true, corner: "BottomLeft", corners: [] };
    var keys = $("hotkeys");
    keys.innerHTML = "";
    keys.appendChild(switchRow(hk.on, false, "Shortcut letter on buttons",
      "The small key letter on each command button. Your key bindings stay as they are.", "",
      function (on) { call("set_hotkeys", "on", on); }));
    var rec = $("recorder");
    rec.innerHTML = "";
    rec.appendChild(switchRow(state.recorder !== false, false, "Flight recorder",
      "The game keeps a diary while you play: what the new features did, pictures of them, and frame timing. Your screenshot key leaves a mark in it.", "",
      function (on) { call("set_recorder", on); }));
    var corner = $("hotkey-corner");
    corner.innerHTML = "";
    corner.appendChild(el("span", "name", "Letter corner"));
    var cornerWords = { BottomLeft: "Bottom left", BottomRight: "Bottom right", TopLeft: "Top left", TopRight: "Top right" };
    hk.corners.forEach(function (c) {
      var btn = el("button", "", cornerWords[c] || c);
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", hk.corner === c ? "true" : "false");
      btn.disabled = state.busy || !hk.on;
      btn.addEventListener("click", function () { call("set_hotkeys", "corner", c); });
      corner.appendChild(btn);
    });
    var z = state.zoom || { height: 310, choices: [] };
    var zoom = $("zoom-height");
    zoom.innerHTML = "";
    zoom.appendChild(el("span", "name", "Zoom-out height" + (z.choices.indexOf(z.height) < 0 ? " (now " + z.height + ")" : "")));
    z.choices.forEach(function (h) {
      var btn = el("button", "", h === 310 ? "310 (normal)" : String(h));
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", z.height === h ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { call("set_zoom", h); });
      zoom.appendChild(btn);
    });
    var f = state.font || { file: "", name: "", folder: "", fonts: [] };
    $("font-state").textContent = f.name || "game default";
    $("font-folder").disabled = state.busy;
    var fonts = $("fonts");
    fonts.innerHTML = "";
    [""].concat(f.fonts).forEach(function (name) {
      var btn = el("button", "", name || "Game default");
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", (name ? name === f.name : !f.file) ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { call("set_font", name); });
      fonts.appendChild(btn);
    });
    var n = state.names || { names: true, badges: true, size: 100, sizes: [], live: false };
    var names = $("names");
    names.innerHTML = "";
    names.appendChild(switchRow(n.names, false, "Names on buttons",
      "With the Chaos Cameo Names Live add-on the game writes each unit's name on its button.",
      n.live ? "" : "needs a newer game build",
      function (on) { call("set_names", "names", on); }));
    names.appendChild(switchRow(n.badges, false, "Badges on buttons",
      "The small marks beside the name: what it can hit, stealth, low power.", "",
      function (on) { call("set_names", "badges", on); }));
    var nameSize = $("name-size");
    nameSize.innerHTML = "";
    nameSize.appendChild(el("span", "name", "Name size"));
    n.sizes.forEach(function (s) {
      var btn = el("button", "", s + "%");
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", n.size === s ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { call("set_names", "size", s); });
      nameSize.appendChild(btn);
    });

    if (!f.fonts.length) fonts.appendChild(el("span", "empty", f.folder ? "No .ttf or .otf files in that folder." : "Choose a folder to see its font files."));

    $("hint").textContent = state.busy ? "Building the Chaos package. This takes a moment."
      : state.is_chaos && state.pending ? "Add-on changes are not built yet. Press Build, then Play." : "";
    $("play").disabled = state.busy || !b.commit || (state.is_chaos && state.pending);
    $("settings").disabled = state.busy;

    clearTimeout(timer);
    if (state.busy) timer = setTimeout(function () { call("state"); }, 500);
  }

  function api() { return window.pywebview && window.pywebview.api; }

  function call(name) {
    var args = Array.prototype.slice.call(arguments, 1);
    if (sample) { draw(window.sampleCall(name, args)); return; }
    if (!api() || !api()[name]) return;
    if (name === "apply" || name === "play") $(name).disabled = true;      // a second click must not start a second one
    api()[name].apply(null, args).then(function (next) { if (next) draw(next); }, function (err) {
      // Python raised: say so, and keep asking while an Apply may still run, so the page never stays stuck
      $("message").hidden = false;
      $("message-text").textContent = "Field Desk hit an error: " + (err && err.message ? err.message : err);
      clearTimeout(timer);
      timer = setTimeout(function () { call("state"); }, 1500);
    });
  }

  $("apply").addEventListener("click", function () { call("apply"); });
  $("again").addEventListener("click", function () { call("apply"); });
  $("play").addEventListener("click", function () { call("play"); });
  $("settings").addEventListener("click", function () { call("open_settings"); });
  $("open-mod").addEventListener("click", function () { call("open_folder", "mod"); });
  $("open-maps").addEventListener("click", function () { call("open_folder", "maps"); });
  $("picture-choose").addEventListener("click", function () { call("choose_picture"); });
  $("picture-remove").addEventListener("click", function () { call("remove_picture"); });
  $("font-folder").addEventListener("click", function () { call("choose_font_folder"); });
  $("message-close").addEventListener("click", function () { call("dismiss"); });

  if (sample || (api() && api().state)) call("state");
  else {
    $("mod-name").textContent = "Starting...";
    window.addEventListener("pywebviewready", function () { call("state"); });
  }
})();
