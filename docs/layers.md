# Layers: where each piece of our work belongs

Printed by `python build_layers.py` from `tools/layers.py`. Change that file, not this page.

The rule: would it still make sense with plain Zero Hour loaded? Then it is engine or base. Does it name a Chaos unit, general, file or map? Then it is the Chaos pack. Does it work on any data but hold a list of the mod's names? Then it is base + list, and the list moves into the pack.

| Home | Count | Means |
|---|---|---|
| engine | 101 | code in our exe; works on any Zero Hour data |
| base | 16 | our rework every pack gets: code plus our own pictures, fonts or settings |
| base+list | 18 | works on any data, but holds a list of the mod's names that must move into the pack |
| chaos | 37 | only makes sense with Shockwave Chaos loaded |
| other | 3 | made for another mod or for the old exe; not part of our game |

## Switches (GXHud.ini)

| Name | Home | Note |
|---|---|---|
| AiDozerSearchOnce | engine |  |
| AimCircles | engine |  |
| AirLineLook | engine |  |
| AirLines | engine |  |
| AutoRepair | engine |  |
| AutoSaveMinutes | engine |  |
| BetterSnow | engine |  |
| BetterSound | engine |  |
| BlowingSand | engine |  |
| BoxArmy | engine |  |
| BuilderLines | engine |  |
| BusierEnemyAI | engine |  |
| CameraShake | engine |  |
| CaptureBar | engine |  |
| CheerOffline | engine |  |
| CloserStays | engine |  |
| CopyBuilding | engine |  |
| DriveTanks | engine |  |
| DriveTanksBehind | engine |  |
| DriveTanksLook | engine |  |
| EscCancels | engine |  |
| FactoryPictures | engine |  |
| FairEyes | engine |  |
| FillBuildings | engine |  |
| FirstPersonHelp | engine |  |
| FixHurtUnits | engine |  |
| FogOrders | engine |  |
| FullSalvageUpgrade | engine | names command sets by general: check them against Chaos's in step 3 |
| GlowTracers | engine |  |
| GroundDust | engine |  |
| GroupsAllFire | engine |  |
| GroupStrip | engine |  |
| GuardEscort | engine |  |
| GuardHoldGround | engine |  |
| GuardNoChase | engine |  |
| HealthBars | engine |  |
| LiveSwitches | engine |  |
| MapCounts | engine |  |
| MouseUpsideDown | engine |  |
| NetStats | engine |  |
| NewFire | engine |  |
| NewsFeed | engine |  |
| OnlinePlay | engine |  |
| OrderLines | engine |  |
| OrderQueue | engine |  |
| PassengersOffGrid | engine |  |
| PatrolRoutes | engine |  |
| PhotoMode | engine |  |
| PickTypes | engine |  |
| PlaceCover | engine |  |
| PlacePower | engine |  |
| PlaneSkid | engine |  |
| PlayerHudInSoloMaps | engine |  |
| PlayerPowerBar | engine |  |
| PlayerShowStrip | engine |  |
| PlayerShowTabBoard | engine |  |
| PlaySoldier | engine |  |
| PlaySoldierAtOnce | engine |  |
| PromotionSpeed | engine |  |
| QuickSave | engine |  |
| RadarShroudBatch | engine |  |
| Ragdolls | engine |  |
| Rain | engine |  |
| RallyAll | engine |  |
| RallyInside | engine |  |
| RallyRemove | engine |  |
| RebuildLost | engine |  |
| RepeatBuild | engine |  |
| SceneSkip | engine |  |
| ShiftBuild | engine |  |
| SmokeShadows | engine |  |
| SmoothFog | engine |  |
| SniperScope | engine |  |
| SoldierAlwaysRuns | engine |  |
| SoldierCross | engine |  |
| SoldierGun | engine |  |
| SoldierGunKicks | engine |  |
| SoldierGunMoves | engine |  |
| SoldierHealth | engine |  |
| SpectatorHideDead | engine |  |
| SpectatorUI | engine |  |
| StanceSymbols | engine |  |
| SubtitleBox | engine |  |
| Subtitles | engine |  |
| SubtitlesEva | engine |  |
| SupplyWarn | engine |  |
| UnitEyes | engine |  |
| UnitStances | engine |  |
| UnlimitedMoney | engine |  |
| WaterWakes | engine |  |
| Wind | engine |  |
| WrecksStay | engine |  |
| BuildTabs | base | draws pictures of ours |
| PlayerHonorLook | base | draws pictures of ours |
| PlayerHudIcons | base | draws pictures of ours |
| PlayerHudTheme | base | draws pictures of ours |
| PlayerLogoLook | base | draws pictures of ours |
| PlayerMedalLook | base | draws pictures of ours |
| PlayerPictureLogo | base | draws pictures of ours |
| TooltipCard | base | draws pictures of ours |
| TooltipCardSize | base | draws pictures of ours |
| TooltipGirl | base | draws pictures of ours |
| BattleScars | base+list | picks blasts by effect name; Chaos's names are in the code beside the plain game's |
| BigBlasts | base+list | picks blasts by effect name; Chaos's names are in the code beside the plain game's |
| BigNukes | base+list | picks blasts by effect name; Chaos's names are in the code beside the plain game's |
| BurningWrecks | base+list | tints Chaos's grey fire pictures |
| Craters | base+list | picks blasts by effect name; Chaos's names are in the code beside the plain game's |
| FireTrucks | base+list | picks blasts by effect name; Chaos's names are in the code beside the plain game's |
| HelicopterDust | base+list | knows helicopters by name, Chaos's too |
| PlayerBothGenerals | base+list | the portrait table knows Chaos's generals |
| PlayerGeneralLook | base+list | the portrait table knows Chaos's generals |
| PlayerPortraitLook | base+list | the portrait table knows Chaos's generals |
| ShockwaveRings | base+list | picks blasts by effect name; Chaos's names are in the code beside the plain game's |
| SmallNukes | base+list | picks blasts by effect name; Chaos's names are in the code beside the plain game's |
| TankDeaths | base+list | tints Chaos's grey fire pictures |
| ToxinFog | base+list | knows which particle systems are poison fields, Chaos's too |

