// Sample data for looking at the page in a browser, without Python. ?state=pending or ?state=busy show those states.
(function () {
  "use strict";
  var want = (location.search.match(/state=(\w+)/) || [])[1] || "normal";
  var notes = {
    "Chaos Avenger Reach": "Avengers shoot down missiles out to 180 instead of 100",
    "Chaos Cameo Names": "Names and icons on the buttons, unit numbers in tooltips",
    "Chaos Cameo Names Classic": "Names and icons on the buttons, unit numbers in tooltips (Classic look)",
    "Chaos Cameo Names Tactical": "Names and icons on the buttons, unit numbers in tooltips (Tactical look)",
    "Chaos Heavy Weapons Plant": "New building with Crazy Mod tanks and V4 Launchers; tidy China dozer menus",
    "Chaos Private Tweaks": "Generals Challenge only: money, a truce, strike warnings, a defense checklist",
    "Chaos Cameo Names Live": "Names written on the buttons by the game itself (small, no redrawn pictures)",
    "Chaos Vanguard Bar": "Vanguard's own sharp bottom bar, themed per faction",
    "Chaos Tooltip Marks": "Tooltips: the + STRONG vs. and - WEAK vs. lines stand out",
    "Chaos Zoom Out": "Camera rises to 450 (on Vanguard, Options.ini sets this instead)",
    "Classic Cameos for SW": "",
    "Ctrl Bar Pro": "The look of the bottom control bar"
  };
  var on = ["Chaos Avenger Reach", "Chaos Cameo Names Tactical", "Chaos Heavy Weapons Plant", "Chaos Private Tweaks",
            "Chaos Tooltip Marks", "Chaos Zoom Out", "Ctrl Bar Pro"];
  if (["pending", "busy", "refused"].indexOf(want) >= 0) on.splice(on.indexOf("Chaos Zoom Out"), 1);
  var state = {
    build: { ref: "try-all", commit: "2244d4e538cae4545581d39f2b3b62cb7d957357", sha256: "16BB9825" },
    zero_hour: "Zero Hour",
    mods: [{ name: "Zero Hour" }, { name: "Contra X" }, { name: "Shockwave Chaos", ours: true }],
    mod: "Shockwave Chaos",
    is_chaos: true,
    details: {
      archives: 24, bytes: 2254857830, built: 1797984000,
      rows: [
        { group: "Mod", name: "Shockwave Chaos 49", note: "The mod itself: generals, units, maps, sounds and menus", archives: 13 },
        { group: "Add-ons", name: "Chaos Cameo Names Tactical", note: notes["Chaos Cameo Names Tactical"], archives: 2 },
        { group: "Add-ons", name: "Chaos Heavy Weapons Plant", note: notes["Chaos Heavy Weapons Plant"], archives: 1 },
        { group: "Add-ons", name: "Tooltip pictures", note: "Colour pictures for the tooltips (our own Vanguard build only)", archives: 1 },
        { group: "Fixes", name: "Chaos for Vanguard fixes", note: "Lets Vanguard load Chaos's units and rules; straight bullets; fonts", archives: 1 }
      ]
    },
    addons: Object.keys(notes).map(function (n) {
      var look = n.indexOf("Chaos Cameo Names") === 0, bar = n === "Ctrl Bar Pro" || n === "Chaos Vanguard Bar";
      return { name: n, note: notes[n], on: on.indexOf(n) >= 0, look: look,
               group: look ? "Button names" : bar ? "Bottom bar" : "",
               ready: n !== "Classic Cameos for SW", needs_build: n === "Chaos Cameo Names Live",
               picture: look || n === "Chaos Heavy Weapons Plant" || n === "Chaos Vanguard Bar",
               wanted: ["Chaos Avenger Reach", "Chaos Private Tweaks", "Chaos Tooltip Marks"].indexOf(n) >= 0 };
    }),
    groups: ["Button names", "Bottom bar"],
    names: { names: true, badges: true, size: 100, sizes: [60, 80, 100, 120, 140, 160], live: false },
    pending: ["pending", "busy", "refused"].indexOf(want) >= 0,
    busy: want === "busy",
    progress: want === "busy" ? { what: "Copying V014_!!ChaosTooltipMarks.big", done: 16, total: 27 } : null,
    log: want === "busy" ? ["same   V001_!ShwW3D.big", "same   V002_!ShwVoice.big", "same   V008_!Shw_ini.big",
                            "remove V014_!!ChaosZoomOut.big (no longer wanted)", "copy   V014_!!ChaosTooltipMarks.big"] : [],
    patches: [
      { file: "340_ControlBarProZH.big", label: "ControlBar Pro", on: true, required: false, missing: false },
      { file: "340_ControlBarPro-Fix1440ZH.big", label: "ControlBar Pro - 1440 fixes", on: true, required: false, missing: false },
      { file: "!GXUI.big", label: "Generals Vanguard UI layouts (adds the Confirm Password field to Host Game)", on: false, required: false, missing: false },
      { file: "!!GXEmblemHD.big", label: "HD faction emblems (upscaled, original colours)", on: true, required: false, missing: false },
      { file: "500_900_CommunityPatch_CoreINI.big", label: "Community patch: the plain game's unit and building rules, with its fixes", on: true, required: true, missing: false }
    ],
    engine_fixes: [{ key: "PassengersOffGrid", name: "Passengers stay out of the collision grid", note: "A change of the map border no longer puts every passenger back in. It made GLA07 and GLA08 lag once Heroic Comanches flew.", on: true, required: true }, { key: "AiDozerSearchOnce", name: "The enemy looks for a dozer once, not once per lost building", note: "A computer player with a wrecked base and no dozer searched every unit and every unit type again for each building it wanted back, every 2 seconds. A small hitch on a steady beat.", on: true, required: true }],
    hud: { icons: true, bar: "usage", picture: false, theme: true },
    rings: true,
    ring_look: { look: "scope-lock", choices: ["Classic", "Lite", "Busy", "hud-glow", "bar-scope", "scope-ruler", "scope-lock", "dash-glow", "spokes", "zone", "soft-zone", "radar"], names: { "hud-glow": "A HUD Glow", "bar-scope": "B Bar Scope", "scope-ruler": "C Scope Ruler", "scope-lock": "D Scope Lock", "dash-glow": "E Dash Glow", "spokes": "F Spokes", "zone": "G Zone", "soft-zone": "H Soft Zone", "radar": "I Radar" }, ready: true },
    guard: { mode: "hold", choices: ["plain", "close", "hold"] },
    subtitles: true,
    subtitles_eva: true,
    aim_circles: true,
    unit_lines: { air_look: "arrow", air_looks: ["ring", "scope", "brackets", "arrow"], builders: true, air: "selected", orders: true, air_choices: ["off", "selected", "all"] },
    tooltip_card: true,
    tooltip_girl: true,
    selection_box: "units",
    build_tabs: "symbols",
    paths: { picture: "D:\\Pictures\\me.png", girls: "D:\\Pictures\\faction girls", font: "C:\\Users\\you\\Fonts" },
    card_size: { size: "compact", choices: ["large", "tight", "compact", "small"] },
    logo: { look: "metal", place: "corner" },
    general_look: "metal",
    medal_look: "metal",
    honor_look: "metal",
    portrait_look: "hd",
    both_generals: true,
    side_pictures: { usa: { on: true, path: "D:\\Pictures\\general-usa.png" }, china: { on: false, path: "" }, gla: { on: false, path: "" } },
    setting_pictures: ["aim circles", "both generals at the end", "build tabs", "challenge medals", "faction logo", "general icon", "general portrait", "selected units", "skirmish medals", "tooltip cards"].concat(["classic", "lite", "busy", "hud-glow", "bar-scope", "scope-ruler", "scope-lock", "dash-glow", "spokes", "zone", "soft-zone", "radar"].map(function (c) { return "ring look: " + c; })),
    looks: [        // cd.battle_looks("")
      {"part": "Blasts", "key": "NewFire", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "heat", "name": "New fire", "note": "Flames and fireballs roll and burn out instead of being one flat picture.", "cost": ""},
      {"part": "Blasts", "key": "BigBlasts", "value": 0, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "burst", "name": "Big 3D explosions", "note": "Fuel air bombs and the MOAB are one rolling cloud of fire, dust and smoke. Works with the Native renderer only.", "cost": ""},
      {"part": "Blasts", "key": "BigNukes", "value": 0, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "burst", "name": "Big 3D nukes", "note": "The Nuclear Missile raises a rolling 3D mushroom on a stem out of its white flash. Works with the Native renderer only.", "cost": ""},
      {"part": "Blasts", "key": "SmallNukes", "value": 0, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "burst", "name": "Small 3D nukes", "note": "Nuke Cannon shells, nuclear bomb trucks and dying reactors and nuclear tanks raise a small 3D mushroom. Works with the Native renderer only.", "cost": "Some FPS when many go off at once"},
      {"part": "Blasts", "key": "FireTrucks", "value": 0, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "burst", "name": "Fire blasts in 3D", "note": "The GLA bomb truck, oil derricks, refineries and some other buildings go up in a rolling 3D fire cloud. Trucks with anthrax keep their blue blast; the Demolition general's nuclear truck belongs to Small 3D nukes. Works with the Native renderer only.", "cost": ""},
      {"part": "Blasts", "key": "BattleScars", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "texture", "name": "Battle scars", "note": "Burn marks stay on the ground for 15 minutes.", "cost": ""},
      {"part": "Blasts", "key": "Craters", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "shadow-flat", "name": "Craters", "note": "Big blasts leave a dent in the ground. For the eye only: units drive over it as before.", "cost": ""},
      {"part": "Blasts", "key": "ShockwaveRings", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "rings", "name": "Shockwave rings", "note": "A ring of dust runs out from big blasts.", "cost": ""},
      {"part": "Blasts", "key": "GlowTracers", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "speed", "name": "Glowing bullets", "note": "Tracer bullets are streaks of light.", "cost": ""},
      {"part": "Blasts", "key": "CameraShakeStrength", "value": 100, "choices": [[0, "None"], [50, "Less"], [100, "Normal"], [200, "Strong"]], "flip": false, "icon": "pulse", "name": "Camera shake", "note": "How much the screen shakes from a blast near where you look.", "cost": ""},
      {"part": "Wrecks and bodies", "key": "TankDeaths", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "wrench", "name": "Turrets fly off", "note": "A tank that blows up throws its turret.", "cost": "Costs some FPS"},
      {"part": "Wrecks and bodies", "key": "PlaneSkid", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "plane", "name": "Skidding planes", "note": "A plane that is shot down slides over the ground with dust and sparks before it breaks up. It hurts nothing on its way. Not in LAN or online matches.", "cost": ""},
      {"part": "Wrecks and bodies", "key": "BurningWrecks", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "burst", "name": "Burning wrecks", "note": "Wrecks burn and glow before they go dark.", "cost": ""},
      {"part": "Wrecks and bodies", "key": "WrecksStay", "value": 150, "choices": [[0, "Off"], [50, "50"], [150, "150"], [300, "300"]], "flip": false, "icon": "tank", "name": "Wrecks stay", "note": "How many burnt out wrecks lie on the battlefield for the whole match; then the oldest sinks away. A building you put on one clears it. Not in LAN or online matches.", "cost": ""},
      {"part": "Wrecks and bodies", "key": "Ragdolls", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "aide", "name": "Limp bodies", "note": "Shot and blasted infantry fall limp instead of all falling the same way.", "cost": ""},
      {"part": "Wind and ground", "key": "Wind", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "wind", "name": "Wind", "note": "Trees sway in gusts and smoke drifts, all one way on a map.", "cost": "Costs some FPS"},
      {"part": "Wind and ground", "key": "BlowingSand", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "cloud", "name": "Blowing sand and snow", "note": "Streaks over the ground on desert and snow maps. Needs Wind.", "cost": ""},
      {"part": "Wind and ground", "key": "SmokeShadows", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "shadow-flat", "name": "Smoke shadows", "note": "Smoke darkens the ground under it.", "cost": ""},
      {"part": "Wind and ground", "key": "GroundDust", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "mountain", "name": "Dust follows the ground", "note": "Dust rings lie on hills instead of cutting through them.", "cost": ""},
      {"part": "Wind and ground", "key": "HelicopterDust", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "follow", "name": "Helicopter dust", "note": "Low helicopters blow dust, or spray over water.", "cost": ""},
      {"part": "Wind and ground", "key": "WaterWakes", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "waves", "name": "Boat wakes", "note": "Boats leave wakes, and things that fall in the water splash.", "cost": ""},
      {"part": "Fog and weather", "key": "SmoothFog", "value": 2, "choices": [[0, "Off"], [1, "A little"], [2, "Medium"], [3, "Soft"]], "flip": false, "icon": "fog", "name": "Round fog edge", "note": "The edge of the fog of war is a soft curve instead of square steps.", "cost": ""},
      {"part": "Fog and weather", "key": "ToxinFog", "value": 0, "choices": [[0, "Off"], [1, "Fast"], [2, "Fine"]], "flip": false, "icon": "cloud", "name": "3D toxin fog", "note": "Toxin and anthrax on the ground are rolling clouds. Works with the Native renderer only.", "cost": "Costs some FPS"},
      {"part": "Fog and weather", "key": "BetterSnow", "value": 1, "choices": [[0, "Off"], [1, "On"]], "flip": true, "icon": "star", "name": "Better snow", "note": "Deeper, softer snowfall on maps where it snows.", "cost": "Costs the most FPS"},
      {"part": "Fog and weather", "key": "Rain", "value": 0, "choices": [[0, "Off"], [1, "Some maps"], [2, "Every map"]], "flip": false, "icon": "drop", "name": "Rain", "note": "Rain on maps without snow. Some maps: picked by the map\u2019s name, always the same ones.", "cost": ""}
    ],
    first_person: [        // cd.first_person("", a game that knows them all)
      {"part": "", "key": "UnitEyes", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "eye", "name": "First person", "note": "Ctrl+E looks out of the eyes of the unit you selected. Off: the key does nothing."},
      {"part": "Soldier", "key": "PlaySoldier", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "aide", "name": "Play the soldier yourself", "note": "E in a soldier's eyes: walk, jump and shoot with it. Missions, challenges and skirmish."},
      {"part": "Soldier", "key": "PlaySoldierAtOnce", "value": 0, "usual": 0, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "play", "name": "Play at once", "note": "Ctrl+E on your own soldier starts to play it, without the E."},
      {"part": "Soldier", "key": "SoldierAlwaysRuns", "value": 0, "usual": 0, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "speed", "name": "Always run", "note": "The soldier runs, and walks while you hold Shift."},
      {"part": "Soldier", "key": "SoldierGun", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "gun", "name": "Gun in the hands", "note": "The soldier's gun and hands in the picture."},
      {"part": "Soldier", "key": "SoldierGunMoves", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "waves", "name": "Gun moves along", "note": "The gun swings a little when you walk and turn."},
      {"part": "Soldier", "key": "SoldierGunKicks", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "burst", "name": "Kick and fire", "note": "The gun jumps back at every shot, with fire at its end."},
      {"part": "Soldier", "key": "SniperScope", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "focus", "name": "Sniper scope", "note": "The right button looks through the scope of a sniper rifle."},
      {"part": "Soldier", "key": "SoldierGunSize", "value": 100, "usual": 100, "range": [60, 140], "flip": false, "unit": "%", "counts": true, "icon": "resize", "name": "Size of the gun", "note": "How much of the picture the gun fills."},
      {"part": "Picture and mouse", "key": "SoldierCross", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "aim", "name": "Cross in the middle", "note": "Red: an enemy you can hit. Orange: too far. Green: a friend."},
      {"part": "Picture and mouse", "key": "SoldierHealth", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "shield", "name": "Health and shots", "note": "The soldier's health and the shots left, at the bottom left."},
      {"part": "Picture and mouse", "key": "FirstPersonHelp", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "keyboard", "name": "Help with the keys", "note": "The keys at the bottom when you begin. H shows them any time."},
      {"part": "Picture and mouse", "key": "MouseUpsideDown", "value": 0, "usual": 0, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "mouse", "name": "Mouse up looks down", "note": "Up and down of the mouse are swapped."},
      {"part": "Picture and mouse", "key": "CloserStays", "value": 0, "usual": 0, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "right-click", "name": "Look closer stays on", "note": "One click of the right button looks closer, the next one goes back. Off: hold it."},
      {"part": "Picture and mouse", "key": "FirstPersonMouse", "value": 100, "usual": 100, "range": [20, 300], "flip": false, "unit": "%", "counts": true, "icon": "speed", "name": "Mouse speed", "note": "How fast the mouse turns your head."},
      {"part": "Picture and mouse", "key": "FirstPersonWidth", "value": 75, "usual": 75, "range": [60, 110], "flip": false, "unit": "\u00b0", "counts": true, "icon": "monitor", "name": "Width of the view", "note": "How many degrees you see from left to right."},
      {"part": "Tanks and cars", "key": "DriveTanks", "value": 1, "usual": 1, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "tank", "name": "Drive tanks", "note": "E in the eyes of a tank or a car: drive it, turn its turret and shoot. Missions, challenges and skirmish."},
      {"part": "Tanks and cars", "key": "DriveTanksBehind", "value": 0, "usual": 0, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "camera", "name": "Start behind it", "note": "You begin behind the tank, not in the commander's seat. The wheel changes it any time."},
      {"part": "Tanks and cars", "key": "DriveTanksLook", "value": 0, "usual": 0, "range": [0, 1], "flip": true, "unit": "%", "counts": true, "icon": "mouse", "name": "Mouse steers", "note": "W drives where you look, the tank turns there by itself. Off: A and D turn it."}
    ],
    escort: true,
    scene_skip: true,
    capture_bar: true,
    rally_remove: true,
    news_feed: true,
    map_counts: true,
    online_play: false,
    official_launcher: true,
    groups_all_fire: true,
    fair_eyes: false,
    rebuild_lost: true,
    order_queue: true,
    shift_build: true,
    rally_all: true,
    rally_inside: true,
    repeat_build: true,
    auto_save: { minutes: 5, choices: [0, 3, 5, 10] },
    quick_save: true,
    promotion: { speed: 100, choices: [50, 100, 150, 200, 300, 500] },
    salvage: { on: true, cost: 4000, seconds: 60 },
    girls: { on: true, good_news: true, tips: true, reminders: true, comfort: true, place: "bar", places: ["bar", "right", "left"], voices: true, have: ["usa_happy", "usa_panic"], missing: ["usa_calm", "usa_worried", "usa_angry", "china_calm", "china_happy", "china_worried", "china_panic", "china_angry", "gla_calm", "gla_happy", "gla_worried", "gla_panic", "gla_angry"], note: "" },
    supply_warn: true,
    girls: { on: true, good_news: true, tips: true, voices: true, have: ["usa_happy", "usa_panic"], missing: ["usa_calm", "usa_worried", "usa_angry", "china_calm", "china_happy", "china_worried", "china_panic", "china_angry", "gla_calm", "gla_happy", "gla_worried", "gla_panic", "gla_angry"], note: "" },
    recorder: true,
    report: { note: "" },
    claude: { state: "done", ready: true, note: "problem-2027-01-01-153012, about $0.21 of your Claude plan", folder: "C:\\Users\\you\\Documents\\GeneralsX\\GeneralsZH\\ProblemReports\\problem-2027-01-01-153012",
      answer: "What I found\nThe game stopped 41 minutes into a skirmish on Twilight Flame. The diary ends right after an automatic save started, and there is a crash note from the same second.\n\nMost likely cause\nThe automatic save ran while the game was out of memory: pc.txt shows 0.4 GB free with the page file, and the crash note names the save writer.\n\nWhat you can try now\nClose the browser before a long match. In Field Desk set Automatic saves to 10 minutes, so fewer saves are written.\n\nFor the modding chat\ndiary-tail.txt lines 371 to 398 ([GXREC] autosave begin, no end), ReleaseCrashInfo.txt line 3, pc.txt line 3." },
    zoom: { height: 450, choices: [310, 350, 400, 450, 500, 600] },
    steps: { now: 60, have: [60, 30] },
    hotkeys: { on: true, corner: "BottomLeft", corners: ["BottomLeft", "BottomRight", "TopLeft", "TopRight"] },
    strikes: { on: true, seconds: 60, attacks: true, choices: [30, 60, 90, 120] },
    font: { file: "D:\\Fonts\\Rajdhani-Bold.ttf", name: "Rajdhani-Bold.ttf", folder: "D:\\Fonts", fonts: ["ComicShannsMonoNerdFont-Regular.otf", "Rajdhani-Bold.ttf", "Tiny5-Regular.ttf"] },
    graphics: {
      size: want === "fullscreen" ? [1234, 777] : [2560, 1600],
      sizes: [[800, 600], [1024, 768], [1234, 777], [1280, 720], [1920, 1080], [1920, 1200], [2560, 1440], [2560, 1600]],
      display_mode: want === "fullscreen" ? "fullscreen" : "borderless", display_modes: ["borderless", "window", "fullscreen"],
      fullscreen_ok: want !== "fullscreen", max_fps: 0, max_fps_choices: [0, 120, 90], cool_card: { on: true, found: true },
      renderer: "native", smooth: 2, detail: "Custom", particles: 2500, textures: 0,
      shadows3d: false, shadows_flat: true, clouds: true, ground_light: true, soft_shore: true, trees: true, animations: true,
      heat: true, auto_particles: true, outlines: true,
      water_ra3: false, water_live: false, water_clear: false, ground: true, soft_fog: true, fx_light: false, governor: true,
      custom_only: ["shadows3d", "shadows_flat", "clouds", "ground_light", "soft_shore", "trees", "animations", "heat",
                    "auto_particles", "outlines", "particles", "textures"],
      choices: { renderer: ["classic", "native"], smooth: [0, 2, 4, 8], detail: ["Low", "Medium", "High", "VeryHigh", "Custom"],
                 particles: [500, 1500, 2500, 3000, 5000], textures: [0, 1, 2],
                 upscaler: ["off", "bilinear", "fsr1"], upscale_level: ["native", "quality", "balanced", "performance", "ultra"],
                 sharpness: [0, 20, 40, 60, 80, 100] },
      upscaler: want === "upscaled" ? "fsr1" : "off", upscaler_asked: "", upscale_level: want === "upscaled" ? "balanced" : "custom",
      upscale_percent: want === "upscaled" ? 59 : 67, sharpness: 20, shadow_map: false, leaf_edges: true,
      renderer_ran: ["native", ""], route: "dxvk vulkan-ok"
    },
    message: want === "refused" ? "Close the game first." : ""
  };
  // Stand-in pictures for looking at the page in a browser: drawn here, never the game's own art.
  window.sampleAddonPicture = function (name, large) {       // a drawing, so the page can be looked at without files
    if (/^ring look: /.test(name)) return "../../../previews/ring-look/" + name.slice(11) + ".jpg";   // the real pictures, when they are on this PC
    var hue = (name.length * 47) % 360, w = large ? 1200 : 480, h = large ? 900 : 270;
    var svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 " + w + " " + h + "'>"
      + "<rect width='100%' height='100%' fill='hsl(" + hue + ",30%,22%)'/>";
    for (var i = 0; i < 6; i++) svg += "<rect x='" + (w * (0.06 + i * 0.15)) + "' y='" + h * 0.2 + "' width='" + w * 0.12
      + "' height='" + w * 0.1 + "' rx='4' fill='hsl(" + hue + ",45%," + (38 + i * 5) + "%)'/>";
    return "data:image/svg+xml," + encodeURIComponent(svg + "</svg>");
  };

  window.samplePicture = function (name) {
    if (name === "Contra X") return "";
    var real = (location.search.match(/pic=([^&]+)/) || [])[1];           // a local file, to try a real picture
    if (real) return decodeURIComponent(real);
    var warm = name === "Shockwave Chaos";
    var svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 800 600'>"
      + "<rect width='800' height='600' fill='" + (warm ? "#6b3a1f" : "#1d2f52") + "'/>"
      + "<path d='M0 250 800 120v480H0z' fill='" + (warm ? "#a4532a" : "#2b477a") + "'/>"
      + "<path d='M0 360 800 280v320H0z' fill='" + (warm ? "#3a2a24" : "#16233d") + "'/>"
      + "<g fill='#14181e'><path d='M330 300h250l32 18-21 24H344l-32-21z'/><path d='M386 300l14-32h125l21 32z'/>"
      + "<path d='M420 268l8-24h70l12 24z'/><path d='M500 252h160v10H503z'/></g></svg>";
    return "data:image/svg+xml," + encodeURIComponent(svg);
  };
  if (want === "many") {
    ["A Global Crisis", "Contra 009 Final Patch 3 Hotfix 2 with the very long folder name", "Operation Firestorm", "Project Raptor",
     "Rise of the Reds", "ShockWave 1.201", "The End of Days", "Untitled", "Zero Hour Enhanced"].forEach(function (n) { state.mods.push({ name: n }); });
    state.mod = "Contra 009 Final Patch 3 Hotfix 2 with the very long folder name";
    state.is_chaos = false;
  }
  if (want === "plain") { state.mod = "Zero Hour"; state.is_chaos = false; }
  if (want === "nobuild") state.build = {};

  // The Keys page: rows as chaos_desk.keys_page shapes the real Chaos list.
  function mrow(folder, title, variant, saves) { return { folder: folder, title: title, variant: variant || "", saves: saves || 0, last: saves ? 1798153011 - 86400 * saves : 0,
    done: /0[1-5] Chaos Tank|0[1-9] Chaos Laser|10 Chaos Laser/.test(folder),
    guide: /Chaos Tank|11 Chaos Laser/.test(folder) ? "own" : /Chaos Nuke|Chaos Air Force/.test(folder) ? (folder[0] === "C" ? "Tank" : "Laser") : "" }; }
  function mset(side, general, n, variant, played) {
    var rows = [];
    for (var i = 1; i <= n; i++) rows.push(mrow(side + (i < 10 ? "0" : "") + i + " Chaos " + general, "Mission " + (i < 10 ? "0" : "") + i, variant, i === played ? 3 : 0));
    return { title: side + ": " + general, side: side, rows: rows };
  }
  state.maps = /maps=none/.test(location.search) ? { found: false, count: 0, sides: [], groups: [] } : {
    found: true, count: 79, notes: /notes=none/.test(location.search) ? { folder: "", count: 0 } : { folder: "D:\\Notes\\Generals", count: 41 }, sides: ["China", "USA", "GLA", "Missions", "Other"],
    groups: [mset("China", "Nuke", 12), mset("China", "Tank", 12, "", 6), mset("USA", "Laser", 12, "Unlocked", 11),
             mset("USA", "Air Force", 11), mset("GLA", "Toxin", 12), mset("GLA", "Stealth", 12, "Ver2"),
             { title: "Other missions", side: "Missions", rows: [mrow("[Mission] Avis Interitus", "Avis Interitus"), mrow("[Coop] North-Korea Conflict", "North-Korea Conflict", "Co-op"), mrow("Battle for Arthandir - Mission 1", "Battle for Arthandir - Mission 1")] },
             { title: "Skirmish and other maps", side: "Other", rows: [mrow("TwinRidgesZHv2", "TwinRidgesZHv2"), mrow("Quarry8ZHv1", "Quarry8ZHv1"), mrow("Crown32ZHv1", "Crown32ZHv1"), mrow("Desert Gauntlet v2", "Desert Gauntlet v2"), mrow("LastStand32ZHv1", "LastStand32ZHv1")] }] };
  state.options = { ranges: { music: [0, 100], sounds: [0, 100], sounds3d: [0, 100], voices: [0, 100], money: [0, 100], scroll: [5, 200], shot_quality: [50, 95], menu_battle: [0, 100] },
    sizes: [0, 5, 8, 12, 16], music: 70, sounds: 63, sounds3d: 70, voices: 70, money: 0, scroll: 100, shot_quality: 80,
    right_click: true, right_drag: true, double_click: false, retaliate: false, edge_scroll: true, keep_mouse: true,
    closest: 100, ground_far: 105, scroll_limit: false, menu_battle: 50,
    steps: { closest: { choices: [50, 75, 100, 150, 200], usual: 100 }, ground_far: { choices: [100, 105, 125, 150, 200], usual: 105 } },
    anchor: false, anchor_moves: true, money_rate: false, keep_replays: true, fps: 5, clock: 0, timer: 5 };
  state.shots = /shots=none/.test(location.search) ? { found: true, count: 0, bytes: 0, rows: [] } : { found: true, count: 14, bytes: 14 * 6200000, rows: [] };
  for (var si = 0; si < 14; si++) state.shots.rows.push({ file: "sshot_202612" + (25 - (si > 4 ? 1 : 0) - (si > 10 ? 1 : 0)) + "_09" + (59 - si * 3) + "14_" + (100 + si) + (si % 3 ? ".jpg" : ".png"),
    when: 1798153011 - si * 1700 - (si > 4 ? 86400 : 0) - (si > 10 ? 86400 : 0), bytes: si % 3 ? 900000 + si * 40000 : 9100000 });
  state.played = { mods: [{ mod: "Shockwave Chaos", week: 22380, total: 148500, sessions: 31 }, { mod: "Contra X", week: 0, total: 5400, sessions: 2 }], week: 22380, total: 153900 };
  window.sampleStorage = function () {
    return [{ what: "Screenshots", kind: "shots", bytes: 443000000, files: 65 }, { what: "Maps", kind: "maps", bytes: 211000000, files: 804 },
      { what: "Saved games", kind: "saves", bytes: 96000000, files: 41 }, { what: "Replays", kind: "replays", bytes: 47000000, files: 9 },
      { what: "Field Desk picture cache", kind: "", bytes: 9100000, files: 268 }, { what: "Backups", kind: "backups", bytes: 3200000, files: 174 },
      { what: "Game diary and logs", kind: "", bytes: 76000, files: 2 }];
  };
  state.backups = { folder: "D:\\Docs\\Field Desk backups", count: 3, last: "2026-12-20 201500", when: 1797721200, note: "" };
  state.news = { count: 6, open: 3, good: 2, problem: 1, kinds: { comfort: 3, play: 2, look: 1, fix: 0 }, groups: [
    { day: "2027-01-01", rows: [
      { id: "fair-eyes", kind: "play", title: "Fair eyes", setting: "Fair eyes", state: "", note: "", when: 0,
        try: "Play a mission and sit just outside an enemy base with long-range units.",
        right: "Enemies leave you alone until they see you or you hit them. Are the defenders too passive?" }] },
    { day: "2026-12-31", rows: [
      { id: "capture-bar", kind: "comfort", title: "Capture bar", setting: "Capture bar", state: "good", note: "", when: 1798700000,
        try: "Capture a building. Let an enemy capture one of yours. Walk the soldier off.",
        right: "A bar in your colour with the seconds left; the enemy's in their colour with a red blinking edge." },
      { id: "wrecks-stay", kind: "look", title: "Wrecks stay", setting: "", state: "problem", note: "GLA04, minute 40: tanks drove around a wreck pile", when: 1798700000,
        try: "Play a long match. The row is on Settings, Battle effects: Wrecks stay.",
        right: "Wrecks lie there to the end. Units drive freely and you can build on them." },
      { id: "scene-skip", kind: "comfort", title: "Skip scenes with Space", setting: "Skip scenes with Space", state: "", note: "", when: 0,
        try: "Start a mission with an opening scene (USA01, GLA06) and press Space.",
        right: "\"Space: skip\" stands in the bottom right corner and the scene runs to its end." },
      { id: "groups-all-fire", kind: "comfort", title: "Groups all fire", setting: "Groups all fire", state: "", note: "", when: 0,
        try: "Send 15 or more tanks at a building or a parked enemy.",
        right: "The back row fires too, and no tanks park inside each other." }] },
    { day: "2026-12-30", rows: [
      { id: "promotion-speed", kind: "play", title: "Promotion speed", setting: "Promotion speed", state: "good", note: "", when: 1798600000,
        try: "Set Promotion speed to 200% and start a new match.",
        right: "The gold ring fills twice as fast." }] }] };
  state.usage = /usage=none/.test(location.search) ? { since: 0, rows: {}, sections: {}, searches: [] } : { since: 1796200000, rows: {
    "Zoom-out height": { changed: 9, found: 2, last: 1798700000 }, "Ring look": { changed: 14, found: 1, last: 1798750000 },
    "Max FPS": { changed: 5, found: 0, last: 1798100000 }, "Tooltip card size": { changed: 2, found: 1, last: 1796300000 },
    "Font for the whole game": { changed: 3, found: 0, last: 1797000000 }, "New renderer": { changed: 4, found: 0, last: 1798500000 },
    "Faction girls": { changed: 1, found: 0, last: 1797500000 }, "Scroll speed": { changed: 2, found: 3, last: 1798000000 },
    "Strike warnings": { changed: 0, found: 1, last: 0 }, "Wrecks stay": { changed: 3, found: 0, last: 1798600000 } },
    sections: { "Graphics": 6, "Rings and warnings": 11, "Battle effects": 4 },
    searches: [{ words: "zoom", at: 1796900000 }, { words: "scroll", at: 1797900000 }, { words: "card size", at: 1796290000 }] };
  state.replays = { found: true, rows: [
    { file: "00000000.rep", folder: "Replays", when: 1798150000, seconds: 2710, map: "USA11 Chaos Laser - Soft", players: ["ME"], computers: ["Hard", "Hard", "Brutal"], bytes: 9400000, last: true, read: true },
    { file: "20261224_124235.rep", folder: "ArchivedReplays", when: 1798090875, seconds: 80, map: "CrownFlat32ZHv1", players: ["ME"], computers: ["Easy"], bytes: 927831, last: false, read: true },
    { file: "20261224_114820.rep", folder: "ArchivedReplays", when: 1798087582, seconds: 4118, map: "[Coop] North-Korea Conflict", players: ["ME", "PAL"], computers: ["Medium", "Medium"], bytes: 21384589, last: false, read: true },
    { file: "20261221_201809.rep", folder: "ArchivedReplays", when: 1797839000, seconds: 0, map: "", players: [], computers: [], bytes: 4096, last: false, read: false }] };
  var day0 = 1798153011;                                    // ?saves=none shows the page without a saves folder
  state.saves = /saves=none/.test(location.search) ? { found: false, rows: [] } : { found: true, rows: [
    { file: "00000041.sav", name: "usa11 chaos laser - soft", map: "usa11 chaos laser - soft.map", when: day0, bytes: 7439324, between: false, read: true, mod: "Shockwave Chaos", sure: true },
    { file: "00000040.sav", name: "usa11 chaos laser - unlocked", map: "usa11 chaos laser - unlocked.map", when: day0 - 33000, bytes: 4187306, between: false, read: true, mod: "Shockwave Chaos", sure: true },
    { file: "00000039.sav", name: "before the big push", map: "usa09 chaos laser - unlocked.map", when: day0 - 53000, bytes: 8924776, between: false, read: true, mod: "Shockwave Chaos", sure: false },
    { file: "00000031.sav", name: "China 06 done", map: "China06 Chaos Nuke.map", when: day0 - 400000, bytes: 120344, between: true, read: true, mod: "Shockwave Chaos", sure: false },
    { file: "00000007.sav", name: "00000007.sav", map: "", when: day0 - 900000, bytes: 3245926, between: false, read: false, mod: "", sure: false }
  ] };
  var wantKeys = (location.search.match(/keys=(\w+)/) || [])[1] || "";
  function kr(keys, name, more) { return Object.assign({ keys: keys, hold: false, name: name, description: "", yours: false }, more || {}); }
  state.keys = {
    can: wantKeys !== "nobuild", found: wantKeys !== "none" && wantKeys !== "nobuild",
    mod: wantKeys === "old" ? "C:\\Mods\\Contra X" : "C:\\Users\\you\\Documents\\GeneralsX\\GeneralsZH\\Mods\\Shockwave Chaos",
    same_mod: wantKeys !== "old", when: 1798116300, shown: 31,
    sections: [
      { title: "Camera", rows: [kr(["Numpad 8"], "Zoom in", { hold: true }), kr(["Numpad 2"], "Zoom out", { hold: true }),
        kr(["Numpad 4"], "Turn the camera left", { hold: true }), kr(["Numpad 6"], "Turn the camera right", { hold: true }),
        kr(["Numpad 5"], "Reset the camera"), kr(["H"], "Center on Command Center", { description: "Jumps to your Command Center." }),
        kr(["Space"], "Go to last radar event"), kr(["Ctrl", "Alt", "Shift", "T"], "Camera follows the selected unit")] },
      { title: "Saved views", rows: [kr(["Ctrl", "F1-F8"], "Set Bookmark"), kr(["F1-F8"], "View Bookmark")] },
      { title: "Groups", rows: [kr(["Ctrl", "0-9"], "Create Team"), kr(["0-9"], "Select Team"), kr(["Shift", "0-9"], "Add Team To Selection"), kr(["Alt", "0-9"], "View Team")] },
      { title: "Selecting", rows: [kr(["E"], "Select Matching Units"), kr(["Q"], "Select All"), kr(["Ctrl", "Right arrow"], "Select Next Unit"),
        kr(["Ctrl", "Left arrow"], "Select Previous Unit"), kr(["`"], "Select Next Worker"), kr(["Shift"], "Select only, give no order", { hold: true })] },
      { title: "Orders", rows: [kr(["S"], "Stop Object"), kr(["X"], "Scatter"), kr(["Ctrl", "F"], "Create Formation"), kr(["Ctrl", "C"], "Cheer"),
        kr(["Ctrl"], "Force attack", { hold: true }), kr(["Alt"], "Set waypoints", { hold: true })] },
      { title: "Screen", rows: [kr(["Esc"], "Options"), kr(["F9"], "Toggle Control Bar"), kr(["F10"], "Show or hide the Vanguard HUD", { yours: true }),
        kr(["F11"], "Show or hide the HUD overlay", { yours: true }), kr(["F12"], "Screenshot"), kr(["Tab"], "Diplomacy screen")] },
      { title: "Chat and beacons", rows: [kr(["Enter"], "Chat with everyone"), kr(["Backspace"], "Chat with allies"), kr(["Ctrl", "B"], "Place a beacon"), kr(["Delete"], "Delete the beacon")] },
      { title: "Speed and replay", rows: [kr(["F"], "Fast forward a replay")] },
      { title: "Vanguard extras", rows: [kr(["Ctrl", "A"], "Select all units"), kr(["Ctrl", "I"], "Select all infantry")] },
      { title: "Our build", rows: [kr(["Caps Lock"], "Range rings", { hold: true, description: "Shows the range of all your defenses." })] }
    ],
    free: [kr([], "Select the hero"), kr([], "Previous worker"), kr([], "Chat with players")], on: true, changes: 0, letters: {}, waiting: false
  };
  if (!state.keys.found) { state.keys.sections = []; state.keys.free = []; state.keys.shown = 0; }
  function eachKey(f) { state.keys.sections.forEach(function (s) { s.rows.forEach(f); }); state.keys.free.forEach(f); }
  eachKey(function (r) {                                    // as chaos_desk_keys.page adds it to each row
    var set = r.keys.some(function (c) { return /\d-/.test(c); }) || r.keys.join() === "Caps Lock" || (r.hold && /^(Ctrl|Alt|Shift)$/.test(r.keys.join()));
    r.id = set ? "" : r.name.replace(/\W+/g, "_").toUpperCase();
    r.fixed = set ? "The number row and F1-F8 stay together." : "";
    r.chord = r.wasChord = r.keys.length ? [r.keys.join("+"), "NONE"] : ["KEY_NONE", "NONE"];
    r.clear = !set && r.keys.length > 0;
    r.was = null;
  });
  // The questions of the Keys page that are not the state: the same answers in shape, much simpler rules.
  var sampleButtons = { A: { name: "War Factory", now: "a", was: "a" }, B: { name: "Barracks", now: "b", was: "b" }, N: { name: "Industrial Plant", now: "n", was: "n" },
    D: { name: "Base Defenses", now: "n", was: "n" }, L: { name: "Clear Mines", now: "l", was: "l" } };
  window.sampleKeys = function (name, args, rows, chord) {
    if (name === "key_menus") return { mod: state.mod, menus: [{ set: "S1", name: "Construction Dozer", side: "Tank General", building: false, buttons: ["A", "B", "N", "D", "L"] },
      { set: "S2", name: "Barracks", side: "Infantry General", building: true, buttons: ["A", "L"] }], buttons: JSON.parse(JSON.stringify(sampleButtons)) };
    if (name === "fix_letters") return args[0].D === args[0].N ? { D: "d" } : {};
    var word = args[2].slice(4), bare = { KPPLUS: "Numpad +" }[word] || word.replace(/^KP(\d)$/, "Numpad $1");
    var caps = ["CTRL", "ALT", "SHIFT"].filter(function (m) { return args[3].indexOf(m) >= 0; }).map(function (m) { return m[0] + m.slice(1).toLowerCase(); }).concat([bare]);
    var other = Object.keys(rows).filter(function (id) { return id !== args[1] && chord(id).caps.join() === caps.join(); })[0];
    return other ? { caps: caps, clash: { id: other, name: rows[other].name, swap: chord(args[1]).caps.length > 0, clear: rows[other].clear, why: "" } } : { caps: caps };
  };

  window.sampleCall = function (name, args) {
    if (name === "note_use") {                               // as cd.note_use counts
      var use = state.usage, at = Math.round(Date.now() / 1000);
      use.since = use.since || at;
      if (args[0] === "search") use.searches.push({ words: args[1], at: at });
      else if (args[0] === "section") use.sections[args[1]] = (use.sections[args[1]] || 0) + 1;
      else {
        var used = use.rows[args[1]] = use.rows[args[1]] || { changed: 0, found: 0, last: 0 };
        if (args[0] === "change") { used.changed++; used.last = at; } else used.found++;
      }
    }
    if (name === "toggle_addon") {
      var group = ""; state.addons.forEach(function (a) { if (a.name === args[0]) group = a.group; });
      state.addons.forEach(function (a) { if (a.name === args[0]) a.on = args[1]; else if (args[1] && group && a.group === group) a.on = false; });
      state.pending = true;
    }
    if (name === "pick_mod") { state.mod = args[0]; state.is_chaos = args[0] === "Shockwave Chaos"; }
    if (name === "dismiss") state.message = "";
    if (name === "set_hud") { if (args[0] === "icons") state.hud.icons = args[1]; else if (args[0] === "theme") state.hud.theme = args[1]; else state.hud.bar = args[1]; }
    if (name === "choose_picture") { if (args[0]) state.side_pictures[args[0]] = { on: true, path: "D:\\Pictures\\general-" + args[0] + ".png" }; else state.hud.picture = true; }
    if (name === "set_logo_look") state.logo.look = args[0];
    if (name === "set_general_look") state.general_look = args[0];
    if (name === "set_medal_look") state.medal_look = args[0];
    if (name === "set_honor_look") state.honor_look = args[0];
    if (name === "set_portrait_look") state.portrait_look = args[0];
    if (name === "set_both_generals") state.both_generals = args[0];
    if (name === "set_picture_logo") state.logo.place = args[0];
    if (name === "set_rings") state.rings = args[0];
    if (name === "set_ring_look") state.ring_look.look = args[0];
    if (name === "set_girls") state.girls.on = args[0];
    if (name === "set_girl_news") state.girls.good_news = args[0];
    if (name === "set_girl_tips") state.girls.tips = args[0];
    if (name === "set_girl_reminders") state.girls.reminders = args[0];
    if (name === "set_girl_comfort") state.girls.comfort = args[0];
    if (name === "set_girl_place") state.girls.place = args[0];
    if (name === "set_girl_voices") state.girls.voices = args[0];
    if (name === "set_steps") state.steps.now = args[0];
    if (name === "set_guard") state.guard.mode = args[0];
    if (name === "set_escort") state.escort = args[0];
    if (name === "set_scene_skip") state.scene_skip = args[0];
    if (name === "set_capture_bar") state.capture_bar = args[0];
    if (name === "set_rally_remove") state.rally_remove = args[0];
    if (name === "set_news_feed") state.news_feed = args[0];
    if (name === "set_map_counts") state.map_counts = args[0];
    if (name === "set_online_play") state.online_play = args[0];
    if (name === "set_groups_all_fire") state.groups_all_fire = args[0];
    if (name === "set_fair_eyes") state.fair_eyes = args[0];
    if (name === "set_rebuild_lost") state.rebuild_lost = args[0];
    if (name === "set_order_queue") state.order_queue = args[0];
    if (name === "set_shift_build") state.shift_build = args[0];
    if (name === "set_rally_all") state.rally_all = args[0];
    if (name === "set_rally_inside") state.rally_inside = args[0];
    if (name === "set_repeat_build") state.repeat_build = args[0];
    if (name === "set_promotion_speed") state.promotion.speed = args[0];
    if (name === "set_auto_save") state.auto_save.minutes = args[0];
    if (name === "set_quick_save") state.quick_save = args[0];
    if (name === "set_subtitles") state.subtitles = args[0];
    if (name === "set_battle_look") state.looks.forEach(function (r) { if (r.key === args[0]) r.value = args[1]; });
    if (name === "set_all_battle_looks") state.looks.forEach(function (r) { if (r.key !== "CameraShakeStrength") r.value = !args[0] || r.key === "Rain" || r.key === "ToxinFog" || r.key === "BigBlasts" || r.key === "BigNukes" || r.key === "SmallNukes" || r.key === "FireTrucks" ? 0 : r.key === "SmoothFog" ? 2 : 1; });
    if (name === "set_first_person") state.first_person.forEach(function (r) { if (r.key === args[0]) r.value = args[1]; });
    if (name === "reset_first_person") state.first_person.forEach(function (r) { r.value = r.usual; });
    if (name === "set_first_person" || name === "reset_first_person") {      // as cd.first_person counts them
      var pv = {}, needs = { PlaySoldierAtOnce: "PlaySoldier", SoldierAlwaysRuns: "PlaySoldier", SoldierCross: "PlaySoldier", SoldierHealth: "PlaySoldier",
        SoldierGunMoves: "SoldierGun", SoldierGunKicks: "SoldierGun", SniperScope: "SoldierGun", SoldierGunSize: "SoldierGun", DriveTanksBehind: "DriveTanks", DriveTanksLook: "DriveTanks" };
      state.first_person.forEach(function (r) { pv[r.key] = r.value; });
      state.first_person.forEach(function (r) { r.counts = r.key === "UnitEyes" || (pv.UnitEyes !== 0 && (!needs[r.key] || pv[needs[r.key]] !== 0)); });
    }
    if (name === "set_subtitles_eva") state.subtitles_eva = args[0];
    if (name === "set_aim_circles") state.aim_circles = args[0];
    if (name === "set_unit_line") state.unit_lines[args[0]] = args[1];
    if (name === "set_tooltip_card") state.tooltip_card = args[0];
    if (name === "set_tooltip_girl") state.tooltip_girl = args[0];
    if (name === "set_build_tabs") state.build_tabs = args[0];
    if (name === "set_selection_box") state.selection_box = args[0];
    if (name === "set_card_size") state.card_size.size = args[0];
    if (name === "set_salvage") state.salvage.on = args[0];
    if (name === "set_supply_warn") state.supply_warn = args[0];
    if (name === "choose_girls_folder") state.girls.note = "2 pictures taken";
    if (name === "set_names") state.names[args[0]] = args[1];
    if (name === "use_my_keys") state.keys.on = args[0];
    if (name === "save_keys") {
      eachKey(function (r) {
        var e = args[0].keys[r.id];
        if (!e) return;
        r.was = r.was || r.keys;
        r.keys = e.key === "KEY_NONE" ? [] : ["CTRL", "ALT", "SHIFT"].filter(function (m) { return e.mods.indexOf(m) >= 0; }).map(function (m) { return m[0] + m.slice(1).toLowerCase(); }).concat([e.key.replace("KEY_", "").replace("NONE", "").split("+").pop()]);
        r.chord = [e.key, e.mods];
        r.yours = true;
        state.keys.changes++;
      });
      Object.keys(args[0].buttons).forEach(function (b) { sampleButtons[b].now = args[0].buttons[b] || sampleButtons[b].was; state.keys.letters[b] = sampleButtons[b].now; state.keys.changes++; });
      state.keys = JSON.parse(JSON.stringify(state.keys));
      state.keys.waiting = true;
    }
    if (name === "set_strikes") state.strikes[args[0]] = args[1];
    if (name === "set_hotkeys") state.hotkeys[args[0]] = args[1];
    if (name === "set_recorder") state.recorder = args[0];
    if (name === "report_to_claude") state.claude = { state: "busy", ready: true, note: "problem-2027-01-01-153012", folder: "", answer: "" };
    if (name === "problem_report") state.report = { note: "problem-2027-01-01-120409.zip, 31 files, 2840 KB" };
    if (name === "set_zoom") state.zoom.height = args[0];
    if (name === "set_font") { state.font.name = args[0]; state.font.file = args[0] ? "D:\\Fonts\\" + args[0] : ""; }
    if (name === "remove_picture") { if (args[0]) state.side_pictures[args[0]] = { on: false, path: "" }; else state.hud.picture = false; }
    if (name === "set_graphics") {
      state.graphics[args[0]] = args[1];
      if (args[0] === "upscaler" && args[1] !== "off" && state.graphics.upscale_level === "custom") state.graphics.upscale_level = "quality";
      if (args[0] === "size") state.graphics.fullscreen_ok = !(args[1][0] === 1234);
    }
    if (name === "choose_guides_folder") state.maps.notes = { folder: "D:\\Notes\\Generals", count: 41 };
    if (name === "set_map_done") state.maps.groups.forEach(function (g) { g.rows.forEach(function (r) { if (r.folder === args[0]) r.done = args[1]; }); });
    if (name === "backup") state.backups = { folder: "D:\\Docs\\Field Desk backups", count: 4, last: "2026-12-25 121004", when: 1798153011, note: "58 files copied to 2026-12-25 121004" };
    if (name === "remove_shots") { state.shots.rows = state.shots.rows.filter(function (r) { return args[0].indexOf(r.file) < 0; }); state.shots.count = state.shots.rows.length; }
    if (name === "remove_shot") { state.shots.rows = state.shots.rows.filter(function (r) { return r.file !== args[0]; }); state.shots.count = state.shots.rows.length; }
    if (name === "set_news_tick") {
      var tally = { "": 0, good: 0, problem: 0 };
      state.news.groups.forEach(function (g) { g.rows.forEach(function (r) {
        if (r.id === args[0]) { r.state = args[1]; r.note = args[1] === "problem" ? args[2] : ""; }
        tally[r.state]++;
      }); });
      state.news.open = tally[""]; state.news.good = tally.good; state.news.problem = tally.problem;
    }
    if (name === "set_option") state.options[args[0]] = args[1];
    if (name === "set_display_mode") state.graphics.display_mode = args[0];
    if (name === "set_cool_card") state.graphics.cool_card.on = args[0];
    if (name === "set_max_fps") state.graphics.max_fps = args[0];
    return state;
  };
})();
