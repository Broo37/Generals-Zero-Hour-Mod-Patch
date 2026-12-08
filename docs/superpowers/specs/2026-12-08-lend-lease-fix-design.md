# Lend Lease Artillery side-bar fix - design (short)

**Intent.** On udr's China Chaos Tank maps the Tank General's Lend Lease Artillery side-bar button shows no clock
and never fires (user report, 2026-12-08). Make it work on the maps the user plays without changing Chaos.

**Cause.** The side bar picks its source building by power type. Chaos's Lend Lease (`SuperweaponV4Paradrop`) has
type `SPECIAL_CLUSTER_MINES`, the same as Cluster Mines on the plain `ChinaCommandCenter` every one of these maps
gives the player (mostly off the map). Picking that building finds no Lend Lease module: no clock, the click is
refused. Checked in Player.cpp, ControlBarCommand.cpp and ActionManager.cpp.

## Approaches

| | Approach | Trade-off |
|---|---|---|
| **A (picked)** | Changed map copies whose `map.ini` removes `ModuleTag_18` (Cluster Mines) from `ChinaCommandCenter` | Only those maps change; more folders in the map list |
| B | Add-on giving Lend Lease its own unused type (e.g. `SPECIAL_DEMORALIZE_OBSOLETE`) | Fixes it everywhere, but changes Chaos for everyone: the skirmish AI fires Cluster-Mines-type powers at its own base entrances (`AISkirmishPlayer::computeSuperweaponTarget`), so AI Kwai's V4 use would change; multiplayer needs the add-on. Against the user's "wait my call" rule |
| C | Do nothing; use the Tank Command Center's own button | No work; the side bar stays broken |

The user picked A ("fixed the copies bro").

## Design

- `build_lend_lease_fix.py` writes `<map> - Lend Lease Fix` for China01, 02, 03, 05, 07, 09, 11 and 12. China04, 06
  and 08 hide the Lend Lease science, so they get no copy.
- China10: the fix goes into the existing `China10 Chaos Tank - No Opinion Drain` copy, the one the user plays,
  through `build_china10_no_drain.py`. No third China10 folder. *(Claude's call.)*
- The map, preview and wave files are copied unchanged. `map.ini` is udr's text plus the block, with its line
  endings kept. China11 has no `map.ini` and gets a new one.
- Guards:
  - The build stops (`ChaosMismatch`) unless the installed Chaos still has the clash, `ModuleTag_18` is still Cluster
    Mines, and removing it leaves no side-bar clash.
  - A `map.ini` that already changes `ChinaCommandCenter`'s `ModuleTag_18` is refused, because a second
    `RemoveModule` would stop the map loading.
- Shared helper `tools/mapcopy.py`. *(Claude's call.)* It also gives the China10 copies the `.wak` wave file their
  first build left out.

**Non-goals.** Changing Chaos. Changing udr's originals. Other side-bar powers: the tests check all 11, and only
Lend Lease clashes. The Artillery General maps.

**Checked before building.**
- No enemy on the 8 maps owns or builds a plain China Command Center. China03's one belongs to the intro outpost,
  which is killed in the intro.
- The Tank General can't buy Cluster Mines.
- Only Chaos defines `ChinaCommandCenter`; no installed add-on overrides it.
- A second `Object ChinaCommandCenter` block in a map.ini stacks on the first (`ThingFactory::newOverride` copies the
  final override). China03 and China10 already have one.