## Add-ons and archives

| Name | Home | Note |
|---|---|---|
| vanguardfixes | engine | the bends; each one is a row under Fixes |
| chaos zoom out | base | a camera setting; on our game Options.ini sets it, the add-on is not needed |
| ctrl bar pro | base | the look of the bottom bar; the copy in use is the one fitted to Shockwave |
| tooltipemoji | base | our colour pictures for tooltips and the HUD |
| chaos faction logos | base+list | our own logos, filed under Chaos's picture names |
| chaos vanguard bar | base+list | our bar and its themes per side, built from Chaos's bar files |
| chaos avenger reach | chaos | changes Chaos's Avenger |
| chaos cameo names | chaos | names and numbers of Chaos's units |
| chaos cameo names classic | chaos | names and numbers of Chaos's units |
| chaos cameo names live | chaos | names and numbers of Chaos's units |
| chaos cameo names tactical | chaos | names and numbers of Chaos's units |
| chaos heavy weapons plant | chaos | a new building made of Chaos's units |
| chaos private tweaks | chaos | Chaos's Generals Challenge maps |
| chaos range rings test | chaos | old test; the engine draws the rings now |
| chaos tip font | chaos | the font of Cameo Names' tooltip icons |
| chaos tooltip marks | chaos | rewrites Chaos's tooltip text |
| chaosloosefiles | chaos | Chaos's intro and generals' videos |

## Builders

