# udr diff: what udr changed on top of the base mission

A read-only tool (2026-12-15, the user: "yes bro if it will make you easier bro"). Every udr per-general map is built
on a map of the older MD_ pack, the original EA campaign remade for Chaos with plain factions: same terrain, 98-100%
the same waypoint names, every base script still there. The tool lists what udr changed on top: his added scripts,
changed values (team sizes, heroic units, AI rebuild counts, script parameters), swapped or added units, buildings,
waypoints and trigger areas, faction changes and map.ini lines. It is for working on his maps:
easier copies (which scripts are his extra difficulty), scout notes, play-as sets (his build locks and button scripts
stand out) and bug hunts (EA's design or udr's edit?).

## Commands

```powershell
python -I build_udr_diff.py                                               # all 56 udr maps
python -I build_udr_diff.py --a "China01 Chaos Tank" --b "China01 Chaos Nuke"  # any two map folders
```

The first writes `dist\udr-diff\<udr map>.md` for each udr map plus `dist\udr-diff\index.md` (one line per map: scripts
added / removed / changed, side changes, objects added / removed / changed). The reports list udr's map content, so
they stay in git-ignored `dist\`. The second prints one report: `--a` is the base, `--b` the newer map (handy for checking
one of our copies against its udr source: China01 Chaos Nuke shows exactly the 4 spare-truck scripts, the setup script,
map.ini and the 47 swapped objects).

## Where the maps come from

Folders are looked up under `Documents\Command and Conquer Generals Zero Hour Data\` in this order:
`Maps_backup_2026-12-15_china_tank_originals` (udr's China Chaos Tank 01-03, 05, 07, 09-12, moved out of the game's
list the same day; first since 2026-12-23, when our copies in `Maps` took the same names, `docs/lend-lease-fix.md`),
`Maps`, `Maps_backup_2026-12-15_md_pack` (MD_CHI01-12, MD_GLA01-12,
MD_USA08-12, the Reborn copies; the user archived the pack on 2026-12-15) and `Maps_backup_2026-11-25_old_udr_USA01-07` (MD_USA01-07). Leave those backups where they are.

Pairs: every folder in `Maps` (or in the China Tank originals backup) named `ChinaNN`, `China NN`, `GLANN` or
`USANN` + " Chaos ", apart from our copies (`... Chaos Nuke / Infantry / Demolition / Toxin`, `- Tao`, `- Infantry`, `- Demolition`, `- Lend Lease Fix`,
`- No Opinion Drain`, `- Soft`, `- Warned`), goes with `MD_CHI` / `MD_GLA` / `MD_USA` + its number: 12 China Chaos Tank,
20 China Chaos Artillery (with udr's Easy / Hard / Unlocked variants), 12 GLA Chaos Stealth Ver2, 12 USA Chaos Laser = 56.
Two maps whose waypoint names overlap less than 90% are refused (`UdrDiffMismatch`): not the same mission.

## A report

- Top: side faction changes (e.g. `Side Player: FactionChinaChooseAGeneral -> FactionChinaTankGeneral`: the MD_ maps'
  "ChooseAGeneral" factions are placeholders udr swaps for his general), a `+added -removed ~changed` line per section,
  the added scripts.
- Then per section (sides, teams, objects, build_lists, areas, paths, scripts, map_ini): each changed item with only
  its differing lines (an `@@` line before each run; in map.ini `@@ near: <block> > <inner block>`, the nearest block
  lines above it), and each added or removed item in full.
- Every value the map stores is compared: the whole dict of a side, a team (`teamUnitMaxCount1=4`, ...) and a placed
  object (`objectVeterancy=3`, `objectMaxHPs`, ...), and a build-list entry's template, name, built, rebuilds, script,
  health and flags. Left out: the per-save ids `uniqueID` / `waypointID`, object facing / height, weather and lighting.
- Keys: sides and teams by name, placed objects and waypoints by script or waypoint name + position (to 0.1, so a
  swapped type is a change), build-list entries by side + position, trigger areas by name (lines: water + points),
  paths by waypoint (`-> next waypoint`), scripts by side + group + name, map.ini as one item. A repeated key gets
  `#2`, `#3`; items of one name pair up by content (identical first, then the most alike), so a script udr put in front
  of EA's one of the same name shows as added and EA's as changed (`(base: ...)` names the base key when it differs).
  A script reads as a flags line (active, one-shot, subroutine, easy/normal/hard, delay, group flags), `IF ... AND ...`
  per OR clause, `THEN ...` and `ELSE ...` actions with their parameters.

As built (2026-12-15, after the final review's fix pass): 56 reports. Examples: China01 Chaos Tank adds 1 script
(TechSetup C, his build locks) and 62 objects and reshapes HillAttack2_Area; GLA12 Chaos Stealth Ver2 adds "Build
Upgrades", "Display POW message 3 C", "GO TRUMP GO", "SICK EM BOI !", "Script 17861"; USA12 Chaos Laser adds 10 scripts
(Karl Gerat, Scud, last effort), 369 objects and 74 AI build-list entries; China 02 Artillery EASY grows team
"Terror_Atkd Con_Right Terror" from 1 to 4 units.

Code: `tools/map_diff.py` (dump, compare, report), `build_udr_diff.py` (pairs, folders, reports). Tests:
`tests/test_map_diff.py`, `tests/test_udr_diff.py`. Design and plan: `docs/superpowers/specs/2026-12-15-udr-diff-design.md`,
`docs/superpowers/plans/2026-12-15-udr-diff.md`.
