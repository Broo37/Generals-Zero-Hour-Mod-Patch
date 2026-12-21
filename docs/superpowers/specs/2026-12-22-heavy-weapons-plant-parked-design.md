# Heavy Weapons Plant: a parked vehicle on the USA and GLA plants

2026-12-22. Status: APPROVED by the user ("its good bro, your pick, and then go install bro").

## Why

The China plants now show the V4's missile in the War Factory's roof (2026-12-21,
`docs/superpowers/specs/2026-12-21-heavy-weapons-plant-missile-design.md`; the user saw it working in game). The
USA and GLA plants still look exactly like a War Factory and an Arms Dealer. The user wants them told apart at a
glance too, each with its own look that matches its button picture: a tank in a hangar door (USA), a gun pickup
under a rusty shed (GLA).

## Goals

- The 5 USA plants (rows `USA`, `AirF`, `SupW`, `Lazr`, `Armor` of `PLANTS`; all copy a War Factory with body
  `ABWarFact`) show Crazy Mod's **Fan Truck**, 1.4x its real size, parked sideways on the War Factory's crane pad.
  This is option B on `previews/heavy-weapons-plant-usa-gla-final.png`.
- The 3 GLA plants (rows `GLA`, `Demo`, `Slth`; all copy an Arms Dealer with body `UBArmDeal`) show Chaos's
  **SCUD Launcher**, at real size, parked sideways under the Arms Dealer's open shed, with its plain missile lying
  flat. This is option E.
- Everything else of the factory look stays: damage looks, snow and night looks, team colour, the build-up.

## Non-goals

- Moving parts: the Fan Truck's fan doesn't spin, the SCUD's missile doesn't rise, no smoke.
- The China missile: it stays byte-identical.
- The button pictures, the plants' units, and any other building.
- Thrax, Leang and the Salvage General: they have no plant.

## Must not happen (anti-goals)

