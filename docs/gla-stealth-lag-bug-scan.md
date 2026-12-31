# GLA Stealth set: lag and bug scan (2026-12-30)

Maps: `GLA01` to `GLA12 Chaos Stealth Ver2` in the Vanguard Maps folder. Read from the map files, Chaos v49 data and the
match diaries (`generals-stderr.log`, `FlightRecorder\session-*.log`). Nothing here was played for this scan.

> **Corrections, 2026-12-30 later:** the blockers only cost time after a map border switch (an engine bug, fixed in
> our Vanguard build; see `pilot-dummies-install.md`). GLA04's helicopters WERE Heroic (its save holds 2970 blockers);
> it ran fine because GLA04 never switches the border. The "enemy AI every 4 s" hitch is a computer player without a
> dozer searching all objects and all unit types once per lost building, every 2 s; also fixed in the build
> (`AiDozerSearchOnce`). The Stealth Palace hitch is not found yet: it does not show in a loaded save.

## Lag

The one proven cause (as understood when this was written) is the helicopter one: a Heroic Comanche (plain, Air Force, Laser, Super Weapon) or Heli Train
gets 99 hidden "pilot blocker" objects, and the game checks all of them for collisions every step.

| Map | Helicopters placed | Blockers if all are Heroic | Diary |
|---|---|---|---|
| GLA04 | 30 Air Force Comanches (team "Guardians of the air") | 2970 | none; the user's match did not lag, so these were not Heroic |
| GLA10 | 30 Comanches | 2970 | none |
| GLA05 | 15 Air Force + 5 plain | 1980 | none |
| GLA07 | 10 Comanches (team "USA Final Defence") | 990 | 1000 blockers seen; step 11.8 ms (median), 76% of steps over 10 ms |
| GLA08 | 5 Air Force Comanches | 495 | 495 blockers seen in the first 6 minutes; step 5.0 ms |
| GLA12 | 5 Laser Comanches | 495 | none |
| GLA09 | 2 Laser Comanches (intro team, outside the map) | 198 | step 1.8 ms, clean |
| GLA03, GLA11 | none placed; the AI can build Comanche teams | grows with what it builds | none |
| GLA01, GLA02, GLA06 | none | 0 | GLA06: step 1.4 ms, clean |

- Later GLA07 and GLA08 matches were smooth (step 2.7 to 3.0 ms) once the helicopters were dead.
- Not found: what makes these placed helicopters Heroic at the start. The maps set no rank on them and Chaos has no
  "born Heroic" module on them. The diaries show that they are on GLA07 and GLA08, and GLA04 did not lag with 30 of them, so the third column is the worst case, not a forecast.
- The fix (`docs/pilot-dummies-install.md`) takes the blockers away per map.

Other slow things seen in the diaries, all one-off spikes, none worth a fix now:

| Map | What | Worst |
|---|---|---|
| GLA09 | The player's own Stealth Palace firing (`Slth_GLAPalace/FireWeaponUpdate`), 6 times | 34 ms |
| GLA07 | Steps where the AI thinks (path finding), 100 to 210 steps a match | over 10 ms |
| several | A tank's death, a building collapsing, a nuke bunker's timer | 7 to 12 ms |

A check of every Chaos object list found no second case like the helicopters (the next biggest puts 5 to 12 soldiers
inside a drone carrier).

## Bugs and traps

| Map | Finding | Risk |
|---|---|---|
| GLA06 | The win needs the enemy (Badguy02) to have 0 buildings. Chaos counts a Demo Trap as a building, and 15 hidden Demo Traps sit in the west corner (x 80 to 390, y 1650 to 1990), plus 7 Tunnel Networks across the map. | No win banner until all 15 traps and 7 tunnels are gone. Same kind of trap as GLA04's sentry gun. |
| GLA04 | Off-map sentry gun counted as a building. | Fixed 2026-12-26 (map.ini), win confirmed. |
| GLA05 | Win = both American sides dead + you hold 3 or more Chemical Bunkers. The Strategy Center buys the sentry gun ring here too, but the second win rule counts by a list of kinds that has no sentry gun, and only inside the play area. | Safe. |
| GLA02, GLA03 | Win at $40,000 in the bank. Your off-map Black Market pays in all match. | Not a bug: the mission ends by itself once you stop spending. |
| GLA07 | Lose if "GroundControl" or "MajorTom" dies. | By design. |
| GLA08 | Lose if you have no Sheik Limo. | By design. |
| GLA09 | Win = capture or destroy the main enemy Command Center. | Safe. |
| GLA01, GLA10, GLA11, GLA12 | Win runs through the end film's timers. | Nothing odd found. |

Objects outside the play area: only film props, roads, the player's own off-map Command Center / Black Market (they give
the tech and money) and reinforcements waiting to fly in (GLA03: 64 Rangers + 8 Chinooks). None of them sits in a win
check, except GLA04's fixed one.

Not checked: scripts that spawn units without end, and anything only a played match can show.
