# Play as Armor: udr's USA Chaos Laser missions as the Armor General (short design)

Approved by the user 2026-12-17: "okay bro and go next sets bro" to Claude's pick of Armor, then "keep mammoth bro and
go" to the short design in chat.

## Intent

The user wants every Chaos general playable on the campaign maps. This is the seventh play-as set. It copies udr's
Townes missions (`USA01 Chaos Laser - Unlocked` ...) so the player is the Armor General:
- faction `FactionAmericaArmorGeneral`, prefix `Armor_`;
- Chaos's taunts call him Ironside.

The copies are named after the general you play: `USA01 Chaos Armor` ... (the user's 2026-12-15 naming rule). udr's
maps stay as they are.

- **Goals:** what the Air Force and Super Weapon sets give, for the Armor General, on the same 11 missions.
- **Non-goals:**
  - rebalancing beyond the stand-ins;
  - mission text;
  - USA10;
  - udr's ICBM-only trigger lines (kept as udr wrote them, as on the two earlier USA sets).
- **Anti-goals:**
  - any change to the 70 older play-as copies (Tao, Infantry, Demolition, Toxin, Air Force, Super Weapon): they must
    rebuild byte-identical;
  - any change to udr's folders or Chaos's files.

## Approaches

1. **Picked (Claude's pick, the user approved): Armor on Townes's maps through the shared builder, no map.ini block.**
   - `TOWNES_SOURCE` plus the Armor `General` table; no builder change.
   - 32 of the 50 Laser names on the maps have an `Armor_` twin.
2. **Rejected: the same, with a map.ini block** that takes the Carrier Airstrike off the plain USA Command Center on
   USA08/09.
   - It would take it from every plain Command Center on those maps.
   - The clash only happens after the player captures one, and those Command Centers belong to friendly and intro
     sides.
3. **Later: Salvage**, the next set, on Kassad's maps.

## The Armor table (Claude's calls, from udr's maps and the installed Chaos v49)

- **Source:** `play_as.TOWNES_SOURCE` as it is (USA01-09, 11, 12; USA10's player is plain USA).
- **Twins:** 32 `Lazr_X` -> `Armor_X`, all things he can build. Notable ones:
  - the Laser Crusader ($900) becomes his Wraith (`Armor_AmericaTankCrusader`, $1000);
  - the Laser Paladin ($1100) becomes his **Mammoth** (`Armor_AmericaTankPaladin`, $2000). This makes the starting
    and gift tanks on USA04, 08, 11 and 12 stronger. The user's call: "keep mammoth".
- **Stand-ins.** A stand-in beats a twin (`new_name`), which keeps two unbuildable twins out:

  | Townes's name (what it is) | Stand-in | Why |
  |---|---|---|
  | `Lazr_AmericaVehicleTomahawk` (Railgun Artillery, $1600) | `Armor_ArmericaVehicleHowitzer` (Mammoth Mattress, $2000; Chaos's spelling) | his artillery. The twin `Armor_AmericaVehicleTomahawk` is an old plain Tomahawk in no command set |
  | `Lazr_AmericaVehicleComanche` (OP Laser Comanche, $1500) | `Armor_AmericaVehicleLittleBird` (Missile Bird, $2000) | his attack helicopter; no Comanche twin |
  | `Lazr_AmericaFireBase` (Laser Designator Base, $1000) | `AmericaFireBase` (Fire Base, $1000) | same price and kind of building; he has none |
  | `Lazr_AmericaInfantryChronoSoldier` | `AmericaInfantryChronoSoldier` | plain unit; he has none |
  | `Lazr_AmericaInfantryPathfinder` | `AmericaInfantryPathfinder` ("Bush Wookie") | plain unit; he has none |
  | `Lazr_SCIENCE_Paradrop1/2/3` | `SCIENCE_CrusaderParadrop1/2/3` | his Crusader Paradrop |
  | `Lazr_SCIENCE_A10ThunderboltMissileStrike1/2/3` | `SCIENCE_A10ThunderboltMissileStrike1/2/3` | his A-10 is the plain one |

- **Leftovers:** Townes's names that stay as they are. They sit only in conditions, lists and locks, never placed,
  put in a team or created.
  - The seven from the earlier USA sets: the ICBM, the B.L.T., the Ixian Infiltrator, the Battle Drone, both PDL
    towers and the Celebrus turret.
  - `Lazr_AmericaVehicleDualM198`: only in lists and locks; its `Armor_` twin is an empty stub with no weapons.
  - `Lazr_AmericaJetStealthFighter`: one object list on USA07.
- **Sciences:**
  - `sciences = {}`: Armor has no Spectre Gunship, Pathfinder, Mech Ambush or Laser Artillery science.
  - These stay in the player's lines: `SCIENCE_AmericaMechAmbush`, `SCIENCE_Pathfinder`, `SCIENCE_SpectreGunshipSolo`,
    `...Solo2`, `...Solo3`, `SCIENCE_USALaserArtillary`.
  - Leaflet Drop, Daisy Cutter and Emergency Repair have the same names on both promotion screens.
  - Corrected after the final review: `SCIENCE_USALaserArtillary` -> `SCIENCE_Howitzer`. The Railgun Artillery's
    stand-in, the Mammoth Mattress, needs that science; USA01's switched-off locks name it.
- **Unlocks:** 5, from the Tao-set rule: a player lock on a power the source can't buy but the general can goes to
  Available.
  - The lines are udr's hidden plain A-10 levels 2/3: USA01 `Limit Player Rank` 2, USA04 `TechTree_Setup` 2, USA05
    `Setup_CommandBar` 1.
  - All sit in scripts udr switched off that no script switches on, so nothing changes in game.
- No idle sides (USA12's unused side is an Air Force side, not his), and no kept sides.
- USA09's map.ini blocks move to `Armor_AmericaCommandCenter` / `Armor_AmericaWarFactory` (`rename_ini_objects`).

## Side bar

- **Clashes with the plain Command Center:**
  `side_bar_clashes([AmericaCommandCenter, Armor_AmericaCommandCenter], side_bar=Armor_SpecialPowerShortcutUSA)`
  gives one: his B-52 Cruise Missile Strike vs the Carrier Airstrike (`ModuleTag_Hornet01`, both
  SPECIAL_CARPET_BOMB).
  - `cc_tags` / `expected_clashes` pin it.
  - `no_fix` = all 11 maps, so no copy gets a block.
  - Accepted on USA08 and USA09, the maps that place plain USA Command Centers.
- **No own clash:** none left after the fix.
- **Captured-CC clash:** his Artillery Barrage (SPECIAL_ARTILLERY_BARRAGE) shares a type with GLA's Skydiver Bomb and
  China's Artillery Barrage. Accepted per map, like Granger's HALO Drop:
  - GLA Command Center: USA01, 02, 04, 06, 08, 09, 11, 12;
  - China Command Center: USA06, 07;
  - Thrax's `Chem_GLACommandCenter`: USA12 (on the Civilian side).
- In every case, after a capture the side-bar button may pick that building. The button on his own Command Center
  keeps working.

## Side effects on udr's mission logic

- **USA11's GLA Rebel Ambush:** it fires on the player's War Factory + Barracks + (Fire Base or Patriot). He can't
  build a Fire Base, so only the Patriot route triggers it.
- **USA04's HillBase checks:** they count the player's Comanches and Railguns, so they now count Missile Birds and
  Mammoth Mattresses. He builds both, so the logic still works.
- **ICBM-only triggers** on USA06/07/11/12 never fire, as for Granger and Alexander.

## Builder additions

None in `tools/play_as.py`. `build_udr_diff._OURS` gets "Armor".

## Dry run (scratch, 11 maps)

- Strings swapped: faction 11, object 416, team_unit 131, param 301, unlock 5; no science, twin or lock lines.
- `check_chaos` and `check_names` pass.
- USA09's map.ini moves its two Object blocks.
- New clashes are exactly the accepted ones above.

## Left to the builder

- the test layout (mirror `tests/test_play_as_super_weapon.py`);
- the doc `docs/play-as-armor.md`;
- the change counts pinned from the dry run;
- the vault note's campaign table;
- the install into both Maps folders;
- the in-game checklist.
