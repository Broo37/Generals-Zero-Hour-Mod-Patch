# Cameo Names real-model art Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A repo tool renders any Chaos unit or building from its real W3D model(s) and textures at the button
angle; Codex redraws 17 own-art button pictures from those renders; the user's picks are built (install on their go).

**Architecture:** `tools/w3d_render.py` holds the W3D reader (chunks, meshes, hierarchy, HLOD), the numpy rasterizer
and the Object -> models step; `render_unit.py` is the command line (any Objects, or `--own-art` for the 17).
The redraw is a Codex round fed by the renders; nothing in `build_cameo_names.py` changes: picked pictures simply
replace `tools\pictures\ccn_<slug>.png`.

**Tech Stack:** Python 3.14, Pillow 12.3 (DDS/TGA reading), numpy 2.5 (new dependency), unittest against the
installed Chaos v49; Codex gpt-6.3-astra via PowerShell codex-companion.

**Spec:** `docs/superpowers/specs/2026-12-21-cameo-names-real-model-art-design.md` (spike: scratchpad
`w3d_spike\render.py`, `all18.py`; same chunk ids and look as the spec's "The tool" section).

## Global Constraints

- Renders and Codex outputs live in git-ignored `dist\own-art\v3-real\`; never shipped in an archive.
- Fire Drill (`OwnArt_FireDrill`) is not rendered or redrawn: 17 units. Soldiers stay in bind pose in renders.
- Missing model / hierarchy / texture, or a chunk past its parent: `W3DMismatch` (no silent skip).
- Look: azimuth 35, elevation 45, orthographic, light 0.55 + 0.6 * |n.sun|, sun (-0.45, 0.55, 0.70) normalised,
  team China (220,30,30) / USA (40,90,230) / GLA (40,170,40) / other (200,200,200), 3x supersampling, drawn area
  centred at 90 % x 88 %, background (204,209,217), output 600 x 480 RGB.
- New files LF (`tools/w3d_render.py`, `render_unit.py`, `tests/test_w3d_render.py`); `build_cameo_names.py` and
  `tools/cameo_names.py` are CRLF and are not edited.
- Search with `rg` only, never `grep`. Worktree `.claude\worktrees\cameo-real-model` only. PowerShell (Bash tool is
  broken here). One big python job at a time.
- Tests: `python -I -m unittest discover -s tests -t . -p "test_w3d_render.py"`; skip classes with
  `@unittest.skipUnless(HAVE_CHAOS, ...)` from `tests.paths` like the other files.

## Review Focus

- A soldier whose skeleton is in another file (`UISmsd_SKN` -> `UISMSD_SKL.W3D`): must load it, never draw bone-local
  vertices (Task 1 `test_skin_uses_separate_hierarchy`).
- A texture named `.tga` that only exists as `.dds` (`nvbtmstr.tga` -> `NVBtmstr.dds`-style): must resolve
  (Task 2 `test_texture_tga_name_finds_dds`).
- A Draw module whose models are all `None` or only construction states (AmericaAirControl `ModuleTag_02`): skipped
  (Task 3 `test_object_models`).
- Glow / muzzle-flash meshes that are visible but additive (`NVBTMSTRBLB1.MUZZLEFX01`): drawn nothing
  (Task 2 `test_additive_skipped`).
- Alpha-cut netting (Mega Man Cannon, Anti-Tank Redoubt): holes, not black sheets; checked by eye on the Task 4
  preview (no unit test).

---

### Task 1: W3D reader

**Files:** Create `tools/w3d_render.py`, `tests/test_w3d_render.py`

**Interfaces:**
- Produces:
  - `class W3DMismatch(ValueError)`
  - `chunks(data: bytes, off=0, end=None) -> Iterator[tuple[int, int, int, bool]]`: one level, (id, body, size,
    holds sub-chunks); `W3DMismatch` when a chunk runs past `end`.
  - `class ArtFiles`: `__init__(self, dirs)` (indexes with `cameo_names._archives(dirs)`), classmethod
    `for_chaos(chaos)` (uses `chaos._dirs`), `read(self, path) -> bytes | None` (case-insensitive, first archive wins).
  - `@dataclass Mesh`: `key` ("CONTAINER.MESH" upper), `attr: int`, `verts (N,3)`, `tris (M,3) int`,
    `infl (N,) int | None`, `shaders: list[bytes]` (16 each), `diffuse: list[np.ndarray]` (RGB 0-1),
    `tex_names: list[str]`, `shader_ids`, `tex_ids` (arrays, len 1 = all triangles), `uv (N,2) | None`.
  - `Part = namedtuple("Part", "mesh verts")` (`verts` in model space after bones).
  - `load_model(files: ArtFiles, name: str) -> list[Part]`: HLOD's last LOD array, hierarchy from the file or
    `Art\W3D\<hierarchy>.W3D`; skips attr & 0x1000, attr & 0x1, geometry types other than 0 / 0x20000; skins per
    vertex by influence bone. Missing model or hierarchy -> `W3DMismatch`.

- [ ] **Step 1: Write the failing tests** (`ModelTests`, real Chaos via `ArtFiles([CHAOS_DIR, GAME_DIR])`):
  - `test_command_tank_parts`: `[p.mesh.key for p in load_model(f, "NVBtMstrBl")]` as a set ==
    `{"NVBTMSTRBL.LIGHT", "NVBTMSTRBL.HOUSECOLOR01", "NVBTMSTRBL.HOUSECOLOR02", "NVBTMSTRBL.CHASSIS"}` (smoke, tread
    and flag meshes are hidden); all verts' bbox min z ~ 0.1, max z ~ 14.24 (`assertAlmostEqual(..., places=1)`).
  - `test_bones_place_parts`: `NVBtMstrBlB1` barrel verts x range ~ (6.07, 33.53) (`places=1`), i.e. moved by its bone.
  - `test_skin_uses_separate_hierarchy`: `UISmsd_SKN` parts == `{"UISMSD_SKN.STINGER", "UISMSD_SKN.UITUNF_SKN"}`,
    min z ~ 0.0, max z ~ 15.04 (`places=1`).
  - `test_missing_model`: `load_model(f, "NoSuchModel")` raises `W3DMismatch`.
  - `test_chunk_past_parent`: `list(chunks(struct.pack("<II", 0x20, 40) + bytes(8)))` raises `W3DMismatch`.
- [ ] **Step 2:** run, expect FAIL (`No module named 'tools.w3d_render'` / import error).
- [ ] **Step 3:** implement the Task 1 interfaces in `tools/w3d_render.py` (port of the spike's `parse_mesh`,
  `parse_hierarchy`, `load_model`, with the spec's chunk ids; pivots 60 bytes `<16sI3f3f4f`, quaternion x y z w).
- [ ] **Step 4:** run, expect PASS.
- [ ] **Step 5:** commit `Cameo Names real-model art: W3D reader (tools/w3d_render.py)`.

### Task 2: Rasterizer and textures

**Files:** Modify `tools/w3d_render.py`, `tests/test_w3d_render.py`, `README.md` (requirements line 229: add numpy)

**Interfaces:**
- Consumes: Task 1 `Mesh`, `Part`, `ArtFiles`, `W3DMismatch`.
- Produces:
  - `texture(files: ArtFiles, name: str) -> np.ndarray` (H, W, 4) 0-1: `Art\Textures\<stem>.dds`, else `.tga`;
    cached per `files`; neither -> `W3DMismatch`.
  - `render(parts: list[Part], team: tuple[int, int, int], files: ArtFiles, size=(600, 480), ss=3, azimuth=35.0,
    elevation=45.0) -> PIL.Image.Image` (RGB): the spike's `render` with the Global Constraints' look; shader byte 3
    (DestBlend) in 1-3 -> triangle skipped; byte 12 (AlphaTest) == 1, or SrcBlend 2 with DestBlend 5 -> alpha < 0.5
    cut; `HOUSECOLOR` in the key -> `clip(mean(rgb) * team / 255 * 1.6)`; UV v flipped; no parts drawn -> `W3DMismatch`.
- [ ] **Step 1: Write the failing tests:**
  - synthetic (no Chaos), `RenderTests`, untextured meshes built with `Mesh(...)` and a fake `ArtFiles([])`:
    - `test_nearer_wins`: two overlapping quads, red at z=0, blue at z=5 (camera above): the shared centre pixel is
      blue-ish (blue channel > red).
    - `test_additive_skipped`: a quad whose shader byte 3 is 1 -> `W3DMismatch` (nothing drawn).
    - `test_house_colour`: a white quad keyed `X.HOUSECOLOR01`, team (220,30,30): centre pixel red > 150, green < 80.
    - `test_centred`: the bbox of non-background pixels is centred within 3 px and spans 90 % of the width or 88 %
      of the height (+- 3 px); corners equal `BACKGROUND`.
  - real (`ChaosRenderTests`): `test_texture_tga_name_finds_dds` (`texture(f, "nvbtmstr.tga")` has 4 channels and
    width >= 128); `test_missing_texture` (`texture(f, "nosuch.tga")` raises); `test_command_tank_render`
    (`render(load_model(f,"NVBtMstrBl") + load_model(f,"NVBtMstrBlB1"), (220,30,30), f)`: size (600, 480), RGB,
    > 25 % of pixels differ from `BACKGROUND`).
- [ ] **Step 2:** run, expect FAIL (`render` / `texture` not defined).
- [ ] **Step 3:** implement; README line 229 gains `, [numpy](https://pypi.org/project/numpy/) (for the real-model
  renderer; tested 2.5)`.
- [ ] **Step 4:** run, expect PASS.
- [ ] **Step 5:** commit `Cameo Names real-model art: rasterizer + textures`.

### Task 3: Units, team colours and the command

**Files:** Modify `tools/w3d_render.py`, `tests/test_w3d_render.py`; Create `render_unit.py`

**Interfaces:**
- Consumes: Tasks 1-2.
- Produces:
  - `object_models(chaos, obj: str) -> list[str]`: per `Draw =` module: `DefaultConditionState` model, else
    `ConditionState = NONE` model, else its first; `None` skipped; unknown Object or no model -> `W3DMismatch`.
  - `team_colour(chaos, obj) -> tuple[int, int, int]`: `Side` (via `cameo_names._first`) containing `America` ->
    USA, `China` -> China, `GLA` -> GLA, else (200,200,200).
  - `render_object(chaos, obj, files=None) -> Image` (files default `ArtFiles.for_chaos(chaos)`).
  - `render_unit.py`: `own_art_objects(chaos) -> dict[str, str]` ({OwnArt name: Object of its first
    `OWN_BUTTON_PICTURES` button that has an `Object`}); `main(argv) -> int`: `render_unit.py <Object> [...] --out
    <dir>` writes `<Object>.png`; `--own-art --out <dir>` writes `<slug>.png` (slug from `OWN_ART`
    `ccn_<slug>.png`); prints one line per picture.
- [ ] **Step 1: Write the failing tests** (`UnitTests`, one shared `cn.Chaos`):
  - `test_object_models`: ChinaTankCommandTank -> `["NVBtMstrBl", "NVBtMstrBlB1"]`; Spec_ChinaVehicleWalkingStuka ->
    `["UVCamel", "UVCamelS1", "UVCamelW"]`; AmericaAirControl -> `["CBNUKEC_G"]`.
  - `test_object_unknown`: `object_models(ch, "NoSuchObject")` raises `W3DMismatch`.
  - `test_team_colour`: ChinaTankCommandTank (220,30,30); AmericaAirControl (40,90,230);
    Salv_GLAInfantryAngryMan (40,170,40); Spec_ChinaVehicleWalkingStuka (220,30,30).
  - `test_own_art_objects`: 17 entries, no `OwnArt_FireDrill`, `OwnArt_CommandTank` -> `ChinaTankCommandTank`,
    `OwnArt_AirSupportCenter` -> `AmericaAirControl`.
  - `test_main_writes_png`: `main(["AmericaAirControl", "--out", tmp])` returns 0 and writes a 600 x 480 RGB
    `AmericaAirControl.png`.
- [ ] **Step 2:** run, expect FAIL.
- [ ] **Step 3:** implement.
- [ ] **Step 4:** run the whole file, expect PASS; `python -I render_unit.py --own-art --out <scratchpad>\r`:
  17 lines, no error (one python at a time).
- [ ] **Step 5:** commit `Cameo Names real-model art: render_unit.py (any Object, --own-art)`.

### Task 4: Renders, Codex redraw, preview (stops for the user's picks)

**Files:** Create `previews/cameo-names-real-model-art.png`; git-ignored `dist\own-art\v3-real\`

- [ ] **Step 1:** `python -I render_unit.py --own-art --out dist\own-art\v3-real\renders` -> 17 PNGs.
- [ ] **Step 2:** write `dist\own-art\v3-real\briefs.md`: per unit the spec's redraw rules (Image 1 =
  `renders\<slug>.png` keep exact shape/parts/colours/markings; Image 2 = `tools\pictures\ccn_<slug>.png` keep its
  idea, memes stay memes (Walking Stuka mech legs, Mega Man Cannon human cannonballs); style refs
  `dist\own-art\v2-2026-12-20\refs\style_*.png` (copy the folder into the worktree's `dist\own-art\` first);
  soldiers (Flak Trooper, Ramjet Tank Hunter, Angry Man): copy outfit/gear/colours, natural combat pose; 5:4, no
  text/logos/insignia, readable at 60 x 48, top-left 30 x 35 % and top-right corner free of the subject).
  Outputs: `<slug>_full.png` and `<slug>.png` (600 x 480 RGB, LANCZOS), prompts appended to `codex-prompts.md`.
- [ ] **Step 3:** run Codex from the worktree in the background (PowerShell `run_in_background`):
  `node C:\Users\admin\.claude\plugins\cache\openai-codex\codex\1.0.6\scripts\codex-companion.mjs task --write
  --model gpt-6.3-astra "<follow dist\own-art\v3-real\briefs.md for all 17 units>"`; when done, check the 17
  `<slug>.png` are 600 x 480 RGB. A prompt the generator refuses: tone it down and rerun that unit only.
- [ ] **Step 4:** preview `previews/cameo-names-real-model-art.png`: per unit a row installed | render | new with the
  unit name, two columns of rows; open it for the user (full path); commit `... real-model art: preview`.
- [ ] **Step 5: STOP.** Ask the user (AskUserQuestion, multiSelect, units grouped 4 per question, 2 calls) which
  units take the new picture. Ledger the picks.

### Task 5: Picked pictures in, rebuild, docs (stops before install)

**Files:** Modify `tools/pictures/ccn_<slug>.png` (picked only), `docs/cameo-names-install.md`, `README.md`,
the spec (as built line)

- [ ] **Step 1:** copy each picked `dist\own-art\v3-real\<slug>.png` over `tools\pictures\ccn_<slug>.png`.
- [ ] **Step 2:** `python -I -m unittest discover -s tests -t . -p "test_cameo_names.py" -k OwnButtonPictureTests`
  -> PASS (sizes/modes); then `-k CameoBuildTests` -> PASS.
- [ ] **Step 3:** build the 3 looks (`python -I build_cameo_names.py --style modern|classic|tactical`, one at a
  time) and compare each with the installed archive by button (scratchpad `ownart_compare.py`, its expected set
  narrowed to the picked units' buttons): only those buttons differ, redraws same pixels, other files equal.
- [ ] **Step 4:** docs: `docs/cameo-names-install.md` section "Real-model pictures (2026-12-21)" (why, the tool and
  its command, picks, as built sizes + hashes, Fire Drill kept), check row 52 (the picked units' buttons look like
  the units in game); README Cameo Names bullet; spec "As built" line. Commit `... real-model art: picked pictures,
  docs`.
- [ ] **Step 5:** whole suite file by file (scratchpad `suite_by_file.ps1`); final review per the execution skill;
  then STOP: install / merge / push only on the user's go.
