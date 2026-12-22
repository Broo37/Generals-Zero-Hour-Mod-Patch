# Heavy Weapons Plant: the V4 missile on the roof (China plants)

2026-12-21. Status: APPROVED by the user ("approved bro").

## Why

In game the Heavy Weapons Plant looks exactly like a War Factory: it is a renamed copy of the general's factory
(docs/superpowers/specs/2026-12-08-heavy-weapons-plant-design.md). The user wants it to look like its button picture
(Codex's drawing "C": a missile standing nose-up in a bay in the roof), so they can tell the two apart at a glance.

## Goals

- The 4 China plants (Kwai, plain China, Infantry, Tao: rows `Tank`, `China`, `Infa`, `Nuke` of `PLANTS`) show the V4's
  missile standing nose-up in the War Factory's main hall roof. All 4 copy the same body (model `NBWarFact`) and share
  the same button picture, so one placement fits all 4.
- Size **C: 2.3x** the V4's missile (the user's pick, 2026-12-21, from `previews/heavy-weapons-plant-missile-sizes.png`).
- Everything else of the War Factory look stays: damage looks, snow and night looks, team colour, the build-up.

## Non-goals

- The USA and GLA plants: later, after the user has seen this one in game.
- A missile that moves, rises or launches.
- A brand-new model, or a building from another mod (a later round; Contra's 137 building models are in
  `dist\hwp-look\contra-buildings-sheet.png`).
- Changing the button picture.

## Must not happen (anti-goals)

- The game won't start, or crashes when a plant is built or destroyed.
- A pink (magenta) missile: the engine's fill for a texture it can't find.
- Any change to the real V4 missile that flies in game (`AVTmhwk_M`).
- The missile floating over a plant that is still being built, or over its rubble.

## Approaches (shown to the user 2026-12-21)

1. **Reuse another building model** (Leang's Advanced War Factory, a civilian hangar). Small job, but nothing in Chaos
   or Crazy Mod looks like the icons; Leang's building also shows up as an enemy building on his maps.
2. **Mix existing parts into a new look**: War Factory + the V4 missile. Medium job; matches the icon's idea while
   staying a real Chaos-style building. **Picked** ("try option 2 bro").
3. **Brand-new model from scratch**: Blender and a W3D export add-on are not on this PC, I can't model by hand, and an
   AI picture-to-3D model would have one look only and need heavy clean-up. Big and uncertain.

## Design

**The missile model.** A new file `Art\W3D\PRIVHWMSL.w3d` in the plant's archive, made at build time from Chaos's
`Art\W3D\AVTmhwk_M.w3d` (the V4's missile: 18,091 bytes in `!ShwW3D.gib`, hierarchy of 7 pivots, 6 meshes on bones 1-6,
HLOD `AVTMHWK_M`, texture `avtomahawk_m.tga`). The copy:

- renames every internal name `AVTMHWK_M` -> `PRIVHWMSL` (hierarchy, mesh containers, HLOD, HLOD sub-objects; the
  same length, so every rename keeps the file size), so the game never mixes it up with the flying missile;
- is 2.3x bigger: every vertex position, every pivot translation and every mesh header's bounding box and sphere
  scaled by 2.3 (a uniform scale leaves normals as they are);
- stands nose-up (+X -> +Z, a -90 degree turn about Y) with its bottom at height 28, centred on (-4, -27) in the War
  Factory's model space: the main hall's raised roof bay (hall top 45, so the tip ends near 91). The numbers come from
  the preview and stay constants, easy to change;
- keeps the game's own texture `avtomahawk_m.tga` (not shipped: the plant tests' texture check must still pass);
- leaves out the model's animation chunk (`0x200`): a building never plays it.

A build that finds `AVTmhwk_M` laid out differently (pivots, meshes, names, size) stops with `PlantMismatch`.

**Putting it on the plant.** Each of the 4 China plant Objects gets a second `Draw = W3DModelDraw` module after the
War Factory's own, with `Model = PRIVHWMSL` by default and `Model = NONE` in every build-up state (the War
Factory's three `AWAITING_CONSTRUCTION PARTIALLY_CONSTRUCTED ACTIVELY_BEING_CONSTRUCTED` combinations, with DAMAGED
and REALLYDAMAGED), in SOLD and in RUBBLE. It stays when the plant is DAMAGED or REALLYDAMAGED, and in SNOW and NIGHT. So the
missile appears when the plant is finished and is gone with the rubble. SOLD: selling sinks the plant with the build-up flags, then keeps it a moment with SOLD alone (EA `BuildAssistant.cpp`); without a SOLD state the missile would pop back up then.

**What ships.** Only the plant archive changes (one new `.w3d`, the 4 China plant Object files). Cameo Names and
Tooltip Marks are untouched. Generals Vanguard gets the rebuilt plant archive (V016), swapped in place.

**Checks.** Tests against the real installed mod:

- the new model reads back with our W3D reader, and no `AVTMHWK` name is left in it;
- its names agree with each other (HLOD <-> hierarchy <-> mesh containers);
- it stands in the bay: its bounding box is centred near (-4, -27), its bottom is at 28 and its top is above the roof;
- its texture is the game's (the existing texture test);
- the 4 China plants carry the module with the NONE states, while the USA and GLA plant files are byte-identical to
  the current build;
- the archive does not ship `AVTmhwk_M.w3d` (the flying missile stays Chaos's).

Then a preview of the **built** file on the War Factory (`previews/heavy-weapons-plant-missile-built.png`).

**Install** (on "install bro"): the plant archive into GenLauncher's Addons folder (no UAC since 2026-12-20) and
Vanguard's V016, sha256 checked, then the 8-second start check. In-game checks go into
`docs/heavy-weapons-plant-install.md`: build a plant as Kwai (no missile while it builds, the missile when it is
done), damage it, destroy it (missile gone), a snow or night map, a plant as plain China, Infantry and Tao, and no pink
anywhere.

## Left to the builder

- Settled while planning: the turn and the move go on the root's child pivots. The engine ignores the root pivot's
  own transform (EA `htree.cpp`, `HTreeClass::Base_Update`: `Pivot[0].Transform = root`).
- Settled while planning: the ConditionState matching rule (EA `SparseMatchFinder::findBestInfoSlow`: most matching
  flags, then fewest extra ones) sends every build-up, sold and rubble combination to a NONE state and everything
  else to the default missile; a test pins it.
- Byte offsets inside the W3D chunks, the module tag name, and whether the module needs a shadow line.
- `tools/w3d_render.py` (merged to main 2026-12-21 with the Cameo Names real-model art) reads W3D files and draws
  the preview; the tests may use its reader too.
