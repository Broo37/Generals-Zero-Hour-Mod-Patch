# GLA Chaos Salvage (the Salvage General)

Copies of udr's twelve GLA Chaos Stealth Ver2 missions where **the player is Chaos's Salvage General**
(`FactionGLASalvageGeneral`, prefix `Salv_`) instead of Kassad, the Stealth General (2026-12-17, the user's "go gla
salvage bro" and "go on bro keep marauder"; the user wants every Chaos general playable on the campaign maps). It is
the eighth and last "pick your general" set, the third on these maps after Juhziz and Thrax
(`docs/play-as-demolition.md`, `docs/play-as-toxin.md`). udr's own maps are left as they are and still play as Kassad.

Build: `python -I build_play_as_salvage.py` writes twelve folders `GLA01 Chaos Salvage` ... `GLA12 Chaos Salvage` into
`Documents\Command and Conquer Generals Zero Hour Data\Maps`; `--maps <folder>` builds somewhere else. The logic is
shared in `tools/play_as.py`; `build_play_as_salvage.py` is his table.
Tests: `tests/test_play_as_salvage.py`, `tests/test_play_as.py` (and the other play-as tests, unchanged).
Design: `docs/superpowers/specs/2026-12-17-play-as-salvage-design.md`; plan:
`docs/superpowers/plans/2026-12-17-play-as-salvage.md`.

**Generals Vanguard** has its own Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`): the 12 folders are copied there
too.

## What changes in each copy

1. **Every Kassad side becomes his**: the player's, and the sides that become yours mid-mission (GLA08's GLA base,
   handed over whole; GLA11's POWs and late reinforcements). GLA09's enemy is the exception (below). GLA02's two
   helper sides already have his faction on udr's map and keep it (below).
2. **Every Kassad thing on the map becomes his, whoever owns it**: placed objects, team unit lists and every script
   parameter naming a Kassad object or button. `Slth_X` becomes `Salv_X` (26 of the 40 Kassad names udr's maps use
   have one), otherwise the stand-in below, or stays where he has nothing like it.
3. Kassad's Recon Vehicle Training locks aimed at the player use his Armored Vehicle Training (below).
4. **His Mega Man Cannon** (his Karl Gerat) is locked, and its build button removed, wherever udr does that to the Scud
   Storm (below).
5. `map.ini` gets one block at the end that makes his side-bar Scavenged Salvage work (below).

The player is the first Kassad side in the map, and the build checks it is the map's human side. Plain GLA things stay
as udr placed them. Mission text, briefings, voice lines and previews still talk about Kassad's war. No rebalancing
beyond the stand-ins.

Chaos gives some of his twins their own look and name: Black Market -> Scrap Yard, Rebel -> Flame Rebel, Terrorist ->
Grenadier Terrorist, RPG Trooper -> Flash Trooper, Tunnel Network -> Flame Network, Combat Cycle -> Combat Buggy, Radar
Van -> Radar Tank, Scud Launcher -> Stalins Organ, Technical -> Badger, Toxin Tractor -> Krait, and **Stinger Site ->
Bunker Bus**. The Bunker Bus shoots ground only (RPGs), so the Stinger Sites udr gives you (GLA05 one, GLA06 one, GLA09
two) no longer hit aircraft: his air defence is the SA2 Sam Site.

### Stand-ins and leftovers (Kassad things he has no version of)

| Kassad's | Shown as | Where | Becomes | Shown as |
|---|---|---|---|---|
| `Slth_GLATankScorpion` | Cobra ($750, 250 hp) | GLA02 4 of yours, GLA05 2, GLA06 6, GLA12 your team (2) + 4 created + 6 in the intro; GLA01: 4 in the allied opening; checks 03 05 06; lists 05 10 12 | `Salv_GLATankMarauder` | Marauder Tank ($1000, 500 hp): his main tank, the user's "keep marauder". Your starting tanks get stronger |
| `Slth_GLAVehicleQuadCannon` | Sniper Quad Cannon ($750) | GLA02's Quad reinforcements; GLA04 1 of yours, GLA05 1, GLA08 2, GLA10 1 (+2 to capture), GLA12 your team (2); GLA11: 3 POWs; checks 03 05 06; lists 05 10 12 | `Salv_GLAVehicleQuadTank` | Quad Cannon Tank ($850): Chaos has a `Salv_` Quad Cannon name, but no button of his builds it |
| `Slth_GLAVehicleRocketBuggy` | Rocket Buggy ($900) | GLA05 1 of yours, GLA12 your team + 5 in the intro; checks 05 06; lists 05 10 12 | `Salv_GLAVehicleWarTruck` | War Truck ($900): same price, anti-tank rockets |
| `Slth_GLAVehicleBombTruck` | Bomb Truck ($1200) | GLA01: 3 of yours + 2 in the allied opening; lists 05 10 12 | `Salv_GLAVehicleScrapCar` | Scrap Car ($150): his car bomb. GLA01's three starting trucks become cheap cars with a smaller blast |
| `Slth_GLAVehicleBattleBus` | Battle Bus ($1000) | GLA11: 3 on side `player0001`; checks 05; lists 10 12 | `Salv_GLAVehicleCommandTruck` | Command Bus ($2500): his battle bus, 10 seats |
| `Slth_GLAInfantryRocketSniper` | Rocket Sniper ($600) | GLA01: 2 in the allied opening base | `Salv_GLAInfantryTunnelDefender` | Flash Trooper ($300): his rocket infantry |
| `Slth_GLAInfantryFundamentalist` | Fundamentalist ($800) | GLA05 checks ("infantry hunters" come at 6) and a list; GLA06 an attack priority; GLA12 a list | `Salv_GLAInfantryShotgunner` | Shotgun Maniac ($400), so udr's "too many fighters" checks still count something you build |
| `Slth_GLAScudStorm` | SCUD Storm | locks 03 06 08 09 10 (button removals 01 02 04 05 name its button); GLA12's "superweapon built" timer and lists | `Salv_GLABaikonurMissile` | Soyuz Missile: Chaos's own pick, his "Construct Scud Storm" button builds it |
| `Slth_GLAInfantryHijacker` | Stealth Hijacker ($600) | GLA10: 3 of yours + 1 placed; GLA12 your team; lists 05 10 12 | `GLAInfantryHijacker` | plain GLA Hijacker ($400): GLA10 hands you hijackers to steal vehicles |
| `Slth_GLAVehicleBiplane` | Biplane | GLA12 list | `GLAVehicleBiplane` | plain GLA Biplane: he builds it |

Leftovers stay Kassad's names: they only sit in build locks, button removals and lists that he can't meet anyway, or
on GLA09's kept enemy: the Underminer and its build button, the Machine Gun Nest, the Advanced Biplane and the Flak
Emplacement (`Slth_GLAMissileStation`).

### The Mega Man Cannon follows the Scud Storm

His worker builds two superweapons: the Soyuz Missile (behind his "Construct Scud Storm" button) and the Mega Man
Cannon, Chaos's name for his Karl Gerat. udr's Scud Storm lines name the Soyuz after the swap, and each lock or button
removal gets the same line for the Mega Man Cannon right after it (`TWINS`, the Demolition set's pick A): 11 lines,
GLA01-06 one each, GLA08 two, GLA09 two, GLA10 one. So the Mega Man Cannon is locked exactly when udr locks the Scud
Storm. udr's GLA12 lists and its "superweapon built" timer name the Soyuz only: building a Mega Man Cannon there does not
start udr's superweapon response.

### Rank powers

| udr's script names | becomes |
|---|---|
| `SCIENCE_TechnicalTraining` (Recon Vehicle Training: Technicals and Rocket Buggies built Veteran) | `SCIENCE_GLAArmoredVehicleTraining` (his Armored Vehicle Training: Badgers and Kraits built Veteran) |

Only in the player's `PLAYER_SCIENCE_AVAILABILITY`, `PLAYER_GRANT_SCIENCE` and `PLAYER_ACQUIRED_SCIENCE` lines. Both are
the rank-1 vehicle training on their general's screen, so udr's locks on it (GLA03 and GLA11 hide it) hide his. No lock
opens. Anthrax Bomb, Cash Bounty, Emergency Aid and Sneak Attack have the same names on both screens, so udr's locks
on them hold for him too. Kassad's Rebel Ambush 1-3 stay in the player's lines: he has no ambush. His Stalins Organ
needs his `SCIENCE_Katyusha`, not Kassad's `SCIENCE_ScudTruck`; no udr line names either.

udr hides the plain `SCIENCE_MarauderTank` on GLA01, 03 and 11. Thrax's Marauder needs it (the Toxin copies open that
lock); his Marauder Tank needs no rank power at all, so the lock stays as udr wrote it and you can build Marauders on
every map.

## GLA09: the enemy stays Kassad

As in the Demolition and Toxin copies: `TheEnemy`, `TheEnemySub1`, `TheEnemySub2` and the intro side `example` are kept
sides (3 factions, 318 strings stay Kassad's). udr's build locks bind every player, so "Byebye scuddy" and "grant sneak
attack (H)" keep Kassad's names and get the same line with his name right after: 3 lines (Soyuz Missile twice, Airpad),
plus the two Mega Man Cannon lines. The Underminer lines are leftovers and get none.

## GLA02: udr's two Salvage sides

udr's GLA02 already gives two helper sides the Salvage faction: `FTWSTH` holds the intro base that is handed to you
(`TEAM_TRANSFER_TO_PLAYER`), and `FauxPlayer` sends the Quad reinforcements; both are left off the score screen. The
builder's "already swapped" check would stop on them, so the table names them (`HIS_SIDES`, the new
`General.his_sides`): the check lets exactly those two through after finding each on the map with his faction. Their
Kassad things become his like everything else, so the base you are handed is his (Command Center, Barracks, Supply
Stash, Flame Rebels, Workers, Badgers) and the Quads are Quad Cannon Tanks.

## The side-bar fix

Same cause as `docs/lend-lease-fix.md`: the side bar picks the building by the power's type. GLA03-09, 11 and 12 give
the player a hidden plain GLA Command Center (GLA01's belongs to the allied opening force; GLA02 and 10 have none). One
of its powers shares a type with his side bar:

| His side-bar power | Plain Command Center power with the same type | Its module |
|---|---|---|
| `SuperweaponGlaSalvageScavenging` (Scavenged Salvage, `EARLY_SPECIAL_FRENZY`) | `SuperweaponMineTrap` (Mine Trap) | `ModuleTag_MineTrap01` |

Each copy's `map.ini` gets at the end:

```ini
; Play as Salvage (build_play_as_salvage.py): the plain GLA Command Center loses the power that shares a type with his side-bar Scavenged Salvage
Object GLACommandCenter
  RemoveModule ModuleTag_MineTrap01
End
```

Every plain GLA Command Center on a map loses the Mine Trap, the enemy's too; no script on the 12 maps fires it. He has
no own clash.

### Captured enemy Command Centers

Accepted (`ACCEPTED_CLASHES`):

| Map | Building | Its power with the same type as his |
|---|---|---|
| GLA01, GLA12 | captured China Command Center | Napalm Strike vs his V1 Strike |
| GLA08, GLA10, GLA12 | captured US Command Center | Carrier Airstrike vs his Phosphorus Air Strike; Super Hercules (Spectre Gunship) vs his Scavenged Salvage |

After such a capture the side-bar button may pick that building and do nothing; the button on your own Command Center
still works. The build stops on any other new clash, and when an accepted one stops happening.

## Safety checks

- The build stops (`PlayAsMismatch`) when the installed Chaos changed what it relies on: a stand-in, twin or button name
  missing or spelled differently; his Karl Gerat button no longer on his worker or building something else;
  `ModuleTag_MineTrap01` no longer holding the Mine Trap; his side-bar clashes before the fix not exactly the one
  above, or anything after it.
- It stops before writing a copy with a side-bar clash Kassad did not have and the table doesn't accept, when an
  accepted one no longer happens, and when a copy's Mega Man Cannon lines are not the table's count.
- It refuses a map whose first Kassad side is not the human side, a map already swapped (a side with his faction that
  `HIS_SIDES` does not name), a `HIS_SIDES` side missing or without his faction, a missing kept side, and a `map.ini`
  that already changes its tag or names a Kassad thing.
- Only the planned strings and lines change: the tests compare each copy with udr's map and pin per map how many
  strings change and of which kind (the Toxin copies' counts without their Ambush renames and unlocks, one fewer on
  GLA12, and the Recon Vehicle Training rename on GLA03 and GLA11).
- **After a Chaos update, rebuild.**

## In-game checklist

1. `GLA01 Chaos Salvage`, any difficulty: you are the Salvage General (his workers, Flame Rebels, his promotion
   screen); your three starting Bomb Trucks are Scrap Cars. _pending_
2. Any map where your rank allows it (GLA07 or GLA12 are quickest): buy Scavenged Salvage; it fires from the side bar
   (the block), and so do his other side-bar powers. _pending_
3. GLA02: the base you are handed is his, the Quad reinforcements are Quad Cannon Tanks, and your Cobras are Marauder
   Tanks. _pending_
4. GLA03: neither the Soyuz Missile nor the Mega Man Cannon can be built all mission (udr locks the Scud Storm there
   for good), and Armored Vehicle Training stays hidden on your promotion screen (also on GLA11). _pending_
5. GLA09: the enemy is still Kassad (stealth units, his Scud Storm). _pending_
6. GLA09 on Normal or Hard: the Soyuz Missile and the Mega Man Cannon are locked at the start and both open when udr's
   "grant sneak attack" script fires (after the enemy's Sneak Attack Command Center falls). _pending_
7. GLA08: the GLA base you reach becomes yours, with his buildings; GLA11: the POWs you free are his. _pending_
8. GLA12: your starting army has Marauder Tanks and War Trucks; the mission loads and plays. _pending_
9. `GLA01 Chaos Salvage` loads and plays on Generals Vanguard. _pending_

## As built (2026-12-17)

- Built with `python -I build_play_as_salvage.py` into GenLauncher's Maps folder: 12 copies, 15 factions and 595
  object/team/parameter strings swapped, 2 science renames (GLA03, GLA11), 11 Mega Man Cannon lines, GLA09 keeps Kassad's 4 sides and gets 3 lock
  lines, GLA02 prints "Salvage sides udr made, kept as they are: FTWSTH, FauxPlayer", the accepted clashes print on
  GLA01, 08, 10 and 12.
- Copied to Vanguard's Maps folder (`Documents\GeneralsX\GeneralsZH\Maps`); SHA-256 of all 37 files equal in both.
- `python -I build_udr_diff.py --a "GLA02 Chaos Stealth Ver2" --b "GLA02 Chaos Salvage"` shows only the planned
  changes: the faction, 25 objects (4 Cobras -> Marauder Tanks), the Quad reinforcements team, the Mega Man Cannon
  button line (the Underminer button removal stays Kassad's) and the map.ini block; GLA05's shows every `Slth_` name
  turned into its twin or stand-in (7 Fundamentalists -> Shotgun Maniacs, 10 Cobras, 8 Rocket Buggies, 6 Quads, 5
  Battle Buses), one Mega Man Cannon line and the block.
- The 81 older play-as copies (Tao, Infantry, Demolition, Toxin, Air Force, Super Weapon, Armor) rebuild
  byte-identical with the changed builder (compared with the user's Maps, nothing written).
