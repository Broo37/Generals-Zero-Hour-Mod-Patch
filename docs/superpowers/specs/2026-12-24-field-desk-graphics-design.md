# Field Desk: a Graphics box (design, 2026-12-24)

Planned in the brainstorming chat; to be built by the `vanguard-mod-manager` chat on branch `vanguard-mods-list`
(Field Desk is not on `main` yet). This file was written in the main checkout: the builder takes it onto its branch.

## Why

The user plays our own Vanguard build through Field Desk and wants one window. The only thing they have opened
Vanguard's own launcher for is graphics ("the last time i used is setting about graphics"), and they are new to
Vanguard, so they do not know yet what each setting does. Vanguard's launcher is closed source; its settings are plain
text files in the game's settings folder (`Documents\GeneralsX\GeneralsZH`), which Field Desk already writes
(`GXHud.ini`, `GXRings.ini`, `Options.ini` for the Zoom-out row).

## Goals

- A **Graphics** box in Field Desk: one row per graphics setting, each with one plain line saying what it does and
  what it costs.
- Every row offers only values the game accepts, checked in the game source (table below).
- The user no longer needs Vanguard's launcher for graphics.

## Non-goals (this round)

- Sound, keys, camera, network settings. The "Game settings" button stays for them and for updating Vanguard.
- `GXGraphics.ini` settings (remastered look, shadow map, upscaler, render scale, sharpness): second round, see the
  end. Frame generation and Reflex: the staged exe is not a Streamline build, never offer them.
- Brightness (`Gamma`): it only works in exclusive fullscreen.
- Texture filter rows: absent, the game already uses the best (anisotropic 16x).
- Strength sliders for the water looks, `GXInfantryLight`, `GXLookGovernorFps`, `ResolutionFontAdjustment`, `FPSLimit`.

## Anti-goals

- A choice that can stop the game from starting. So `GXGraphicsBackend` is never written (`dxvk` skips the crash
  fallback), and Fullscreen only offers screen sizes the monitor reports.
- Losing or changing any other line of `Options.ini`.
- Writing while the game runs: the game's Options menu holds an old copy of the file and would write over us.
- Preset buttons that hide what they change (approach B, not picked).

## Approaches

| | What | Trade-off |
|---|---|---|
| **A. Graphics box (picked by the user, "yes bro A")** | One row per setting, written straight to `Options.ini` | Medium job; teaches what each setting does |
| B. Presets only | Three buttons (Sharp / Balanced / Fast) | Small, but hides what changes and gives no single-setting control |
| C. Everything | Graphics + sound + keys + camera | Big; mostly settings the user has never opened |

## What the user decided

- Field Desk takes over game settings from Vanguard's launcher; graphics only for now.
- Approach A.
- This chat plans; the `vanguard-mod-manager` chat builds.

