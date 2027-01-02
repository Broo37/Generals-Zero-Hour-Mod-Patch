// Chaos Desk: draws one state object and sends every click to Python (tools/chaos_desk_app/app.py).
// Opened with ?state=normal (or pending, busy, refused) it draws sample.js instead: that is for looking at the page in
// a browser. Without that it waits for Python, however long the bridge takes.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var state = null;
  var timer = null;
  var claudeWords = "";                              // what is typed for Report to Claude, kept over a redraw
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

  function hours(seconds) {
    var m = Math.round(seconds / 60);
    return m < 1 ? "under a minute" : m < 60 ? m + " min" : Math.floor(m / 60) + " h" + (m % 60 ? " " + (m % 60) + " min" : "");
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

  // ---- the icon of every row on the Settings page: the row's name -> a drawing in icons.js. Disk space goes by the
  // row's kind where it has one. A row that is not in here gets a dot. A test checks that every drawing exists.
  var PATCH_ICON = "patch", NO_ICON = "dot";
  var ROW_ICONS = {
    // Graphics
    "Screen size": "resize",
    "Window": "window",
    "Max FPS": "gauge",
    "Cool card": "snow",
    "New renderer": "chip",
    "Smooth edges": "curve",
    "Detail": "sliders",
    "3D shadows": "shadow-3d",
    "Flat shadows": "shadow-flat",
    "Cloud shadows": "cloud",
    "Ground lighting": "daylight",
    "Soft shoreline": "shore",
    "Trees": "tree",
    "Extra animations": "wind",
    "Heat haze": "heat",
    "Fewer particles when FPS drops": "fewer",
    "Outline units behind buildings": "outline",
    "Particles": "particles",
    "Textures": "texture",
    "RA3-style water": "waves",
    "Moving water": "breaker",
    "Clearer water": "drop",
    "Remastered ground": "mountain",
    "Soft fog of war": "fog",
    "Bigger explosion light": "burst",
    "Lower effects when FPS is low": "gauge",
    "Upscaler": "upscale",
    "Upscale level": "percent",
    "Upscale sharpness": "focus",
    "Sun shadow map": "sun",
    "Smooth leaf and fence edges": "leaf",
    // Sound
    "Music": "music",
    "Sound effects": "bell",
    "Battle sounds": "burst",
    "Voices": "speech",
    "Money sound": "coin",
    // Controls
    "Right click gives orders": "right-click",
    "Hold right button to scroll": "mouse-drag",
    "Double click to attack-move": "double-click",
    "Keep the mouse inside the game": "pointer-in",
    "Scroll speed": "speed",
    "Scroll at the screen edge": "edge",
    "Show the scroll anchor": "anchor",
    "Anchor follows the mouse": "follow",
    "Units fight back together": "swords",
    "FPS counter": "gauge",
    "Clock": "clock",
    "Match timer": "stopwatch",
    "Money per minute": "coin",
    "Screenshot quality": "camera",
    "Keep every replay": "film",
    // Game screen
    "Pictures instead of words": "shapes",
    "Faction colours": "palette",
    "Power bar": "bolt",
    "Faction logo": "medal",
    "General icon": "star",
    "Challenge medals": "medal",
    "Skirmish medals": "medal",
    "General portrait": "aide",
    "Both generals at the end": "swords",
    "Your picture in the emblem box": "crest",
    "Your picture as USA": "picture",
    "Your picture as China": "picture",
    "Your picture as GLA": "picture",
    "Logo with your picture": "corner",
    "Range rings": "rings",
    "Ring look": "palette",
    "Strike warnings": "alert",
    "Attack alerts": "siren",
    "Early warning": "stopwatch",
    "Faction girls": "aide",
    "Good news too": "star",
    "Her tips": "coin",
    "Her reminders": "bell",
    "A kind word after a defeat": "heart",
    "Her place": "corner",
    "Her own voice": "mic",
    "Her pictures": "picture",
    "Shortcut letter on buttons": "keycap",
    "Letter corner": "corner",
    "Zoom-out height": "zoom-out",
    "Closest zoom": "zoom-in",
    "Ground drawn farther": "mountain",
    "Zoom-out limit while scrolling": "zoom-out",
    "Battle in the main menu": "burst",
    "Guard orders": "shield",
    "Escorts keep up": "speed",
    "Groups all fire": "tank",
    "Fair eyes": "eye",
    "Rebuild what I lost": "wrench",
    "Orders in a row": "route",
    "Build more with Shift": "hammer",
    "One rally point for all": "rally",
    "Rally into bunkers": "flag",
    "Repeat production": "wrench",
    "Promotion speed": "star",
    "Capture bar": "flag",
    "Remove a rally point": "flag",
    "News feed": "bell",
    "Unit stances": "flag",
    "What is on a map": "map",
    "Online play": "globe",
    "Mission subtitles": "speech",
    "Skip scenes with Space": "film",
    "Automatic saves": "save",
    "Quick save and quick load": "save",
    "Aim circles": "focus",
    "Builder lines": "hammer",
    "Aircraft lines": "plane",
    "Aircraft mark": "aim",
    "Order lines": "follow",
    "Selected units": "shapes",
    "Build tabs": "wrench",
    "Tooltip cards": "tag",
    "Her comment on the card": "speech",
    "Tooltip card size": "resize",
    "Full Salvage upgrade": "wrench",
    "Low supply warning": "coin",
    "EVA\u2019s words too": "bell",
    "Subtitle box": "speech",
    "Simulation steps": "pulse",
    "Flight recorder": "diary",
    "Report a problem": "alert",
    "Report to Claude": "speech",
    "Font for the whole game": "type",
    "Names on buttons": "tag",
    "Badges on buttons": "medal",
    "Name size": "text-size",
    // Disk space: a kind, or the name of a row without one
    "shots": "camera",
    "maps": "map",
    "saves": "save",
    "replays": "film",
    "backups": "shield",
    "Game diary and logs": "diary",
    "Field Desk picture cache": "picture",
    "All together": "disk",
    // Battle effects: every other row brings its own icon (tools/chaos_desk.py, BATTLE_LOOKS)
    "All of them": "burst",
    // First person: the other rows bring their own too (FIRST_PERSON)
    "All of it": "again"
  };

  // Rows that are set once and then left alone (names as in ROW_ICONS, a test checks them): they stand behind a "More"
  // line at the end of their group, closed at every start. See foldRows.
  var SET_ONCE = [
    "Letter corner",
    "Name size",
    "Your picture as USA",
    "Your picture as China",
    "Your picture as GLA",
    "Logo with your picture",
    "Closest zoom",
    "Ground drawn farther",
    "Zoom-out limit while scrolling",
    "Battle in the main menu",
    "Tooltip card size",
    "Her place",
    "Early warning",
    "Her pictures",
    "Show the scroll anchor",
    "Anchor follows the mouse",
    "Screenshot quality",
    "Upscale level",
    "Upscale sharpness"
  ];

  var PICTURE_SIDES = ["usa", "china", "gla"];

  function rowIcon(name, icon) {
    var ic = el("span", "ic rowic");
    ic.setAttribute("data-size", "20");
    window.setIcon(ic, icon || ROW_ICONS[name] || NO_ICON);
    return ic;
  }

  function switchRow(on, locked, name, note, tag, onchange) {
    var li = el("li", on ? "" : "off");
    li.appendChild(lever(on, locked, name, onchange));
    li.appendChild(el("span", "name", name));
    li.appendChild(el("span", "tag", tag || ""));
    if (note) li.appendChild(el("span", "note", note));
    return li;
  }

  // A row on the Settings page: its icon, its name, then a dropdown, a few buttons or a switch, its note underneath.
  function pickRow(name, note, tag, control, locked, icon) {
    var li = el("li", "pick" + (locked ? " off" : ""));
    li.appendChild(rowIcon(name, icon));
    li.appendChild(el("span", "name", name));
    var right = el("span", "ctl");
    if (tag) right.appendChild(el("span", "tag", tag));
    right.appendChild(control);
    li.appendChild(right);
    if (note) li.appendChild(el("span", "note", note));
    return li;
  }

  // A switch on the Settings page sits on the right, where the other rows have their control (switchRow, for the
  // Library's add-ons, has it on the left).
  function flipRow(on, locked, name, note, tag, onchange, icon) {
    return pickRow(name, note, tag, lever(on, locked, name, onchange), !on, icon);
  }

  // The start of a row that is not in a list (its buttons follow): its icon and its name.
  function rowHead(box, name, more) {
    var words = el("span", "name", name + (more || ""));
    if (more) words.setAttribute("data-row", name);            // the row's own name, without what it is now
    box.appendChild(rowIcon(name));
    box.appendChild(words);
  }

  // The name of the row `node` is, "" when it is none (a head, a "More" line).
  function rowName(node) {
    var words = node.querySelector(".name");
    return node.getAttribute("data-row") || (words ? words.getAttribute("data-row") || words.textContent : "");
  }

  // A row with a slider: a volume or a speed. Written when the slider is let go, not while it moves.
  function levelRow(name, note, value, range, unit, onchange, locked, icon) {
    var box = el("span", "level"), input = el("input"), out = el("output", "", value == null ? "Game\u2019s own" : value + unit);
    input.type = "range";
    input.min = range[0];
    input.max = range[1];
    input.step = 1;
    input.value = value == null ? Math.round((range[0] + range[1]) / 2) : value;
    input.setAttribute("aria-label", name);
    input.disabled = !!locked || state.busy;
    var sent = false;
    input.addEventListener("input", function () { out.textContent = input.value + unit; });
    input.addEventListener("pointerdown", function () { sliding = true; });
    input.addEventListener("change", function () { sent = true; onchange(Number(input.value)); });
    // "Game's own" sits in the middle: a click that leaves it there still means "this value"
    input.addEventListener("click", function () { if (value == null && !sent) { sent = true; noteUse("change", name); onchange(Number(input.value)); } });
    box.appendChild(input);
    box.appendChild(out);
    return pickRow(name, note, "", box, !!locked, icon);
  }

  function headRow(words) { return el("li", "head", words); }

  // The file or folder a row was given, on a line of its own under it; nothing while there is none.
  // The path under a row that takes a file or a folder, with a button that opens that place (kind: a word of
  // open_folder; the program looks the path up itself).
  function showPath(id, path, kind) {
    var line = $(id);
    line.hidden = !path;
    line.textContent = "";
    if (!path) return;
    var text = el("span", "where", path);
    text.title = path;
    line.appendChild(text);
    if (!kind) return;
    var b = el("button", "quiet out"), ic = el("span", "ic");
    b.type = "button";
    window.setIcon(ic, "folder");
    b.appendChild(ic);
    b.appendChild(document.createTextNode("Open folder"));
    b.setAttribute("aria-label", "Open folder: " + path);
    b.addEventListener("click", function () { call("open_folder", kind); });
    line.appendChild(b);
  }

  // Settings, Battle effects: the rows come from tools/chaos_desk.py (BATTLE_LOOKS), so a new effect needs no code here.
  function drawEffects() {
    var rows = state.looks || [], box = $("effects"), all = $("effects-all"), part = "";
    var on = function (key) { return rows.some(function (r) { return r.key === key && r.value !== 0; }); };
    all.innerHTML = "";
    rowHead(all, "All of them");
    [[true, "As the game has them", "Every effect on, only the rain off."], [false, "All off", "The most FPS. The camera shake stays as it is."]].forEach(function (c) {
      var btn = el("button", "", c[1]);
      btn.type = "button";
      btn.title = c[2];
      btn.disabled = state.busy || !rows.length;
      btn.addEventListener("click", function () { call("set_all_battle_looks", c[0]); });
      all.appendChild(btn);
    });
    box.innerHTML = "";
    rows.forEach(function (r) {
      if (r.part !== part) { part = r.part; box.appendChild(headRow(part)); }
      var needsWind = r.key === "BlowingSand" && !on("Wind");
      var tag = needsWind ? "Switch Wind on first" : r.cost;
      if (r.flip) box.appendChild(flipRow(r.value !== 0 && !needsWind, needsWind, r.name, r.note, tag,
        function (value) { call("set_battle_look", r.key, value ? 1 : 0); }, r.icon));
      else box.appendChild(pickRow(r.name, r.note, tag, buttons(r.name, r.choices, r.value,
        function (value) { call("set_battle_look", r.key, Number(value)); }), false, r.icon));
    });
  }

  // While a slider is held the Sound and Controls rows are not rebuilt: an answer to the last change must not take
  // the slider out of the hand.
  var sliding = false, optionsDrawn = null;
  window.addEventListener("pointerup", function () { setTimeout(function () { sliding = false; }, 0); });
  window.addEventListener("pointercancel", function () { sliding = false; });

  // ---- Settings, First person: the rows come from tools/chaos_desk.py (FIRST_PERSON), only those the staged game knows
  var personDrawn = null;

  function drawPerson() {
    var rows = state.first_person || [], list = $("person"), all = $("person-all"), part = "";
    var mark = JSON.stringify([rows, state.busy]);
    if (sliding || mark === personDrawn) return;
    personDrawn = mark;
    list.innerHTML = "";
    all.innerHTML = "";
    all.hidden = !rows.length;
    $("person-none").hidden = !!rows.length;
    rows.forEach(function (r) {
      if (r.part !== part) { part = r.part; list.appendChild(headRow(part)); }
      var set = function (value) { call("set_first_person", r.key, Number(value)); };
      if (r.flip) {
        var li = flipRow(r.value !== 0, !r.counts, r.name, r.note, "", set, r.icon);
        li.classList.toggle("off", !r.counts || r.value === 0);
        list.appendChild(li);
      } else list.appendChild(levelRow(r.name, r.note, r.value, r.range, r.unit, set, !r.counts, r.icon));
    });
    if (!rows.length) return;
    rowHead(all, "All of it");
    var usual = el("button", "", "Defaults");
    usual.type = "button";
    usual.title = "Every row on this page as the game first had it.";
    usual.disabled = state.busy || rows.every(function (r) { return r.value === r.usual; });
    usual.addEventListener("click", function () { call("reset_first_person"); });
    all.appendChild(usual);
  }

  // ---- Settings, Sound and Controls: more of the game's own Options.ini
  var SIZE_WORDS = { 0: "Off", 5: "Small", 8: "Medium", 12: "Large", 16: "Very large" };

  function drawOptions(o) {
    var sound = $("sound"), controls = $("controls"), mark = JSON.stringify([o, state.busy]);
    if (sliding || mark === optionsDrawn) return;
    optionsDrawn = mark;
    sound.innerHTML = "";
    controls.innerHTML = "";
    $("sound-none").hidden = !!o;
    $("controls-none").hidden = !!o;
    if (!o) return;
    var set = function (what) { return function (value) { call("set_option", what, value); }; };
    var level = function (list, what, name, note, unit) { list.appendChild(levelRow(name, note, o[what], o.ranges[what], unit, set(what))); };
    var flip = function (what, name, note, locked) { controls.appendChild(flipRow(!!o[what], !!locked, name, note, "", set(what))); };
    var sized = function (what, name, note) {
      var options = o.sizes.map(function (n) { return [n, SIZE_WORDS[n] || "Size " + n]; });
      if (o.sizes.indexOf(o[what]) < 0) options.push([o[what], "Size " + o[what], true]);
      controls.appendChild(pickRow(name, note, "", dropdown(name, options, o[what], false, set(what)), false));
    };
    level(sound, "music", "Music", "The soundtrack in the menus and in a match.", "");
    level(sound, "sounds", "Sound effects", "Clicks, alarms and other sounds that do not come from a place on the map.", "");
    level(sound, "sounds3d", "Battle sounds", "Guns, engines and explosions on the map.", "");
    level(sound, "voices", "Voices", "Unit replies and the announcer.", "");
    level(sound, "menu_battle", "Battle in the main menu", "How loud the battle behind the main menu is, on top of Battle sounds. The menu\u2019s music and clicks stay.", "%");
    level(sound, "money", "Money sound", "The ticking when money comes in or goes out. 0 is silent.", "");

    controls.appendChild(headRow("Mouse"));
    flip("right_click", "Right click gives orders", "Left click selects, right click moves and attacks. Off is the classic way: left click does both.");
    flip("right_drag", "Hold right button to scroll", "Drag with the right button held to move the camera. Only with right-click orders.", !o.right_click);
    flip("double_click", "Double click to attack-move", "A double click on the ground sends the selected units there, fighting on the way.");
    flip("keep_mouse", "Keep the mouse inside the game", "During a match the pointer cannot leave the game\u2019s screen.");
    controls.appendChild(headRow("Scrolling"));
    level(controls, "scroll", "Scroll speed", "How fast the camera moves with the arrow keys and at the screen edge.", "%");
    flip("scroll_limit", "Zoom-out limit while scrolling", "Over low ground the camera comes down at once, so it is never higher than your zoom-out height. Off: it stays level and comes down when you stop scrolling.");
    flip("edge_scroll", "Scroll at the screen edge", "The camera moves when the pointer touches the edge of the screen.");
    flip("anchor", "Show the scroll anchor", "A mark where a right-button drag started.");
    flip("anchor_moves", "Anchor follows the mouse", "The mark moves along while you drag.");
    controls.appendChild(headRow("Units"));
    flip("retaliate", "Units fight back together", "When one of your units is attacked, idle units near it join in.");
    controls.appendChild(headRow("On screen"));
    sized("fps", "FPS counter", "The frames-per-second number.");
    sized("clock", "Clock", "Your PC\u2019s time of day.");
    sized("timer", "Match timer", "How long the match has run.");
    flip("money_rate", "Money per minute", "The game\u2019s own income readout beside your money.");
    controls.appendChild(headRow("Files"));
    level(controls, "shot_quality", "Screenshot quality", "For the .jpg screenshots. Higher is sharper and larger.", "");
    flip("keep_replays", "Keep every replay", "Each match\u2019s replay is copied to ArchivedReplays with its date. Off keeps the last one only.");
  }

  // options: [value, words, shown but not pickable]
  function dropdown(label, options, current, locked, onchange) {
    var s = el("select");
    s.setAttribute("aria-label", label);
    s.disabled = !!locked || state.busy;
    options.forEach(function (o, i) {
      var opt = el("option", "", o[1]);
      opt.value = String(i);
      opt.disabled = !!o[2];
      opt.selected = String(o[0]) === String(current);
      s.appendChild(opt);
    });
    s.addEventListener("change", function () { onchange(options[Number(s.value)][0]); });
    return s;
  }

  function buttons(label, options, current, onchange) {
    var box = el("span", "choice inline");
    box.setAttribute("role", "radiogroup");
    box.setAttribute("aria-label", label);
    options.forEach(function (o) {
      var btn = el("button", "", o[1]);
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", o[0] === current ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { onchange(o[0]); });
      box.appendChild(btn);
    });
    return box;
  }

  var DETAIL_NOTES = {
    Low: "Low: 500 particles, half-size textures; shadows, clouds, ground lighting and soft shoreline off.",
    Medium: "Medium: 1500 particles, everything on but 3D shadows.",
    High: "High: 3000 particles, everything on.",
    VeryHigh: "Very high: 5000 particles, everything on.",
    Custom: "Custom: you set each row below yourself."
  };
  var GRAPHICS_ROWS = [      // [what, name, note]; a what without a switch in the state is a dropdown or a head
    ["shadows3d", "3D shadows", "Real shadows from units and buildings. The most costly row here."],
    ["shadows_flat", "Flat shadows", "Simple dark patches under units. Cheap."],
    ["clouds", "Cloud shadows", "Cloud shadows that drift over the ground."],
    ["ground_light", "Ground lighting", "Light and shade painted on the terrain."],
    ["soft_shore", "Soft shoreline", "Water fades into the shore instead of ending in a hard line."],
    ["trees", "Trees", "Draws the trees on the map."],
    ["animations", "Extra animations", "Small extra movements on units and scenery."],
    ["heat", "Heat haze", "The shimmer over fire and jet exhaust. Can cost FPS in big fights."],
    ["auto_particles", "Fewer particles when FPS drops", "The game thins smoke and sparks by itself when the frame rate falls."],
    ["outlines", "Outline units behind buildings", "Shows the outline of a unit that a building hides."],
    ["particles"], ["textures"], ["#water"],
    ["water_ra3", "RA3-style water", "Vanguard\u2019s new water look. Its tint needs Soft shoreline."],
    ["water_live", "Moving water", "Waves that move."],
    ["water_clear", "Clearer water", "See through the water to the ground below. Has no effect while RA3-style water is on."],
    ["ground", "Remastered ground", "Vanguard\u2019s reworked ground look."],
    ["soft_fog", "Soft fog of war", "The edge of the fog fades smoothly instead of in steps."],
    ["fx_light", "Bigger explosion light", "Explosions light up more of the ground around them."],
    ["governor", "Lower effects when FPS is low", "The game turns its new looks down by itself when the frame rate falls. It never changes your saved settings."]
  ];

  function drawGraphics(g) {
    $("graphics-box").hidden = !g;
    $("graphics-none").hidden = !!g;
    if (!g) return;
    var list = $("graphics");
    list.innerHTML = "";
    var set = function (what) { return function (value) { call("set_graphics", what, value); }; };
    var custom = g.detail === "Custom";
    var locked = function (what) { return !custom && g.custom_only.indexOf(what) >= 0; };
    var lockTag = function (what) { return locked(what) ? "Pick Custom to change" : ""; };
    var withNow = function (options, current) {       // a value in the file that is not one of the choices stays visible
      var known = options.some(function (o) { return String(o[0]) === String(current); });
      return known ? options : [[current, "now " + current, true]].concat(options);
    };

    list.appendChild(el("li", "head", "Screen"));
    var sizes = g.sizes.map(function (s) { return [s.join(" "), s[0] + " x " + s[1]]; });
    if (!g.size) sizes.unshift(["", "Monitor\u2019s own size", true]);
    var badSize = g.display_mode === "fullscreen" && !g.fullscreen_ok;
    var sizeRow = pickRow("Screen size", badSize ? "Your monitor does not have this size. Pick one from the list."
      : "The size the game draws at. Smaller is faster and less sharp.", "",
      dropdown("Screen size", sizes, g.size ? g.size.join(" ") : "", false,
        function (v) { call("set_graphics", "size", v.split(" ").map(Number)); }));
    if (badSize) sizeRow.className += " warn";
    list.appendChild(sizeRow);
    list.appendChild(pickRow("Window", "Borderless fills the screen and lets you switch to other windows quickly.", "",
      buttons("Window", [["borderless", "Borderless"], ["window", "Window"], ["fullscreen", "Fullscreen"]], g.display_mode,
        function (v) { call("set_display_mode", v); })));
    list.appendChild(pickRow("Max FPS", "The most pictures a second the game draws. Lower keeps the laptop cooler. Screen is your monitor\u2019s own rate.", "",
      buttons("Max FPS", g.max_fps_choices.map(function (n) { return [n, n ? String(n) : "Screen"]; }), g.max_fps,
        function (v) { call("set_max_fps", Number(v)); })));
    list.appendChild(flipRow(g.cool_card.on, !g.cool_card.found, "Cool card", "Holds the graphics card at 1300 MHz while you play: a much cooler laptop. "
      + "Windows asks for permission the first time only.", g.cool_card.found ? "" : "NVIDIA cards only", function (on) { call("set_cool_card", on); }));
    var ran = g.renderer === "native" ? g.renderer_ran : ["", ""];
    list.appendChild(pickRow("New renderer", "Vanguard\u2019s new way of drawing the game. Go back to Classic if something looks wrong."
      + (ran[0] === "native" ? " Your last game ran on Native." : ran[0] ? " Your last game fell back to Classic: " + ran[1] + "." : ""), "",
      buttons("New renderer", [["classic", "Classic"], ["native", "Native"]], g.renderer, set("renderer"))));
    list.appendChild(pickRow("Smooth edges", "Smooths the jagged edges of units and buildings. Higher costs more FPS.", "",
      dropdown("Smooth edges", [[0, "Off"], [2, "2x"], [4, "4x"], [8, "8x"]], g.smooth, false, set("smooth"))));

    list.appendChild(el("li", "head", "Detail"));
    var details = [["Low", "Low"], ["Medium", "Medium"], ["High", "High"], ["VeryHigh", "Very high"], ["Custom", "Custom"]];
    if (!g.detail) details.unshift(["", "Game\u2019s pick", true]);
    list.appendChild(pickRow("Detail", DETAIL_NOTES[g.detail] || "The game picks for your PC until you choose.", "",
      dropdown("Detail", details, g.detail || "", false, set("detail"))));

    GRAPHICS_ROWS.forEach(function (r) {
      var what = r[0];
      if (what === "#water") list.appendChild(el("li", "head", "Water and ground"));
      else if (what === "particles")
        list.appendChild(pickRow("Particles", "The most smoke, fire and spark pieces at once. Lower is faster in big fights.", lockTag(what),
          dropdown("Particles", withNow(g.choices.particles.map(function (n) { return [n, String(n)]; }), g.particles),
            g.particles, locked(what), set(what)), locked(what)));
      else if (what === "textures")
        list.appendChild(pickRow("Textures", "How sharp the pictures on units and ground are. Lower saves memory.", lockTag(what),
          dropdown("Textures", [[0, "Full"], [1, "Half"], [2, "Quarter"]], g.textures, locked(what), set(what)), locked(what)));
      else list.appendChild(flipRow(!!g[what], locked(what), r[1], r[2], lockTag(what), set(what)));
    });

    list.appendChild(el("li", "head", "Speed and extras"));
    var noUp = g.upscaler === "off", upTag = noUp ? "Pick an upscaler first" : "";
    list.appendChild(pickRow("Upscaler",
      (g.upscaler_asked ? "Off (this build cannot run " + g.upscaler_asked + "). " : "")
        + "Draws the 3D world smaller and stretches it: more FPS, a softer picture. The bars and text stay sharp.", "",
      buttons("Upscaler", [["off", "Off"], ["bilinear", "Simple"], ["fsr1", "FSR"]], g.upscaler, set("upscaler"))));
    var levelWords = { native: "Full size", quality: "Quality", balanced: "Balanced", performance: "Performance", ultra: "Fastest" };
    var levelPercent = { native: 100, quality: 67, balanced: 59, performance: 50, ultra: 33 };
    var levels = g.choices.upscale_level.map(function (l) { return [l, (levelWords[l] || l) + " (" + levelPercent[l] + " %)"]; });
    if (g.upscale_level === "custom") levels.unshift(["custom", "Custom (" + g.upscale_percent + " %)", true]);
    list.appendChild(pickRow("Upscale level", "How small the world is drawn, per side, before it is stretched. Smaller is faster and softer.", upTag,
      dropdown("Upscale level", levels, g.upscale_level, noUp, set("upscale_level")), noUp));
    list.appendChild(pickRow("Upscale sharpness", "Sharpens the stretched picture. Too much looks grainy.", upTag,
      dropdown("Upscale sharpness", withNow(g.choices.sharpness.map(function (n) { return [n, String(n)]; }), g.sharpness),
        g.sharpness, noUp, set("sharpness")), noUp));
    var classic = g.renderer === "classic";
    list.appendChild(flipRow(g.shadow_map, classic, "Sun shadow map", "A newer kind of shadow from the sun. Needs a game restart.",
      classic ? "New renderer only" : "", set("shadow_map")));
    var noLeaf = classic || g.smooth === 0;
    list.appendChild(flipRow(g.leaf_edges, noLeaf, "Smooth leaf and fence edges", "Softens the cut-out edges of leaves, fences and wires.",
      noLeaf ? "New renderer and Smooth edges 2x or more" : "", set("leaf_edges")));

    var words = g.route.split(/\s+/), route = "";
    if (g.route === "dxvk vulkan-ok") route = "Graphics route: DXVK (Vulkan works)";
    else if (words[0] === "compat") route = "Graphics route: safe mode";
    else if (g.route) route = "Graphics route: " + g.route;
    $("graphics-route").textContent = route;
    $("graphics-route").hidden = !route;
  }

  // Every draw rebuilds the lists, which would drop the keyboard's place. Remember it as "the n-th control inside the
  // nearest part with an id" and put it back afterwards.
  var CONTROLS = "button, select, input";

  function focusMark() {
    var at = document.activeElement, home = at;
    if (!at || at === document.body || !at.matches(CONTROLS)) return null;
    if (at.id) return { id: at.id };
    while (home && !home.id) home = home.parentElement;
    if (!home) return null;
    return { home: home.id, n: Array.prototype.indexOf.call(home.querySelectorAll(CONTROLS), at) };
  }

  function focusBack(mark) {
    if (!mark || (document.activeElement && document.activeElement !== document.body
                  && document.body.contains(document.activeElement))) return;
    var home = $(mark.id || mark.home);
    var to = mark.id ? home : home && home.querySelectorAll(CONTROLS)[mark.n];
    if (to && !to.disabled) to.focus({ preventScroll: true });
  }

  function draw(next) {
    var mark = focusMark();
    drawAll(next);
    focusBack(mark);
  }

  function drawAll(next) {
    state = next;
    var b = state.build || {};
    $("build").innerHTML = "";
    if (b.commit) {
      $("build").appendChild(el("span", "lead", "Our build "));
      $("build").appendChild(el("b", "", b.commit.slice(0, 7)));
      if (b.ref) $("build").appendChild(el("span", "from", " from " + b.ref));   // left out in a window with no room for it
      $("build").title = "Our build " + b.commit.slice(0, 7) + (b.ref ? " from " + b.ref : "");
    } else {
      $("build").textContent = "Our build is not staged";
    }

    $("message").hidden = !state.message;
    $("message-text").textContent = state.message || "";

    var mods = $("mods"), ours = $("mods-ours"), anyOurs = false;
    mods.innerHTML = "";
    ours.innerHTML = "";
    var addonsOn = (state.addons || []).filter(function (a) { return a.on; }).length;
    state.mods.forEach(function (m) {
      anyOurs = anyOurs || !!m.ours;
      var li = el("li"), btn = el("button"), thumb = el("i", "thumb"), words = el("span", "", m.name);
      thumb.setAttribute("data-mod", m.name);
      words.appendChild(el("small", "", m.name === state.zero_hour ? "No mod"
        : m.ours ? addonsOn + (addonsOn === 1 ? " add-on on" : " add-ons on") : "Mod"));
      btn.appendChild(thumb);
      btn.appendChild(words);
      wantPicture(m.name);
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
    var mine = ((state.played && state.played.mods) || []).filter(function (m) { return m.mod === state.mod; })[0];
    $("mod-played").hidden = !mine;
    if (mine) {
      $("mod-played").textContent = (mine.week ? "Played " + hours(mine.week) + " in the last 7 days, " + hours(mine.total) + " in all"
        : "Played " + hours(mine.total) + " in all, none in the last 7 days")
        + " (" + mine.sessions + (mine.sessions === 1 ? " session)." : " sessions).");
      $("mod-played").title = "Counted from Play in Field Desk until the game closes, since 25 Dec 2026.";
    }
    $("mod-name").textContent = state.mod;
    $("mod-facts").textContent = plain
      ? "The game as Vanguard ships it, with no mod."
      : d.archives
        ? (state.is_chaos ? "With your " + addonsOn + (addonsOn === 1 ? " add-on. " : " add-ons. ") : "")
          + d.archives + (d.archives === 1 ? " archive, " : " archives, ") + size(d.bytes) + ", built " + day(d.built) + "."
        : "No archives in this folder yet.";
    showPictures();
    $("open-mod").disabled = plain;

    $("pending").hidden = !state.pending || state.busy;
    var apply = $("apply");
    apply.className = "apply" + (state.busy ? " busy" : state.pending ? " ready" : "");
    apply.querySelector(".label").textContent = state.busy ? "Building..." : "Build";
    window.setIcon(apply.querySelector(".ic"), state.busy ? "wait" : "hammer");
    apply.disabled = state.busy || !state.pending;            // nothing to build: Play is the button
    apply.hidden = !state.is_chaos;
    $("again").hidden = state.pending || state.busy;          // the same build once more, e.g. after an add-on's files changed
    $("again").disabled = state.busy;

    var addons = $("addons");
    var anyPicture = state.addons.some(function (a) { return a.picture; });
    var held = document.activeElement && document.activeElement.getAttribute("data-addon");   // the list is redrawn
    addons.innerHTML = "";
    // the pick-one groups first, each under its own line, then everything that goes together
    (state.groups || []).concat([""]).forEach(function (group) {
      var members = state.addons.filter(function (a) { return (a.group || "") === group; });
      if (!members.length) return;
      if (PICKERS[group]) {                         // one of a few, as cards
        addons.appendChild(el("li", "head", group));
        addons.appendChild(pickerRow(group, members));
        return;
      }
      addons.appendChild(el("li", "head", group ? group + ": one at a time" : "On together"));
      members.forEach(function (a) {
        var row = switchRow(a.on, (!a.ready || a.needs_build) && !a.on, a.name, a.note,
          !a.ready ? "not installed" : a.needs_build ? "needs a newer game build" : "",
          function (on) { call("toggle_addon", a.name, on); });
        if (anyPicture) { row.classList.add("pic"); row.insertBefore(addonThumb(a), row.children[1]); }
        addons.appendChild(row);
      });
    });

    if (held) Array.prototype.forEach.call(addons.querySelectorAll("button.shot, button.card"), function (b) {
      if (b.getAttribute("data-addon") === held) b.focus();
    });

    // While a build runs: the step in plain words, a bar, and the builder's own lines behind "Show details".
    // After it: the lines stay open, so a "Stopped: ..." is never hidden.
    var log = $("log"), pr = state.busy ? (state.progress || { what: "Starting", done: 0, total: null }) : null;
    var part = pr && pr.total ? Math.max(0.03, Math.min(1, pr.done / pr.total)) : null;
    $("building").hidden = !pr;
    $("bar-meter").hidden = !pr;
    if (pr) {
      $("build-step").textContent = pr.what;
      $("build-count").textContent = pr.total ? "Step " + Math.min(pr.done + 1, pr.total) + " of " + pr.total : "";
      [$("build-meter"), $("bar-meter")].forEach(function (m) {
        m.classList.toggle("unknown", part === null);
        m.firstElementChild.style.width = part === null ? "" : Math.round(part * 100) + "%";
      });
      if (part === null) $("build-meter").removeAttribute("aria-valuenow");
      else $("build-meter").setAttribute("aria-valuenow", String(Math.round(part * 100)));
      $("build-meter").setAttribute("aria-valuetext", pr.what);
    }
    $("log-toggle").querySelector(".label").textContent = showLog ? "Hide details" : "Show details";
    window.setIcon($("log-toggle").querySelector(".ic"), showLog ? "up" : "down");
    $("log-toggle").setAttribute("aria-expanded", showLog ? "true" : "false");
    log.hidden = !(state.log && state.log.length) || (state.busy && !showLog);
    log.textContent = (state.log || []).join("\n");
    if (state.busy) log.scrollTop = log.scrollHeight;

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
      var patch = flipRow(p.on, p.required || p.missing, p.label, p.label !== p.file ? p.file : "",
        p.required ? "required" : p.missing ? "not in this copy" : "",
        function (on) { call("set_patch", p.file, on); }, PATCH_ICON);
      patch.classList.toggle("fixed", !!p.required);            // What you use: a row nobody can change
      patches.appendChild(patch);
    });
    var fixes = $("engine-fixes");
    fixes.innerHTML = "";
    (state.engine_fixes || []).forEach(function (f) {
      var fix = flipRow(f.on, true, f.name, f.note, "required", function () {}, PATCH_ICON);
      fix.classList.add("fixed");
      fixes.appendChild(fix);
    });

    var h = state.hud || { icons: false, bar: "old", picture: false };
    var hud = $("hud");
    hud.innerHTML = "";
    hud.appendChild(flipRow(h.icons, false, "Pictures instead of words",
      "Income, power, cash and XP wear a small picture, and the figures sit in the middle of their boxes.", "",
      function (on) { call("set_hud", "icons", on); }));
    hud.appendChild(flipRow(!!h.theme, false, "Faction colours",
      "The bar wears your faction's colour (USA blue, China red, GLA green), and the row ends with the crest, your general's badge and name.", "",
      function (on) { call("set_hud", "theme", on); }));
    var bar = $("hud-bar");
    bar.innerHTML = "";
    rowHead(bar, "Power bar");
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
    showPath("picture-path", (state.paths || {}).picture, "picture");
    $("picture-choose").disabled = state.busy;
    $("picture-remove").disabled = state.busy || !h.picture;
    PICTURE_SIDES.forEach(function (side) {
      var own = (state.side_pictures || {})[side] || { on: false, path: "" };
      $("picture-state-" + side).textContent = own.on ? "chosen" : h.picture ? "the one above" : "none";
      showPath("picture-path-" + side, own.path, "picture-" + side);
      $("picture-choose-" + side).disabled = state.busy;
      $("picture-remove-" + side).disabled = state.busy || !own.on;
    });
    var lg = state.logo || { look: "default", place: "corner" };
    var logos = $("logos");
    logos.innerHTML = "";
    logos.appendChild(withPicture(pickRow("Faction logo",
      "The USA, China and GLA logo in the box at the right end of the bar, on the corner badge and beside your general\u2019s name. Default is the game\u2019s own.", "",
      buttons("Faction logo", [["default", "Default"], ["flat", "New, flat"], ["metal", "New, metal"]], lg.look,
        function (v) { call("set_logo_look", v); })), "Faction logo", "The two new sets: USA, China and GLA"));
    logos.appendChild(withPicture(pickRow("General icon",
      "Your general\u2019s badge at the right end of the money row, and on the score screen after a match. Default is the game\u2019s own.", "",
      buttons("General icon", [["default", "Default"], ["flat", "New, flat"], ["metal", "New, metal"]], state.general_look || "default",
        function (v) { call("set_general_look", v); })), "General icon", "The two new sets, four generals a side"));
    logos.appendChild(withPicture(pickRow("Challenge medals",
      "The generals\u2019 round medals on the map of the Generals Challenge menu. Default is the game\u2019s own.", "",
      buttons("Challenge medals", [["default", "Default"], ["flat", "New, flat"], ["metal", "New, metal"]], state.medal_look || "default",
        function (v) { call("set_medal_look", v); })), "Challenge medals", "Each medal: plain, under the mouse, picked"));
    logos.appendChild(withPicture(pickRow("General portrait",
      "The generals\u2019 photos on the loading screen, in the Generals Challenge menu, on its versus screen and after a win or a loss. Default is the game\u2019s own.", "",
      buttons("General portrait", [["default", "Default"], ["hd", "HD photo"], ["anime", "Anime"]], state.portrait_look || "default",
        function (v) { call("set_portrait_look", v); })), "General portrait", "Default, HD photo and anime"));
    logos.appendChild(withPicture(flipRow(state.both_generals === true, false, "Both generals at the end",
      "After a Generals Challenge match your own general stands beside the enemy on the win and lose screen, the winner in a gold frame. Off: the enemy alone, as the game made it.", "",
      function (on) { call("set_both_generals", on); }), "Both generals at the end", "After a win and after a loss"));
    logos.appendChild(withPicture(pickRow("Skirmish medals",
      "Twelve medals with bronze, silver and gold in the Skirmish menu, for superweapons fired, wins with each side, things built and things destroyed. They count in missions too. Default is the game\u2019s own Battle Honors.", "",
      buttons("Skirmish medals", [["default", "Default"], ["flat", "New, flat"], ["metal", "New, metal"]], state.honor_look || "default",
        function (v) { call("set_honor_look", v); })), "Skirmish medals", "The twelve medals: bronze, silver and gold"));
    var anyPicture = h.picture || PICTURE_SIDES.some(function (s) { return ((state.side_pictures || {})[s] || {}).on; });
    logos = $("picture-logo");
    logos.innerHTML = "";
    logos.appendChild(pickRow("Logo with your picture",
      "Where the logo goes while your picture has its box: a small badge on the corner, or the big logo behind the picture. Behind shows only where the picture is see-through.",
      anyPicture ? "" : "needs a picture",
      buttons("Logo with your picture", [["corner", "Corner badge"], ["behind", "Behind the picture"], ["off", "No logo"]], lg.place,
        function (v) { call("set_picture_logo", v); })));

    var rings = $("rings");
    rings.innerHTML = "";
    rings.appendChild(flipRow(state.rings !== false, false, "Range rings",
      "Rings when you select a defense or place one. Holding Caps Lock shows all your defenses either way.", "",
      function (on) { call("set_rings", on); }));
    var rl = state.ring_look || { look: "Classic", choices: ["Classic", "Lite", "Busy"], ready: false };
    var ringRow = pickRow("Ring look",
      "How your own range rings are drawn: Classic is the plain line, Lite and Busy have their own look for USA, China and GLA. A to I are the nine tactical looks. Point at a look to see its picture. Enemy rings and strike rings stay Classic."
        + (rl.ready ? "" : " The pictures for the looks are not in your game folder yet, so the game draws Classic."), "",
      buttons("Ring look", rl.choices.map(function (c) { return [c, (rl.names || {})[c] || c]; }), rl.look, function (v) { call("set_ring_look", v); }));
    ringRow.classList.add("many");
    var lookKey = function (c) { return "ring look: " + c.toLowerCase(); };
    var hasLook = function (c) { return (state.setting_pictures || []).indexOf(lookKey(c)) >= 0; };
    if (rl.choices.some(hasLook)) {                    // a picture of the look: yours, or the one under the mouse
      var lookView = el("span", "lookview"), lookShot = el("button", "shot"), lookCap = el("span", "cap"), lookShown = null;
      lookShot.type = "button";
      lookShot.title = "See the picture";
      var showLook = function (c) {
        var nm = (rl.names || {})[c] || c;
        lookShown = c;
        lookShot.style.backgroundImage = "";
        lookShot.classList.remove("got");
        lookShot.disabled = !hasLook(c);
        lookShot.setAttribute("aria-label", "Picture of the ring look " + nm);
        lookCap.textContent = nm + (c === rl.look ? " (your look)" : "") + (hasLook(c) ? "" : ": no picture of it yet");
        if (hasLook(c)) askPicture("setting_picture", lookKey(c), true, function (uri) {
          if (lookShown === c && uri) { lookShot.style.backgroundImage = "url(" + JSON.stringify(uri) + ")"; lookShot.classList.add("got"); }
        });
      };
      lookShot.addEventListener("click", function () { openPicture("Ring look: " + ((rl.names || {})[lookShown] || lookShown), "", "setting_picture", lookKey(lookShown)); });
      var lookBox = ringRow.querySelector(".choice");
      [].forEach.call(lookBox.children, function (btn, i) {
        btn.addEventListener("mouseenter", function () { showLook(rl.choices[i]); });
        btn.addEventListener("focus", function () { showLook(rl.choices[i]); });
      });
      lookBox.addEventListener("mouseleave", function () { showLook(rl.look); });
      lookView.appendChild(lookShot);
      lookView.appendChild(lookCap);
      ringRow.querySelector(".ctl").appendChild(lookView);
      showLook(rl.look);
    }
    rings.appendChild(ringRow);
    rings.appendChild(withPicture(flipRow(state.aim_circles !== false, false, "Aim circles",
      "The circle under the mouse while you aim Guard, a power or an area weapon moves, closes in and flashes on the click, and selected guards show the spot they hold. Off gives the game\u2019s plain circle.", "",
      function (on) { call("set_aim_circles", on); }), "Aim circles", "Six shots from a loaded game: gold is Guard, the other colours are powers"));
    var ul = state.unit_lines || { builders: true, air: "selected", orders: true };
    rings.appendChild(withPicture(flipRow(ul.builders !== false, false, "Builder lines",
      "Dashes in your colour run from each of your builders to the site it is on its way to, with nothing selected. They go when it starts building.", "",
      function (on) { call("set_unit_line", "builders", on); }), "Builder lines", "From a loaded game"));
    rings.appendChild(withPicture(pickRow("Aircraft lines",
      "A thin line straight down from an aircraft, with a mark on the ground, so you see which spot it is over. Selected: the ones you selected and the one under the mouse. All: every aircraft you can see, in its owner\u2019s colour.", "",
      buttons("Aircraft lines", [["off", "Off"], ["selected", "Selected"], ["all", "All"]], ul.air || "selected",
        function (v) { call("set_unit_line", "air", v); })), "Aircraft lines", "From a loaded game"));
    rings.appendChild(withPicture(pickRow("Aircraft mark",
      "The shape on the ground under an aircraft. Arrow: points where the aircraft is heading. Scope: a broken ring that turns slowly, with a cross. Brackets: a locked square. Ring: a plain circle. All but Ring have a height scale on the line.", "",
      buttons("Aircraft mark", [["arrow", "Arrow"], ["scope", "Scope"], ["brackets", "Brackets"], ["ring", "Ring"]], ul.air_look || "arrow",
        function (v) { call("set_unit_line", "air_look", v); }), ul.air === "off"), "Aircraft mark", "Arrow, scope, brackets and ring, from a loaded game"));
    rings.appendChild(withPicture(flipRow(ul.orders !== false, false, "Order lines",
      "Dashes along the ground from your selected units to where they go. Green is move, orange attack-move, red attack, gold guard, blue get in, dock or repair.", "",
      function (on) { call("set_unit_line", "orders", on); }), "Order lines", "From a loaded game"));
    var k = state.strikes || { on: true, seconds: 60, choices: [] };
    rings = $("warnings");
    rings.innerHTML = "";
    rings.appendChild(flipRow(k.on, false, "Strike warnings",
      "A box and a siren before an enemy superweapon is ready, and a red ring where an enemy power lands.", "",
      function (on) { call("set_strikes", "on", on); }));
    rings.appendChild(flipRow(k.attacks !== false, false, "Attack alerts",
      "Every fight over your things is told, also a second one elsewhere, with an arrow on the screen's edge. Space twice goes to the fight before.", "",
      function (on) { call("set_strikes", "attacks", on); }));
    var early = $("strike-seconds");
    early.innerHTML = "";
    rowHead(early, "Early warning");
    k.choices.forEach(function (s) {
      var btn = el("button", "", s + " s");
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", k.seconds === s ? "true" : "false");
      btn.disabled = state.busy || !k.on;
      btn.addEventListener("click", function () { call("set_strikes", "seconds", s); });
      early.appendChild(btn);
    });
    var subs = $("subtitles");
    subs.innerHTML = "";
    subs.appendChild(flipRow(state.subtitles === true, false, "Mission subtitles",
      "What the voices in a mission say, written at the bottom of the screen. Only for lines the game has the words for.", "",
      function (on) { call("set_subtitles", on); }));
    subs.appendChild(flipRow(state.subtitles === true && state.subtitles_eva === true, state.subtitles !== true, "EVA\u2019s words too",
      "Her everyday calls as well: unit lost, low power, building under attack. In every match, not only missions.", "",
      function (on) { call("set_subtitles_eva", on); }));
    subs.appendChild(flipRow(state.subtitle_box !== false, false, "Subtitle box",
      "The typed mission captions and the spoken lines sit on a dark plate with a coloured bar and a small tag that says who speaks: TRANSMISSION, RADIO or EVA. Off: the bare words, as before.", "",
      function (on) { call("set_subtitle_box", on); }));
    subs.appendChild(withPicture(pickRow("Build tabs",
      "The four tabs over the commands: buildings, soldiers, vehicles and aircraft from anywhere, without selecting the factory or the builder. The gold number is how many are being made.", "",
      buttons("Build tabs", [["symbols", "Symbols"], ["words", "Words"]], state.build_tabs || "symbols",
        function (v) { call("set_build_tabs", v); })), "Build tabs", "With symbols, and with words"));
    subs.appendChild(withPicture(pickRow("Selected units",
      "The box at the bottom right when you select different kinds of units together. Every unit: a small picture for each one with its health, in pages; click keeps one, Ctrl+click its kind, Shift+click takes it out. Each kind: one picture a kind with its count. Off: the first unit only, as the game made it.", "",
      buttons("Selected units", [["units", "Every unit"], ["kinds", "Each kind"], ["off", "Off"]], state.selection_box || "units",
        function (v) { call("set_selection_box", v); })), "Selected units", "Every unit, and each kind"));
    subs = $("cards");
    subs.innerHTML = "";
    subs.appendChild(withPicture(flipRow(state.tooltip_card !== false, false, "Tooltip cards",
      "The tooltip of a unit or a building you can build is a card: bars for armour, attack, range and speed (each against the best of the open build menu, the best one wears a crown), and GND / AIR badges for what it can hit. Off gives the lines of text.", "",
      function (on) { call("set_tooltip_card", on); }), "Tooltip cards", "A drawing on a screenshot, with sample numbers"));
    subs = $("card-girl");
    subs.innerHTML = "";
    subs.appendChild(flipRow(state.tooltip_girl !== false, false, "Her comment on the card",
      "Your faction girl says one line about the unit at the foot of its tooltip card, with her explaining face: what it is best at among the buttons shown, and what it cannot hit. Needs Tooltip cards and the faction girls on.", "",
      function (on) { call("set_tooltip_girl", on); }));
    drawEffects();
    drawPerson();
    var sv = state.salvage || { on: false, cost: 4000, seconds: 60 };
    subs = $("salvage");
    subs.innerHTML = "";
    subs.appendChild(flipRow(sv.on === true, false, "Full Salvage upgrade",
      "A new upgrade on the GLA Black Market ($" + sv.cost + ", " + sv.seconds + " s): every vehicle that can use salvage gets its full salvage level at once, and so do the ones you build or capture later. For matches against the computer.", "",
      function (on) { call("set_salvage", on); }));
    subs.appendChild(flipRow(state.supply_warn !== false, false, "Low supply warning",
      "A line and a radar ping when a supply pile next to one of your supply centres has $3,000 or less left, and again when it has run out. So you can move on before the money stops. It only watches; nothing in the match changes.", "",
      function (on) { call("set_supply_warn", on); }));
    var cs = state.card_size || { size: "compact", choices: ["large", "tight", "compact", "small"] };
    var sizes = $("card-size");
    sizes.innerHTML = "";
    rowHead(sizes, "Tooltip card size");
    [["large", "Large", "The first card: the most room around everything, GND / AIR on a row of their own."],
     ["tight", "Tight", "As wide as Large and the same letters, with less room: a thinner header with GND / AIR in it, closer rows, the description as one paragraph."],
     ["compact", "Compact", "Tight, and narrower: the four bars stand in two pairs."],
     ["small", "Small", "Compact, with smaller letters."]
    ].forEach(function (c) {
      if (cs.choices.indexOf(c[0]) < 0) return;
      var btn = el("button", "", c[1]);
      btn.type = "button";
      btn.title = c[2];
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", cs.size === c[0] ? "true" : "false");
      btn.disabled = state.busy || state.tooltip_card === false;
      btn.addEventListener("click", function () { call("set_card_size", c[0]); });
      sizes.appendChild(btn);
    });
    var gd = state.guard || { mode: "plain", choices: ["plain", "close", "hold"] };
    var guard = $("guard-mode");
    guard.innerHTML = "";
    rowHead(guard, "Guard orders");
    [["plain", "As the mod made it", "The Guard button chases what comes near, as always. Ctrl+G still gives Guard Close."],
     ["close", "Never chase", "The Guard button gives Guard Close: your units fight inside their guard area and never run after an enemy that leaves it."],
     ["hold", "Never chase, never move", "As Never chase, and a guarding unit stays on its spot: it fires at what its gun reaches from there and lets the rest be. Not in LAN or online matches."]
    ].forEach(function (c) {
      if (gd.choices.indexOf(c[0]) < 0) return;
      var btn = el("button", "", c[1]);
      btn.type = "button";
      btn.title = c[2];
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", gd.mode === c[0] ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { call("set_guard", c[0]); });
      guard.appendChild(btn);
    });
    var sceneSkip = $("scene-skip");
    sceneSkip.innerHTML = "";
    sceneSkip.appendChild(flipRow(state.scene_skip !== false, false, "Skip scenes with Space",
      "While a mission plays a scene with the black bars, press Space: it runs to its end in a few seconds and you get the controls back. Nothing of the mission is left out. Films still end with Esc.", "",
      function (on) { call("set_scene_skip", on); }));
    var au = state.auto_save || { minutes: 5, choices: [0, 3, 5, 10] };
    sceneSkip.appendChild(pickRow("Automatic saves",
      "The game saves itself while you play, so after a loss or a crash you go back a few minutes. It keeps the last three, called Auto-save in the Load list, and never touches your own saves. Not in LAN or online matches.", "",
      buttons("Automatic saves", au.choices.map(function (c) { return [c, c === 0 ? "Off" : c + " min"]; }), au.minutes,
        function (v) { call("set_auto_save", v); })));
    sceneSkip.appendChild(flipRow(state.quick_save !== false, false, "Quick save and quick load",
      "Ctrl+S saves the match at once, without the menu. Ctrl+L goes back to that save: the first press asks, the second one loads. It is one slot of its own, called Quick save in the Load list, and never touches your own saves. Both keys can be changed on the Keys page. Off: the two keys do nothing. Not in LAN or online matches.", "",
      function (on) { call("set_quick_save", on); }));
    var escort = $("escort");
    escort.innerHTML = "";
    escort.appendChild(flipRow(state.escort !== false, false, "Escorts keep up",
      "Units you order to guard a moving unit drive beside it, at its speed, and still fight what comes near. Off: they drive to where it was, stop, and set off again. Not for jets, and not in LAN or online matches.", "",
      function (on) { call("set_escort", on); }));
    var captureBar = $("capture-bar");
    captureBar.innerHTML = "";
    captureBar.appendChild(flipRow(state.capture_bar !== false, false, "Capture bar",
      "A building that is being captured shows a bar with the time left, in the capturer's colour. For your captures, and when somebody captures yours: then its edge blinks red.", "",
      function (on) { call("set_capture_bar", on); }));
    captureBar.appendChild(flipRow(state.rally_remove !== false, false, "Remove a rally point",
      "Select a factory that has a rally point and give the rally point click on its own flag: the rally point is gone and new units stop at the door again. A click beside the flag moves it as always. Off: a click on the flag just sets it there again. Not in LAN or online matches.", "",
      function (on) { call("set_rally_remove", on); }));
    captureBar.appendChild(flipRow(state.news_feed !== false, false, "News feed",
      "Every line the game tells you becomes a row with a colour and a mark at the left: red danger, amber warning, green good news, blue news. A repeat counts up (x3), and a row with a place takes a click: the camera goes there. The newest danger is a banner at the top. The NEWS tab opens the last 16 lines. Off: the plain white lines.", "",
      function (on) { call("set_news_feed", on); }));
    captureBar.appendChild(flipRow(state.unit_stances !== false, false, "Unit stances",
      "With your own fighting units selected, three parts show over the money row: FREE FIRE (as always), STAND GROUND (shoots what comes in reach, never runs after an attacker) and HOLD FIRE (takes no target by itself; an attack you order still goes). Click a part to set it. Missions and skirmish only; a loaded save starts on free fire.", "",
      function (on) { call("set_unit_stances", on); }));
    captureBar.appendChild(flipRow(state.map_counts !== false, false, "What is on a map",
      "A map\u2019s picture in the game\u2019s menus says how many supply places and tech buildings the map has, beside the small marks the game already puts on it.", "",
      function (on) { call("set_map_counts", on); }));
    var online = $("online-play");
    online.innerHTML = "";
    online.appendChild(flipRow(state.online_play === true, false, "Online play",
      "Off: the game stays away from Vanguard\u2019s servers (no sign-in, no relay, no Discord status) and the Online button is grey. Matches in your own network are left alone. On: as Vanguard has it.", "",
      function (on) { call("set_online_play", on); }));
    var allFire = $("groups-all-fire");
    allFire.innerHTML = "";
    allFire.appendChild(flipRow(state.groups_all_fire !== false, false, "Groups all fire",
      "Tanks and other vehicles you send to attack each find their own spot in range, so the back of a big group fires too. A target that drives is chased as before. Off: they stop behind the front row, as the game always did. Not in LAN or online matches.", "",
      function (on) { call("set_groups_all_fire", on); }));
    var fairEyes = $("fair-eyes");
    fairEyes.innerHTML = "";
    fairEyes.appendChild(flipRow(state.fair_eyes === true, false, "Fair eyes",
      "Enemy units only pick targets their own side can see, as yours do. They still fight back at whoever hits them, and a mission's own attack waves still come. Off: they pick targets through the fog, as the game always did. Not in LAN or online matches.", "",
      function (on) { call("set_fair_eyes", on); }));
    var rebuild = $("rebuild-lost");
    rebuild.innerHTML = "";
    rebuild.appendChild(flipRow(state.rebuild_lost !== false, false, "Rebuild what I lost",
      "A building you lose leaves a see-through picture with its price. Ctrl+R sends free builders to put them all back, power first when it is low; Ctrl+R again stops. Right click a price to forget that building. Off: a lost building is just gone. Not in LAN or online matches.", "",
      function (on) { call("set_rebuild_lost", on); }));
    rebuild.appendChild(withPicture(flipRow(state.rally_inside !== false, false, "Rally into bunkers",
      "Select a factory and right-click a bunker, a building soldiers can garrison, a tunnel or a parked transport: its flag goes on the roof, and new units walk there and get in. Who does not fit waits beside it. Needs orders on the right mouse button (the game\u2019s Alternate Mouse). Not in LAN or online matches.", "",
      function (on) { call("set_rally_inside", on); }), "Rally into bunkers", "From a loaded game"));
    var orderQueue = $("order-queue");
    orderQueue.innerHTML = "";
    orderQueue.appendChild(flipRow(state.order_queue !== false, false, "Orders in a row",
      "Hold Shift and give your units one order after the other: go there, attack that, get repaired, then guard here. They do them in that order, and numbers on the ground show what comes next. An order without Shift, or Stop, ends the list. Off: every order counts at once. The list is not kept in a save. Not in LAN or online matches.", "",
      function (on) { call("set_order_queue", on); }));
    var shiftBuild = $("shift-build");
    shiftBuild.innerHTML = "";
    shiftBuild.appendChild(flipRow(state.shift_build !== false, false, "Build more with Shift",
      "Hold Shift while you place a building to place several: you pay each one right away, and the same builder puts them up one after the other. On a unit's button Shift queues 5 and Ctrl fills the whole queue (9), as far as the money goes. Off: only if you tick it in Pro Rules, on the Skirmish screen. Not in LAN or online matches.", "",
      function (on) { call("set_shift_build", on); }));
    var rallyAll = $("rally-all");
    rallyAll.innerHTML = "";
    rallyAll.appendChild(flipRow(state.rally_all !== false, false, "One rally point for all",
      "Hold Shift while you set a factory's rally point: every building of yours that trains soldiers, tanks or aircraft sends its new units there. Supply and command centers keep their own. Without Shift only the one you picked. Off: always only the one you picked. Not in LAN or online matches.", "",
      function (on) { call("set_rally_all", on); }));
    var repeat = $("repeat-build");
    repeat.innerHTML = "";
    repeat.appendChild(flipRow(state.repeat_build !== false, false, "Repeat production",
      "Alt + click a unit's build button and its factory keeps making that unit, one after the other, at the usual price. A green frame marks the button. Alt + click again, or take the unit out of the queue, and it stops. With no money it waits. Off: Alt + click is a plain click. Not in LAN or online matches; forgotten when a save is loaded.", "",
      function (on) { call("set_repeat_build", on); }));
    var ps = state.promotion || { speed: 100, choices: [50, 100, 150, 200, 300, 500] };
    var promo = $("promotion-speed");
    promo.innerHTML = "";
    rowHead(promo, "Promotion speed");
    ps.choices.forEach(function (c) {
      var btn = el("button", "", c === 100 ? "Normal" : c + "%");
      btn.type = "button";
      btn.title = c === 100 ? "General's points as the mod gives them."
        : "Your kills and special abilities give " + c + "% of the general's points. The computer's stay normal, a mission's highest rank stays, and LAN or online matches stay normal.";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", ps.speed === c ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { call("set_promotion_speed", c); });
      promo.appendChild(btn);
    });
    var st = state.steps || { now: 60, have: [60] };
    var steps = $("sim-steps");
    steps.innerHTML = "";
    rowHead(steps, "Simulation steps");
    [[60, "60 a second (smoother)"], [30, "30 a second (lighter in big fights)"]].forEach(function (c) {
      var btn = el("button", "", c[1]);
      var there = st.have.indexOf(c[0]) >= 0;
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", st.now === c[0] ? "true" : "false");
      btn.disabled = state.busy || !there;
      if (!there) btn.title = "The staged build does not have this one";
      btn.addEventListener("click", function () { call("set_steps", c[0]); });
      steps.appendChild(btn);
    });
    var g = state.girls || { on: true, good_news: true, voices: false, have: [], missing: [], note: "" };
    var girls = $("girls");
    girls.innerHTML = "";
    girls.appendChild(flipRow(g.on, false, "Faction girls",
      "A small drawn aide of your side: her face and a line on strike warnings, a note at the screen's edge for news, the whole girl for special moments.", "",
      function (on) { call("set_girls", on); }));
    girls.appendChild(flipRow(g.on && g.good_news, !g.on, "Good news too",
      "Buildings and upgrades ready, a new rank, your superweapon ready, the greeting. Off keeps the warnings only.", "",
      function (on) { call("set_girl_news", on); }));
    girls.appendChild(flipRow(g.on && g.tips !== false, !g.on, "Her tips",
      "She says so when 10,000 or more has been lying around for a minute, and when a dozer or worker has had nothing to do for half a minute (Space goes to it).", "",
      function (on) { call("set_girl_tips", on); }));
    girls.appendChild(flipRow(g.on && g.reminders !== false, !g.on, "Her reminders",
      "She says so when promotion points wait to be spent, when a general's power or superweapon has been ready for a minute and a half, and when a barracks, war factory or airfield that could build stands still (Space goes to it). Each is told once, several ready powers in one note. While you are under attack, points and factories wait longer.", "",
      function (on) { call("set_girl_reminders", on); }));
    girls.appendChild(flipRow(g.on && g.comfort !== false, !g.on, "A kind word after a defeat",
      "When you lose, she stays at your side with the same report as at a victory: match time, losses and what you destroyed.", "",
      function (on) { call("set_girl_comfort", on); }));
    var places = $("girl-place");
    places.innerHTML = "";
    rowHead(places, "Her place");
    [["bar", "Above the bar", "As before: the whole girl stands above the command bar, left of the side bar, her bubble beside her. She steps up when spoken words or a mission caption would cover her."],
     ["right", "Right corner", "In the free corner between the command bar and the unit box, her bubble over her head. The spoken words end above her there. On a screen with no free corner she stands above the bar."],
     ["left", "Left corner", "In the free corner between the minimap and the command bar, her bubble over her head. On a screen with no free corner she stands above the bar."]
    ].forEach(function (c) {
      if ((g.places || ["bar", "right", "left"]).indexOf(c[0]) < 0) return;
      var btn = el("button", "", c[1]);
      btn.type = "button";
      btn.title = c[2];
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", (g.place || "bar") === c[0] ? "true" : "false");
      btn.disabled = state.busy || !g.on;
      btn.addEventListener("click", function () { call("set_girl_place", c[0]); });
      places.appendChild(btn);
    });
    girls.appendChild(flipRow(g.on && g.voices, !g.on, "Her own voice",
      "Each girl speaks her own lines: mission control for the USA, a proud foreman for China, a desert mechanic for the GLA. Off: all three share the same lines.", "",
      function (on) { call("set_girl_voices", on); }));
    $("girls-state").textContent = g.note || (g.have.length + " of " + (g.have.length + g.missing.length) + " pictures (named like usa_happy.png)");
    $("girls-folder").disabled = state.busy;
    showPath("girls-path", (state.paths || {}).girls, "girls");
    var hk = state.hotkeys || { on: true, corner: "BottomLeft", corners: [] };
    var keys = $("hotkeys");
    keys.innerHTML = "";
    keys.appendChild(flipRow(hk.on, false, "Shortcut letter on buttons",
      "The small key letter on each command button. Your key bindings stay as they are.", "",
      function (on) { call("set_hotkeys", "on", on); }));
    var rec = $("recorder");
    rec.innerHTML = "";
    rec.appendChild(flipRow(state.recorder !== false, false, "Flight recorder",
      "The game keeps a diary while you play: what the new features did, pictures of them, and frame timing. Your screenshot key leaves a mark in it.", "",
      function (on) { call("set_recorder", on); }));
    var pack = el("button", "quiet out"), packIcon = el("span", "ic");
    pack.type = "button";
    pack.disabled = !!state.busy;
    window.setIcon(packIcon, "box");
    pack.appendChild(packIcon);
    pack.appendChild(el("span", "label", "Pack a report"));
    pack.addEventListener("click", function () { call("problem_report"); });
    rec.appendChild(pickRow("Report a problem",
      "Something went wrong in a match? One click packs the game\u2019s diary, the last crash note, your settings, the build name and your newest save into one zip file, and opens its folder. It stays on this PC: nothing is sent anywhere.",
      state.report && state.report.note ? "Made " + state.report.note : "", pack, false));
    var cl = state.claude || { state: "idle", answer: "", note: "", folder: "", ready: false };
    var clBox = el("span", "claude"), clWords = el("textarea"), clSend = el("button", "quiet");
    clWords.rows = 3;
    clWords.maxLength = 2000;
    clWords.placeholder = "What happened? For example: the game froze when I loaded my save on Twilight Flame.";
    clWords.setAttribute("aria-label", "What happened");
    clWords.value = claudeWords;
    clWords.disabled = state.busy || cl.state === "busy" || !cl.ready;
    clWords.addEventListener("input", function () { claudeWords = clWords.value; clSend.disabled = !claudeWords.trim(); });
    clSend.type = "button";
    clSend.appendChild(el("span", "label", cl.state === "busy" ? "Claude is reading\u2026" : "Report to Claude"));
    clSend.disabled = clWords.disabled || !claudeWords.trim();
    clSend.addEventListener("click", function () { call("report_to_claude", claudeWords); });
    clBox.appendChild(clWords);
    clBox.appendChild(clSend);
    if (cl.state === "busy") clBox.appendChild(el("span", "wait", "Claude is reading the report. This takes a minute or two; you can keep using Field Desk."));
    if (cl.state === "done" || cl.state === "failed") {
      clBox.appendChild(el("div", "answer" + (cl.state === "failed" ? " bad" : ""), cl.answer));
      var clOpen = el("button", "quiet");
      clOpen.type = "button";
      clOpen.appendChild(el("span", "label", "Open the report folder"));
      clOpen.addEventListener("click", function () { call("open_folder", "claude"); });
      clBox.appendChild(clOpen);
    }
    var clRow = pickRow("Report to Claude",
      "Type what went wrong and Claude reads the report for you: the game\u2019s diary, the crash note, your settings, the newest save\u2019s name and your newest screenshots. The answer shows here and is kept in the report folder, so a modding chat can read it too. Claude can only read that folder. It uses a little of your Claude plan."
        + (cl.ready ? "" : " Claude Code was not found on this PC."),
      cl.note && cl.state !== "idle" ? cl.note : "", clBox, false);
    clRow.classList.add("many");
    rec.appendChild(clRow);
    var corner = $("hotkey-corner");
    corner.innerHTML = "";
    rowHead(corner, "Letter corner");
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
    rowHead(zoom, "Zoom-out height", z.choices.indexOf(z.height) < 0 ? " (now " + z.height + ")" : "");
    z.choices.forEach(function (h) {
      var btn = el("button", "", h === 310 ? "310 (normal)" : String(h));
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", z.height === h ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { call("set_zoom", h); });
      zoom.appendChild(btn);
    });
    [["closest", "closest-zoom", "Closest zoom", "", "How close the camera may come to the ground. Lower is closer."],
      ["ground_far", "ground-far", "Ground drawn farther", "%", "Only for when you see the ground end in black at the edge of the view. More ground costs FPS."]].forEach(function (r) {
      var o = state.options, box = $(r[1]), steps = o && o.steps[r[0]];
      box.innerHTML = "";
      box.hidden = !steps;
      if (!steps) return;
      rowHead(box, r[2], steps.choices.indexOf(o[r[0]]) < 0 ? " (now " + o[r[0]] + r[3] + ")" : "");
      steps.choices.forEach(function (c) {
        var btn = el("button", "", c + r[3] + (c === steps.usual ? " (normal)" : ""));
        btn.type = "button";
        btn.title = r[4];
        btn.setAttribute("role", "radio");
        btn.setAttribute("aria-checked", o[r[0]] === c ? "true" : "false");
        btn.disabled = state.busy;
        btn.addEventListener("click", function () { call("set_option", r[0], c); });
        box.appendChild(btn);
      });
    });
    var f = state.font || { file: "", name: "", folder: "", fonts: [] };
    $("font-state").textContent = f.name || "game default";
    $("font-folder").disabled = state.busy;
    showPath("font-path", (state.paths || {}).font, "font");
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
    names.appendChild(flipRow(n.names, false, "Names on buttons",
      "With the Chaos Cameo Names Live add-on the game writes each unit's name on its button.",
      n.live ? "" : "needs a newer game build",
      function (on) { call("set_names", "names", on); }));
    names.appendChild(flipRow(n.badges, false, "Badges on buttons",
      "The small marks beside the name: what it can hit, stealth, low power.", "",
      function (on) { call("set_names", "badges", on); }));
    var nameSize = $("name-size");
    nameSize.innerHTML = "";
    rowHead(nameSize, "Name size");
    n.sizes.forEach(function (s) {
      var btn = el("button", "", s + "%");
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", n.size === s ? "true" : "false");
      btn.disabled = state.busy;
      btn.addEventListener("click", function () { call("set_names", "size", s); });
      nameSize.appendChild(btn);
    });

    drawGraphics(state.graphics);
    drawOptions(state.options);

    if (!f.fonts.length) fonts.appendChild(el("span", "empty", f.folder ? "No .ttf or .otf files in that folder." : "Choose a folder to see its font files."));

    // The bar under every page: what Play will start, and when it cannot, why.
    var g = state.graphics;
    var badSize = !!g && g.display_mode === "fullscreen" && !g.fullscreen_ok;
    var bp = state.busy && state.progress;
    var why = state.busy ? "Building: " + (bp ? bp.what + (bp.total ? " (step " + Math.min(bp.done + 1, bp.total) + " of " + bp.total + ")" : "") : "starting") + "."
      : !b.commit ? "Our game build is not staged, so there is nothing to start."
      : state.is_chaos && state.pending ? "Add-on changes are not built yet. Press Build, then Play."
      : badSize ? "Fullscreen needs a screen size your monitor has. Pick one in Settings, Graphics." : "";
    var hint = $("hint"), first = el("span"), second = el("span", why ? "why" : "");
    hint.innerHTML = "";
    first.appendChild(el("b", "", state.mod));
    if (state.is_chaos) first.appendChild(document.createTextNode(" with " + addonsOn + (addonsOn === 1 ? " add-on" : " add-ons")));
    var screen = g ? ({ borderless: "Borderless", window: "Window", fullscreen: "Fullscreen" }[g.display_mode] || "Borderless")
      + ", " + (g.size ? g.size[0] + " x " + g.size[1] : "the monitor\u2019s own size") + (g.max_fps ? ", " + g.max_fps + " FPS" : "") + ". " : "";
    second.textContent = why || screen + (state.is_chaos ? "Everything is built." : "Ready.");
    hint.appendChild(first);
    hint.appendChild(second);
    $("play").disabled = state.busy || !b.commit || (state.is_chaos && state.pending) || badSize;
    $("settings").disabled = state.busy;
    $("settings").hidden = state.official_launcher === false;     // our own game needs it no more; the button goes with it
    $("restart").disabled = state.busy;

    showPage();

    clearTimeout(timer);
    if (state.busy) timer = setTimeout(function () { call("state"); }, 500);
    else if (state.claude && state.claude.state === "busy") timer = setTimeout(function () { call("state"); }, 2000);
  }

  // Which page and which settings section is open. Kept here, not in the state: every draw calls showPage again.
  var page = "mods", section = "graphics", tab = "addons";
  var showLog = false;                              // the builder's own lines, while a build runs

  // The big picture of each mod: asked from Python once per mod, kept here. null = asked, "" = it has none.
  var pictures = {};

  function wantPicture(name) {
    if (name in pictures) return;
    pictures[name] = null;
    var got = function (uri) { pictures[name] = uri || ""; showPictures(); };
    if (sample) got(window.samplePicture ? window.samplePicture(name) : "");
    else if (api() && api().mod_picture) api().mod_picture(name).then(got, function () { got(""); });
    else delete pictures[name];
  }

  // A pick-one group shown as cards, one per add-on. With none picked the game shows the mod's own.
  var PICKERS = { "Bottom bar": true };

  function pickerRow(group, members) {
    var li = el("li", "cards"), box = el("div", "cardrow");
    box.setAttribute("role", "radiogroup");
    box.setAttribute("aria-label", group);
    function card(name, note, picked, locked, tag, a, pick) {
      var b = el("button", "card");
      b.type = "button";
      b.setAttribute("role", "radio");
      b.setAttribute("aria-checked", picked ? "true" : "false");
      b.setAttribute("data-addon", "card:" + name);
      b.disabled = state.busy || (locked && !picked);
      var shot = el("span", "cardshot");
      if (a && a.picture) {
        if (addonPics[a.name]) shot.style.backgroundImage = "url(" + JSON.stringify(addonPics[a.name]) + ")";
        else if (!(a.name in addonPics)) {
          addonPics[a.name] = "";
          askAddonPicture(a.name, false, function (uri) {
            if (uri === null) { delete addonPics[a.name]; return; }
            addonPics[a.name] = uri || "";
            if (uri) shot.style.backgroundImage = "url(" + JSON.stringify(uri) + ")";
          });
        }
      } else shot.classList.add("plain");
      b.appendChild(shot);
      b.appendChild(el("span", "name", name));
      b.appendChild(el("span", "note", tag || note || ""));
      b.addEventListener("click", function () { if (!picked) pick(); });
      return b;
    }
    members.forEach(function (a) {
      var locked = !a.ready || a.needs_build;
      box.appendChild(card(a.name, a.note, a.on, locked,
        !a.ready ? "not installed" : a.needs_build ? "needs a newer game build" : "", a,
        function () { call("toggle_addon", a.name, true); }));
    });
    li.appendChild(box);
    return li;
  }

  // The preview picture of each add-on: the small one asked once per add-on, the large one when it is opened.
  var addonPics = {};

  function askAddonPicture(name, large, got) {
    if (sample) got(window.sampleAddonPicture ? window.sampleAddonPicture(name, large) : "");
    else if (api() && api().addon_picture) api().addon_picture(name, large).then(got, function () { got(""); });
    else got(null);
  }

  function addonThumb(a) {
    if (!a.picture) return a.wanted ? el("span", "shot none", "Screenshot wanted") : el("span", "shot gap");
    var b = el("button", "shot");
    b.type = "button";
    b.setAttribute("data-addon", a.name);
    b.setAttribute("aria-label", "Picture of " + a.name);
    b.title = "See the picture";
    if (addonPics[a.name]) b.style.backgroundImage = "url(" + JSON.stringify(addonPics[a.name]) + ")";
    else if (!(a.name in addonPics)) {
      addonPics[a.name] = "";
      askAddonPicture(a.name, false, function (uri) {
        if (uri === null) { delete addonPics[a.name]; return; }
        addonPics[a.name] = uri || "";
        if (uri) b.style.backgroundImage = "url(" + JSON.stringify(uri) + ")";      // b may not be on the page yet
        Array.prototype.forEach.call(document.querySelectorAll("button.shot"), function (s) {
          if (s.getAttribute("data-addon") === a.name && uri) s.style.backgroundImage = "url(" + JSON.stringify(uri) + ")";
        });
      });
    }
    b.addEventListener("click", function () { openViewer(a.name, a.note); });
    return b;
  }

  // Pictures asked from Python by a method and a key (a map folder, a screenshot file): each is asked once, and
  // only when its place on the page scrolls into view.
  var pics = {}, picWaits = {}, viewerOpens = null, viewerBins = null;

  // The Recycle Bin button asks twice: the first click only changes its words.
  function binButton(sure) {
    var b = $("viewer-bin");
    b.classList.toggle("sure", !!sure);
    b.querySelector(".label").textContent = sure ? "Click again to move it" : "Move to Recycle Bin";
  }

  function askPicture(method, key, large, got) {
    var id = method + "|" + (large ? 1 : 0) + "|" + key;
    if (id in pics) { got(pics[id]); return; }
    if (picWaits[id]) { picWaits[id].push(got); return; }
    picWaits[id] = [got];
    var done = function (uri) {
      if (uri != null) pics[id] = uri;               // "" is "it has none"; null is "ask again"
      var waits = picWaits[id];
      delete picWaits[id];
      waits.forEach(function (w) { w(uri || "", uri == null); });
    };
    if (sample) done(/^(Twin|Quarry)/.test(key) ? "" : window.sampleAddonPicture(key, large));
    else if (api() && api()[method]) api()[method](key, large).then(done, function () { done(null); });
    else done(null);
  }

  function loadLazy(node) {
    askPicture(node._ask[0], node._ask[1], false, function (uri, failed) {
      if (failed) {                                  // could not be read just now: once more, a little later
        node._tries = (node._tries || 0) + 1;
        if (node._tries < 3) setTimeout(function () { if (document.body.contains(node)) loadLazy(node); }, 2500);
        else node.classList.add("nopic");
        return;
      }
      if (uri) node.style.backgroundImage = "url(" + JSON.stringify(uri) + ")";
      node.classList.add(uri ? "got" : "nopic");
      if (!uri && "disabled" in node) node.disabled = true;
    });
  }

  var lazy = "IntersectionObserver" in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      lazy.unobserve(e.target);
      loadLazy(e.target);
    });
  }, { rootMargin: "400px" }) : null;

  function lazyPicture(node, method, key) {
    node._ask = [method, key];
    if (lazy) lazy.observe(node); else loadLazy(node);
  }

  // A Settings row with a preview picture: a small one before its control, the large one on a click. Only when the
  // picture is on this PC (state.setting_pictures).
  function withPicture(li, name, note) {
    var key = name.toLowerCase();
    if ((state.setting_pictures || []).indexOf(key) < 0) return li;
    var b = el("button", "shot");
    b.type = "button";
    b.setAttribute("aria-label", "Picture of " + name);
    b.title = "See the picture";
    b.addEventListener("click", function () { openPicture(name, note, "setting_picture", key); });
    lazyPicture(b, "setting_picture", key);
    var ctl = li.querySelector(".ctl");
    ctl.insertBefore(b, ctl.firstChild);
    return li;
  }

  function openPicture(name, note, method, key, opens, bins) {
    viewerBins = bins || null;
    $("viewer-bin").hidden = !bins;
    binButton(false);
    var box = $("viewer"), img = $("viewer-picture"), token = method + "|" + key;
    $("viewer-name").textContent = name;
    $("viewer-note").textContent = note || "";
    img.removeAttribute("src");
    img.alt = "Picture of " + name;
    if (pics[method + "|0|" + key]) img.src = pics[method + "|0|" + key];
    box.setAttribute("data-addon", token);
    box.classList.toggle("small", method === "map_picture");
    viewerOpens = opens || null;
    $("viewer-open").hidden = !opens;
    if (!box.open) box.showModal();
    $("viewer-close").focus();                     // never the Recycle Bin button: Enter must not start a removal
    askPicture(method, key, method !== "map_picture", function (uri, failed) {      // a map has one size only
      if (!box.open || box.getAttribute("data-addon") !== token) return;
      if (uri) img.src = uri;
      else if (failed) $("viewer-note").textContent = (note ? note + ". " : "") + "The picture could not be read just now.";
    });
  }

  function openViewer(name, note) {
    var box = $("viewer"), img = $("viewer-picture");
    box.classList.remove("small");
    viewerBins = null;
    $("viewer-bin").hidden = true;
    viewerOpens = null;
    $("viewer-open").hidden = true;
    $("viewer-name").textContent = name;
    $("viewer-note").textContent = note || "";
    img.removeAttribute("src");
    img.alt = "Picture of " + name;
    if (addonPics[name]) img.src = addonPics[name];             // the small one at once, the sharp one when it comes
    box.setAttribute("data-addon", name);
    if (!box.open) box.showModal();
    askAddonPicture(name, true, function (uri) {
      if (uri && box.open && box.getAttribute("data-addon") === name) img.src = uri;
    });
  }

  function showPictures() {
    if (!state) return;
    var hero = $("hero-picture"), uri = pictures[state.mod] || "";
    if (hero.getAttribute("src") !== uri) { if (uri) hero.src = uri; else hero.removeAttribute("src"); }
    hero.hidden = !uri;
    Array.prototype.forEach.call(document.querySelectorAll(".thumb"), function (t) {
      var pic = pictures[t.getAttribute("data-mod")];
      t.style.backgroundImage = pic ? "url(" + JSON.stringify(pic) + ")" : "";
    });
  }

  // ---- the Keys page: the game's own list with the user's changes in it. Locked until "Edit keys" is pressed; what is
  // changed then stays on the page (keyEdit) until Save sends it all at once.
  var keysDrawn = null;
  var keyEdit = null;                  // null: locked. { keys: {id: {key, mods, caps}}, buttons: {id: letter, "none" or null}, open, busy }
  var keyRows = {};                    // id -> the row as Python sent it
  var keyMenus = null, keyMenusFor = null, menuSide = "", menuSet = "";
  // One small drawing per group (our own fixed table, never text from the file; 24 x 24, one line weight).
  var KEY_ICONS = {
    "Camera": '<path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2"/>',
    "Saved views": '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>',
    "Groups": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "Selecting": '<path d="M3 3l7.07 16.97 2.51-7.39 7.39-2.51L3 3z"/><path d="M13 13l6 6"/>',
    "Orders": '<circle cx="12" cy="12" r="10"/><path d="M22 12h-4M6 12H2M12 6V2M12 22v-4"/>',
    "Screen": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "Chat and beacons": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "Speed and replay": '<path d="M13 19l9-7-9-7v14zM2 19l9-7-9-7v14z"/>',
    "Vanguard extras": '<path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>',
    "Our build": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "No key yet": '<rect x="3" y="3" width="18" height="18" rx="3" stroke-dasharray="4 3"/>',
    "Other": '<circle cx="5" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="19" cy="12" r="1.5"/>'
  };

  // Which key was pressed, by its place on the keyboard: the game reads the same places.
  var KEY_CODES = { NumpadDecimal: "KPDEL", NumpadMultiply: "KPSTAR", NumpadSubtract: "KPMINUS", NumpadAdd: "KPPLUS", NumpadEnter: "KPENTER",
    NumpadDivide: "KPSLASH", Backspace: "BACKSPACE", Enter: "ENTER", Space: "SPACE", Tab: "TAB", Minus: "MINUS", Equal: "EQUAL",
    BracketLeft: "LBRACKET", BracketRight: "RBRACKET", Semicolon: "SEMICOLON", Quote: "APOSTROPHE", Backquote: "TICK", Backslash: "BACKSLASH",
    Comma: "COMMA", Period: "PERIOD", Slash: "SLASH", ArrowUp: "UP", ArrowDown: "DOWN", ArrowLeft: "LEFT", ArrowRight: "RIGHT", Home: "HOME",
    End: "END", PageUp: "PGUP", PageDown: "PGDN", Insert: "INS", Delete: "DEL" };
  var KEY_MODS = ["NONE", "CTRL", "ALT", "CTRL_ALT", "SHIFT", "SHIFT_CTRL", "SHIFT_ALT", "SHIFT_ALT_CTRL"];      // Ctrl 1, Alt 2, Shift 4

  function gameKey(e) {
    var m = /^(?:Key([A-Z])|Digit(\d)|(F(?:[1-9]|1[0-2]))|Numpad(\d))$/.exec(e.code || "");
    var name = m ? m[1] || m[2] || m[3] || "KP" + m[4] : KEY_CODES[e.code];
    return name ? "KEY_" + name : "";
  }

  function heldWords(e) {
    return [e.ctrlKey && "Ctrl", e.altKey && "Alt", e.shiftKey && "Shift"].filter(Boolean);
  }

  function modWord(path) {
    var last = String(path || "").replace(/[\\\/]+$/, "").split(/[\\\/]/).pop();
    return last || (state ? state.zero_hour : "Zero Hour");
  }

  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  function keyChanges() { return keyEdit ? Object.keys(keyEdit.keys).length + Object.keys(keyEdit.buttons).length : 0; }

  function keyChord(id) {              // the key an action has now, unsaved changes included
    var e = keyEdit && has(keyEdit.keys, id) ? keyEdit.keys[id] : undefined, r = keyRows[id];
    if (e) return { key: e.key, mods: e.mods, caps: e.caps };
    return { key: r.chord[0], mods: r.chord[1], caps: r.keys };
  }

  function setKey(id, chord) {
    var r = keyRows[id];
    if (r.chord[0] === chord.key && r.chord[1] === chord.mods) delete keyEdit.keys[id];
    else keyEdit.keys[id] = chord;
  }

  // One change taken back. The other half of a swap goes back with it, or two actions would sit on one key.
  function undoKey(id) {
    var r = keyRows[id];
    delete keyEdit.keys[id];
    Object.keys(keyEdit.keys).forEach(function (o) {
      var e = keyEdit.keys[o];
      if (r.chord[0] !== "KEY_NONE" && e.key === r.chord[0] && e.mods === r.chord[1]) undoKey(o);
    });
  }

  function keyEditsToSend() {
    var out = { keys: {}, buttons: Object.assign({}, keyEdit.buttons) };
    Object.keys(keyEdit.keys).forEach(function (id) {
      var e = keyEdit.keys[id];
      out.keys[id] = { key: e.key, mods: e.mods };
    });
    return out;
  }

  function ask(name, args, done) {     // a question to Python that is not the state
    if (sample) { setTimeout(function () { done(window.sampleKeys(name, args, keyRows, keyChord)); }, 0); return; }
    if (!api() || !api()[name]) { done(null); return; }
    api()[name].apply(null, args).then(done, function () { done(null); });
  }

  // The menus are asked for when the page opens, and again when the mod or the saved letters are others.
  function askKeyMenus() {
    var k = state && state.keys, mark = k && k.found && JSON.stringify([state.mod, k.on, k.letters]);
    if (!mark || page !== "keys" || keyMenusFor === mark) return;
    if (keyMenus && keyMenus.mod !== state.mod) {
      keyMenus = null;
      if (keyEdit) keyEdit.buttons = {};                          // another mod has other buttons and pictures
      Object.keys(pics).forEach(function (p) { if (p.indexOf("button_picture|") === 0) delete pics[p]; });
    }
    keyMenusFor = mark;
    ask("key_menus", [], function (got) {
      if (keyMenusFor !== mark) return;
      if (!got) { keyMenusFor = null; return; }
      keyMenus = got;
      redrawKeys();
    });
  }

  function openKey(what) {
    keyEdit.open = what;
    redrawKeys();
  }

  function pressed(e) {
    var open = keyEdit && keyEdit.open;
    if (!open || page !== "keys" || keyEdit.busy) return;
    // an answer with buttons is on the page: Tab, Enter and Space work them; every other key is a new try
    if (open.said && !e.ctrlKey && !e.altKey && ["Tab", "Enter", "Space"].indexOf(e.code) >= 0) return;
    e.preventDefault();
    e.stopPropagation();
    if (e.repeat) return;
    if (e.code === "Escape") { openKey(null); return; }
    if (open.button) {
      if (e.code === "Backspace" || e.code === "Delete") setLetter(open.button, "");
      else if (/^Key[A-Z]$/.test(e.code) && !e.ctrlKey && !e.altKey) setLetter(open.button, e.code.slice(3).toLowerCase());
      else { open.said = { error: "A button takes one letter, A to Z. Backspace takes its letter away." }; redrawKeys(); }
      return;
    }
    if (/^(Control|Alt|Shift|Meta|OS)/.test(e.code)) {
      open.said = null;
      open.caps = heldWords(e);
      redrawKeys();
      return;
    }
    var key = gameKey(e), mods = KEY_MODS[(e.ctrlKey ? 1 : 0) + (e.altKey ? 2 : 0) + (e.shiftKey ? 4 : 0)];
    if (!key) { open.said = { error: "The game cannot use that key." }; redrawKeys(); return; }
    tryKey(open, key, mods);
  }

  function tryKey(open, key, mods) {
    ask("try_key", [keyEditsToSend(), open.id, key, mods], function (got) {
      if (!keyEdit || keyEdit.open !== open) return;              // cancelled meanwhile
      got = got || { error: "Field Desk could not check that key. Try again." };
      open.caps = got.caps || [];
      open.key = key;
      open.mods = mods;
      if (got.error || got.clash) { open.said = got; redrawKeys(); return; }
      setKey(open.id, { key: key, mods: mods, caps: open.caps });
      openKey(null);
    });
  }

  function released(e) {
    var open = keyEdit && keyEdit.open;
    if (!open || open.button || open.said || page !== "keys" || !/^(Control|Alt|Shift)/.test(e.code)) return;
    e.preventDefault();
    open.caps = heldWords(e);
    redrawKeys();
  }

  function takeKey(open, how) {        // the two answers to "another action has it"
    var other = open.said.clash.id, mine = keyChord(open.id);
    if (how === "swap") setKey(other, mine);
    else setKey(other, { key: "KEY_NONE", mods: "NONE", caps: [] });
    setKey(open.id, { key: open.key, mods: open.mods, caps: open.caps });
    openKey(null);
  }

  function saveKeys() {
    keyEdit.open = null;
    keyEdit.busy = true;
    redrawKeys();
    var done = function (next) {
      if (keyEdit) keyEdit.busy = false;
      if (next && !next.message) keyEdit = null;                  // refused: the changes stay on the page
      keysDrawn = null;
      if (next) draw(next); else drawKeys();
    };
    if (sample) { done(window.sampleCall("save_keys", [keyEditsToSend(), keyRows])); return; }
    api().save_keys(keyEditsToSend()).then(done, function (err) {
      $("message").hidden = false;
      $("message-text").textContent = "Field Desk hit an error: " + (err && err.message ? err.message : err);
      done(null);
    });
  }

  function editPressed() {             // one button: Edit keys, then Cancel, and Save as soon as something changed
    if (!keyEdit) { keyEdit = { keys: {}, buttons: {}, open: null, busy: false }; redrawKeys(); }
    else if (keyChanges()) saveKeys();
    else { keyEdit = null; redrawKeys(); }
  }

  function redrawKeys() {
    keysDrawn = null;
    drawKeys();
  }

  function small(words, onclick, cls) {
    var b = el("button", "mk" + (cls ? " " + cls : ""), words);
    b.type = "button";
    b.disabled = !!(keyEdit && keyEdit.busy);
    b.addEventListener("click", onclick);
    return b;
  }

  function capsInto(box, keys, cls) {
    keys.forEach(function (c, i) {
      if (i) box.appendChild(el("span", "plus", "+"));
      box.appendChild(el("kbd", cls || "", c));
    });
    if (!keys.length) box.appendChild(el("span", "nokey", "No key"));
  }

  function drawKeyBar(k, found) {
    var n = keyChanges(), b = $("keys-edit"), sw = $("keys-on");
    $("keys-bar").hidden = !found;
    if (!found) return;
    b.className = "quiet" + (n ? " save" : "");
    b.disabled = !!(keyEdit && keyEdit.busy) || (!keyEdit && state.busy);
    b.querySelector(".label").textContent = !keyEdit ? "Edit keys" : keyEdit.busy ? "Saving" : n ? "Save" : "Cancel";
    window.setIcon(b.querySelector(".ic"), !keyEdit ? "pencil" : n ? "save" : "cross");
    $("keys-undo").hidden = !n;
    $("keys-undo").disabled = !!(keyEdit && keyEdit.busy);
    sw.innerHTML = "";
    sw.appendChild(lever(k.on, !!keyEdit || !k.changes, "Use my keys", function (on) { call("use_my_keys", on); }));
    sw.appendChild(el("b", "", "Use my keys"));
    var words = keyEdit ? (n ? n + (n === 1 ? " change" : " changes") + " not saved yet" : "Click Change on a row, or a button's picture, then press the new key")
      : !k.changes ? "You have not changed a key yet"
      : !k.on ? "Off: the game uses its normal keys. Your " + k.changes + (k.changes === 1 ? " change is" : " changes are") + " kept"
      : k.changes + (k.changes === 1 ? " change" : " changes") + (k.waiting ? ", from the game's next start" : ", in the game");
    sw.appendChild(el("span", "words" + (n ? " due" : ""), words));
  }

  // ---- the build buttons: one menu at a time, as it stands on the game's bar
  function letterOf(id) {              // the letter a button has now, unsaved changes included ("" for none)
    var info = keyMenus.buttons[id], e = keyEdit && has(keyEdit.buttons, id) ? keyEdit.buttons[id] : undefined;
    return e === undefined ? info.now : e === null ? info.was : e === "none" ? "" : e;
  }

  function putLetter(id, letter) {
    var info = keyMenus.buttons[id];
    if (letter === info.now) delete keyEdit.buttons[id];
    else keyEdit.buttons[id] = letter === info.was ? null : letter || "none";
  }

  function setLetter(id, letter) {
    putLetter(id, letter);
    openKey(null);
  }

  function menuClashes(m) {            // letter -> the buttons that want it, first come first served
    var by = {}, out = {};
    m.buttons.forEach(function (b) { var l = letterOf(b); if (l) (by[l] = by[l] || []).push(b); });
    Object.keys(by).forEach(function (l) { if (by[l].length > 1) out[l] = by[l]; });
    return out;
  }

  function fixLetters(menu) {
    var now = {};
    Object.keys(keyMenus.buttons).forEach(function (b) { now[b] = letterOf(b); });
    ask("fix_letters", [now, menu], function (got) {
      if (!keyEdit || !got) return;
      Object.keys(got).forEach(function (b) { putLetter(b, got[b]); });
      redrawKeys();
    });
  }

  function pickMenu() {                // a menu to start with: a builder with a clash, else the first with one
    var bad = keyMenus.menus.filter(function (m) { return Object.keys(menuClashes(m)).length; });
    var m = bad.filter(function (x) { return /dozer|worker/i.test(x.name); })[0] || bad[0] || keyMenus.menus[0];
    menuSide = m.side;
    menuSet = m.set;
  }

  function drawKeyMenus(found) {
    var box = $("keys-menu"), menus = keyMenus && keyMenus.menus;
    box.innerHTML = "";
    box.hidden = !found || (keyMenus && !menus.length);
    if (box.hidden) return;
    var head = el("h3"), icon = el("span", "ic");
    icon.setAttribute("data-size", "18");
    window.setIcon(icon, "hammer");
    head.appendChild(icon);
    head.appendChild(el("span", "", "Build buttons"));
    box.appendChild(head);
    if (!menus) { box.appendChild(el("p", "", "Reading the button menus of " + state.mod + "\u2026")); return; }
    var here = menus.filter(function (m) { return m.side === menuSide; });
    if (!here.length) { pickMenu(); here = menus.filter(function (m) { return m.side === menuSide; }); }
    var menu = here.filter(function (m) { return m.set === menuSet; })[0] || here[0];
    menuSet = menu.set;
    var sides = [], bad = 0;
    menus.forEach(function (m) {
      m.bad = Object.keys(menuClashes(m)).length;
      if (m.bad) bad++;
      if (sides.indexOf(m.side) < 0) sides.push(m.side);
    });
    function pick(label, options, value, onchange) {
      var s = el("select");
      s.setAttribute("aria-label", label);
      options.forEach(function (o) { var e = el("option", "", o[1]); e.value = o[0]; e.selected = o[0] === value; s.appendChild(e); });
      s.addEventListener("change", function () { onchange(s.value); if (keyEdit) keyEdit.open = null; redrawKeys(); });
      head.appendChild(s);
    }
    pick("General", sides.map(function (s) { return [s, s]; }), menuSide, function (v) { menuSide = v; menuSet = ""; });
    pick("Unit or building", here.map(function (m) { return [m.set, m.name + (m.bad ? "  (!)" : "")]; }), menuSet, function (v) { menuSet = v; });
    var clash = menuClashes(menu), late = {}, wanted = {};
    Object.keys(clash).forEach(function (l) { clash[l].forEach(function (b, i) { wanted[b] = 1; if (i) late[b] = 1; }); });
    if (keyEdit && menu.bad) head.appendChild(small("Fix it for me", function () { fixLetters(menu.set); }, "strong"));
    var grid = el("div", "g");
    menu.buttons.forEach(function (id) {
      var info = keyMenus.buttons[id], letter = letterOf(id), open = keyEdit && keyEdit.open && keyEdit.open.button === id;
      var moved = keyEdit && has(keyEdit.buttons, id);
      var b = el(keyEdit ? "button" : "div", "b" + (wanted[id] ? " bad" : "") + (open ? " ed" : "") + (moved ? " new" : ""));
      var pic = el("span", "pic");
      pic._ask = ["button_picture", id];
      if ("button_picture|0|" + id in pics) loadLazy(pic); else if (lazy) lazy.observe(pic); else loadLazy(pic);
      pic.appendChild(el("kbd", letter && !late[id] ? "" : "none", open ? "?" : letter ? letter.toUpperCase() : "\u2013"));
      b.appendChild(pic);
      b.appendChild(el("span", "nm", info.name));
      if (letter !== info.was) b.appendChild(el("small", "", info.was ? "normally " + info.was.toUpperCase() : "normally no letter"));
      if (keyEdit) {
        b.type = "button";
        b.disabled = keyEdit.busy;
        b.setAttribute("aria-label", info.name + ", " + (letter ? "letter " + letter.toUpperCase() : "no letter") + ". Change it");
        b.addEventListener("click", function () { openKey(open ? null : { button: id }); });
      }
      grid.appendChild(b);
    });
    box.appendChild(grid);
    var foot = el("p"), open = keyEdit && keyEdit.open && keyEdit.open.button;
    if (open && menu.buttons.indexOf(open) >= 0) {
      foot.appendChild(el("b", "", "Press a letter for " + keyMenus.buttons[open].name + ". "));
      foot.appendChild(document.createTextNode(keyEdit.open.said ? keyEdit.open.said.error + " " : "Backspace: no letter. Esc: leave it. "));
      if (letterOf(open) !== keyMenus.buttons[open].was)
        foot.appendChild(small("Back to normal", function () { setLetter(open, keyMenus.buttons[open].was); }));
    } else if (menu.bad) {
      foot.className = "due";
      foot.textContent = Object.keys(clash).map(function (l) {
        var names = clash[l].map(function (b) { return keyMenus.buttons[b].name; });
        return names.length + " buttons want " + l.toUpperCase() + ": " + names[0] + " has it, " + names.slice(1).join(" and ") + (names.length > 2 ? " get" : " gets") + " no key.";
      }).join(" ");
    } else foot.textContent = "Every button here has a key of its own" + (menu.buttons.every(letterOf) ? "." : ", or none.");
    box.appendChild(foot);
    if (bad) {
      var all = el("p", "all", (bad === 1 ? "1 menu of " : bad + " of the ") + menus.length + " menus in this mod " + (bad === 1 ? "has" : "have") + " two buttons on one letter (marked with !). ");
      if (keyEdit) all.appendChild(small("Fix all of them", function () { fixLetters(null); }));
      box.appendChild(all);
    }
  }

  function keyRow(r, section) {
    var li = el("li"), box = el("span", "caps"), what = el("span", "what"), end = el("span", "end");
    var id = r.id, open = keyEdit && id && keyEdit.open && keyEdit.open.id === id ? keyEdit.open : null;
    var moved = keyEdit && id && has(keyEdit.keys, id), now = id ? keyChord(id).caps : r.keys;
    if (r.hold) box.appendChild(el("span", "hold", "Hold"));
    if (open) box.appendChild(el("span", "waitkey", open.caps && open.caps.length ? open.caps.join(" + ") + (open.said ? "" : " + \u2026") : "Press the new key"));
    else capsInto(box, now, moved ? "new" : "");
    what.appendChild(el("span", "name", r.name));
    if (r.yours && !moved) what.appendChild(el("span", "tag", "changed by you"));
    if (moved) what.appendChild(el("span", "tag due", "not saved yet"));
    if (r.description) what.appendChild(el("small", "", r.description));
    var before = moved ? r.keys : r.was;
    if (before && !open) what.appendChild(el("small", "", (moved ? "was " : "normally ") + (before.join(" + ") || "no key")));
    if (open) {
      li.className = "ed";
      var acts = el("div", "acts"), said = open.said;
      if (said) {
        var c = said.clash;
        what.appendChild(el("span", "said", said.error || open.caps.join(" + ") + " is already " + c.name + "."
          + (c.swap ? "" : c.why && !c.clear ? " It cannot take " + (keyChord(id).caps.join(" + ") || "nothing") + " in return: " + c.why : "")));
        if (c && c.swap) acts.appendChild(small("Swap the two", function () { takeKey(open, "swap"); }, "go"));
        if (c && c.clear) acts.appendChild(small("Take it, " + c.name + " gets no key", function () { takeKey(open, "clear"); }));
        what.appendChild(el("small", "", "Or press other keys."));
      }
      if (r.was && r.wasChord) acts.appendChild(small("Back to " + (r.was.join(" + ") || "no key"), function () { tryKey(open, r.wasChord[0], r.wasChord[1]); }));
      if (r.clear && now.length) acts.appendChild(small("No key", function () { setKey(id, { key: "KEY_NONE", mods: "NONE", caps: [] }); openKey(null); }));
      acts.appendChild(small("Leave it", function () { openKey(null); }));
      what.appendChild(acts);
    } else if (keyEdit && id) {
      if (moved) end.appendChild(small("Undo", function () { undoKey(id); keyEdit.open = null; redrawKeys(); }));
      var b = small("Change", function () { openKey({ id: id, caps: [], said: null }); });
      b.setAttribute("aria-label", "Change the key of " + r.name);
      end.appendChild(b);
    } else if (keyEdit) {
      end.appendChild(el("span", "fixed", "Fixed"));
      end.title = r.fixed;
    }
    li.setAttribute("data-find", ((r.hold ? "hold " : "") + now.join(" + ") + " " + r.name + " " + r.description + " " + section
      + (r.yours ? " changed by you" : "") + (moved ? " not saved yet" : "")).toLowerCase());
    li.appendChild(box);
    li.appendChild(what);
    if (end.childNodes.length) li.appendChild(end);
    return li;
  }

  function drawKeys() {
    var k = state && state.keys, mark = JSON.stringify([k, state && state.mod, state && state.busy]);
    askKeyMenus();
    if (mark === keysDrawn) return;                        // a redraw would lose the place and the search text
    keysDrawn = mark;
    var list = $("keys-list"), lead = $("keys-lead");
    var focused = document.activeElement && list.contains(document.activeElement);
    list.innerHTML = "";
    var found = !!(k && k.found);
    $("keys-find").hidden = !found;
    if (!k) lead.textContent = "The key list could not be read.";
    else if (!found) lead.textContent = k.can ? "Start the game once to fill this list."
      : "This game build cannot list its keys yet. Stage a newer build.";
    else if (!k.same_mod) lead.textContent = "This list is from " + modWord(k.mod) + ". Start the game with "
      + state.mod + " to refresh it.";
    else lead.textContent = "Keys of " + modWord(k.mod) + ", as the game had them at its last start ("
      + new Date(k.when * 1000).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) + ")"
      + (k.waiting ? ", with your changes." : ".");
    lead.className = found && !k.same_mod ? "stale" : "";
    keyRows = {};
    var sections = found ? k.sections.slice() : [];
    if (keyEdit && found && k.free.length) sections.push({ title: "No key yet", rows: k.free });
    sections.forEach(function (s) { s.rows.forEach(function (r) { if (r.id) keyRows[r.id] = r; }); });
    drawKeyBar(k, found);
    drawKeyMenus(found);
    // two columns filled by height: a row that opens moves only what is under it
    var cols = [el("div", "col"), el("div", "col")], tall = [0, 0];
    sections.forEach(function (s) {
      var box = el("section", "keysec"), ul = el("ul");
      var head = el("h3"), icon = el("span", "icon");
      icon.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        + 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (KEY_ICONS[s.title] || KEY_ICONS.Other) + "</svg>";
      head.appendChild(icon);
      head.appendChild(el("span", "", s.title));
      head.appendChild(el("span", "n", String(s.rows.length)));
      box.appendChild(head);
      s.rows.forEach(function (r) { ul.appendChild(keyRow(r, s.title)); });
      box.appendChild(ul);
      var at = tall[0] <= tall[1] ? 0 : 1;
      tall[at] += 64 + s.rows.reduce(function (sum, r) { return sum + (r.description ? 68 : 48); }, 0);
      cols[at].appendChild(box);
    });
    if (found) cols.forEach(function (c) { list.appendChild(c); });
    var free = found && !keyEdit ? k.free : [];
    $("keys-unbound").hidden = !free.length;
    $("keys-unbound-head").textContent = free.length + (free.length === 1 ? " action has no key" : " actions have no key");
    $("keys-unbound-names").textContent = free.map(function (f) { return f.name; }).join(", ");
    filterKeys();
    var next = list.querySelector("li.ed .acts button");
    if (focused && next) next.focus({ preventScroll: true });
  }

  function filterKeys() {
    var k = state && state.keys, words = $("keys-search").value.toLowerCase().split(/\s+/).filter(Boolean), shown = 0;
    Array.prototype.forEach.call(document.querySelectorAll("#keys-list .keysec"), function (box) {
      var any = false;
      Array.prototype.forEach.call(box.querySelectorAll("li"), function (li) {
        var text = li.getAttribute("data-find");
        var hit = words.every(function (w) { return text.indexOf(w) >= 0; });
        li.hidden = !hit;
        if (hit) { any = true; shown++; }
      });
      box.hidden = !any;
    });
    var found = !!(k && k.found), free = found && !keyEdit ? k.free.length : 0;
    $("keys-menu").classList.toggle("away", words.length > 0);
    $("keys-count").textContent = !found ? "" : shown + (shown === 1 ? " key shown" : " keys shown")
      + (free ? ", " + free + (free === 1 ? " action has no key" : " actions have no key") : "") + ".";
    $("keys-nomatch").hidden = !(found && words.length && !shown);
    $("keys-unbound").hidden = !free || words.length > 0;     // the folded list is not searched
  }

  // ---- the Saves page: what the game wrote in each save; nothing here changes anything
  var savesDrawn = null;

  function mapsMark() {
    return state && state.maps ? String(state.maps.groups.reduce(function (n, g) { return n + g.rows.length; }, 0)) : "";
  }

  function drawSaves() {
    var s = state && state.saves, mark = JSON.stringify(s) + mapsMark();
    if (mark === savesDrawn) return;
    savesDrawn = mark;
    var list = $("saves-list"), rows = s && s.found ? s.rows : [];
    list.innerHTML = "";
    $("saves-find").hidden = !rows.length;
    $("open-saves").disabled = !(s && s.found);
    $("saves-lead").textContent = !s ? "The saves could not be read."
      : !s.found ? "The game has no saves folder yet."
      : !rows.length ? "No saves yet. Save in a mission and it shows here."
      : "Your saved games, newest first.";
    if (rows.length) {
      var cols = el("li", "cols");
      ["Save", "Mod", "Saved", "Size", "File"].forEach(function (c) { cols.appendChild(el("span", "", c)); });
      list.appendChild(cols);
    }
    rows.forEach(function (r) {
      var li = el("li"), what = el("span", "what");
      var when = new Date(r.when * 1000);
      what.appendChild(el("span", "name", r.name));
      if (r.between) what.appendChild(el("span", "tag", "between missions"));
      if (!r.read) what.appendChild(el("span", "tag", "could not be read"));
      if (r.map) what.appendChild(mapLink("small", "", r.map, r.map));
      li.appendChild(what);
      var from = el("span", "from" + (r.mod ? "" : " unknown"), r.mod || "not known");
      if (r.mod && !r.sure) { from.appendChild(el("small", "", "probably")); from.title = "A guess from the save\u2019s name: it was made before Field Desk kept a note of each Play."; }
      else if (!r.mod) from.title = "Made before Field Desk kept a note of each Play, and its name does not say.";
      li.appendChild(from);
      li.appendChild(el("span", "when", when.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })));
      li.appendChild(el("span", "size", size(r.bytes)));
      li.appendChild(el("span", "file", r.file));
      li.setAttribute("data-find", (r.name + " " + r.map + " " + r.file + " " + r.mod).toLowerCase());
      list.appendChild(li);
    });
    filterSaves();
  }

  function drawBackup() {
    var b = state && state.backups;
    $("backup-now").disabled = !b || state.busy;
    $("open-backups").hidden = !(b && b.count);
    $("backup-state").textContent = !b ? "" : b.note ? b.note + "."
      : b.count ? "Last backup: " + day(b.when) + ". " + b.count + (b.count === 1 ? " backup kept." : " backups kept.")
      : "Copies your saved games and every settings file into a dated folder. Nothing is changed or removed.";
  }

  function filterSaves() {
    var words = $("saves-search").value.toLowerCase().split(/\s+/).filter(Boolean), shown = 0, all = 0;
    Array.prototype.forEach.call(document.querySelectorAll("#saves-list li:not(.cols)"), function (li) {
      var text = li.getAttribute("data-find");
      var hit = words.every(function (w) { return text.indexOf(w) >= 0; });
      li.hidden = !hit;
      all++;
      if (hit) shown++;
    });
    $("saves-count").textContent = !all ? "" : words.length ? shown + " of " + all + " shown." : all + (all === 1 ? " save." : " saves.");
    $("saves-nomatch").hidden = !(all && words.length && !shown);
  }

  // ---- the Maps page: the folders of Maps, filed into campaign sets; nothing here changes anything
  var mapsDrawn = null, mapSide = "All";
  var SIDE_WORDS = { Missions: "Other missions", Other: "Skirmish and other" };

  function drawMaps() {
    var m = state && state.maps, mark = JSON.stringify(m);
    if (mark === mapsDrawn) return;
    mapsDrawn = mark;
    var list = $("maps-list"), sides = $("maps-sides"), found = !!(m && m.found && m.count);
    list.innerHTML = "";
    sides.innerHTML = "";
    $("maps-find").hidden = !found;
    sides.hidden = !found;
    $("maps-lead").textContent = !m ? "The maps could not be read." : !m.found ? "The game has no Maps folder yet."
      : !m.count ? "No maps in the Maps folder yet." : "Your maps, by campaign set.";
    var notes = (m && m.notes) || { folder: "", count: 0 };
    $("notes-state").textContent = !notes.folder ? "Have mission notes (scout reports, guides)? Choose their folder and each map with a note gets a button to open it."
      : notes.count ? notes.count + (notes.count === 1 ? " mission note" : " mission notes") + " found. A map with a note has a book button."
      : "No mission notes found. It looks for folders like \u201cChina Chaos Tank\u201d with notes like \u201cChina02 - Scout Report.md\u201d.";
    showPath("notes-path", notes.folder, "notes");
    if (!found) { filterMaps(); return; }
    if (m.sides.indexOf(mapSide) < 0) mapSide = "All";
    ["All"].concat(m.sides).forEach(function (s) {
      var b = el("button", "", SIDE_WORDS[s] || s);
      b.type = "button";
      b.setAttribute("role", "radio");
      b.setAttribute("data-side", s);
      b.addEventListener("click", function () { mapSide = s; filterMaps(); });
      sides.appendChild(b);
    });
    m.groups.forEach(function (g) {
      var box = el("section", "keysec mapsec"), ul = el("ul"), head = el("h3");
      box.setAttribute("data-side", g.side);
      head.appendChild(el("span", "", g.title));
      var beaten = g.rows.filter(function (r) { return r.done; }).length, tally = el("span", "n");
      if (beaten) { tally.appendChild(el("b", "", beaten + " of " + g.rows.length)); tally.appendChild(document.createTextNode(" done")); }
      else tally.textContent = String(g.rows.length);
      head.appendChild(tally);
      box.appendChild(head);
      g.rows.forEach(function (r) {
        var li = el("li"), what = el("span", "what"), open = el("button", "open"), pic = el("button", "mappic");
        li.setAttribute("data-folder", r.folder.toLowerCase());
        pic.type = "button";
        pic.setAttribute("aria-label", "Picture of " + r.folder);
        pic.addEventListener("click", function () { openPicture(r.folder, g.title, "map_picture", r.folder); });
        lazyPicture(pic, "map_picture", r.folder);
        li.appendChild(pic);
        what.appendChild(el("span", "name", r.title));
        if (r.variant) what.appendChild(el("span", "tag", r.variant));
        li.appendChild(what);
        var played = el("span", "played", !r.saves ? "" : r.saves === 1 ? "1 save" : r.saves + " saves");
        if (r.saves) played.title = "Last save: " + day(r.last);
        li.appendChild(played);
        var tick = el("button", "open tick"), tic = el("span", "ic");
        tick.type = "button";
        tick.setAttribute("aria-pressed", r.done ? "true" : "false");
        tick.setAttribute("aria-label", "Beaten: " + r.folder);
        tick.title = r.done ? "You ticked this mission as beaten. Click to untick." : "Tick this mission as beaten";
        window.setIcon(tic, r.done ? "check" : "circle");
        tick.appendChild(tic);
        tick.addEventListener("click", function () { call("set_map_done", r.folder, !r.done); });
        if (r.done) li.className = "done";
        li.appendChild(tick);
        if (r.guide) {
          var note = el("button", "open note" + (r.guide === "own" ? "" : " lent")), nic = el("span", "ic");
          note.type = "button";
          note.title = r.guide === "own" ? "Open your note for this mission"
            : "Open your note for this mission (written for the " + r.guide + " set: same mission, another general)";
          note.setAttribute("aria-label", "Open the note for " + r.folder);
          window.setIcon(nic, "book");
          note.appendChild(nic);
          note.addEventListener("click", function () { call("open_guide", r.folder); });
          li.appendChild(note);
        } else li.appendChild(el("span", "nonote"));
        open.type = "button";
        open.title = "Open this map\u2019s folder";
        open.setAttribute("aria-label", "Open the folder of " + r.folder);
        var ic = el("span", "ic");
        window.setIcon(ic, "folder");
        open.appendChild(ic);
        open.addEventListener("click", function () { call("open_map", r.folder); });
        li.appendChild(open);
        li.setAttribute("data-find", (r.folder + " " + g.title + " " + r.title + " " + r.variant).toLowerCase());
        ul.appendChild(li);
      });
      box.appendChild(ul);
      list.appendChild(box);
    });
    filterMaps();
  }

  // a save or a replay names its map: one click shows that map's row on the Maps page
  function mapFolder(name) {
    var want = String(name || "").toLowerCase().replace(/\.map$/, ""), hit = "";
    if (!want || !state || !state.maps) return "";
    state.maps.groups.forEach(function (g) { g.rows.forEach(function (r) { if (r.folder.toLowerCase() === want) hit = r.folder; }); });
    return hit;
  }

  function goMap(folder) {
    page = "maps";
    mapSide = "All";
    $("maps-search").value = "";
    showPage();
    filterMaps();
    var want = folder.toLowerCase(), row = null;
    Array.prototype.forEach.call(document.querySelectorAll("#maps-list li"), function (li) {
      li.classList.remove("found");
      if (li.getAttribute("data-folder") === want) row = li;
    });
    if (!row) return;
    row.classList.add("found");
    row.scrollIntoView({ block: "center" });
    var first = row.querySelector("button.open");
    if (first) first.focus({ preventScroll: true });
  }

  function mapLink(tag, cls, text, name) {
    var folder = mapFolder(name);
    if (!folder) return el(tag, cls, text);
    var b = el("button", "maplink" + (cls ? " " + cls : ""), text);
    b.type = "button";
    b.title = "Show this map on the Maps page";
    b.addEventListener("click", function () { goMap(folder); });
    return b;
  }

  function filterMaps() {
    var words = $("maps-search").value.toLowerCase().split(/\s+/).filter(Boolean), shown = 0, all = 0;
    Array.prototype.forEach.call(document.querySelectorAll("#maps-sides button"), function (b) {
      b.setAttribute("aria-checked", b.getAttribute("data-side") === mapSide ? "true" : "false");
    });
    Array.prototype.forEach.call(document.querySelectorAll("#maps-list .mapsec"), function (box) {
      var any = false, mine = mapSide === "All" || box.getAttribute("data-side") === mapSide;
      Array.prototype.forEach.call(box.querySelectorAll("li"), function (li) {
        var text = li.getAttribute("data-find");
        var hit = mine && words.every(function (w) { return text.indexOf(w) >= 0; });
        li.hidden = !hit;
        all++;
        if (hit) { any = true; shown++; }
      });
      box.hidden = !any;
    });
    $("maps-count").textContent = !all ? "" : shown === all ? all + (all === 1 ? " map." : " maps.") : shown + " of " + all + " shown.";
    $("maps-nomatch").hidden = !(all && !shown);
  }

  // ---- the Replays page: the matches the game recorded; nothing here changes anything
  var replaysDrawn = null;

  function span(seconds) {
    if (!seconds) return "";
    var m = Math.floor(seconds / 60), s = seconds % 60;
    return m >= 60 ? Math.floor(m / 60) + " h " + (m % 60) + " min" : m ? m + " min " + (s < 10 ? "0" : "") + s + " s" : s + " s";
  }

  function against(r) {
    var tally = {}, order = [];
    r.computers.forEach(function (c) { if (!tally[c]) { tally[c] = 0; order.push(c); } tally[c]++; });
    var foes = order.map(function (c) { return tally[c] + " " + c; }).join(", ");
    var others = r.players.length > 1 ? (r.players.length - 1) + (r.players.length === 2 ? " other player" : " other players") : "";
    return [others, foes ? foes + (r.computers.length === 1 ? " computer" : " computers") : ""].filter(Boolean).join(", ");
  }

  function drawReplays() {
    var p = state && state.replays, mark = JSON.stringify(p) + mapsMark();
    if (mark === replaysDrawn) return;
    replaysDrawn = mark;
    var list = $("replays-list"), n = p ? p.rows.length : 0;
    list.innerHTML = "";
    list.hidden = !n;
    $("open-replays").hidden = !(p && p.found);
    $("replays-lead").textContent = !p ? "The replays could not be read." : !p.found ? "The game has no replay folder yet."
      : !n ? "No replays yet. The game records every match by itself."
      : n + (n === 1 ? " recorded match." : " recorded matches.") + " Newest first.";
    if (!n) return;
    var cols = el("li", "cols");
    ["Played", "Map", "Against", "Length", "Size"].forEach(function (w) { cols.appendChild(el("span", "", w)); });
    list.appendChild(cols);
    p.rows.forEach(function (r) {
      var li = el("li"), name = el("span", "name");
      name.appendChild(mapLink("span", "", r.map || r.file, r.map));
      var when = new Date(r.when * 1000);
      li.appendChild(el("span", "when", day(r.when) + ", " + when.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" })));
      if (r.last) name.appendChild(el("span", "tag", "Last match"));
      name.title = r.file;
      li.appendChild(name);
      li.appendChild(el("span", "when", r.read ? against(r) : "Not readable"));
      li.appendChild(el("span", "size", span(r.seconds)));
      li.appendChild(el("span", "size", size(r.bytes)));
      list.appendChild(li);
    });
  }

  // ---- the What's new page: what came with the newest builds, each with its check; the ticks are the user's own
  var newsDrawn = null, newsOpenOnly = false, newsNoteOpen = "", newsKind = "";
  // What a thing is (tools/chaos_desk.py NEWS_KINDS): the filter's words, the row's tag, and the lead when it is picked.
  var NEWS_KINDS = [["comfort", "Comforts", "Comfort", "comforts the old game does not have"], ["play", "New ways to play", "New way to play", "new ways to play"],
    ["look", "Looks", "Look", "new looks"], ["fix", "Fixes", "Fix", "fixes"]];

  // What the Settings row of that name stands on now: "On", "Off", the picked choice, "" when it is neither kind of row.
  function settingsNow() {
    var now = {};
    settingRows().forEach(function (r) {
      var lever = r.node.querySelector("[role=switch]"), pick = r.node.querySelector("[role=radio][aria-checked=true]");
      now[r.name] = lever ? (lever.getAttribute("aria-checked") === "true" ? "On" : "Off") : pick ? pick.textContent : "";
    });
    return now;
  }

  function longDay(ymd) {
    var p = ymd.split("-");
    return new Date(+p[0], +p[1] - 1, +p[2]).toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
  }

  function newsMark(cls, icon, words, on, click) {
    var b = el("button", "mark " + cls), ic = el("span", "ic");
    b.type = "button";
    b.setAttribute("aria-pressed", on ? "true" : "false");
    ic.setAttribute("data-size", "15");
    window.setIcon(ic, icon);
    b.appendChild(ic);
    b.appendChild(el("span", "label", words));
    b.addEventListener("click", click);
    return b;
  }

  function newsWords(label, text) {
    var p = el("p", "words");
    p.appendChild(el("b", "", label));
    p.appendChild(el("span", "", text));
    return p;
  }

  function showSettingOf(name) {
    page = "settings";
    showPage();
    var row = settingRows().filter(function (r) { return r.name === name; })[0];
    if (row) goToSetting(row);
  }

  function drawNews() {
    var p = state && state.news, chip = $("news-chip");
    chip.hidden = !(p && p.open);
    chip.textContent = p ? String(p.open) : "";
    var typing = document.activeElement && document.activeElement.classList.contains("newsnote");
    var now = page === "news" ? settingsNow() : {};
    var mark = JSON.stringify(p) + newsOpenOnly + newsNoteOpen + newsKind + JSON.stringify(now);
    if (mark === newsDrawn || typing) return;
    newsDrawn = mark;
    var list = $("news-list"), strip = $("news-kinds"), counts = (p && p.kinds) || {};
    var ofKind = function (r) { return !newsKind || r.kind === newsKind; };
    list.innerHTML = "";
    strip.innerHTML = "";
    strip.hidden = !(p && p.count);
    if (newsKind && !counts[newsKind]) newsKind = "";
    [["", "All", "", ""]].concat(NEWS_KINDS).forEach(function (k) {
      var n = k[0] ? counts[k[0]] || 0 : p ? p.count : 0;
      if (k[0] && !n) return;
      var b = el("button", "", k[1]);
      b.type = "button";
      b.setAttribute("role", "radio");
      b.setAttribute("aria-checked", newsKind === k[0] ? "true" : "false");
      b.appendChild(el("span", "n", String(n)));
      b.addEventListener("click", function () { newsKind = k[0]; drawNews(); });
      strip.appendChild(b);
    });
    var kindOf = NEWS_KINDS.filter(function (k) { return k[0] === newsKind; })[0];
    var openOf = 0;
    (p ? p.groups : []).forEach(function (g) { g.rows.forEach(function (r) { if (ofKind(r) && !r.state) openOf++; }); });
    $("news-open-only").setAttribute("aria-pressed", newsOpenOnly ? "true" : "false");
    $("news-open-only").hidden = !(p && p.count);
    $("news-lead").textContent = !p || !p.count ? "Nothing new is listed."
      : p.count + " things came with the newest builds. " + (p.open ? p.open + " not tried yet" : "You tried them all")
        + (p.good ? ", " + p.good + (p.good === 1 ? " works" : " work") : "")
        + (p.problem ? ", " + p.problem + (p.problem === 1 ? " has a problem" : " have a problem") : "") + ".";
    if (kindOf) $("news-lead").textContent = counts[newsKind] + " " + kindOf[3] + ". " + (openOf ? openOf + " not tried yet." : "You tried them all.");
    (p ? p.groups : []).forEach(function (g) {
      var all = g.rows.filter(ofKind);
      var rows = all.filter(function (r) { return !newsOpenOnly || !r.state; });
      if (!rows.length) return;
      var box = el("section", "newsday"), head = el("h3"), ul = el("ul", "newslist");
      var open = all.filter(function (r) { return !r.state; }).length;
      head.appendChild(el("span", "", "In your game since " + longDay(g.day)));
      head.appendChild(el("span", "n", open ? open + " not tried" : "all tried"));
      box.appendChild(head);
      rows.forEach(function (r) {
        var li = el("li", r.state || ""), top = el("div", "newstop"), marks = el("div", "marks");
        top.appendChild(el("span", "name", r.title));
        var kind = NEWS_KINDS.filter(function (k) { return k[0] === r.kind; })[0];
        if (kind && !newsKind) top.appendChild(el("span", "kind k-" + r.kind, kind[2]));
        if (r.setting && now[r.setting]) top.appendChild(el("span", "now" + (now[r.setting] === "Off" ? " off" : ""), now[r.setting]));
        if (r.setting) {
          var go = el("button", "goto", "Show its switch");
          go.type = "button";
          go.addEventListener("click", function () { showSettingOf(r.setting); });
          top.appendChild(go);
        }
        li.appendChild(top);
        marks.appendChild(newsMark("good", "check", "Works", r.state === "good", function () {
          newsNoteOpen = "";
          call("set_news_tick", r.id, r.state === "good" ? "" : "good", "");
        }));
        marks.appendChild(newsMark("problem", "alert", "Problem", r.state === "problem", function () {
          newsNoteOpen = r.state === "problem" ? "" : r.id;
          call("set_news_tick", r.id, r.state === "problem" ? "" : "problem", "");
        }));
        li.appendChild(marks);
        if (r.try) li.appendChild(newsWords("Try", r.try));
        if (r.right) li.appendChild(newsWords("Right when", r.right));
        if (r.state === "problem") {
          var line = el("div", "noterow");
          if (newsNoteOpen === r.id || !r.note) {
            var box2 = el("input", "newsnote"), keep = el("button", "quiet", "Keep note");
            box2.type = "text";
            box2.maxLength = 300;
            box2.value = r.note;
            box2.placeholder = "What went wrong? Which mission, which minute?";
            box2.setAttribute("aria-label", "What went wrong with " + r.title);
            keep.type = "button";
            var send = function () { newsNoteOpen = ""; box2.blur(); call("set_news_tick", r.id, "problem", box2.value); };
            keep.addEventListener("click", send);
            box2.addEventListener("keydown", function (e) { if (e.key === "Enter") send(); });
            line.appendChild(box2);
            line.appendChild(keep);
          } else {
            var change = el("button", "goto", "Change note");
            change.type = "button";
            change.addEventListener("click", function () { newsNoteOpen = r.id; drawNews(); });
            line.appendChild(el("span", "said", "\u201C" + r.note + "\u201D"));
            line.appendChild(change);
          }
          li.appendChild(line);
        }
        ul.appendChild(li);
      });
      box.appendChild(ul);
      list.appendChild(box);
    });
    if (p && p.count && !list.firstChild) list.appendChild(el("p", "newsdone", "Nothing left to try. Well played."));
  }

  // ---- the Screenshots page: the game's screenshots by day; nothing here changes anything
  var shotsDrawn = null, picking = false, picked = {};

  function pickBar() {
    var names = Object.keys(picked), bytes = 0;
    names.forEach(function (n) { bytes += picked[n]; });
    $("pick-bar").hidden = !picking;
    $("pick-shots").setAttribute("aria-pressed", picking ? "true" : "false");
    $("pick-count").textContent = !names.length ? "Click the pictures you want to remove."
      : names.length + (names.length === 1 ? " picture picked, " : " pictures picked, ") + size(bytes) + ".";
    $("pick-bin").disabled = !names.length;
    $("pick-bin").classList.remove("sure");
    $("pick-bin").querySelector(".label").textContent = "Move to Recycle Bin";
    Array.prototype.forEach.call(document.querySelectorAll(".shottile"), function (t) {
      t.classList.toggle("picking", picking);
      t.classList.toggle("picked", picking && t.getAttribute("data-file") in picked);
    });
  }

  function drawShots() {
    var s = state && state.shots, mark = JSON.stringify(s);
    if (mark === shotsDrawn) return;
    shotsDrawn = mark;
    var list = $("shots-list");
    list.innerHTML = "";
    $("shots-lead").textContent = !s ? "The screenshots could not be read." : !s.found ? "The game has no Screenshots folder yet."
      : !s.count ? "No screenshots yet. Take one in a match with the game\u2019s screenshot key."
      : s.count + (s.count === 1 ? " picture, " : " pictures, ") + size(s.bytes) + " on disk. Newest first.";
    $("open-shots").hidden = !(s && s.found);
    var box = null, grid = null, last = "", count = null, n = 0;
    (s ? s.rows : []).forEach(function (r) {
      var when = new Date(r.when * 1000), words = day(r.when);
      if (words !== last) {
        last = words;
        n = 0;
        box = el("section", "shotday");
        var head = el("h3");
        head.appendChild(el("span", "", words));
        count = el("span", "n");
        head.appendChild(count);
        grid = el("div", "shotgrid");
        box.appendChild(head);
        box.appendChild(grid);
        list.appendChild(box);
      }
      count.textContent = String(++n);
      var tile = el("button", "shottile"), img = el("span", "img"), cap = el("span", "cap");
      var time = when.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
      tile.type = "button";
      tile.setAttribute("aria-label", "Screenshot of " + words + ", " + time);
      cap.appendChild(el("span", "", time));
      cap.appendChild(el("span", "", size(r.bytes)));
      tile.appendChild(img);
      tile.appendChild(cap);
      tile.setAttribute("data-file", r.file);
      tile.addEventListener("click", function () {
        if (picking) {
          if (r.file in picked) delete picked[r.file]; else picked[r.file] = r.bytes;
          pickBar();
          return;
        }
        openPicture(words + ", " + time, r.file + ", " + size(r.bytes), "shot_picture", r.file, function () { call("open_shot", r.file); },
          function () { call("remove_shot", r.file); });
      });
      lazyPicture(img, "shot_picture", r.file);
      grid.appendChild(tile);
    });
    var still = {};                                  // a picture that left the folder is no longer picked
    (s ? s.rows : []).forEach(function (r) { if (r.file in picked) still[r.file] = r.bytes; });
    picked = still;
    $("pick-shots").hidden = !(s && s.count);
    if (!(s && s.count)) picking = false;
    pickBar();
  }

  function showPage() {
    drawBackup();
    drawNews();
    $("news-page").hidden = page !== "news";
    $("page-news").setAttribute("aria-pressed", page === "news" ? "true" : "false");
    drawReplays();
    $("replays-page").hidden = page !== "replays";
    $("page-replays").setAttribute("aria-pressed", page === "replays" ? "true" : "false");
    drawShots();
    $("shots-page").hidden = page !== "shots";
    $("page-shots").setAttribute("aria-pressed", page === "shots" ? "true" : "false");
    drawKeys();
    drawMaps();
    $("maps-page").hidden = page !== "maps";
    $("page-maps").setAttribute("aria-pressed", page === "maps" ? "true" : "false");
    drawSaves();
    $("saves-page").hidden = page !== "saves";
    $("page-saves").setAttribute("aria-pressed", page === "saves" ? "true" : "false");
    $("keys-page").hidden = page !== "keys";
    $("page-keys").setAttribute("aria-pressed", page === "keys" ? "true" : "false");
    // Library: Chaos has add-ons and a contents list, another mod only the list, Zero Hour neither
    var chaos = !!(state && state.is_chaos), plain = !!state && state.mod === state.zero_hour;
    var shown = chaos ? tab : "contents";
    $("tabs").hidden = !chaos;
    $("chaos-only").hidden = !chaos || shown !== "addons";
    $("contents").hidden = plain || shown !== "contents";
    $("plain-note").hidden = !plain;
    document.querySelector(".mod").classList.toggle("bare", plain);
    $("tab-addons").setAttribute("aria-selected", shown === "addons" ? "true" : "false");
    $("tab-contents").setAttribute("aria-selected", shown === "contents" ? "true" : "false");
    $("mods-page").hidden = page !== "mods";
    $("settings-page").hidden = page !== "settings";
    $("page-mods").setAttribute("aria-pressed", page === "mods" ? "true" : "false");
    $("page-settings").setAttribute("aria-pressed", page === "settings" ? "true" : "false");
    $("mods-dot").hidden = !(state && state.pending && page === "settings");
    SECTIONS.forEach(function (s) {
      $("settings-" + s).hidden = s !== section;
      if (s === section) $("section-" + s).setAttribute("aria-current", "true");
      else $("section-" + s).removeAttribute("aria-current");
    });
    foldRows();
    drawUsage();
    markFound();
  }

  // ---- Settings, Find a setting: the rows are read from the page itself, so a new row is found without a line here
  // The pages in the order of the side menu: each has a button "section-<id>" and a box "settings-<id>". "screen" is Top
  // bar and pictures, the first of the six that were one page called Game screen.
  var SECTIONS = ["graphics", "sound", "controls", "screen", "rings", "girl", "buttons", "missions", "whole", "effects", "person",
    "patches", "storage", "usage"];
  var found = null;                   // { section, name, until }: the row to blink; a draw rebuilds the rows, so it is kept by name

  function settingRows() {
    var rows = [];
    SECTIONS.forEach(function (s) {
      var root = $("settings-" + s), group = "";
      var title = (root.querySelector(".title h2") || {}).textContent || "";
      Array.prototype.forEach.call(root.querySelectorAll("h3.part, .switches > li, .choice, .picture, .storage > li"), function (n) {
        if (n.matches("h3.part, li.head")) { group = n.textContent; return; }
        var gone = n.closest("[hidden]"), name = n.querySelector(".name");
        if ((gone && gone !== root && root.contains(gone)) || !name || n.parentNode.closest(".switches > li, .choice, .picture")) return;
        var note = n.querySelector(".note");
        rows.push({ section: s, group: group, node: n, name: rowName(n), fixed: n.classList.contains("fixed"),
          where: title + (group ? ", " + group : ""),
          words: (name.textContent + " " + (note ? note.textContent : "") + " " + group + " " + title).toLowerCase() });
      });
    });
    return rows;
  }

  // ---- Settings, the "More" lines: every draw builds the rows anew, so this runs after each one. The line itself and
  // whether it is open are kept here, by page and group.
  var folds = {};                     // "page/group" -> { open, line, button }
  var openFolds = sample && /more=1/.test(location.search);

  function foldRows() {
    var groups = {};
    settingRows().forEach(function (r) {
      var key = r.section + "/" + r.group;
      (groups[key] = groups[key] || []).push(r);
    });
    var folded = function (r) { return SET_ONCE.indexOf(r.name) >= 0; };
    Object.keys(folds).forEach(function (key) {                 // its rows are not there now, e.g. without a settings folder
      if (!(groups[key] || []).some(folded)) folds[key].line.remove();
    });
    Object.keys(groups).forEach(function (key) {
      var rows = groups[key], once = rows.filter(folded);
      if (!once.length) return;
      // the group's end: in a list with heads of its own after its last row, else before the next group of the page
      var end = rows[rows.length - 1].node, page = $("settings-" + rows[0].section);
      var inList = !!end.parentNode.querySelector(":scope > li.head"), fold = folds[key];
      if (!fold) {
        fold = folds[key] = { open: openFolds, line: el(inList ? "li" : "div", "more"), button: el("button") };
        fold.button.type = "button";
        fold.button.id = "more-" + Object.keys(folds).length;            // a draw gives the keyboard's place back by it
        fold.button.addEventListener("click", function () { fold.open = !fold.open; foldRows(); });
        fold.line.appendChild(fold.button);
      }
      if (!inList) {
        while (end.parentNode !== page) end = end.parentNode;
        while (end.nextElementSibling && end.nextElementSibling !== fold.line && !end.nextElementSibling.matches("h3.part")) end = end.nextElementSibling;
      }
      if (end.nextElementSibling !== fold.line) end.parentNode.insertBefore(fold.line, end.nextElementSibling);
      once.forEach(function (r) { r.node.classList.toggle("folded", !fold.open); });
      fold.button.textContent = fold.open ? "Less" : "More (" + once.length + ")";
      fold.button.title = once.map(function (r) { return r.name; }).join(", ");
      fold.button.setAttribute("aria-expanded", fold.open ? "true" : "false");
    });
  }

  // ---- Settings, What you use: each change, opened page and search is told to Python, which counts it in a file on this
  // PC (cd.note_use). Told a moment later, so the row's own call goes first; no answer is waited for.
  function noteUse(kind, name) {
    setTimeout(function () {
      if (sample) window.sampleCall("note_use", [kind, name]);
      else if (api() && api().note_use) api().note_use(kind, name).catch(function () {});
    }, 0);
  }

  // One ear for every row, whatever its control is made of and whoever draws it: a new row needs no line here. Every
  // press counts, even one that is then refused because the game is open. Not counted: a press on the choice that is
  // already on, and a look at a row's picture.
  function rowPressed(e) {
    var t = e.target.closest(e.type === "click" ? "button" : "select, input");
    if (!t || t.disabled || t.matches(".shot, [role=radio][aria-checked=true]")) return;
    var row = t.closest(".switches > li, .choice:not(.inline), .picture, .fonts"), name = row && rowName(row);
    if (name) noteUse("change", name);
  }

  var searchTold = "";                // one search is told once: at its first hit, or when the box is left
  function tellSearch() {
    var words = $("settings-search").value.trim().toLowerCase();
    if (!words || words === searchTold) return;
    searchTold = words;
    noteUse("search", words);
  }

  // A page's name as the side menu says it.
  function sectionName(s) { return $("section-" + s).querySelector("span:not(.ic)").firstChild.textContent; }

  // The table: every row the search knows, but for Disk space, which has sizes and no settings. It only shows.
  var SEARCHES_KEEP = 200;            // as in tools/chaos_desk.py: a full list means "this many or more"
  var usageSort = "changed", usageDown = false;
  var USAGE_COLUMNS = ["name", "order", "changed", "found", "last"];

  function drawUsage() {
    if (!state || section !== "usage") return;
    var u = state.usage || { since: 0, rows: {}, sections: {}, searches: [] }, body = $("usage");
    var rows = settingRows().filter(function (r) { return r.section !== "storage"; }).map(function (r, i) {
      var c = u.rows[r.name] || { changed: 0, found: 0, last: 0 };
      return { name: r.name, page: sectionName(r.section), fixed: r.fixed, order: i, changed: c.changed, found: c.found, last: c.last };
    });
    var by = [usageSort, "changed", "found", "last", "order"];            // what is equal falls back to "least used first"
    rows.sort(function (a, b) {
      if (a.fixed !== b.fixed) return a.fixed ? 1 : -1;
      for (var i = 0; i < by.length; i++) {
        var x = a[by[i]], y = b[by[i]];
        if (x !== y) return (x < y ? -1 : 1) * (i === 0 && usageDown ? -1 : 1);
      }
      return 0;
    });
    USAGE_COLUMNS.forEach(function (c) {
      var head = $("usage-by-" + c).parentNode;
      if (c === usageSort) head.setAttribute("aria-sort", usageDown ? "descending" : "ascending");
      else head.removeAttribute("aria-sort");
    });
    $("usage-lead").textContent = (u.since ? "Counting since " + day(u.since) + "." : "Nothing is counted yet: change a row or search for one.")
      + " The numbers stay on this PC; nothing is sent anywhere.";
    $("usage-never").textContent = String(rows.filter(function (r) { return !r.fixed && !r.changed; }).length);
    $("usage-changed").textContent = String(rows.filter(function (r) { return r.changed; }).length);
    $("usage-searches").textContent = u.searches.length >= SEARCHES_KEEP ? SEARCHES_KEEP + "+" : String(u.searches.length);
    body.innerHTML = "";
    rows.forEach(function (r) {
      var tr = el("tr"), name = el("th", "", r.name);
      name.scope = "row";
      tr.appendChild(name);
      tr.appendChild(el("td", "", r.page));
      tr.appendChild(el("td", "n" + (r.changed ? " some" : ""), r.fixed ? "always on" : String(r.changed)));
      tr.appendChild(el("td", "n" + (r.found ? " some" : ""), String(r.found)));
      tr.appendChild(el("td", r.last ? "some" : "", r.last ? day(r.last) : r.fixed ? "" : "never"));
      body.appendChild(tr);
    });
  }

  function markFound() {
    if (!found) return;
    if (Date.now() > found.until || page !== "settings") {
      Array.prototype.forEach.call(document.querySelectorAll(".sheet .found"), function (n) { n.classList.remove("found"); });
      found = null;
      return;
    }
    var row = settingRows().filter(function (r) { return r.section === found.section && r.name === found.name; })[0];
    if (row && !row.node.classList.contains("found")) row.node.classList.add("found");
    return row;
  }

  function openSection(s) {
    if (s !== section) document.querySelector("#settings-page .sheet").scrollTop = 0;
    section = s;
    showPage();
    if (s === "storage") askStorage();
    if (s === "person" || s === "usage") call("state");                  // a fresh read
    noteUse("section", sectionName(s));
  }

  function goToSetting(row) {
    var fold = folds[row.section + "/" + row.group];
    if (fold && SET_ONCE.indexOf(row.name) >= 0) fold.open = true;        // it stands behind a "More" line
    section = row.section;
    found = { section: row.section, name: row.name, until: Date.now() + 2200 };
    showPage();
    if (section === "storage") askStorage();
    $("section-" + section).scrollIntoView({ block: "nearest" });         // the side menu may be longer than the window
    var hit = markFound();
    if (hit) hit.node.scrollIntoView({ block: "center" });
    setTimeout(markFound, 2300);
  }

  function drawSettingHits() {
    var words = $("settings-search").value.toLowerCase().split(/\s+/).filter(Boolean), list = $("settings-hits");
    list.innerHTML = "";
    var hits = !words.length ? [] : settingRows().filter(function (r) {
      return words.every(function (w) { return r.words.indexOf(w) >= 0; });
    });
    var inName = function (r) { return words.every(function (w) { return r.name.toLowerCase().indexOf(w) >= 0; }) ? 0 : 1; };
    hits.sort(function (a, b) { return inName(a) - inName(b); });
    hits.slice(0, 12).forEach(function (r) {
      var li = el("li"), btn = el("button", "", r.name);
      btn.type = "button";
      btn.appendChild(el("small", "", r.where));
      btn.addEventListener("click", function () {
        tellSearch();
        noteUse("found", r.name);
        goToSetting(r);
      });
      li.appendChild(btn);
      list.appendChild(li);
    });
    list.hidden = !hits.length;
    $("settings-nohit").hidden = !words.length || !!hits.length;
  }

  // ---- Settings, Disk space: asked for when the section opens (counting 200 map folders is not for every state)
  var storageAsked = false;

  function drawStorage(rows) {
    var list = $("storage"), total = 0, files = 0, most = 1;
    list.innerHTML = "";
    rows.forEach(function (r) { total += r.bytes; files += r.files; most = Math.max(most, r.bytes); });
    $("storage-lead").textContent = !rows.length ? "The game's folders could not be read."
      : "What the game's folders hold on this PC. Nothing here removes anything.";
    rows.forEach(function (r) {
      var li = el("li"), bar = el("span", "meter"), fill = document.createElement("i");
      li.appendChild(rowIcon(r.kind || r.what));
      li.appendChild(el("span", "name", r.what));
      fill.style.width = (r.bytes ? Math.max(1, Math.round(100 * r.bytes / most)) : 0) + "%";
      if (!r.bytes) fill.style.minWidth = "0";
      bar.appendChild(fill);
      li.appendChild(bar);
      li.appendChild(el("span", "size", r.bytes ? size(r.bytes) : "empty"));
      li.appendChild(el("span", "files", r.files + (r.files === 1 ? " file" : " files")));
      if (r.kind && r.files) {
        var b = el("button", "quiet out"), ic = el("span", "ic");
        b.type = "button";
        window.setIcon(ic, "folder");
        b.appendChild(ic);
        b.appendChild(document.createTextNode("Open folder"));
        b.setAttribute("aria-label", "Open folder: " + r.what);
        b.addEventListener("click", function () { call("open_folder", r.kind); });
        li.appendChild(b);
      } else li.appendChild(el("span", "", ""));
      list.appendChild(li);
    });
    if (rows.length) {
      var sum = el("li", "sum");
      rowHead(sum, "All together");
      sum.appendChild(el("span", "", ""));
      sum.appendChild(el("span", "size", size(total)));
      sum.appendChild(el("span", "files", files + " files"));
      sum.appendChild(el("span", "", ""));
      list.appendChild(sum);
    }
  }

  function askStorage() {
    if (storageAsked) return;
    storageAsked = true;
    $("storage-lead").textContent = "Counting\u2026";
    var done = function (rows) { storageAsked = false; if (page === "settings" && section === "storage") drawStorage(rows || []); };
    if (sample) done(window.sampleStorage());
    else if (api() && api().storage) api().storage().then(done, function () { done([]); });
    else done([]);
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
  $("restart").addEventListener("click", function () { call("restart"); });
  $("open-mod").addEventListener("click", function () { call("open_folder", "mod"); });
  $("open-maps").addEventListener("click", function () { call("open_folder", "maps"); });
  $("picture-choose").addEventListener("click", function () { call("choose_picture"); });
  $("picture-remove").addEventListener("click", function () { call("remove_picture"); });
  PICTURE_SIDES.forEach(function (side) {
    $("picture-choose-" + side).addEventListener("click", function () { call("choose_picture", side); });
    $("picture-remove-" + side).addEventListener("click", function () { call("remove_picture", side); });
  });
  $("font-folder").addEventListener("click", function () { call("choose_font_folder"); });
  $("girls-folder").addEventListener("click", function () { call("choose_girls_folder"); });
  $("page-mods").addEventListener("click", function () { page = "mods"; showPage(); });
  $("page-keys").addEventListener("click", function () { page = "keys"; showPage(); call("state"); });   // a fresh read
  $("page-saves").addEventListener("click", function () { page = "saves"; showPage(); call("state"); });
  $("page-maps").addEventListener("click", function () { page = "maps"; showPage(); call("state"); });
  $("page-shots").addEventListener("click", function () { page = "shots"; showPage(); call("state"); });
  $("open-shots").addEventListener("click", function () { call("open_folder", "shots"); });
  $("pick-shots").addEventListener("click", function () { picking = !picking; picked = {}; pickBar(); });
  $("pick-cancel").addEventListener("click", function () { picking = false; picked = {}; pickBar(); });
  $("pick-bin").addEventListener("click", function () {
    var b = $("pick-bin"), names = Object.keys(picked);
    if (!names.length) return;
    if (!b.classList.contains("sure")) {
      b.classList.add("sure");
      b.querySelector(".label").textContent = "Click again to move " + names.length + (names.length === 1 ? " picture" : " pictures");
      return;
    }
    pickBar();                                   // back to the first click; the pictures that stay remain picked
    call("remove_shots", names);
  });
  $("backup-now").addEventListener("click", function () { call("backup"); });
  $("open-backups").addEventListener("click", function () { call("open_folder", "backups"); });
  $("page-replays").addEventListener("click", function () { page = "replays"; showPage(); call("state"); });
  $("open-replays").addEventListener("click", function () { call("open_folder", "replays"); });
  $("page-news").addEventListener("click", function () { page = "news"; showPage(); call("state"); });
  $("news-open-only").addEventListener("click", function () { newsOpenOnly = !newsOpenOnly; drawNews(); });
  $("viewer-open").addEventListener("click", function () { if (viewerOpens) viewerOpens(); });
  $("viewer-bin").addEventListener("click", function () {
    if (!viewerBins) return;
    if (!$("viewer-bin").classList.contains("sure")) { binButton(true); return; }
    var go = viewerBins;
    viewerBins = null;
    $("viewer").close();
    go();
  });
  $("maps-search").addEventListener("input", filterMaps);
  $("notes-folder").addEventListener("click", function () { call("choose_guides_folder"); });
  $("saves-search").addEventListener("input", filterSaves);
  $("open-saves").addEventListener("click", function () { call("open_folder", "saves"); });
  $("keys-search").addEventListener("input", filterKeys);
  $("keys-edit").addEventListener("click", editPressed);
  $("keys-undo").addEventListener("click", function () { keyEdit.keys = {}; keyEdit.buttons = {}; keyEdit.open = null; redrawKeys(); });
  window.addEventListener("keydown", pressed, true);           // before the page's own shortcuts
  window.addEventListener("keyup", released, true);
  $("keys-search").addEventListener("focus", function () { if (keyEdit && keyEdit.open) openKey(null); });
  $("page-settings").addEventListener("click", function () {
    page = page === "settings" ? "mods" : "settings";
    showPage();
    if (page === "settings" && section === "storage") askStorage();
    if (page === "settings" && section === "usage") call("state");
  });
  $("settings-back").addEventListener("click", function () { page = "mods"; showPage(); $("page-settings").focus(); });
  $("log-toggle").addEventListener("click", function () { showLog = !showLog; draw(state); });
  $("tab-addons").addEventListener("click", function () { tab = "addons"; showPage(); });
  $("tab-contents").addEventListener("click", function () { tab = "contents"; showPage(); });
  SECTIONS.forEach(function (s) { $("section-" + s).addEventListener("click", function () { openSection(s); }); });
  ["click", "change"].forEach(function (what) {          // before the row's own work: that draws the row anew
    document.querySelector("#settings-page .sheet").addEventListener(what, rowPressed, true);
  });
  USAGE_COLUMNS.forEach(function (c) {
    $("usage-by-" + c).addEventListener("click", function () {
      usageDown = c === usageSort && !usageDown;
      usageSort = c;
      drawUsage();
    });
  });
  $("settings-search").addEventListener("input", function () { searchTold = ""; drawSettingHits(); });
  $("settings-search").addEventListener("blur", tellSearch);
  $("settings-search").addEventListener("keydown", function (e) {
    var first = document.querySelector("#settings-hits button");
    if (e.key === "Enter" && first) first.click();
    if (e.key === "ArrowDown" && first) { e.preventDefault(); first.focus(); }
    if (e.key === "Escape") { $("settings-search").value = ""; drawSettingHits(); }
  });
  $("settings-hits").addEventListener("keydown", function (e) {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    var all = Array.prototype.slice.call(document.querySelectorAll("#settings-hits button")), at = all.indexOf(document.activeElement);
    e.preventDefault();
    if (e.key === "ArrowUp" && at <= 0) $("settings-search").focus();
    else (all[at + (e.key === "ArrowDown" ? 1 : -1)] || all[at]).focus();
  });
  window.addEventListener("keydown", function (e) {
    if (e.ctrlKey && e.key.toLowerCase() === "f" && page === "settings") { e.preventDefault(); $("settings-search").focus(); $("settings-search").select(); }
  });
  // the game's own First Person page writes the same lines: a game started some other way may have changed them
  window.addEventListener("focus", function () { if (page === "settings" && section === "person" && !sliding) call("state"); });
  // the rows that stand in index.html
  Array.prototype.forEach.call(document.querySelectorAll("#settings-page .picture > .name"), function (n) {
    n.parentNode.insertBefore(rowIcon(n.textContent), n);
  });
  if (sample) {         // for looking at a page in a browser: ?state=normal&page=settings&section=screen
    page = (location.search.match(/page=(\w+)/) || [])[1] || "mods";
    if (["mods", "settings", "keys", "saves", "maps", "shots", "replays", "news"].indexOf(page) < 0) page = "mods";
    $("keys-search").value = decodeURIComponent((location.search.match(/find=([^&]+)/) || [])[1] || "");
    section = (location.search.match(/section=(\w+)/) || [])[1];           // an id of SECTIONS; ?more=1 opens the "More" lines
    newsKind = (location.search.match(/kind=(\w+)/) || [])[1] || "";       // ?kind=comfort: the What's new filter
    if (SECTIONS.indexOf(section) < 0) section = "graphics";
    tab = /tab=contents/.test(location.search) ? "contents" : "addons";
    if (/sfind=/.test(location.search)) window.addEventListener("load", function () {          // ?sfind=zoom[&sgo=1]: the settings search
      setTimeout(function () {
        $("settings-search").value = decodeURIComponent(location.search.match(/sfind=([^&;]+)/)[1]);
        drawSettingHits();
        var first = document.querySelector("#settings-hits button");
        if (/sgo=1/.test(location.search) && first) first.click();
      }, 120);
    });
    if (page === "settings" && section === "storage") window.addEventListener("load", function () { setTimeout(askStorage, 50); });
    if (/go=map/.test(location.search)) window.addEventListener("load", function () {          // ?go=map: the first save's map link
      setTimeout(function () { var l = document.querySelector("#saves-list .maplink"); if (l) l.click(); }, 80);
    });
    if (/pick=1/.test(location.search)) window.addEventListener("load", function () {          // ?pick=1: picking, three picked
      setTimeout(function () {
        $("pick-shots").click();
        Array.prototype.slice.call(document.querySelectorAll(".shottile"), 0, 3).forEach(function (t) { t.click(); });
      }, 50);
    });
    if (/view=shot/.test(location.search)) window.addEventListener("load", function () {       // ?view=shot: a screenshot, open
      setTimeout(function () {
        var tile = document.querySelector(".shottile");
        if (tile) tile.click();
        if (/sure=1/.test(location.search)) $("viewer-bin").click();
      }, 50);
    });
    if (/view=1/.test(location.search)) window.addEventListener("load", function () {      // ?view=1: the large picture, open
      setTimeout(function () { openViewer("Chaos Cameo Names Tactical", "Names and icons on the buttons"); }, 50);
    });
  }
  $("message-close").addEventListener("click", function () { call("dismiss"); });
  $("viewer-close").addEventListener("click", function () { $("viewer").close(); });
  $("viewer").addEventListener("click", function (e) { if (e.target === $("viewer")) $("viewer").close(); });   // the dark around it

  window.fieldDeskRefresh = function () { call("state"); };       // the window came back after a game
  if (sample || (api() && api().state)) call("state");
  else {
    $("mod-name").textContent = "Starting...";
    window.addEventListener("pywebviewready", function () { call("state"); });
  }
})();