| Name | Home | Note |
|---|---|---|
| build_vanguard_ring_looks.py | base | pictures for the engine's range rings |
| build_zoom_out.py | base | a camera setting |
| build_game_logos.py | base+list | our own logos, filed under Chaos's picture names |
| build_vanguard_bar.py | base+list | our bar and its themes per side, built from Chaos's bar files |
| build_artillery01_soft.py | chaos | a copy of a Chaos mission |
| build_avenger_reach.py | chaos | an add-on to Chaos's units or text |
| build_cameo_names.py | chaos | an add-on to Chaos's units or text |
| build_china10_no_drain.py | chaos | a copy of a Chaos mission |
| build_gla04_win.py | chaos | a copy of a Chaos mission |
| build_heavy_weapons_plant.py | chaos | an add-on to Chaos's units or text |
| build_lend_lease_fix.py | chaos | a copy of a Chaos mission |
| build_pilot_dummies.py | chaos | an add-on to Chaos's units or text |
| build_play_as_air_force.py | chaos | a copy of a Chaos mission |
| build_play_as_armor.py | chaos | a copy of a Chaos mission |
| build_play_as_demolition.py | chaos | a copy of a Chaos mission |
| build_play_as_infantry.py | chaos | a copy of a Chaos mission |
| build_play_as_salvage.py | chaos | a copy of a Chaos mission |
| build_play_as_super_weapon.py | chaos | a copy of a Chaos mission |
| build_play_as_tao.py | chaos | a copy of a Chaos mission |
| build_play_as_toxin.py | chaos | a copy of a Chaos mission |
| build_private.py | chaos | an add-on to Chaos's units or text |
| build_scout_report.py | chaos | reads Chaos's units or missions for a page |
| build_tooltip_marks.py | chaos | an add-on to Chaos's units or text |
| build_udr_diff.py | chaos | reads Chaos's units or missions for a page |
| build_unit_lookup.py | chaos | reads Chaos's units or missions for a page |
| build_usa07_win.py | chaos | a copy of a Chaos mission |
| build_usa11_soft.py | chaos | a copy of a Chaos mission |
| build_usa12_soft.py | chaos | a copy of a Chaos mission |
| build_vanguard_chaos.py | chaos | builds the pack; its base half splits off in step 4 |
| build_contra_cameo_names.py | other | for the mod Contra |
| build_exe_patch.py | other | patches the old exe; our game has the fix in its code |
| build_overlord_asi.py | other | a fix loaded into the old exe |

## Fixes the pack builder makes today

| Name | Home | Note |
|---|---|---|
| dead shortcut buttons | engine | not cured yet: a button for a power the object has no module for |
| flat bullets | engine | 36 projectiles; a hidden lob shows at 60 ticks a second, with any mod |
| intro film slot | engine | only EALogoMovie is played; play the mod's own intro |
| number too big | engine | HellStorm's RecenterTime; read it as the old game did |
| object files emptied and moved | engine | 44 + 10 files so the unit subfolders are read; the card says so instead |
| patch files emptied | engine | 2,135 files of the community patch; the pack card turns the patch off |
| second GameData file | engine | the rules are read before the mod is mounted; read them after |
| tooltip font | engine | the tooltip is forced to the language file's spare font |
| caption font | base | our font for captions |
| maps copied over | chaos | Chaos's missions and our copies of them |

## Names of Chaos in the game code

Files of the fork that say Chaos by name. Many more name Zero Hour's own generals (Lazr_, Demo_, Nuke_ ...); those are the base game's names and stay.

| File | What it holds |
|---|---|
| `Core/GameEngine/Include/GameClient/GXPortrait.h` | poses by Chaos's ChallengeMode.ini names |
| `Core/GameEngine/Include/GameClient/RemasterBattleScars.h` | scar sizes by effect name |
| `Core/GameEngine/Source/GameClient/System/Image.cpp` | two Chaos generals with one picture for every pose |
| `GeneralsMD/Code/GameEngine/Include/GameClient/GXIdleJets.h` | says Chaos by name: read in step 3 |
| `GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Update/AIUpdate/GXStrikePlan.inl` | says Chaos by name: read in step 3 |
| `GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/GXFireTruckMath.h` | bomb truck and fire effect names |
| `GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/GXNukeCloudMath.h` | nuke effect names |
| `GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/W3DRemasterFuelAirMath.h` | fuel air and MOAB effect names |
| `GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/W3DRemasterGasMath.h` | poison field names |
| `GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/W3DRemasterRotorWashSim.h` | helicopter names |
| `GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/W3DRemasterShockwavesSim.h` | blast kinds by effect name |
| `GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameClient/W3DRemasterBigBlast.cpp` | which blast gets a 3D cloud |
| `GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameClient/W3DRemasterTankDeaths.cpp` | tint for Chaos's pale fire pictures |
| `GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameClient/W3DRemasterWrecks.cpp` | tint for Chaos's grey fire picture |
| `GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameClient/W3DScene.cpp` | Chaos's airpad repair sheet left out of a draw pass |
