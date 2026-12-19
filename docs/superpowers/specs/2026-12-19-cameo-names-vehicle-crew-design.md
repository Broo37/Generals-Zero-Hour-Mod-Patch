# Cameo Names: the GLA Vehicle Crew gets its own picture (2026-12-19)

User, after the shared-pictures round: "bro vehicle crew from gla too bro". Pick: "Crew only (Recommended)".

## Why it is plain today

Chaos draws the Vehicle Crew (`GLAInfantryTankCrew`, the soldiers that climb out of a destroyed GLA vehicle) with
the Fundamentalist's pictures: portrait `SUFundamentalists_L`, unit picture `SUFundamentalists`. The Stealth
General's Fundamentalist (`Slth_GLAInfantryFundamentalist`) and the upgraded Worker
(`GLAInfantryAttackWorkerExtraTough`) use the same two. Three different names, so the shared-pictures rule
(`_agreed_name`) leaves both pictures plain, which is right for the picture: any one name is wrong for two units.

## Approaches

- **A (picked): crew only.** Cameo Names ships a copy of Chaos's `Data\INI\Object\GLA\Vanilla\Infantry\TankCrew.ini`
  (12,589 bytes, the crew is its only object) with the crew's `SelectPortrait` and `ButtonImage` pointing at two new
  pictures, copies of the Fundamentalist's. Those get "Vehicle Crew", the soldier icon and the crew's can-hit badge
  like every named picture. The Fundamentalist and the Worker keep the shared pictures, plain.
- B: the same for every Chaos picture whose users' names differ: 69 pictures, 233 units, 93 Chaos files (some over
  1 MB). Rejected: far more Chaos data frozen in our archive.
- C: leave it plain.

## Build notes

- New in `tools/cameo_names.py`: a table of units that get their own pictures (just the crew and its file), and a
  function that copies the unit's Chaos file with only the two picture lines changed; new picture names
  `CCN_GLAInfantryTankCrew_L` (portrait) and `CCN_GLAInfantryTankCrew` (unit). It stops with a mismatch error if
  Chaos moves the crew, renames a picture, or the file holds the lines more or less than once.
- The reader layers the copy in with the Heavy Weapons Plant's files (`add_overlay`) and learns the two new names as
  copies of the Fundamentalist's pictures, so the redraw step names them like any single-user picture. The archive
  ships the copy; zz_CCN_Redraw.ini defines the two new pictures (on our sheets).
- Checked 2026-12-19: no other archive ships that path (GenLauncher add-ons, our dist, Vanguard's mod folder and
  patch overlay). In Vanguard the Cameo Names archive (V017) loads after Chaos's INI (V008), so ours wins there
  too; the file is in a subfolder, so Vanguard's top-level object file quirk does not apply.
- A copy freezes Chaos's file: rebuild Cameo Names after a Chaos update (as already needed); the tests compare the
  copy with Chaos's file line by line, so a Chaos change shows up.
- Tests: the copy differs from Chaos's in exactly the two lines; the crew's redraws are ("Vehicle Crew",
  "Infantry"); the Fundamentalist pictures stay left; the built archive carries the file; no clash with the plant's
  files. In game: kill a GLA vehicle, select the crew that climbs out (53 GLA vehicles of every GLA general drop
  one, through Chaos's OCL_TankCrewVet0-3).

Preview: `previews/cameo-names-vehicle-crew.png`.
