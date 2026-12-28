# Zero Hour Remastered, round two: seven more effects and a Field Desk page

Written 2026-12-26 by the claude-personal chat. Follows [vanguard-borrow-from-remastered.md](vanguard-borrow-from-remastered.md)
(round one; its line "No Field Desk rows" is done here). **Status: built, pushed to the fork, and looked at in loaded saves on a
hidden desktop. Merged into `try-all` on the user's word ("Merge and build"), staged since 2026-12-26 22:31 (`7c5544f`) and in
every build staged after it. The user's checks B13 to B20 are open. The pair named below is history: do not stage it.**

The user, 2026-12-26: "Build 1 to 7" and "can each feature that cost fps got radio button on our field desk?"

## Handover to claude-team

**What to check:** `try-all` `663275b` = Full Salvage (`01cdb60`) + branch `battlefield-looks-2` (`926131f`), merged without a clash.
That branch sits on the Reforged work, so these came in with it and still need the check the user planned for them
(see [vanguard-borrow-from-reforged.md](vanguard-borrow-from-reforged.md)): factory pictures, load-up key, aim circles, orders into
the fog, patrol routes, and two fixes for saves and map scripts. Photo mode is not in.

Round two alone (about 4,850 new lines, some 790 of them in files we already had):

```bash
git -C C:/dev/gx diff 0fa5812 926131f --diff-filter=M
```

**The pair of that merge** (history; both of `try-all` `663275b`; each loads `00000044.sav` on the hidden desktop, no crash):

| Steps | Folder | exe SHA-256 starts |
|---|---|---|
| 60 | `C:\dev\gx-artifacts\51961990049\generalszh-win64` | `D74FD3C8` |
| 30 | `C:\dev\gx-artifacts\51962006969-30steps\generalszh-win64` | `FC6DC88A` |

An older save asks once whether to load it, as it was made by another build.

**Never merge or stage `battlefield-looks-2-probe`:** the same code + photo mode + a player for test steps.

**Field Desk:** page Settings -> Battle effects, merged into `vanguard-mods-list` on 2026-12-26 (`cfaaaa3`). See "Battle effects page"
in [chaos-desk.md](chaos-desk.md). With an older game build its switches do nothing.

## The seven

All only draw, read their switch in `GXHud.ini` once when the game starts, and never touch the match.

| # | What the player sees | Switch | Default |
|---|---|---|---|
| 1 | Fire and fireballs roll and burn out, in real orange | `NewFire` | on |
| 2 | Smooth camera shake with a strength | `CameraShake`, `CameraShakeStrength` (0 to 200) | on, 100 |
| 3 | Shot and blown-up infantry fall limp, each its own way | `Ragdolls` (32 at once) | on |
| 4 | Wind: trees sway, smoke drifts; blowing sand or snow; smoke shadows | `Wind`, `WindStrength` (0 to 100), `BlowingSand` (needs Wind), `SmokeShadows` | on, 50 |
| 5 | Tracer bullets are streaks of light | `GlowTracers` | on |
| 6 | The edge of the fog of war is a smooth curve | `SmoothFog` (0 off to 3) | 2 |
| 7 | Dust rings lie on hills | `GroundDust` | on |

Changed after looking at them:

- **Smoke shadows** of many smoke systems over one place added up to a black floor. The spots at one place now share a limit.
- **Tracers** were made for a bloom we do not have, so the streak is wider and brighter than in Remastered.
- **Fog edge:** 3 let a little unseen ground show through, so the default is 2.

## Worth a hard look

- `W3DModelDraw.cpp` (3): a body's own pose, dropped when the model is swapped. New lines only above the `#line 3175`.
- `animobj.cpp` / `htree.h` (3): the pose is put over the animation in `Remaster_Set_Pose`; without one it is the old code.
- `W3DShroud.cpp` (6): the drawn fog picture is a second, larger one. Look at alt-tab, a loaded save and a second match.
- `W3DView.cpp` (2): the shake moves only the camera that draws, and the classic shake stays in cutscenes.
- `W3DTreeBuffer.cpp` (4): the sway uses more shader constants than before (c9 to c29).
- `W3DParticleSys.cpp` (1, 4, 7): fire pictures, drift, shadows and laid-down dust all start here.

## Checks

Done, 2026-12-26:

- `tests/gx/battlefield_looks2_core_test.cpp` passes here; GitHub runs it before each build. All builds green.
- Both builds of the pair load `00000044.sav` on a hidden desktop, no crash.
- Seen in loaded saves, on and off side by side: fire, ragdolls (shot and blown up), dust ring climbing a hill, fog edge at all
  four strengths, tracers, smoke shadows after the fix. The last two were looked at again in a test build of `926131f`.
- The frame rate could only be ranked, not measured: the PC was busy, and the same scene ran at 103 to 134 FPS from run to run.
  All runs agreed that Better snow costs the most (snow maps only), then flying turrets and wind. All effects of both rounds
  together cost about a fifth in a staged fight with 24 tanks and 16 soldiers dying.

**Not tested:** a real match, alt-tab, save and then a second match, long games. Wind, sand and camera shake ran without trouble,
but still pictures do not show whether they look right in motion.

In game, by the user:

- B13. Any fight: fire is orange and rolls; muzzle flashes and flame tanks still look right.
- B14. Infantry shot and shelled: they fall limp, nobody hangs in the air, twitches or stays standing.
- B15. Camera shake on a big strike: smooth, not too strong. Field Desk has None / Less / Normal / Strong.
- B16. Trees sway and smoke drifts the same way; sand streaks on a desert map are not in the way.
- B17. The edge of the fog: smooth, moves along with your units, does not flicker, and shows no enemy it should hide.
- B18. Machine guns: bullets glow. Big battles: the ground under smoke gets darker, never black.
- B19. Alt-tab, load a save, then a second match: fog, fire and trees still right.
- B20. A big late fight: if it is slow, Field Desk -> Battle effects, first the rows marked with a cost.

## Left out

The nuke's glow, the art for the fuel air bomb, Aurora and MOAB, Remastered's smoke limit and its automatic trimming: they need
Remastered's renderer or art pack, or repeat what Vanguard has.

## Source and credit

[ZeroHourRemastered-Engine](https://github.com/DoMiNaToRuk2/ZeroHourRemastered-Engine), v1.0.4, commit `4e8db2b`, by DoMiNaToR and the
0 Hour Remastered contributors, GPL-3.0 with EA's terms: keep the notices in the `W3DRemaster*` and `Remaster*` files.
