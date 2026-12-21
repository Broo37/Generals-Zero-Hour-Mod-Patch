# Cameo Names: button art from the real models (design, 2026-12-21)

## Why

User 2026-12-21: "when you create new art, are you reading the real texture and unit/building shape so you can more
sharply generate the new art?" No: for the 18 own build-button pictures
(`2026-12-20-cameo-names-own-button-art-design.md`) Codex saw only Chaos's old 2D button picture, a few Chaos button
pictures for style, and a text line ("uses the Battlemaster tank model"). Where Chaos's model differs from that guess
the picture is wrong: the Command Tank is a casemate tank (no turret), the Air Support Center an office building with
a radio mast (not an airbase), the Flak Trooper the Stinger soldier with a launcher.

A throwaway test (scratchpad `w3d_spike\render.py`, 2026-12-21) rendered 17 of the 18 units straight from Chaos's
W3D models and textures, at the button angle, in 1-3 s each. User picks: "Yes, make it a tool", "Redraw all 18",
"Approve, plan it" (Fire Drill kept), "Codex poses them" (soldiers).

## Goals

1. A repo tool that renders any Chaos unit or building from its real model(s) and paint to a 600 x 480 PNG at the
   button-picture angle, with tests against the installed mod.
2. Codex redraws 17 of the 18 own-art pictures with the render as the shape reference; the user picks old or new
   per unit; picked ones are built and installed.

## Non-goals

- Fire Drill (`OwnArt_FireDrill`): a power button (`Command_UnderminerSuperweaponAttack`, no Object, no model). Keeps
  its picture (user's pick).
- Animation: soldiers render in their bind pose (T-pose); Codex draws the pose (user's pick). No animation reader.
- Contra, portraits, build queue, the Demolition Jarmen Kell: unchanged. Renders are never shipped in an archive.

## Anti-goals

- A unit picture changing without the user's pick. A render that silently drops a part (missing model, hierarchy or
  texture must stop the tool, like the builders' `...Mismatch` errors).

## Approaches

- **A. Python renderer in the repo (chosen):** W3D reader + numpy rasterizer (textured triangles, z-buffer, one sun),
  proven by the test. Adds numpy (installed: 2.5.3) next to Pillow.
- B. Blender + a W3D import add-on, scripted: nicer light, but a big install on a machine short of memory, and an
  outside add-on to keep working. Rejected.
- C. In-game screenshots by the user: no tool, but manual and uneven angles/light. Rejected (user picked the tool).

## The tool (decided in the test)

- **Model pick:** each `Draw = ...` module of the Object gives its `DefaultConditionState` model, else its
  `ConditionState = NONE` model, else its first; `None`/`NONE` skipped; all drawn at the Object's origin.
  Command Tank = `NVBtMstrBl` + `NVBtMstrBlB1`; Walking Stuka = `UVCamel` + `UVCamelS1` + `UVCamelW`;
  Air Support Center = `CBNUKEC_G`.
- **Files:** `Art\W3D\<model>.W3D` and `Art\Textures\<stem>.dds`, else `.tga`, looked up archive by archive like
  `cameo_names._archives` (Chaos folder, then Zero Hour, then Generals; sorted names, first hit wins). A hierarchy not
  in the model's file is `Art\W3D\<hierarchy>.W3D`.
- **W3D:** meshes (header 0x1F: attributes, name, container; vertices 0x02; triangles 0x20; influences 0x0E;
  shaders 0x29; vertex materials 0x2A/0x2D; texture names 0x30/0x31/0x32; first material pass 0x38 with vertex
  material ids 0x39, shader ids 0x3A, first texture stage 0x48 with texture ids 0x49 and UVs 0x4A), hierarchy 0x100
  (pivots 0x102, 60 bytes, quaternion x y z w, parents first), HLOD 0x700 (last LOD array 0x702 = full detail,
  sub-objects 0x704 = bone + `CONTAINER.MESH`). Skip meshes with attribute 0x1000 (hidden: smoke, flags, muzzle
  flashes) or 0x1, or a geometry type other than normal / skin; skins place each vertex by its influence bone.
  Skip additive / multiply shaders (DestBlend 1-3); alpha test where the shader asks or blends (cut at 0.5).
  Texture V is flipped (1 - v).
- **Look:** orthographic camera, azimuth 35 deg, elevation 45 deg (front toward the bottom left, like Chaos's
  cameos); light = 0.55 ambient + 0.6 sun; meshes named `HOUSECOLOR*` tinted by the side's colour (China 220,30,30;
  USA 40,90,230; GLA 40,170,40; by the Object's `Side`); 3x supersampling; cropped to what is drawn and centred at
  90 % x 88 % of the picture on a flat light grey.
- **Errors:** a missing model, hierarchy, or texture, or a chunk running past its parent, raises `W3DMismatch`.
- **Use:** a small command `render_unit.py <Object> [...] --out <folder>`.

## The redraw

- 17 units: Codex model gpt-6.3-astra (PowerShell codex-companion, as on 2026-12-20). Per unit: Image 1 = the render
  ("keep this exact machine or building: shape, parts, colours, markings"), Image 2 = the installed picture ("keep its
  idea; memes stay memes": Walking Stuka mech legs, Mega Man Cannon human cannonballs), Chaos style pictures as
  before. Soldiers: copy outfit, gear and colours, natural combat pose. Same rules as the first round: painted
  early-2000s RTS cameo look, 5:4, no text/logos/insignia, readable at 60 x 48, top-left 30 x 35 % and top-right
  corner free of the subject (badges).
- Output: git-ignored `dist\own-art\v3-real\` (renders, full-size and 600 x 480 pictures, prompts).
- Preview `previews/cameo-names-real-model-art.png`: per unit installed | render | new. The user picks per unit.
- Picked pictures replace `tools\pictures\ccn_<slug>.png`; rebuild the 3 Chaos looks; compare with the installed
  builds (only the picked units' buttons may differ); install (GenLauncher add-on folders need no UAC since
  2026-12-20) + Vanguard V017 on the user's go; docs, README, check row.

## Left to the builder

File layout inside the tool, how the chunk reader is shared with `crazy_mod._w3d_chunks`, exact test models beyond
the ones named here, the preview layout.

## As built (2026-12-21)

`tools/w3d_render.py` + `render_unit.py` (17 tests in `tests/test_w3d_render.py`); textures are looked up in Chaos,
Zero Hour and the original Generals folder (`ArtFiles.for_game` / `for_chaos`: the Battlemaster family's paint is
only in Generals' `Textures.big`). Codex redrew the 17; the user took 13 (Flak Trooper, Command Tank, Immolator
Cannon and Walking Stuka keep their round-2 pictures). The final review found the model pick incomplete: the game
applies each Draw module's default `HideSubObject` / `ShowSubObject` lines, so the tool now does too (and notes
spawned units); the 3 renders that changed (SCUD Position, Mega Man Cannon, Frog Rocket Launcher) were redrawn. Rebuilt looks differ from the installed ones in exactly the
13 units' 20 buttons. Details and hashes: `docs/cameo-names-install.md`, "Real-model pictures (2026-12-21)".