- The game won't start, or crashes when a plant is built, sold or destroyed.
- A pink (magenta) vehicle: the engine's fill for a texture it can't find.
- Any change to the real Fan Truck or SCUD Launcher units (`AVFanTruck.w3d` stays Crazy's own, `UVScudLchr.w3d` the
  game's).
- The vehicle floating over a plant that is still being built, sold or turned to rubble.
- A vehicle on the path new units take out of the door.

## Approaches (shown to the user 2026-12-21 / 22)

How to give a factory its own look was settled in the China round: approach 2, "mix existing parts". The factory
body is untouched, and a renamed copy of an existing model is added as one extra Draw module. Reusing another
building model or making a brand-new one was turned down then (no building in Chaos or Crazy looks like the
pictures; there's no modelling tool on this PC).

This round chose the part and its spot, from three preview sheets:

1. `previews/heavy-weapons-plant-usa-gla-options.png` (1-12): a Crusader / Paladin / Battletank / Buzzsaw (USA) and a
   Technical / Quad Cannon / Scorpion (GLA), in the doorway, beside it, or in front. A vehicle in the doorway would
   have every new unit drive through it, so those spots were dropped.
2. `previews/heavy-weapons-plant-usa-gla-more.png` (13-32): Crazy Mod vehicles (Fan Truck, Teapot, Quad Duster...,
   Cookie Crawler, C.F.O., Cookie SCUD), two-vehicle showrooms, 1.4x sizes.
3. The user's picks were "gla but with regular scud, usa with fan truck". The final sheet
   `previews/heavy-weapons-plant-usa-gla-final.png` shows them in 6 options: A/B Fan Truck at real size / 1.4x;
   C SCUD in the yard (tile 28's spot); D the same with its missile raised; E SCUD sideways under the shed; F E at 1.2x.
   - C and D hide the SCUD's cab under the canopy.
   - F puts the truck's tail on the GLA exit path (y -15).
   - The user took my pick, B + E.

## Design

**The models.** Two new files in the plant's archive, made at build time the way the missile is
(`tools/hwp_missile.py`):

| | USA | GLA |
|---|---|---|
| Source | Crazy Mod's `Art\W3D\AVFanTruck.w3d` (49,937 bytes; the copy the plant already ships for the Fan Truck unit) | the game's `Art\W3D\UVScudLchr.w3d` (137,220 bytes) |
| Copy | `Art\W3D\PRIVHWFANT.w3d`, internal names `AVFANTRUCK` -> `PRIVHWFANT` | `Art\W3D\PRIVHWSCUD.w3d`, `UVSCUDLCHR` -> `PRIVHWSCUD` |
| Layout the build expects | 18 pivots, 12 meshes, 1 animation chunk (the fan spin) | 49 pivots, 26 meshes, no animation |
| Names renamed | 27 | 55 |
| Size | 1.4x | 1.0 |
| Turn about the up axis | -90 degrees (nose toward -Y) | +90 degrees (nose toward +Y) |
| Box centre on the ground plan | (36.0, 24.2), the War Factory's crane pad | (29.6, 27.2), under the Arms Dealer's shed |
| Bottom height | 0.8 (the pad's top, measured on `ABWarFact`) | 0.65 (the shed's floor, 0.63: the final review found 0.0 sunk) |

- The rename touches only the name fields: the hierarchy name, each mesh's container name, the HLOD name and its
  hierarchy name, and each HLOD sub-object name. Both names are 10 letters, so every field keeps its size.
  - The SCUD's texture is called `UVScudLchr.tga`, after the model, so a blind find-and-replace would break its skin.
  - Texture names stay as they are: both models keep the textures the game or the plant already has (none new
    ship).
- Scale and turn work as on the missile: vertices, pivot translations and mesh header bounds are scaled. The turn
  and the move go on the root's child pivots, because the engine ignores the root pivot's own transform.
- The animation chunk is left out (the Fan Truck's fan spin, played only while it fires).
- The box centre and bottom are measured on the parts the game shows by default (the Draw module's hide lines
  applied), leaving out the HEADLIGHT beam meshes. A W3DModelDraw hides those except at NIGHT (EA
  `W3DModelDraw::replaceModelConditionState` / `hideAllHeadlights`). So on a night map the parked SCUD shows its
  headlights, as a SCUD does.
- A source laid out differently (size, pivots, meshes, names, animation) stops the build with `ParkedMismatch`.

**Putting it on the plant.** Each USA and GLA plant Object gets one more `Draw = W3DModelDraw ModuleTag_PRIVHWPParked`
after the factory's own modules:

- `OkToChangeModelColor = Yes` (the vehicle's team stripes follow the owner, as on the missile);
- the default state shows the model. On the SCUD it carries Chaos's own lines from `GLAVehicleScudLauncher`'s default
  state, `ShowSubObject = TURRET` and `HideSubObject = TURRETUP01 TURRETUP02`, so only the plain missile shows (the
  upgrade warheads stay hidden);
- `Model = NONE` in the same states as the missile: build-up, SOLD, RUBBLE, POST_COLLAPSE.

**Body checks.** Spot and bottom were measured on one body per side. The build stops (`ParkedMismatch`) unless the
factory's first W3DModelDraw shows `ABWarFact` (USA) or `UBArmDeal` (GLA) in its first state. That state is
`DefaultConditionState` on the War Factories and `ConditionState = NONE` on the Arms Dealers.

**What ships.** Only the plant archive changes: the two new `.w3d` files and the 8 USA / GLA plant Object files,
each with the module added. Every other file stays byte-identical to the installed build (sha256 `216D6962...`):
the China plants, the button lists, and the Fan Truck unit's own `AVFanTruck.w3d`. Cameo Names and Tooltip Marks are
untouched. Generals Vanguard gets the rebuilt archive as V016.

**Checks.** Tests against the real installed mod and Crazy Mod:

- the copies read back with our W3D reader. Each is its source scaled, turned and moved by one offset, with its box
  centre and bottom where the table says. No old name is left outside texture names, and the textures are the
  source's own;
- the SCUD copy with the module's hide lines shows the plain missile (`WEAPONA01`) and not the upgrade warheads;
- the module's show / hide lines equal Chaos's SCUD default state;
- the best-match rule (EA `SparseMatchFinder`) sends build-up, sold, rubble and post-collapse to NONE, and damaged,
  snow and night states to the vehicle;
- each USA / GLA plant carries its side's module once, and the China plants carry none;
- a factory with another body stops the build;
- against the installed build: only the 8 plant files differ, by exactly the module, plus the 2 new models.

Then a preview of the **built** files on both factories (`previews/heavy-weapons-plant-parked-built.png`).

**Install** (the user said "go install bro"): the plant archive goes into GenLauncher's Addons folder (no UAC) and
Vanguard's V016, sha256 checked, then the start check. In-game checks go into `docs/heavy-weapons-plant-install.md`:

- a USA plant, then a GLA plant: no vehicle while it builds, the vehicle when it's done, in your colour;
- new units leave without driving through the vehicle;
- sell and destroy: the vehicle goes with the building;
- the other generals' plants look the same;
- no pink anywhere.

## Left to the builder

- Settled while designing:
  - the rename stays inside the name fields;
  - the bottoms (pad top 0.8, ground 0);
  - HEADLIGHT meshes stay out of the measurement (hidden by day in the engine).
- The module tag name, constants' layout, and how the missile's helpers are shared (the missile's output must stay
  byte-identical).

## Final review fixes (2026-12-22)

The fresh whole-branch review found three things the static previews never showed. I fixed all three on the user's
"your pick, then install" (each with a test that failed first):

- **The SCUD's floor.** The Arms Dealer has a floor at 0.63 under the whole shed, so the wheels were sunk. Its bottom is
  now 0.65. `test_wheels_on_the_floor` measures the factory's surface under every tire of both vehicles.
- **The War Factory's crane** stands on the pad the Fan Truck parks on. At rest its yellow arm poked out of the truck's
  roof; while a unit is built it swung out through the truck's side. The 5 USA plants leave that Draw module out
  (`Parked.drop_draw`, `drop_draw`).
- **Fortified Structure's spike barricade** (`1BARICADEX01`, only in the Arms Dealer's fortified look `UBArmDlEG`)
  runs across the SCUD's tail. The 3 GLA plants hide it in those 12 states (`Parked.body_hide`, `hide_in_body`). The
  sandbags and wire stay.

Left as they are: Kassad's camo net drapes over the SCUD (reads as a camouflaged launcher); the SCUD's night headlight
beams reach past the plant (no hide line can stop them; check 38 asks the user).
