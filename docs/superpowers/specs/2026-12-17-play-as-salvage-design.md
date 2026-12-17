# Play as Salvage: udr's GLA Chaos Stealth missions as the Salvage General (short design)

Approved by the user 2026-12-17: "after install go gla salvage bro", then "go on bro keep marauder" to the short design
in chat.

## Intent

The user wants every Chaos general playable on the campaign maps. This is the eighth and last play-as set. It copies
udr's Kassad missions (`GLA01 Chaos Stealth Ver2` ...) so the player is the Salvage General:
- faction `FactionGLASalvageGeneral`, prefix `Salv_`.

The copies are named after the general you play: `GLA01 Chaos Salvage` ... `GLA12 Chaos Salvage` (the user's
2026-12-15 naming rule). udr's maps stay as they are.

- **Goals:** what the Demolition and Toxin sets give, for the Salvage General, on the same 12 missions.
- **Non-goals:** rebalancing beyond the stand-ins; mission text; udr's lines that name things he has no version of.
- **Anti-goals:**
  - any change to the 81 older play-as copies (Tao, Infantry, Demolition, Toxin, Air Force, Super Weapon, Armor):
    they must rebuild byte-identical;
  - any change to udr's folders or Chaos's files.

## Approaches

1. **Picked (Claude's pick, the user approved): Salvage on Kassad's maps through the shared builder**, with one small
   builder addition for GLA02 (below), a map.ini block for the Mine Trap, and the Karl Gerat following udr's Scud Storm
   lines as on the Demolition set.
2. **Rejected: no block.** His Scavenged Salvage side-bar button would clash with the Mine Trap on the plain GLA Command
   Center udr hides for the player on 10 maps; no script fires the Mine Trap, so the block costs nothing.
3. **Rejected: a stand-in for the Underminer (his Mega Man Cannon) instead of Karl Gerat twins.** udr removes the
   Underminer's button from the Arms Dealer, not the worker, so the Karl Gerat would stay buildable on GLA01/02.

## The Salvage table (Claude's calls, from udr's maps and the installed Chaos v49)

- **Source:** `play_as.KASSAD_SOURCE` as it is (GLA01-12).
- **Twins:** 26 of the 40 Kassad names on the maps have a `Salv_` twin, all his to build except the Quad Cannon (below).
  Chaos gives some his own look: Black Market -> Scrap Yard, Rebel -> Flame Rebel, Terrorist -> Grenadier Terrorist,
  RPG Trooper -> Flash Trooper, Stinger Site -> Bunker Bus (ground only; his air defence is the SA2 Sam Site), Tunnel
  Network -> Flame Network, Combat Cycle -> Combat Buggy, Radar Van -> Radar Tank, Scud Launcher -> Stalins Organ,
  Technical -> Badger, Toxin Tractor -> Krait.
- **Stand-ins** (a stand-in beats a twin, `new_name`):

  | Kassad's name (what it is) | Stand-in | Why |
  |---|---|---|
  | `Slth_GLATankScorpion` (Cobra, $750, 250 hp) | `Salv_GLATankMarauder` (Marauder Tank, $1000, 500 hp) | his main tank; the user's call "keep marauder". Starting tanks on GLA02/05/06/12 get stronger |
  | `Slth_GLAVehicleQuadCannon` (Sniper Quad Cannon) | `Salv_GLAVehicleQuadTank` (Quad Cannon Tank, $850) | the `Salv_` Quad Cannon twin is in no command set |
  | `Slth_GLAVehicleRocketBuggy` (Rocket Buggy, $900) | `Salv_GLAVehicleWarTruck` (War Truck, $900) | same price, anti-tank rockets |
  | `Slth_GLAVehicleBombTruck` (Bomb Truck) | `Salv_GLAVehicleScrapCar` (Scrap Car, $150) | his car bomb; GLA01's 3 starting trucks get weaker |
  | `Slth_GLAVehicleBattleBus` (Battle Bus) | `Salv_GLAVehicleCommandTruck` (Command Bus, $2500) | his battle bus (10 seats) |
  | `Slth_GLAInfantryRocketSniper` (Rocket Sniper) | `Salv_GLAInfantryTunnelDefender` (Flash Trooper) | his rocket infantry, as the earlier GLA sets |
  | `Slth_GLAInfantryFundamentalist` (Fundamentalist, $800) | `Salv_GLAInfantryShotgunner` (Shotgun Maniac, $400) | a fighting infantry for GLA05's "infantry hunters" checks |
  | `Slth_GLAScudStorm` (Scud Storm) | `Salv_GLABaikonurMissile` (Soyuz Missile) | Chaos's own: his "Construct Scud Storm" button builds it |
  | `Slth_GLAInfantryHijacker` | `GLAInfantryHijacker` | plain GLA's, as the earlier GLA sets |
  | `Slth_GLAVehicleBiplane` | `GLAVehicleBiplane` | plain GLA's; he builds it |

- **Leftovers:** the Toxin set's four (Underminer, its button, Machine Gun Nest, Advanced Biplane) plus
  `Slth_GLAMissileStation` (Flak Emplacement: GLA09's enemy, kept, and one GLA12 object list).
- **Karl Gerat twins** (`twins`, Demolition's pick A): his Mega Man Cannon (`Salv_GLAKarlGeratSuperweapon`, button
  `Salv_Command_ConstructGLAKarlGeratSuperweapon` on `Salv_GLAWorkerCommandSet`) gets a line after each of udr's Scud
  Storm lock and button lines: 11 lines (GLA01-06 one each, GLA08 two, GLA09 two, GLA10 one).
- **Sciences:** `sciences = {}`; no unlocks. Kassad's Rebel Ambush 1-3 and Recon Vehicle Training stay in the
  player's lines (he has no version). The one twin whose science differs (Scud Launcher: `SCIENCE_ScudTruck` ->
  Stalins Organ's `SCIENCE_Katyusha`) is in no udr line.
  - **Correction (final review, 2026-12-17):** he does have a version of Recon Vehicle Training: his rank-1 Armored
    Vehicle Training (`SCIENCE_GLAArmoredVehicleTraining`, Badgers and Kraits Veteran) sits in its slot. So
    `sciences = {"SCIENCE_TechnicalTraining": "SCIENCE_GLAArmoredVehicleTraining"}`: udr's GLA03 and GLA11 locks hide his.
- **Kept sides:** GLA09's enemy stays Kassad (as on the Toxin set).

## Side bar

- **Block:** the plain GLA Command Center's Mine Trap (`ModuleTag_MineTrap01`, EARLY_SPECIAL_FRENZY) shares a type with
  his Scavenged Salvage. Every copy's map.ini removes it. No udr script fires the Mine Trap.
- **No own clash.**
- **Captured-CC clashes, accepted per map:** V1 Strike vs a China Command Center's Napalm Strike (GLA01, GLA12);
  Phosphorus Air Strike vs a US Command Center's Carrier Airstrike and Scavenged Salvage vs its Spectre Gunship (GLA08,
  GLA10, GLA12).

## Builder addition: sides udr already gave his faction

GLA02 gives two helper sides the Salvage faction: `FTWSTH` (the intro base handed to the player) and `FauxPlayer`
(the Quad reinforcements). The builder's "already swapped" check stops on any side with the general's faction.

- New `General.his_sides = {source map: frozenset(sides)}`. `player_side` lets exactly those sides through, after
  checking each is on the map with his faction; a copy's own player side still stops the build.
- `check_chaos` checks its keys are source maps (as for `idle_sides`).
- With the field empty, the swap is unchanged: the 81 older copies rebuild byte-identical (checked by a scratch
  rebuild compared with the installed copies).
- `build_udr_diff._OURS` gets "Salvage".

## Dry run (scratch, 12 maps)

- Strings swapped: faction 15, object 314, team_unit 16, param 265; added lines: 11 twin, 3 lock (GLA09).
- `check_chaos` and `check_names` pass.
- With the block, new clashes are exactly the accepted ones above.

## Left to the builder

The test layout (mirror `tests/test_play_as_toxin.py` and the Demolition `TwinTest`), the doc
`docs/play-as-salvage.md`, the change counts pinned from the dry run, the vault note's campaign table, the install into
both Maps folders, and the in-game checklist.
