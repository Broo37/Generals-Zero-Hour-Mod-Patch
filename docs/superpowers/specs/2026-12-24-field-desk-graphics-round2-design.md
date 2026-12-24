# Field Desk Graphics box, round two: the second settings file (design, 2026-12-24)

Follows `2026-12-24-field-desk-graphics-design.md` (round one, `Options.ini`). Planned in the field-desk-app chat;
built by the `vanguard-mod-manager` chat after round one is in. Small change: three more rows groups in the same box.

## Why

Vanguard keeps a few graphics settings in a second file, `GXGraphics.ini` (same folder, same `Key = value` format),
because the game's own Options screen would write over them in `Options.ini`. The user asked for round two ("go round
two bro"). One of them matters for a worry the user has had for weeks (FPS at 2560 x 1600, zoom-out, the USA07 lag):
the upscaler draws the 3D world smaller and stretches it, which is the biggest FPS lever Vanguard has.

## What is in the file (checked in `GXGraphicsSettings.cpp` / `.h`, fork `my-build` 727254f)

| Key | Game accepts | Default | Offer? |
|---|---|---|---|
| `GXUpscaler` | `off`, `bilinear`, `fsr1` work; `fsr3`, `dlss`, `xess`, `metalfx` fall back to off in this build | `off` | Yes |
| `GXUpscaleQuality` | `native` 100 %, `quality` 67 %, `balanced` 59 %, `performance` 50 %, `ultra` 33 %, `custom` | `custom` | Yes, the five presets |
| `GXRenderScale` | 33-100, only with quality `custom` | 67 | No: the presets cover it |
| `GXUpscaleSharpness` | 0-100 | 20 | Yes |
| `GXShadowMap` | `on` / `off` (also 1/yes, 0/no) | `off` | Yes; new renderer only, needs a restart |
| `GXAlphaToCoverage` | `yes` / `no` (also on/1, off/0) | `yes` | Yes; new renderer with Smooth edges 2x or more only |
| `GXRemastered` | bool | off | **No.** The source says the remastered look is not drawn yet (`GX_REMASTERED_UI 0`, "0 until a real REMASTERED look is drawn"); the key only flips an empty hook |
| `GXFrameGen`, `GXReflex` | need a Streamline build | 0 | **No.** The staged exe is not one |

The user has no `GXGraphics.ini` today, so every row starts at the game's default.

## Approaches

| | What | Trade-off |
|---|---|---|
| **Same box, second file (picked: the only sensible way)** | The rows join the Graphics box; the reader and writer of round one get a file per row | Small; one place for all graphics |
| A separate "Advanced" box | Its own box on the sheet | More to scroll, and the upscaler is not an advanced thing for this user: it is the FPS fix |
| Write the keys into `Options.ini` | One file | Wrong: the game reads them only from `GXGraphics.ini` |

## The rows (planner's calls)

A fourth group in the Graphics box, **Speed and extras**, after Water and ground:

| Row | Control | Choices | Written to `GXGraphics.ini` |
|---|---|---|---|
| Upscaler | buttons | Off / Simple / FSR | `GXUpscaler = off` / `bilinear` / `fsr1` |
| Upscale level | dropdown | Full size / Quality / Balanced / Performance / Fastest | `GXUpscaleQuality = native` / `quality` / `balanced` / `performance` / `ultra` |
| Upscale sharpness | dropdown | 0 / 20 / 40 / 60 / 80 / 100 | `GXUpscaleSharpness` |
| Sun shadow map | switch | on / off | `GXShadowMap = on` / `off` |
| Smooth leaf and fence edges | switch | on / off | `GXAlphaToCoverage = yes` / `no` |

- Row lines: Upscaler "Draws the 3D world smaller and stretches it: more FPS, a softer picture. The bars and text
  stay sharp." Upscale level shows the percent ("Balanced: 59 % per side").
- Upscale level and sharpness are greyed while Upscaler is Off ("Pick an upscaler first").
- **Switching the upscaler on writes `GXUpscaleQuality` first** when the key is absent or `custom` (`quality`), so
  Field Desk never leaves the game on the hidden `custom` + render-scale pair. A `custom` already in the file is
  shown as "Custom (NN %)" until the user picks a preset.
- Sun shadow map and Smooth leaf edges are greyed with "New renderer only" while New renderer is Classic; Smooth
  leaf edges also while Smooth edges is Off.
- Reading: values in any case; an upscaler the build cannot run (`dlss`, `fsr3`, ...) is shown as "Off (this build
  cannot run dlss)".
- Same rules as round one: gate first (settings folder, game closed), one key per write, other lines kept,
  `_hud_write(user_dir, key, value, "GXGraphics.ini")`. All of these are read once at game start.

## Not checked in game

- Whether the upscaler also runs on the Classic renderer (the code path does not ask for the new one, so it is
  offered on both), and whether sharpness changes anything with Simple.
- How much FPS each level gives on this PC. First user check below.

## Tests

As round one: defaults with no file; each row writes its exact text and reads it back; odd case read; refusals
(bad value, game running, no folder); other lines of `GXGraphics.ini` kept; upscaler on writes the level first when
absent or `custom`; `Options.ini` is never touched by these rows.

## Checks for the user

1. Upscaler FSR + Balanced, play a heavy map: FPS up, picture a bit softer, bars and text as sharp as before.
2. Upscale level Fastest: clearly blurry world. Back to Quality.
3. Sun shadow map on (New renderer Native): shadows look different; say if you like it and what FPS does.
4. Upscaler Off again: the picture is exactly as before.

## Left to the builder

Wording, layout, names; whether the group folds. If check 1 shows the upscaler does nothing on Classic, grey it there.
