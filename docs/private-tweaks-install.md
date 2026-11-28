# Chaos Private Tweaks: install and test

Private add-on for Shockwave Chaos v49. It only changes the 9 Generals Challenge missions: money, a 20-minute
truce, the superweapon rule and 30-second strike warnings with a red ring on all of them, plus weapon changes on Dr. Thrax and General Townes (Tao's is built but switched off).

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