Everything below is my proposal (the planner's calls), not something the user picked row by row. They saw a rough
sketch of the box with placeholder choices and agreed to the idea.

## The rows

Field Desk words on the left; the builder may polish wording. "Custom only" rows are shown greyed with "pick Custom
to change" when Detail is not Custom (the game ignores them then, `GameLOD.cpp::init` 396-411).

**Controls** (user, 2026-12-24: "some of settings can you make dropdown bro?"; which rows is the planner's pick):
a row with four or more choices is a dropdown (Screen size, Smooth edges, Detail, Particles, Textures); a row with
two or three named choices keeps buttons (Window, New renderer); on / off rows keep switches. A dropdown is new to
Field Desk's page: style it in the existing olive / khaki / brass look, and keep it usable with the keyboard.

### Screen

| Row | Choices | Written as |
|---|---|---|
| Screen size | The monitor's reported modes, 800x600 or larger, plus the current value if it is not in the list | `Resolution = W H` (a space; `1920x1080` does not parse) |
| Window | Borderless / Window / Fullscreen | Not a file key: Play adds nothing / `-win` / `-fullscreen` (`W3DDisplay.cpp` 548-582). Stored in Field Desk's own `settings.json` as `display_mode`, default `borderless` (what Play does today) |
| New renderer | Classic / Native | `GXRenderer = classic` / `native` |
| Smooth edges | Off / 2x / 4x / 8x | `AntiAliasing = 0` / `2` / `4` / `8` |

`GXDisplayMode` in the user's `Options.ini` is Vanguard's launcher's own note; the game never reads it. Field Desk
leaves it alone.

In Borderless any size is drawn and scaled to the monitor; in Fullscreen a size the monitor cannot show can end in a
Direct3D error at start. So with Fullscreen picked, a current size that the monitor does not report is shown as a
warning on the row, and Play refuses with "Pick a screen size your monitor has." until one is picked.

### Detail

| Row | Choices | Written as |
|---|---|---|
| Detail | Low / Medium / High / Very high / Custom | `StaticGameLOD = Low` / `Medium` / `High` / `VeryHigh` / `Custom` |
| 3D shadows (Custom only) | on / off | `UseShadowVolumes` |
| Flat shadows (Custom only) | on / off | `UseShadowDecals` |
| Cloud shadows (Custom only) | on / off | `UseCloudMap` |
| Ground lighting (Custom only) | on / off | `UseLightMap` |
| Soft shoreline (Custom only) | on / off | `ShowSoftWaterEdge` |
| Trees (Custom only) | on / off | `ShowTrees` |
| Extra animations (Custom only) | on / off | `ExtraAnimations` |
| Heat haze (Custom only) | on / off | `HeatEffects` |
| Fewer particles when FPS drops (Custom only) | on / off | `DynamicLOD` |
| Outline units behind buildings (Custom only) | on / off | `BuildingOcclusion` |
| Particles (Custom only) | 500 / 1500 / 2500 / 3000 / 5000 | `MaxParticleCount` |
| Textures (Custom only) | Full / Half / Quarter | `TextureReduction = 0` / `1` / `2` |

Under the Detail row, a line says what the picked preset means (Low: 500 particles, shadows, clouds, ground lighting
and soft shoreline off, half-size textures; Medium: 1500, all on but 3D shadows; High: 3000, all on; Very high: 5000,
all on).

**Switching Detail to Custom always writes `TextureReduction`** (the current value if it is 0, 1 or 2, else `0`).
Absent, the game's default is -1, and by the loader's reading textures can then shrink to about 32 pixels.

### Water and ground (Vanguard's new looks)

| Row | Choices | Written as | Note for the row's line |
|---|---|---|---|
| RA3-style water | on / off | `GXWaterRA3` | The tint needs Soft shoreline |
| Moving water | on / off | `GXWaterLive` | |
| Clearer water | on / off | `GXWaterClear` | Has no effect while RA3-style water is on |
| Remastered ground | on / off | `GXGround` | |
| Soft fog of war | on / off | `GXFogInterpolation` | |
| Bigger explosion light | on / off | `GXFxLight` | |
| Lower effects when FPS is low | on / off | `GXLookGovernor` | Never changes the saved settings |

A key missing from the file shows as the game's default: yes for all of these except `GXFxLight` (no) and
`GXRenderer` (classic), `AntiAliasing` (0), `MaxParticleCount` (2500), and yes for the Custom switches. A missing
`StaticGameLOD` is the game's own hardware pick: show "Game's pick" until the user chooses one.

### Status line (read only)

The first line of `gxgraphics.txt` in the settings folder, in plain words: `dxvk vulkan-ok` = "Graphics route: DXVK
(Vulkan works)"; `compat ...` = "Graphics route: safe mode (...)". The game writes this file; Field Desk never does.

## Rules for writing `Options.ini`

Checked in `Core\GameEngine\Source\Common\UserPreferences.cpp::load` and `OptionPreferences.cpp`:

- `Key = value`; key names are case-sensitive; no comments.
- **Switches are written `yes` / `no` only.** For the retail keys anything but `yes` is off (`1`, `true`, `on` too);
  when reading, treat exactly that way (case-insensitive `yes`), and for the `GX` switches also accept
  `1 / t / true / y / ok`.
- One key is changed per click; every other line is kept as it is. The game re-sorts the file itself, so line order
  does not matter. If a key is in the file twice the game takes the last: change that one.
- Reuse the existing one-key writer (`_hud_write(user_dir, key, value, OPTIONS_FILE)`) and the gate
  (`_hud_gate`: no settings folder, or the game runs, refuses with the usual messages), as the Zoom-out row does.
- Values are checked in Python against the lists above before anything is written ("That is not a ... choice.").

## How it fits Field Desk

- `tools/chaos_desk.py`: `graphics_settings(user_dir, ...)` (what the page draws) and `set_graphics(user_dir, what,
  value, running=None)`; `play_command(..., display_mode=...)` adds `-win` / `-fullscreen`.
- Monitor modes come from Windows (`EnumDisplaySettingsW` through `ctypes`), behind a parameter so tests pass a list.
- `tools/chaos_desk_app/app.py`: `Api.set_graphics`, `Api.set_display_mode`; the state gains a `graphics` block.
- Page: a "Graphics" box under "From Vanguard" on the sheet (these are the game's settings, not our add-ons), with
  the three groups above; the Custom rows fold away when Detail is not Custom. `sample.js` gets graphics data so the
  page can be checked in a browser.
- The "Game settings" button stays, with the caption "Sound, keys, updates: Vanguard's launcher".
- All changes show from the next game start (the water and ground rows from the next map, but they are still refused
  while the game runs).

## Tests (as the rest of Field Desk: temp folders, no real game)

- Each row: reads the default with no file / no key; reads each accepted value; writes exactly the listed text;
  refuses any other value, a missing settings folder and a running game.
- Writing one key keeps every other line byte for byte, including `GXDisplayMode` and unknown keys.
- Custom: switching to it writes `TextureReduction` when the key is absent or negative, and keeps 0 / 1 / 2.
- `play_command`: the three window choices give no flag / `-win` / `-fullscreen`; Fullscreen with a size outside the
  monitor list is refused.
- Resolution: `W H` parsing, the `x` form read as absent, the current odd size kept in the list.

## Checks for the user (after it is built)

1. The Graphics box shows your real values: 2560 x 1600, Borderless, Native, Smooth edges 2x, Detail Custom.
2. Switch Moving water on, Play, look at a map with water; switch it off again.
3. Pick Detail High: the Custom rows grey out. Pick Custom again: your old switches are back.
4. With the game running, change a row: "Close the game first.", nothing changes.
5. Open Vanguard's launcher afterwards: it shows the same graphics values.

## Small calls (the planner's, after a builder read the design)

- No `Resolution` key: the row says "Monitor's own size" (what Borderless draws then, `W3DDisplay.cpp` 1640-1662).
- Detail to Custom writes `TextureReduction` first, then `StaticGameLOD`, so a failure in between never leaves Custom
  without it.
- A Custom-only row is only greyed on the page while Detail is a preset; Python does not refuse it.
- A value in the file that is not one of the choices (a `MaxParticleCount` of 4000) is shown as "now 4000" beside
  the choices, as the Zoom-out row does.
- Monitor modes are the primary monitor's. If Windows reports none, Fullscreen is not refused (a failed query must
  not lock Play).
- `_hud_write` changes every line with the key, any case; the result is what the game reads, so reuse it.

## Left to the builder

- Wording of the row lines, layout inside the box, whether the Custom rows fold or grey.
- Function and field names.
- Whether check 5 holds for the Window row (Vanguard's launcher keeps its own `GXDisplayMode`; ours is separate).

## Second round (not now)

`GXGraphics.ini` in the same folder (`GXGraphicsSettings.cpp` 80-170): `GXRemastered` (yes/no, default off),
`GXShadowMap` (native renderer only), `GXUpscaler` (`bilinear` / `fsr1` only in this build), `GXUpscaleQuality`,
`GXRenderScale` (33-100), `GXUpscaleSharpness` (0-100), `GXAlphaToCoverage`. The file's exact format is not checked
yet.

## Source of the facts

Read on fork checkout `my-build` 727254f (the staged exe is from sibling commit 8752122; the files cited do not
differ in preference reads). `OptionPreferences.cpp` (getters, lines 71-1023), `GameLOD.cpp` (presets 248-275, Custom
396-411), `W3DDisplay.cpp` (display mode 548-582, anti-aliasing 1788, `gxFxLightOn` 3811, governor 2869),
`GXGraphicsSettings.cpp::nativeRendererRequested` 252, `Water\GXWater*Glue.inl`, `TerrainTex.cpp::gxgDecideForMap`
226, `W3DShroud.cpp` 160, `WinMain.cpp::gxPickD3D` 1195. Not run in game: the 32-pixel texture case, and how the menu
looks at odd screen sizes.
