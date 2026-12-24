# Chaos Private Tweaks: install and test

Private add-on for Shockwave Chaos v49. It only changes the 9 Generals Challenge missions: money, a 20-minute
truce, the superweapon rule and 30-second strike warnings with a red ring on all of them, a defense checklist on Dr. Thrax's mission (see "Defense plan"), plus weapon changes on Dr. Thrax and
General Townes (Tao's is built but switched off).

**Weapon changes and map.ini:** the game ignores a map.ini `Weapon` block whose name already exists (it builds an
unused copy). So each changed weapon is a renamed copy (`Priv...`) of Chaos's, and the unit's `WeaponSet`s are
repeated in an `Object` override that points at the copies. The tests compare every copy with Chaos's own
definition, so a Chaos update that changes these weapons makes the tests fail instead of going stale.

## Rebuild (for example after a Chaos update)

```powershell
cd D:\PROJECTFILE\Project_AI\cnc-generals
python -I -m unittest discover -s tests -t .
python -I build_private.py
```

If Chaos changed the map, the build stops with "map does not match what the patch expects" and writes nothing.

## Install

1. Copy `dist\!!!ChaosPrivateTweaks.gib` to
   `<game>\GLM\Shockwave Chaos Mod\Addons\Chaos Private Tweaks\1\`
2. In GenLauncher, select Shockwave Chaos Mod and turn on the **Chaos Private Tweaks** add-on.
   If GenLauncher doesn't list it, close GenLauncher, back up `<game>\.GenLauncherFolder\GenLauncherCfg.yaml`,
   and add an entry that copies the existing `Ctrl Bar Pro` add-on entry with `Name: Chaos Private Tweaks`.

## In-game checklist (Generals Challenge → Dr. Thrax, Hard)

| # | Check | If it fails |
|---|---|---|
| 1 | Your cash is $50,000 at the start | Chaos's map is still loading first: rename the archive with more `!` and retest |
| 2 | The map loads | The game may need a compressed map: add a RefPack encoder to the build |
| 3 | A Scourge needs about twice as many volleys to kill the same building | The launcher override (`Object Chem_GLAVehicleScudLauncher`) was not applied: check that map.ini is inside the archive |
| 4 | An ECM Tank or Quad near a building zaps Scourge rockets (beam visible) | The new laser weapon may not load from map.ini: switch to the Avenger's laser weapon |
| 5 | Later in the game Thrax's attacks thin out but don't stop | If they stop completely, raise Thrax's $50,000 start |

## Results

(fill in after testing)

## Townes check (Normal/Hard)

Rail Artillery has to come within about 350 to hit your buildings, so a Fire Base (300) nearly reaches it. Townes's missile lasers are unchanged. Done with renamed rail-gun copies (`PrivLazr_ArtillaryRailgun*`) and an `Object Lazr_AmericaVehicleTomahawk` override.

## Tao check (switched off)

**On hold since 2026-11-20:** the user plays Tao with the truce only first. `TAO_RANGE = False` in
`build_private.py` keeps it out of the add-on; set it to `True`, rebuild and reinstall to turn it on.

When on, Tao's siege guns have range 350 instead of 450–500, so they have to come within about 350 to hit your buildings,
nearly in reach of a Fire Base (300). Units: Nuke Launcher, Rad Cannon, Nuke Gattling Cannon, Inferno Cannon, and
his Nuke Site building (it shares the Nuke Launcher's gun). Damage, reload and minimum range are unchanged. Done with
renamed copies (`Priv<Chaos name>`) and `Object` overrides in `mods/tao-private/map_additions.ini`; tests in
`tests/test_tao_ini.py`. If you play the challenge **as Tao**, the final mission is Tao vs Tao on this map, so your own
siege units there also have range 350.

## Money rules (all 9 missions)

You start with $50,000; each enemy AI starts with $30,000 and its refill scripts are off. Granger's Supply Drop cash is $500 every 25 s. Check: your cash shows $50,000 at the start of any mission, and no enemy stalls in the first minutes.


## 20-minute truce (all 9 missions)

For the first 20 minutes you and every enemy are neutral. He builds his base but no
army, and his wave clocks, general's powers and superweapon timers are paused. At 20:00
you are enemies again and his attacks follow their normal schedule, starting at minute 20.
Code: `tools/patch_truce.py` (length: `TRUCE_SECONDS`; paused scripts: `HOLD`).

- During the truce your units won't attack him, and his won't attack you. Don't fire
  your own superweapons at him in that time.
- Townes's base turrets and Leang's ledge artillery are part of the truce too.
- Kwai's nuke: owning a superweapon or parking $15k of units near his base no longer starts his silo charging
  before 20:00, and his "fire the nuke" trigger is paused too.
- Leang: his production comes back at 20:00 like everyone else's. (His own production switch is a one-time
  script; on Hard it fires as soon as you own a Strategy Center / Propaganda Center / Palace, which used to
  lock his army off for the whole game. That switch is paused until 20:00 now.)
- Only Juhziz keeps production off past 20:00, until his own clock (90 s after the paused intro timer) turns
  it on.
- Fresh charge: powers that charged during the truce don't all fire at 20:00. Each "fire when ready" power
  script switches on one Chaos charge time after 20:00 (`RECHARGE`): Scud Storm 5 min (Thrax, Juhziz),
  Karl Gerät 5 min (Juhziz), Kwai's carpet bomb 3, paradrop 3.5, cluster mines 4, artillery 5, EMP 6,
  Alexander's A-10 4, Leang's napalm 4, grinder mines 4, artillery 5, Granger's particle cannon 4.
  Kwai's nuke, Kassad's Scud Storm, Alexander's big cannon and Townes's cannons already start charging only
  after 20:00, so they are unchanged.
- Superweapons and general's powers follow your rules after the truce: see the next section.
- Check: no attack, nuke, particle cannon or air raid before 20:00. Shortly after 20:00
  the first wave comes, not every wave at once, and no superweapon lands in the first 3 minutes.
- If a map ignores the truce (enemy shoots at once), the game may not read our added
  scripts: note which map.

## Superweapons and general's powers: 30-second warning with a red ring (your rules, 2026-11-23 and 2026-11-27)

Code: `tools/patch_strikes.py` (`GROUPS`, `POWERS`, `DEAD_POWERS`), `tools/warn.py`, `tools/markers.py`,
`tools/base_spots.py`; tests: `tests/test_patch_strikes.py`, `test_warn.py`, `test_markers.py`, `test_base_spots.py`;
designs: `docs/superpowers/specs/2026-11-23-superweapon-rule-design.md`,
`docs/superpowers/specs/2026-11-26-strike-warnings-design.md`; survey: `docs/challenge-superweapons.md`.

**What you see, 30 seconds before every strike:**
- a caption at the top: "ENEMY SCUD STORM INCOMING - GET OUT OF THE RED RING" (far strikes: "... - LANDS AWAY FROM
  YOUR BASE"), an air-raid siren, and a radar ping on the target;
- a **red ring** on the ground at the exact spot, with a puff of flare smoke in the middle. Superweapon rings cover
  everywhere the blast can do damage (Scud Storm 625 across, Karl Gerat 800, nuke 600, Earthshaker 700, particle
  cannons 350); power rings are the power's own targeting circle (at least 200 across);
- a clock "Scud Storm launch: 0:30". At 0:00 the strike is ordered at the centre of the ring. The ring stays 30 s
  (superweapons) or 60 s (powers, planes take a while) after that, then disappears.
- Superweapons also show a long clock ("Scud Storm: 27:41") counting down to their next warning.

**Where strikes land (set spots), shown all game:** from the start of the map, a small **amber bullseye** (150
across) marks each spot below, so you can keep it clear or build walls and tough buildings right on it (the marks
don't block building). When a strike is warned, the red ring appears around the same centre.


- Each map has 4 spots around your starting point (about 200–350 away, on flat dry ground near your start's height,
  at least 300 from enemy buildings). Base strikes take turns among them, superweapons and powers together.
- Superweapon strikes 1 and 2 hit a base spot; every later strike lands on 3 far spots in turn, away from both bases.
- Alexander's cannons 2–3 firing at his cannon 1 after you capture it: the ring is on cannon 1.

**Superweapons** (unchanged rule, now warned): every strike waits 27.5–31.5 minutes plus the 30 s warning, so the
first lands about 48–52 minutes into the game (Thrax's Scud Storm on Easy: about 78–82). Several buildings of one kind
share one strike per ~30 min and 2 base strikes in total. **New: Granger on Hard** builds a Particle Cannon with his
Sky Crane at about minute 29; it now follows the same rule (it used to fire every 4 minutes).

**General's powers:** Chaos still decides when; each now warns first and fires at the ring 30 s later. The Nov 23
"aim at your shield building" rule is gone, and powers no longer wait for you to own a wall or tough building.
Leang's powers are now warned too (they fire from his first command center still standing).

**Left without a warning, because they can never fire:** Tao's nuke drop and cluster bomb, Juhziz's dirty nuke, Kwai's
cluster mines and carpet bomb, Alexander's MOAB and "Specter" cruise missile, Granger's MOAB (nothing on their maps
carries these powers; a test fails the build if a Chaos update changes that). Harmless powers (repairs, spy scans,
GPS scrambler) and the intro cinematics get no warning either.

**Check in game** (any challenge map, after 20:00):
0. At the start: 4 amber bullseyes around your base (and a few far away). Try building a wall on one.
1. When a strike comes: caption, siren, radar ping and the 0:30 clock show up.
2. The red ring appears on the ground where the strike then lands. If you see only the smoke puff and no ring, tell
   me: the ring picture didn't load. (In the fog of war you see neither, which is normal for far spots.)
   Park a cheap unit just outside a ring: it should come through unhurt.
3. The ring and the clock go away after the strike.
4. Two strikes close together show two rings.
5. Granger on Hard: a Particle Cannon appears near his base around minute 30, and its strikes are warned too.

Old builds: `dist\backup\!!!ChaosPrivateTweaks.2026-11-23-1658.gib` (before the END fix),
`dist\backup\!!!ChaosPrivateTweaks.2026-11-27-before-warnings.gib` (shield aiming, no warnings).

## Defense plan (Phase 1: Dr. Thrax)

A checklist of what defense to build, where, how many and by when. It is only on **Dr. Thrax's mission** so far
(`GC_ChemGeneral`, all three difficulties, all 12 generals you can play). The other 8 missions come later, after you
tell me where their attacks come from. It only reads what you own. It never changes units, money, the enemy or the
truce.

Code: `tools/defense_data.py` (the plan: `PLANS`), `tools/defense_generals.py` (the buildings per general),
`tools/defense_scripts.py` (the map scripts), `tools/markers.py` (the green ring). Switch: `DEFENSE_PLAN = True` in
`build_private.py`; with `False` the add-on is built without the checklist. Design:
`docs/superpowers/specs/2026-12-02-defense-checklist-design.md`.

### What you see

- **At the start:** the Objectives window (the button next to the idle-worker spanner by the minimap) holds the plan:
  a header, one numbered line per task, and a last line "Defense plan: see Objectives (button by the minimap)". The
  mission's own opening captions still show after ours.
- **Top left of the screen:** a clock and up to 3 task lines. During the truce:

  ```text
  Truce ends: 12:41
  North gate, Stinger Site left: 6
  North-west gate, Stinger Site left: 3
  North gate, Toxin Network left: 3
  ```

  The number counts down as you build. A building counts **from the moment your dozer starts it**. If you cancel it,
  the number goes back up. Build **inside the gate's green ring**: a building standing anywhere inside the ring, even
  right on its inner edge, is counted. The counting area is a 16-sided shape that reaches a little past the drawn
  ring, so a building just outside it may count too; one far from the ring does not.
- **Green ring:** a faint green ring on the ground at each gate that still has open tasks. Build inside it. It goes away
  when the gate's last task is done.
- **A task is done:** its corner line goes away, a caption "Done: North gate, 6 x Stinger Site" shows, the Objectives
  window gets that line, and the next waiting task appears in the corner. A task that is done stays done, even if the
  buildings are destroyed later.
- **Truce over:** a caption "Truce over". The top clock then counts down to the next attack ("Tank attack in: 4:20").
  When it reaches zero a caption "Tank attack now: North gate" shows and the clock moves on to the next attack. After
  the last one the clock goes away.
- A "Done", "Truce over" or "attack now" caption waits while a superweapon warning caption is on screen, so it never
  covers one. The corner line still changes at once.
- **Save and load:** the corner lines come back at once. The Objectives window after a load is one of two things, and
  the in-game check (item 9) tells which: it either **still shows the plan** (the game saved it), or it is **empty**
  until the next "Done", "Truce over" or "attack now" caption, then it gets the whole plan back. Either way nothing is
  lost, and no line shows twice.

The game shows no match clock, so times are written as **time after the truce**. "truce + 3:00" means 3:00 after the
truce ends, which is 23:00 on a clock that started with the match. "by truce end" means ready before 20:00, so
build it during the truce.

### The gates (all difficulties)

| Gate | Where (map units) | Which enemy attack comes in here |
|---|---|---|
| North gate | (800, 820), radius 300 | Thrax's hunting teams, the Hand of Nurgle, the bombers, and his middle back-door path |
| North-west gate | (210, 945), radius 300 | his west back-door path and the acid truck path; the Kirov flies in over here |
| East gate | (1170, 290), radius 300 | the road over the bridge from his base |

You start in the south-west corner of the map. North of your base is one wide open plain, so the North and
North-west gates are not split by walls or cliffs. They are split by the roads his teams take (the two rings are about
600 apart). The East gate is across the river, at the bridge. The gate spots come from reading the map's ground and his
waypoint paths. Where north is on your minimap with the default camera is still to be confirmed in the game (checklist
item 7).

### The plan, by difficulty

How the times were worked out: Thrax's wave clock starts when the truce ends. A team arrives after it is released,
built, and has driven or flown its route. The deadline is the first arrival minus 1 minute, rounded down to 30 seconds.
"By truce end" means the first team arrives within about a minute and a half of the truce ending.

The counts below are before merging. For each general, tasks at the same gate that name the **same building** are added
into one line ("6 x Stinger Site"), their reasons joined ("Nurgle + bombers + tanks") and the earliest deadline kept.
The corner never lists the same building twice for one gate.

**Easy (5 tasks)**

| # | Gate | Build (role) | Count | Deadline | Why | First arrives |
|---|---|---|---|---|---|---|
| 1 | North | anti-missile | 1 | by truce end | Hand of Nurgle: a missile launcher that out-ranges most defenses; shoot its missiles down (or hunt it) | 1:23 |
| 2 | North | anti-air | 1 | by truce end | bombers | 1:01 |
| 3 | North | anti-tank | 1 | by truce end | tanks (Maus team) | 0:54 |
| 4 | North-west | anti-air | 2 | truce + 3:00 | Kirov if you own a superweapon: his hardest air unit, it comes only then | 4:04 |
| 5 | East | anti-tank | 1 | truce + 12:30 | tanks. Easy sends no team east (see "What can change the timing"); this is the first Easy army anywhere | 13:31 |

Attack clock (after the truce): Tank North-west at 13:30, Tank North-west at 25:20, Tank North at 36:50.

**Normal (7 tasks)**

| # | Gate | Build (role) | Count | Deadline | Why | First arrives |
|---|---|---|---|---|---|---|
| 1 | North | anti-missile | 2 | by truce end | Hand of Nurgle | 1:23 |
| 2 | North | anti-air | 2 | by truce end | bombers | 1:01 |
| 3 | North | anti-tank | 2 | by truce end | tanks | 0:54 |
| 4 | North-west | anti-air | 3 | truce + 3:00 | Kirov if you own a superweapon | 4:04 |
| 5 | North | anti-infantry | 2 | truce + 4:00 | rebels coming down the middle back-door path | 5:04 |
| 6 | East | anti-tank | 1 | truce + 6:00 | toxin trucks over the bridge | 7:20 |
| 7 | North | detector | 1 | truce + 14:30 | Jarmen Kell, a stealth sniper | 15:38 |

Attack clock (after the truce): Tank North at 4:20, Tank North at 6:20, Tank North at 9:50, Tank East at 14:50.
The first waves read as you told me: North (4:24), then North-west (5:07), then East (7:20).

**Hard (8 tasks)**

| # | Gate | Build (role) | Count | Deadline | Why | First arrives |
|---|---|---|---|---|---|---|
| 1 | North | anti-missile | 3 | by truce end | Hand of Nurgle | 1:23 |
| 2 | North | anti-air | 3 | by truce end | bombers (and biplanes at 8:57) | 1:01 |
| 3 | North | anti-tank | 3 | by truce end | tanks | 0:54 |
| 4 | East | anti-tank | 2 | truce + 0:30 | toxin trucks over the bridge | 1:49 |
| 5 | North-west | anti-air | 4 | truce + 3:00 | Kirov if you own a superweapon | 4:04 |
| 6 | North | anti-infantry | 3 | truce + 3:30 | tunnel defenders | 4:47 |
| 7 | East | anti-infantry | 2 | truce + 3:30 | rebels over the bridge | 4:56 |
| 8 | North | detector | 1 | truce + 11:00 | Jarmen Kell | 12:02 |

Attack clock (after the truce): Tank East at 1:40, Tank North-west at 4:10, Tank East at 6:30, Air North at 8:50,
Tank East at 11:30.

Anti-missile: a general with no building that shoots down missiles (Leang) gets no task for it. The gate's other line
carries "hunt Nurgle" in its reason instead: send units to kill the Hand of Nurgle.

### The buildings, per general (a first pick)

Each task names one building for the general you play. A task counts only that building. This table is **a first
pick**, made from Chaos's own files, and you may want to change it after a match. The names are Chaos's own spelling.

| General | Anti-air | Anti-tank | Anti-infantry | Detector | Anti-missile |
|---|---|---|---|---|---|
| Air Force | Advanced Patriot Missile System | Fire Base | Sentinel Tower | Advanced Patriot Missile System | Advanced Patriot Missile System |
| Toxin | Stinger Site | Stinger Site | Toxin Network | Toxin Network | Stinger Site |
| Nuke | Gattling Cannon | Nuke Site | Gattling Cannon | Gattling Cannon | Gattling Cannon |
| Superweapon | EMP Patriot System | Fortified Fire Base | Fortified Fire Base | EMP Patriot System | EMP Patriot System |
| Tank | AP Gattling Cannon | Ramjet Turret | AP Gattling Cannon | AP Gattling Cannon | AP Gattling Cannon |
| Laser | Laser Defense Turret | Advanced Laser Turret | Laser Defense Turret | Laser Defense Turret | Laser Defense Turret |
| Stealth | Stinger Site | Stinger Site | Machine Gun Nest | Tunnel Network | Stinger Site |
| Infantry | Fortified Gattling Cannon | Mortar Pit | Fortified Gattling Cannon | Fortified Gattling Cannon | Fortified Gattling Cannon |
| Demolition | Stinger Site | Anti-Tank Redoubt | Tunnel Network | Tunnel Network | Stinger Site |
| Leang (Special Weapons) | Gun Battery | Hellstorm Cannon | Sentinel Cannon | Sentinel Cannon | none |
| Deathstrike (Salvage) | SA2 Sam Site | Pak-43 | Flame Network | Flame Network | SA2 Sam Site |
| Ironside (Armor) | Phalanx | Guardian Defence Turret | Vaporiser Vulcan Turret | Gazer Aircraft Detection Turret | Phalanx |

**Judgement picks you may want to change:**

- **Superweapon general:** the EMP Patriot instead of the Pop-Up Patriot.
- **Demolition general:** the Anti-Tank Redoubt for tanks. It needs a Palace first.
- **Laser general:** the Advanced Laser Turret for tanks. It needs a Strategy Center first.
- **Ironside:** the Gazer turret as the detector. It has no real gun, but it is the only building that spots stealth.
- **Stand-ins for anti-infantry:** the Fortified Fire Base (Superweapon general) and the Laser Defense Turret (Laser
  general), because neither has a small-arms defense. Explosive guns are fine against infantry.
- **Leang** has no anti-missile building (see above).

To change one, tell me the general, the role and the building. It is one line in `tools/defense_generals.py`.

### What can change the timing

The times above are the earliest the clock allows, worked out from Thrax's own scripts. These things can move them:

1. **A big base on Normal and Hard can release his waves at the truce end.** Normal wave 3 fires early if your base is
   worth 35000 or more, and Hard waves 1 to 3 at 10000, 20000 and 30000. After 20 minutes your base may well be worth
   that. Then the East attack can come much sooner than the plan says (Normal about 1:18, Hard about 0:31 after the
   truce, instead of 7:20 and 1:49). The plan follows your own experience (East last), so it uses the normal clock.
2. **The Hand of Nurgle, the Maus tanks and the bombers come at the truce end only if you own a Tech Center** (Strategy
   Center and the like). Without one they come at about 16:00 after the truce.
3. **On Easy, Thrax sends no team east.** The East task is kept as a fallback, with the time of his first army anywhere.
4. **The Kirov comes only once you own a superweapon.** The earliest it can be there is about 4 minutes after the truce
   ends. If you never build one, the North-west anti-air is early but harmless.
5. **North and North-west are one open plain.** Thrax's routes split them, not walls. A team may use the other gate
   than the plan says.

**If the timing is off after a match, tell me:** which attack came, from where, and about how long after the truce
ended (the top clock tells you when the truce ended). I will move that task's deadline or gate.

### How to change a plan

Tell me, for example, "the East attack came at 3:00 on Normal" or "make the Kirov line 6". I edit
`PLANS` in `tools/defense_data.py`: each task is a gate, a role, a count, a deadline in seconds after the truce, and a
reason. Then rebuild and reinstall (see "Rebuild" and "Install" above). Limits: at most 3 task lines in the corner, and
every line is at most 60 characters.

### In-game checklist (Generals Challenge, Dr. Thrax, any general, Normal first)

| # | Check | If it fails |
|---|---|---|
| 1 | The Objectives window shows the plan at the start, with the buildings of the general you play | Tell me what the window shows. It may cut or wrap long lines |
| 2 | The mission's own opening captions still show | Tell me which one went missing |
| 3 | The corner shows "Truce ends" and the first 3 task lines. After the truce the top clock counts down to the next attack, and that attack arrives about when the clock runs out | Tell me the clock and when the attack really came |
| 4 | Starting a defense in the gate's ring lowers its number by 1. Cancelling it brings the number back | Tell me the building and where it stood. It may be outside the ring |
| 5 | When a task is done: the line goes away, the "Done" caption shows, the next task appears, the window gets a "Done" line | Tell me which step is missing |
| 6 | The green ring shows where to build and goes away when the gate's tasks are done | If you see no ring, the ring picture did not load: tell me |
| 7 | The compass names match the minimap (North is up) | Tell me which way each gate really is |
| 8 | There is no FPS change you can feel | Tell me the map and the difficulty |
| 9 | Save, then load: the corner lines are still there. The Objectives window either still shows the plan, or is empty until the next "Done", "Truce over" or "attack now" caption and then gets the whole plan back. **Note which of the two happened** | Tell me what was missing after the load, and whether the window was empty right after it |
| 10 | The gates match where Dr. Thrax really attacks (North first, then North-west, then East) | Tell me where each attack came in |
| 11 | The North gate's anti-missile building (for most generals the same as the anti-air one) shoots down the Hand of Nurgle's missiles | Tell me which general and which building. The first pick may need to change |

### Results

(fill in after testing)

## Defense plan (Phase 2: General Tao)

Built 2026-12-25 on the user's pick ("defense checklist check general nuke tao bro", then "yes bro go"). It works the
same way as Dr. Thrax's plan above; only the differences are listed here. Picture: `previews/defense-plan-tao-1.png`.

### The gates

Your base is the south-west corner. Every attack team follows the path `Center` and then hunts. The path forks into
five roads that all end on the north-east side of your base, and the game picks the road at random at the fork
(checked in the engine source, `AIFollowWaypointPathState::getNextWaypoint`). So both gates get the same tasks, and
the "attack now" caption names no gate on this map.

| Gate | Centre | Ring radius | Roads that end here |
|---|---|---|---|
| North gate | (790, 1180) | 200 | round the mountain, and one down the middle |
| East gate | (1030, 800) | 200 | two down the middle, and the east road |

### The plan (each line at both gates)

| Role | Easy | Normal | Hard | Deadline | For |
|---|---|---|---|---|---|
| anti-infantry | 1 | 2 | 3 | truce + 4:00 | Red Guards, Tank Hunters, Siege Soldiers |
| anti-tank | 1 | 2 | 3 | truce + 5:30 | Battlemasters, Siege Cannons, Gattling Tanks |
| anti-air | - | 2 | 3 | truce + 9:30 | Kirovs, MiG Bombers |
| anti-tank, one more | - | 1 | 1 | truce + 10:30 | Overlords |
| detector | - | - | 1 | truce + 12:00 | the stealthed Convoy Trucks |

Lines that name the same building merge, as on Dr. Thrax's map, so a general whose one building does two jobs sees a
bigger number (playing General Tao on Hard: 7 x Gattling Cannon per gate).

Clocks, counted from the truce end: Infantry 5:15, Tank 6:30; Normal and Hard also Air 10:40, Tank 11:45 and
Nuke Cannon 12:50; Hard also Air 13:00 and Tank 13:45. These are estimates (the build timer, plus the build time, plus
about 3000 of road at the team's fastest unit). Nuke Cannons and Heavy Artillery outrange base defenses, so they get a
clock and no task: go and hunt them.

### In-game checklist (Generals Challenge, General Tao, Normal first)

| # | Check | If it fails |
|---|---|---|
| T1 | The Objectives window shows "Defense plan (General Tao, Normal)" with the buildings of the general you play | Tell me what it shows |
| T2 | Two green rings on the north-east side of your base, not overlapping | Tell me where they are |
| T3 | His armies come in through or next to the two rings | Tell me where they really came in |
| T4 | The corner clock: "Infantry attack in:" after the truce, and infantry arrive about when it runs out | Tell me the clock and when they really came |
| T5 | The "attack now" captions name no gate | Tell me what the caption said |
| T6 | "Nuke Cannon attack in:" shows on Normal, and Nuke Cannons come about then | Tell me what you saw |

### Results

Not played yet.
