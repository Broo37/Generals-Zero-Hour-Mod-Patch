# Play as Toxin: udr's GLA Chaos Stealth missions as Dr. Thrax (short design)

Approved by the user 2026-12-15 ("ok bro lets go", after "bro on next set lets do your recommendation").

## Intent

The user wants every Chaos general playable on the campaign maps (vault note "Chaos - Plain USA, China, GLA vs the
Generals"). Five picks have no set yet; this is the fourth play-as set and the first of those five: udr's twelve
Kassad missions (`GLA01 Chaos Stealth Ver2` ...) copied so the player is Dr. Thrax, the Toxin General
(`FactionGLAToxinGeneral`, prefix `Chem_`). Copies are named after the general you play: `GLA01 Chaos Toxin` ...
`GLA12 Chaos Toxin` (the user's 2026-12-15 naming rule). udr's maps stay as they are.

Goals: the same result the Demolition set gives, for Thrax; Thrax's side-bar powers work. Non-goals: rebalancing,
mission text, a fix for Chaos's own Toxin quirks. Anti-goals: any change to the Tao, Infantry or Demolition copies
(their 36 folders must rebuild byte-identical); any change to udr's folders or Chaos's files.

## Approaches

1. **Toxin on Kassad's maps through the shared builder (picked, Claude's pick, the user handed it over).** One more
   `General` table in a `build_play_as_toxin.py`, on `play_as.KASSAD_SOURCE`. A dry run on scratch copies built all
   12 maps once the three small builder additions below were in.
2. Salvage on Kassad's maps: 12 of the 37 Kassad names udr's maps use have no `Salv_` twin (Scud Storm, Cobra, Battle
   Bus, Bomb Truck, Rocket Buggy, Flak Emplacement...), so many stand-ins and much more guessing. Later.
3. A USA general on Townes's maps: needs a new `Source` table for udr's USA Laser maps first. Later.

## Toxin's table (Claude's calls, from the installed Chaos v49)

- Twins: 34 of the 42 Kassad names (corrected in Task 2; a byte scan had missed 5) are `Chem_` + the same name
  (Toxin's own Scud Storm included, so udr's Scud Storm
  locks need no twin lines, unlike Juhziz's Karl Gerat).
- Stand-ins: `Slth_GLAInfantryHijacker` -> `GLAInfantryHijacker` (plain Hijacker, as for Juhziz: GLA10 hands you
  hijackers); `Slth_GLAInfantryRocketSniper` -> `Chem_GLAInfantryTunnelDefender` (Toxin RPG Trooper);
  `Slth_GLAInfantryFundamentalist` ($800) -> `Chem_GLAInfantryToxinGrenadier` (Toxin Grenadier, $800), so GLA05's
  "infantry hunters come at 6" checks still count something you build.
- Leftovers (left as Kassad's names, only in locks, button removals and lists): the Underminer, its build button
  `Slth_Command_ConstructGLATankUnderminer`, `Slth_GLAMachineGunSite`, `Slth_GLAVehicleAdvancedBiplane`.
- Sciences: `SCIENCE_RebelAmbush1/2/3` -> `Chem_SCIENCE_RebelAmbush1/2/3` (Thrax's own Ambush; udr's maps name all
  three in the player's science lines on GLA01-05 and 08-11).
- Kept sides: GLA09's enemy (TheEnemy, TheEnemySub1, TheEnemySub2, example) stays Kassad, as for Juhziz; his global
  build locks get Thrax's copies after udr's lines (the builder already does this).
- Side bar, before the fix (`side_bar_clashes`, in this order): Thrax's Ambush vs the plain GLA Command Center's Rebel
  Ambush (`ModuleTag_11`); Thrax's Acid Strike (`SuperweaponCropDustah`, type `SPECIAL_CHINA_CARPET_BOMB`) vs the
  Sturmtiger (`SuperweaponGLASturmtiger`, the same type) on Thrax's own Command Center and on the plain one
  (`ModuleTag_12`).
- The map.ini block removes `ModuleTag_11` and `ModuleTag_12` from `GLACommandCenter`. No script on the 12 maps fires
  the Sturmtiger, so enemies lose nothing. GLA06: only `ModuleTag_12`, so its enemy's scripted Rebel Ambush keeps
  working (the user's Demolition call, "i dont use the gla ambush"); there Thrax's side-bar Ambush clash is accepted.
- Chaos's own clash: Thrax's Command Center holds both Acid Strike and the Sturmtiger. It is in every Toxin game and is
  accepted on every map. Engine source (GeneralsGameCode): the side bar picks the building by type
  (`Player::findMostReadyShortcutSpecialPowerOfType`) but fires the button's exact power on it
  (`Object::doSpecialPowerAtLocation` -> `getSpecialPowerModule(template)`), so Acid Strike fires; its side-bar clock
  can follow the Sturmtiger's (`findSpecialPowerModuleInterface(type)` returns the first module of the type).
- Accepted on GLA09 (a captured Kassad Command Center): Thrax's Ambush vs its Rebel Ambush, Acid Strike vs its
  Sturmtiger.

## Builder additions (tools/play_as.py)

1. `General.own_clashes`: clashes Chaos gives the general on his own buildings in every game; `check_chaos` expects
   exactly these left after the fix, and `build` accepts them on every map.
2. `General.map_cc_tags`: per source map, the tags its block removes instead of `cc_tags` (each a subset of
   `cc_tags`); GLA06 uses it.
3. `check_names`: a science rename may end on a step between two levels of the general's power (a prerequisite of a
   science on his promotion screen), as it may start on one of the source's: `Chem_SCIENCE_RebelAmbush2` is off
   Thrax's screen like `SCIENCE_RebelAmbush2` is off Kassad's.

## Left to the builder

Test layout (mirror `tests/test_play_as_demolition.py`), the doc `docs/play-as-toxin.md`, pinned change counts from
the first green run, the install into both Maps folders (GenLauncher's and Vanguard's), and the in-game checklist.
