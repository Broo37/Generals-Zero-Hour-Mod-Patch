"""Scout Report, part 4: hand-written notes per mission, read from each mission's script by Claude (not checked in a
real match), and the script's trigger areas worth drawing on the picture. Keyed by the mission's short name
("China06"). Every line names what in the script it comes from, so it can be checked again after a map update.
"""
import collections

Area = collections.namedtuple("Area", "polygon label kind")
# kind: "win" (green fill: where you must go), "lose" (red fill: an enemy getting there loses the mission) or "alarm"
# (red outline: going in sets off the enemy)
Target = collections.namedtuple("Target", "name label kind")
# one object on the map, by its script name (any side) or, for an unnamed starting building, by a template the player
# owns; kind: "win" (green ring: destroy or capture it to win) or "keep" (cyan ring: losing it loses the mission);
# label "" draws the ring only
Glance = collections.namedtuple("Glance", "win tips")
# one row of the index's At a Glance table: what wins the mission and 1-3 short things worth knowing first, each
# taken from that mission's lines below (no "|", it would break the table)

NOTES = {
    "China01": {
        "lines": [
            '🎯 **Goal:** destroy the GLA Nuclear Bunker at F2 (the script calls it BigNuke). The mission is won '
            'about 10 seconds after it dies (or if it ever becomes yours); the rest of the GLA does not have to '
            'die. Its spot is revealed from the start, pinged on the radar 5 seconds after you get control and '
            'again every 3 minutes, and the bunker blinks every few seconds (scripts WinCondition, '
            'Win_IntermediateCheer, Cheer1Done, Start_Objective_Timer, MissionObjective_Display, '
            'MissionObjective_Loop, FlashBunker, Re-Flash_Bunker, FreeRadar).',
            '⚠️ **Lose check:** you lose when all your buildings that can build are gone AND you have no Battle '
            'Master, Dragon, Redguard, Tank Hunter, Overlord and Dozer. It counts the plain China names, not your'
            ' Tank General ones (Tank_...), so once the base is gone your own Tank General army most likely does '
            'not save you; only the free plain Battle Masters and Overlords count (script LoseCondition).',
            '💣 **Car bombs at your door:** the first time any of your units enters B4-C5 (right at your base), '
            'two GLA car bombs rush your two bunkers (B5 and C5). A bunker and the troops inside blow up the '
            'moment the GLA hits it. When either car bomb dies, a real attack group sets off from C6-D6 and hunts'
            ' you: nothing on Easy; Normal 2 Rebels + 2 Technicals; Hard 2 more car bombs, 2 Terrorists, 4 '
            'Rebels, 2 Technicals (scripts BunkerAttackStart, CarBomb1_Sequential, CarBomb2_Sequential, '
            'BlowUpBunker1, BlowUpBunker2, BaseAttack1_RealAttack, BaseAttack1_Sequential_Real, EasySetup, '
            'MediumSetup).',
            '🌉 **Bridge zone (C6-D7):** the first time you step in, a GLA group from D5-E5 and D6 hunts you (Hard'
            ' 2 Rebels + 2 Technicals, Normal 1 Technical, Easy none), and your 5 free Battle Masters appear at '
            'C7. Stepping on D6 (the tunnel spot) also makes the GLA hiding in the tunnel network (entrance F3) '
            'come out of the exit at E6 and hunt one second later (Hard 3 Rebels, Normal 1, Easy none) (scripts '
            'BridgeTeam_Start, BridgeTeam_Sequential, ExtraTanksStart, CaveTeamGarrison, ExitTunnel1, '
            'TunnelTerroristsAttack, EasySetup, MediumSetup).',
            '🎬 **Forest film (E4-F5):** once something of yours has stepped on C5, the first time you have units '
            'in the forest at E4-F5 you lose control for about 25 seconds: 4 MiGs bomb the 11-unit GLA group '
            'parked at G5 and the script then kills all of it, then you get control back (scripts BaseAttack1, '
            'CUTSCENESetup, CUTSCENESpawnMigs, CUTSCENEMigs Moving, CUTSCENEKillAll, CUTSCENEFadeToBlack, '
            'CUTSCENEReturnToPlayerControl).',
            '⛰️ **East side ambushes (G3-H4, G5-G6):** any unit of yours in G5-G6 sends the hill group along the '
            'hill path (Hard Scorpion + 2 Technicals, Normal 1 Technical, Easy none). Your team entering G3-H4 '
            'wakes the tent "cave" at H4 (its garrison walks out, also if you destroy the tent) and 3 Technicals '
            'at G4-H4 hunt you on every level, plus a Scorpion at G4 on Hard. The same G3-H4 area also wakes the '
            'second hill group, Hard only: 2 Rebels, 1 Scorpion, 1 Technical (scripts HillAttack_Start, '
            'HillAttack_Sequential, Cave1Ambush_Begin, Cave1Team_Sequential, Cave1Destroyed, HillAttack2Start, '
            'EasySetup, MediumSetup).',
            '🛡️ **Bunker guards (F2-G3):** stepping into F2-G3, right around the bunker, wakes the last Scorpions'
            ' (Hard 3, Normal 1, Easy none). Three Stinger Sites stand at E3, F3 and G2; Easy and Normal delete '
            'the ones named Stinger1 and Stinger2 (see Unsure) (scripts FinalBaseDefense, EasySetup, '
            'MediumSetup).',
            '🎁 **Free tanks:** the 5 plain Battle Masters from the bridge zone become yours and roll to D6. Two '
            'hidden groups flash and become yours when your units spot them (switched on 7 seconds after you get '
            'control): 2 Overlords made at A8 and B8, and most likely the 2 War Masters + 2 Dragons placed for '
            'the helper side (their spot is not in my dump). The plain Battle Masters and Overlords also count '
            'for the lose check (scripts ExtraTanksStart, ExtraTanks_Sequential, MissionBriefing2, '
            'ExtraTanks2Found, ExtraTanks3Found, INTROReturnToPlayerControl, INTROEnableBonuses).',
            '💰 **Money, tech, no timers:** about 1 second after you get control your cash is set to 20,000 (Easy)'
            ' or 15,000 (Normal); on Hard no script sets any. You start at rank 2, the Tank dozer has no Nuclear '
            'Missile Launcher button, and Uranium Shells and Nuclear Tanks upgrades are added to the Power Plant.'
            ' There is no countdown and no repeating wave: every enemy group above is a one-time trigger set off '
            'by your units entering an area, and the "Forest Ambush" script is never switched on (scripts '
            'Difficulty_Init, EasySetup, MediumSetup, TechSetup, ForestAmbush_Start).',
        ],
        "areas": [Area('CarBomb_TriggerArea', 'Car bombs launch', 'alarm'),
                  Area('BridgeAttackArea', 'Bridge team + 5 tanks', 'alarm'),
                  Area('FinalArea', 'Last Scorpions wake', 'alarm')],
        "targets": [Target('BigNuke', 'WIN: Nuclear Bunker', 'win')],
    },
    "China02": {
        "lines": [
            '🎯 **Goal:** destroy three buildings: the Convention Center (G4, in the middle of the GLA base) and '
            'the two parking garages (left at F4, right at G4). When all three are down the GLA sides stop '
            'fighting, your units are told to stand still, a cheer and a speech play, and the game then calls '
            'VICTORY. The rest of the GLA does not have to die (scripts Win_Condition (Destroyed), Win_Cheer, '
            'Win_XO Announcement, Win_Announce(With final Cheer)).',
            '⚠️ **Lose check:** you lose when "all your build facilities are destroyed" **and** you own none of '
            'ten plain China things (Red Guard, Tank Hunter, Battle Master, Dragon, Gattling Tank, Dozer, Supply '
            'Truck, Bunker, Gattling Cannon, Power Plant). All ten are the original China names, not your Tank '
            'General ones, so they always count as zero and the check shrinks to "every build facility gone". '
            'Most likely tanks, infantry or dozers still alive do not save you (script ON_Loss Condition).',
            '🏢 **The Convention Center keeps the defence alive:** at the start 4 guard squads (5 Rebels + 1 '
            'Terrorist each) and 2 patrols (3 Rebels) appear at G4 and take posts around E3-F5 and G3. Every '
            'squad that dies is replaced 20-60 seconds later, as long as the Convention Center stands. Hurting it'
            ' sends extras from G4: at the first damage 3 Rebels per side after 3-10 s plus 1 Terrorist per side '
            '15-30 s later; below half health 2 Rebels per side and 1 Terrorist per side; below a quarter 1 Rebel'
            ' and 1 Terrorist per side (only while it still stands). When it dies, the replacing stops and the 4 '
            'guard squads go hunting you at once (the 2 patrols do not: their hunt script is never switched on) '
            '(scripts ON_Terror_Initial Spawn_Rebel Guards, Terror_Rebel Left/Right/Mid-Left/Mid-Right/Left '
            'Patrol/Right Patrol _OnDestroyed, _Spawn and _ToHunt, Terror_Con Center_Attacked, Terror_Con '
            'Center_@ 50%, Terror_Con Center_@ 25%).',
            '🚗 **The garages send out car bombs when hurt (once per step):** the left garage (F4) sends a suicide'
            ' car 3-5 s after its first damage, another 8-11 s later, one more below half health and one below a '
            'quarter. The right garage (G4) is half broken in the script: its first reaction waits for a timer '
            'that nothing ever sets, so only its below-half-health car (4-6 s) is sure, and its below-a-quarter '
            "step calls the left garage's chain instead (a car on the left side, and only if the left garage "
            'still stands) (scripts Terror_Garage Left_Attacked / @ 50% / @ 25%, Terror_GarageL_*, Terror_ Garage'
            ' Right_Attacked / @ 50% / @ 25%, Terror_GarageR_*).',
            '☣️ **Toxin base alarm (north, D1):** the moment any unit of yours stands in the big northern area '
            '(B1-F3), or 10 minutes after you build a Tank General Command Center, a short scene shows the Toxin '
            'Tractors and locks your orders for about 12 seconds. Then GLA Toxin Tractors come out of the Toxin '
            'Arms Dealer (D1) and hunt you, infantry first; a new one is built 30-120 s (first) or 45-180 s '
            '(second) after one dies, until the Arms Dealer is destroyed (scripts Toxin_Begin Building if..., '
            "Toxin1.0_'EVA' RE_Toxin Tractors, Toxin_Tractor (1)/(2) Dies, Created and Build Delay, Toxin_Build "
            "Toxin Tractor (1)/(2), Timers_GLA Build Timers, Audio_'EVA' Toxin Base Dead).",
            '🏰 **GLA main base alarm (E1-H7):** the Demo GLA base (G4-G5, $25,000 at the start) is switched on to'
            ' build units and buildings when any unit of yours enters the Convention Center Area, or 5 minutes '
            'after the Toxin base woke, whichever comes first. Its attack teams (Rebels, Terrorists, Technicals) '
            'follow set roads from G4-H5 across the city; the ends I can read are B4 or A3 next to your start '
            '(and D1 / E1 in the north for two "surplus" roads). If every production building of that base is '
            'destroyed, all three GLA sides (Demo base, Terrorists, Toxin) are sent to hunt you (scripts '
            'GLAMain_Perimeter Breached_Start Build, GLAMain_Set Startup Delay Timer, GLAMain_Base Startup, '
            'GLAMain_Setup, GLAMain_Send All to Hunt, GLAMain_*_OnCreate).',
            "🤖 **Much of the enemy's other reaction most likely never happens for the Tank General:** the "
            "Terrorists' attack squads and car bombs wait for you to build or own the plain China Barracks, "
            'Supply Center, War Factory, Battle Master or Dragon (the two Rebel squads also wait on a timer '
            'nothing sets); the reinforcement train that would bring 6 Red Guards and 4 Tank Hunters to A3 waits '
            'for a plain Barracks, Bunker, Command Center, Power Plant or Supply Center built by you; the 8 city '
            'patrols hang on a switch no script turns on; and the 5 Hi-rise Terrorist teams on the map are never '
            'created by any script (scripts Terror_Build Conditions_*, Enable_Trans Train_Timer, '
            'ON_GLAMain_Switch_City Patrol Teams).',
            '🚢 **Ferry (D6):** the first time any unit of yours enters the ferry area (C5-D6), a short scene '
            '(about 15 seconds without orders) hands the ferry to you and tells the GLA to leave it alone. Its '
            'waypoints run between D6 and F7 on the south-east coast (scripts Ferry1.0_Player Enters Area to '
            'Ferry1.6_Audio_Unlock&Unletterbox).',
            '⏱️ **Start, money, difficulty:** you start with $10,000 (the Demo GLA base with $25,000), and the '
            "Nuclear Missile Launcher button is taken off the Tank General dozer's menu. The lose check, the "
            'first guard squads and the 3-minute "Terrorists triggered" clock only switch on after the intro (it '
            'blows up the Tsing Ma Bridge at E7) and the Convention Center fly-by end. Easy, Normal and Hard run '
            "exactly the same scripts: all 363 are d=111 (scripts Set User's Initial Cash, GLAMain_Setup, Set "
            "User's Unbuildables, INTROBlowTheBridge, INTROCameraMove07_alt, Con1.0alt_'RedGuard'_RE_Con Center, "
            'Con1.6alt_End Con Cinematic, INTROReturnToPlayerControl_alt, The ON Switch!, ON_Terror_Con Center '
            'Delay).',
        ],
        "areas": [Area('Toxin Tractor Build', 'Toxin base wakes', 'alarm'),
                  Area('Convention Center Area', 'GLA main base wakes', 'alarm')],
        # the three goal buildings are civilian, so only these rings show them on the picture
        "targets": [Target('Terror_Convention Center/Barracks', 'WIN: these 3', 'win'),
                    Target('Terror_Park Struct Left', '', 'win'), Target('Terror_Park Struct Right', '', 'win')],
    },
    "China03": {
        "lines": [
            '🎯 **Goal: destroy every GLA production building, plus one Stinger Site.** You win 13 seconds after '
            'the GLA Main Force (main base F6-H8) and the GLA Stronghold have no production building left and the'
            ' Stinger Site named GLAMain_StingerSite3 (F7) is down. The Stronghold only owns a Barracks (D6) and '
            'an Arms Dealer (D7). The Dam does not have to fall and there is no spot to walk to (scripts '
            'Condition_Win, Run To Win, winthegame 4).',
            '⚠️ **Lose check: your Bunker (D3) and an off-map Command Center (cyan rings):** the check counts only '
            'the plain China buildings (Command Center, Bunker, Barracks, War Factory, Power Plant, Supply Center,'
            ' ...) and a plain Dozer. Your Tank General buildings and Dozers are named Tank_..., so they most '
            'likely never count. The map gives you exactly one plain Bunker (D3) and one plain Command Center, '
            'and that one stands past the north-west edge of the map, most likely where no enemy can reach it. '
            'The game ends in defeat 6 seconds after both are gone, so while the off-map one stands this check '
            'most likely cannot fire, even if the Bunker falls. A second check ("every plain China unit is dead")'
            ' is switched off on the first frame because you own those plain buildings (scripts If player has '
            'buildings - change lose condition, Condition_Lose_A, Lose Condition_Init, Lose_Condition; the '
            "Command Center's spot read from the map).",
            '🌊 **The Three Gorges Dam (E3) is objective 1 and a cutscene trigger.** The game flashes it and '
            'repeats the objective text every 90 seconds. Once its health falls under 25 percent the game takes '
            'over: it kills the Dam itself, floods the lower valley (A3-F8, over 15 seconds), starts draining the'
            ' upper lake (E1-H4, over 10 minutes) and runs the GLA "Begin Production" script (which creates the '
            'front and back gate guards, 4 Rebels each, at G7 and F7). When the cutscene ends, the second '
            'objective text repeats every 2 minutes and the whole GLA Stronghold is ordered to hunt you. The Dam '
            'belongs to an American side that has no units (scripts (v0.3)3.0_Text_Objective 1, Display Objective'
            ' 1, Display Objective 2, Dam1.1_Detect_Dam At 25%, Dam1.3_Hold on_Dam (Scene 1), Upper Water Level '
            'Drains, GLA_Begin Production, Dam2.8_End_Cinematic).',
            '💣 **The GLA wants the Dam down too:** as soon as you get control (the script also has a 10-minute '
            'backup timer) the GLA Main Force starts building a "Dam Demo Team" of up to 3 Scorpions. When 3 of '
            'them reach F4 while the Dam still has health, they attack it, and the Dam is their top target. A '
            'voice line plays when any GLA side hits the Dam. The same script also switches on the GLA Main '
            "Force's base and unit building (scripts Build Dam Demo Team (User has Dozer), Dam Demo Countdown, "
            "GLA_Dam Attack Reminder, GLA_Demo Team Priorities, Dam_Audio_Attacked by GLA, If User's Dozer is "
            'selected, If First Dozer is selected).',
            '⏱️ **Big counter-attacks wait for the Dam:** the scripts that send the bridge force run only after '
            'the Dam is destroyed. Three minutes after it falls a voice line says the sandbar is one minute away.'
            ' At 4 minutes the sandbar shows: the team "GLA_BridgeRebels" (up to 20 Rebels, moved to F3 during '
            'the cutscene) walks the "To User Base" road (it runs from the GLA base at G7 up the east side to G3,'
            ' west over F2-E2 and down past D3, C4 and B4) and then hunts, the 3 Scorpions at G3 hunt, and the '
            'music changes. 5 seconds after the cutscene ends, the southern force (up to 5 Rebels + 5 Scorpions '
            'of the "Strong Expand" side, waiting at C7-D7) is sent to hunt you too (scripts Upper Water Level '
            'Drains, Upper Water Level Low, Upper Water Clears Sandbar, Set to Hunt_Bridge Rebels, '
            'Dam2.1a_Move_GLABridgeGuys, Dam1.7c_Move Bridge Guard Across Bridge, Send Southern Teams).',
            '🚨 **Alarm zones (red outlines):** (1) Back door, C7-D7 south of your base: the first time a team of '
            'yours enters, the GLA Main Force runs "Begin Production" (gate guards, base building now, units 2 '
            'minutes later) and builds a back-door group (2 Scorpions + 3 + 3 Rebels). Until the Dam cutscene '
            'resets it, its attack teams then hunt you directly instead of first walking their long road. (2) GLA'
            ' main base, F6-H8: the first time a team of yours enters, all three GLA sides (Main Force, '
            'Stronghold, Strong Expand) are ordered to hunt you. (3) Shooting Stinger Site 3 (F7) makes all 6 '
            'garrison squads leave their buildings and sends every GLA side after you (scripts GLA_Protect the '
            'back door, GLA_Begin Production, Attack User--Terrorist(1-3) Team, GLA_Hunt_Main Base Attacked, '
            'GLA_Ungarrison All).',
            "🪖 **What waits for you at the start:** the GLA Stronghold's survivors of the outpost attack "
            '(Scorpions and Rebels around C5-C6 and B6, south of your base) are ordered to guard their spots; '
            'shoot any one of them and all of them hunt you. A separate script orders the whole Stronghold to '
            'hunt as soon as you get control, so how long they stay parked is unclear. At the same moment the GLA'
            ' Main Force puts out its patrols (2 Rebel patrols and 2 Scorpion patrols in the base, 6 Scorpions on'
            ' town patrol F3-H6) and 6 garrison squads of 4 Rebels that walk into the nearest buildings (they '
            'appear at F4, H3, G7, G8, F7, F8) (scripts (v0.3)3.2_GLAStrong_Do Stuff, (v0.3)3.3_IQ_GLAStrong '
            'Teams, Start Scene, Spawn Clock, Counter & Tank Patrols, Scorp City 1--Patrol the City, Create '
            'Garrison Guys, Garrison Guys Enter Nearest).',
            '💰 **Money and difficulty:** the GLA Main Force is set to 100,000 cash at the start, on every '
            'difficulty. The supply dock at your start (D2) is filled to 45,000 only on Easy and Normal; Hard has'
            ' no such script, so the dock keeps whatever the map gave it. This is the only script in the mission '
            'that differs by difficulty. The GLA is also told to research Scorpion Rockets and Camo Netting right'
            ' away (scripts Give GLA 100K, *** Money Money ***, Setup_Upgrades).',
            '🎁 **Small things:** a free extra Dozer waits at B2: move any unit into the area A2-B2 and it joins '
            'you. Your Dozer loses its Nuclear Missile Launcher button (Uranium Shells and Nuclear Tanks appear '
            'on your Power Plant instead). The Black Lotus and Dojo voice checks look for the plain China Black '
            'Lotus and Red Guard, not your Tank_ ones, so the Lotus lines fall back to other voices and the Dojo '
            'line never plays (scripts If dozer B is selected, Setup_Upgrades, LOTUS - Terrible Price, LOTUS - '
            'Supplies Here, LOTUS - Build Up, Audio_Chatter_"Tsing Long Dojo").',
        ],
        "areas": [Area('Backdoor Alarm', 'Back-door alarm', 'alarm'),
                  Area('GLA Main Base Area', 'GLA base: all hunt', 'alarm')],
        "targets": [Target('GLAMain_StingerSite3', 'WIN: Stinger Site 3', 'win'),
                    Target('ChinaCommandCenter', 'KEEP: Command Ctr', 'keep'),   # unnamed: the player's plain one
                    Target('DeBunker', 'KEEP: Bunker', 'keep')],
    },
    "China04": {
        "lines": [
            '🎯 **Goal:** destroy Stinger Site 04 in the far north-east (H2, green WIN mark). It is the only site '
            'the script checks: when it dies your input is locked, MiGs blow up the GLA Chemical Factory (F3) in '
            'a short cutscene, and the game announces victory about 25 seconds later. Until then the Chemical '
            'Factory cannot be hurt (scripts ENDING_SONGTEST, ENDING 2_ScreenSetup, '
            'ENDING_Chemicalfactory_explosion C, ChemPlantDestroyed C, Chem Plant Explode Rotate C, AnnounceWin, '
            'MissionBegin).',
            '🧱 **The other Stinger Sites are optional but pay you back:** Sites 01 (E7), 02 (G5), 02A (H5) and 03'
            ' (E4) each drop 3 Red Guards and 2 Tank Hunters near the site when destroyed (02 and 02A give one '
            'each); Site 04 gives nothing. Killing all four named sites does nothing special, it only switches '
            'off the 60-second reminders (scripts StingerSite01Destroyed, StingerSite02Destroyed, '
            'StingerSite02ADestroyed, StingerSite03Destroyed, StingerSite04Destroyed, AllStingersDestroyed, '
            'StingerSiteReminderControl).',
            '⚠️ **Lose check:** you lose only when everything you own is gone. Losing the Black Lotus alone does '
            'not end the mission. A second, long "no units" check counts original China names (ChinaBarracks, '
            'ChinaCommandCenter, ChinaTankBattleMaster ...) and needs an original Barracks and Command Center, '
            'not your Tank General ones, so that part most likely never fires (scripts NormalLose, '
            'Mission_Fail_No_Units; Mission_Fail_No_Credits_No_Units is never switched on).',
            '🥷 **Black Lotus comes back only in a set order:** if she dies, the scripts try to drop a Tank '
            'General Black Lotus at a spot that follows your progress: B7 at the start, E7 after Site 01, G5 '
            'after Site 02 or 02A, E4 after Site 03. Each spot needs the earlier sites down and the later ones '
            'still standing, so killing the sites out of order (for example E4 before E7) matches no spot and she'
            ' may not return (scripts BlackLotus_FirstDeath, BlackLotusReinforce@Start, @Site01, @Site02, '
            '@Site03).',
            '🚨 **Alarm zones (your units trip them, no timers):** C2-D3, edge of the GLA base: any infantry or '
            'vehicle of yours pulls the three Rebel groups (D1-E2) from wandering to guard posts and sends the '
            'Technical from D1 to C2 to unload more Rebels. F1-G2, chemical area: Rebels hiding in the Toxin '
            'Tunnel (H2) come out and garrison four buildings there. The town (B3-D5): your first Red Guards or '
            'any vehicle make the Toxin Tank guards stand guard and ask the GLA for a 5-Rebel garrison team. D7: '
            'any infantry makes the Site 01 Rebels aggressive. G5-H6: the Bridge Guards hunt you (scripts '
            'Technical01, ToxinGarrisonExitTunnel, GarrisonToxinStructures, GuardToxinTank01, GuardToxinTank02, '
            'GuardToxinTank03, TriggerAmbush, FlashStingerSite02).',
            '🏭 **Eavesdrop cutscene and the GLA Outpost:** when any infantry of yours reaches F4-F5, your input '
            'locks for about 30 seconds (your units stop, GLA and you are made neutral meanwhile) while the '
            'camera looks at GLA guards and then the GLA-held War Factory "Outpost" at A5, which flashes. After '
            'it a GLA Toxin Truck at E4 is sent to D4 and the second objective text appears. Capturing the '
            'Outpost (it must end up owned by you; destroying it pays nothing) gives +$5,000 and 6 Red Guards, 4 '
            'Tank Hunters and 1 Hacker at A5 (scripts TriggerEvesdrop, EvesdropOutpostHint, EndEvesdropSetPiece, '
            'WarFactoryObjective_Init, OutpostCaptured).',
            '🚗 **Capturing the Outpost wakes the GLA:** at once the GLA may build units and base, and four '
            '3-Rebel teams are ordered to garrison the town buildings around C3. Timers then run: the car bomb at'
            ' C3 rams the Outpost after 20-40 seconds, the one at C4 after 50-80, and one Toxin Tractor with 5 '
            'Rebels is ordered after 160-220. Once the C3 car bomb is gone (also if you shoot it before capture),'
            ' the Car Bomb hangar (C4) makes a new car bomb 60-120 seconds later that hunts your buildings; '
            'destroying the hangar stops it. A 25-50 second repeat timer is set, but that script is one-time, so '
            'probably only one comes (scripts OutpostCaptured, CarBomb01Attack, CarBomb02Attack, '
            'ToxinTractorAttack, TownGarrison01_OnCreate to TownGarrison04_OnCreate, EnableCarBombs, '
            'SpawnCarBomb, DisableCarBombFactroy).',
            '💰 **Money and difficulty:** after the intro you get $10,000 and the GLA gets $20,000. Every script '
            'exists on Easy, Normal and Hard, so the scripts do not change with difficulty (scripts '
            'GiveStartingUnitsRedGuard, OutpostCaptured; all scripts d=111).',
            '🤖 **No timed waves, and the GLA reaction checks look for original China things:** apart from the '
            'capture timers above, the scripts send no waves; only five small patrols wander (east E5-G8, west '
            'A5-C5). The GLA\'s "China is building tanks" and "China has infantry" checks count ChinaTankDragon, '
            'ChinaTankGattling, ChinaTankBattleMaster, ChinaInfantryRedguard and ChinaInfantryTankHunter, not '
            'your Tank_ versions, so any GLA team that waits for them most likely never starts (scripts '
            'BeginGLAPatrols, AssainPatrol01, AssainPatrol02, RebelPatrol01, RebelPatrol03, RebelPatrol04, '
            'China_Is_Building_Condition, China_Has_Infantry).',
        ],
        "areas": [Area('StingerSite04Area', 'Kill Stinger 04 = WIN', 'win'),
                  Area('GLABasePerimeter', 'GLA base guards wake', 'alarm'),
                  Area('ToxinGarrisonArea', 'Tunnel Rebels pop out', 'alarm')],
    },
    "China05": {
        "lines": [
            '🎯 **Goal:** destroy (or capture) 11 named GLA buildings in four camps; 13 seconds after the last one'
            ' is done the game says Victory. North-east camp G1-G2 (Arms Dealer + Barracks), west camp C4-D4 '
            '(Barracks + Arms Dealer), south camp B6 (Arms Dealer + Barracks, same cell), and the main base in '
            'the north-west (Command Center + Supply Stash at A1, Palace B2, Black Market B1, Barracks A3). Every'
            ' 4 minutes the radar pings each camp that is not finished. The Arms Dealers at G4 and E4, the '
            'Barracks at E8 and the camp Supply Stashes are not on the list (scripts Win_Condition, '
            'Win_Condition_D to Win_Condition_O, mission obj NE, mission obj SO, mission obj WE, mission obj '
            'BASE, mission_objective_repeat, Run To Win, winthegame 4).',
            '⚠️ **Lose:** you lose when you have no buildings left. The check also asks for "fewer than 1 plain '
            'ChinaVehicleDozer", but your Tank General dozers are Tank_ChinaVehicleDozer, so that part is always '
            'true: living dozers do not save you. Defeat comes 6 seconds later (scripts Lose_Condition, '
            'Lose_Condition C).',
            '✈️ **Free Carpet Bomb and limits:** at the start the game gives you the Carpet Bomb power with a '
            '1-second countdown, so it is ready at once; its button is put on the plain ChinaAirfield, not on '
            'your Tank_ChinaAirfield (H8), and the plain one stands past the map edge, so most likely you fire it '
            'from the power shortcut bar, not from an airfield you can click. If you send more than 5 bombs while no '
            'camp is finished, the advisor nags "use the bombs wisely". Artillery Training, Artillery Barrage 3, '
            'EMP Pulse and the early Carpet Bomb science are hidden, the Nuclear Missile Launcher is taken off '
            "your dozer's menu (Nuclear Tanks and Uranium Shells upgrades go on your Power Plant), and your rank "
            'is capped at 4 (scripts Start_Scene_2, use the bombs wisely please, Lose a bomber counter 2, '
            'Setup_CommandBar, Setup_World, JGS - Intro Extra Start).',
            '💣 **Hidden traps (111 in the scout report):** Demo Traps lie around the north-east camp (C1-G3), the'
            ' west camp (B2-D5) and the south camp (A6-F8). The map holds three stacked copies at nearly every '
            'spot (named easy, normal, hard). The two "Delete ... Demo Traps" scripts run on Hard only and remove'
            ' the hard and normal copies; no script removes any on Easy or Normal, so as the dump reads there you'
            ' meet up to three per spot (see Unsure). The only trap script: the first time a trap hits your units'
            ' a voice says "lookout" (scripts Delete HARD Demo Traps, Delete NORMAL Demo Traps, if triggered demo'
            ' trap, lookout).',
            '🚨 **Alarm zone, whole north-west corner (A1-D4):** while any unit of yours stands in it, the main '
            'GLA base sends its 2 Terrorists hunting every 30 seconds and builds new ones. Seven parked Car Bombs'
            ' also wake up once when you enter their area and then hunt you, with a voice warning each time: '
            'E5-F5, F4-G5, D4-E5, D7-E8 (next to your base), A5-B6, A4-B5 and C1-D2 (scripts MBBM2_Build, '
            'Setup_Terrorists, Car_Bomb_A to Car_Bomb_G, lookout).',
            '🏚️ **Already there when you start:** 40 groups (90 infantry: 82 Rebels and 8 Tunnel Defenders) walk '
            'into the nearest buildings all over the map between 20 and 55 seconds into the mission, on every '
            'difficulty. Five lone Technicals drive fixed patrol loops; the south-west loop runs through your '
            'base (E6-H8). The nine Angry Mob groups are never created, because the script that makes them is '
            'never switched on (scripts Start Spawned Garrison Teams, Garrison1to5 to Garrison36to40, '
            'Setup_Patrols, A_SW_Patrol, Setup_MOBs_1to9).',
            '⏱ **Waves:** two attack teams (a Technical plus 5 Tunnel Defenders each): the north-east one is '
            'built 160 s after play starts, the south one at 240 s, each gets +2000 money for its side, and they '
            'hunt you 10 s after they appear. A new one is built only after the old one is dead (120-180 s later '
            'for north-east, 240-320 s for south), so a team you ignore means no new team. Every 130-160 s '
            'another group is built in a rotation, starting 2 minutes in: north-east 2 Marauder tanks, west 2 '
            'Quad Cannons, south 2 Marauder tanks, main base 3 Terrorists, then round again. An enemy train '
            'appears in the south-west corner (A8) 30 s into play, is ordered to hunt after 105 s, and comes '
            'again every 30 minutes (scripts Attack Team 2 group, Setup_MOBs, Build_At_NE, Build_At_WE, '
            'Build_At_SO, Build_At_GLA, The_Train, Attack_Playa).',
            '💰 **Money and difficulty:** all four GLA sides (north-east, south, west, main base) get 15,000 at '
            'the start on every difficulty, and base building and unit building are switched on for them once '
            'play starts. You get 15,000 on Easy and 7,500 on Hard; the script leaves Normal alone. On Easy and '
            'Normal 5 extra Quad Cannons (D3, C1, B1, A7, C8) are killed at the start, so on Hard they stay. The '
            'supply dock next to your base (H6) is set to 35,000 (scripts Setup_World, Setup_Enemy, EASY Give '
            'Money, HARD Take Money, EASY & NORMAL Kill some guys).',
            '🤖 **Two enemy answers most likely never fire for the Tank General:** the Scorpion patrols (2 each '
            'from north-east, west, south, every 240-300 s in turn) start only when you own a plain '
            'ChinaTankOverlord, and the Rocket Buggy team (1 each from the three camps) only answers 5 or more '
            'plain ChinaGattlingCannon in your base; your units are Tank_... versions, which these checks do not '
            'count (scripts Start_Scuds, Build_At_NE_Scud, When_Carpet_Bombs_Attack, '
            'Reset_When_Carpet_Bombs_Attack).',
        ],
        "areas": [Area('Enemy_Base', 'Terrorists every 30 s', 'alarm'),
                  Area('AreaCB_B', 'Car bomb trigger', 'alarm'),
                  Area('AreaCB_C', 'Car bomb trigger', 'alarm')],
        "targets": [Target('NEAD', 'WIN: NE camp', 'win'), Target('NEBA', '', 'win'),
                    Target('WEBA', 'WIN: W camp', 'win'), Target('WEAD', '', 'win'),
                    Target('SOAD', 'WIN: S camp', 'win'), Target('SOBA', '', 'win'),
                    Target('MBCC', 'WIN: main base', 'win'), Target('MBSS', '', 'win'), Target('MBPA', '', 'win'),
                    Target('MBBM1', '', 'win'), Target('MBBM2', '', 'win')],
    },
    "China06": {
        "lines": [
            "🎯 **Goal:** walk your Black Lotus onto the west end of the train bridge (D1, green WIN mark). That "
            "starts the ending and wins; the rest of the base does not have to die (script End_TriggerEvent: one "
            "Black Lotus in area \"Black Lotus Goes Here\").",
            "🧱 **The WIN spot sits among the Stinger Sites at D1-D2** (they hit ground too, Range 225): clear them "
            "before the Black Lotus walks in.",
            "⚠️ **Keep the Black Lotus alive:** the lose check is \"no Black Lotus and no China Barracks\", and it "
            "counts only the original China Barracks, not your Tank General one, so losing her most likely ends "
            "the mission (script Lose Condition).",
            "🚨 **Alarm zone (red outline, A1-D3):** while any of your units is inside, every GLA patrol and the "
            "\"surprise\" Scorpions, Quad Cannons and Technicals hunt you; when you all leave, they go back to their "
            "patrols (scripts GLA_Bridge Alarm_*).",
            "🚂 **Trains bring waves:** a civilian train comes 30-120 seconds after the last one left. Every time it "
            "stops at Side City station (H5), a GLA team gets off 8 seconds later and walks to you by the F5 road or "
            "the back door at D8; the teams grow over four trains (the biggest comes twice), then start over. "
            "Capital City station (C1) drops a team only on the first train (scripts Civ_Spawn_Train, Civ_Train_@ "
            "... Station, GLA_SideCity_Team 1-4, GLA_CapitalCity_Team 1).",
            "💰 **Money:** on Normal and Hard the GLA starts with nothing, and its garrison teams (Rebels and RPG "
            "Troopers in buildings) appear only on those two. When your cash drops below 300 the game pings the "
            "north and south supply spots (scripts Initial Cash_*, ON_Spawn_Initial Garrison Teams, Audio_Funds "
            "Low).",
            "🤖 The GLA's \"build attack units when you have more than 4 tanks\" rule counts the original China tanks, "
            "not your Tank General ones, so it likely never fires (script GLA_Create Player Unit Object List).",
        ],
        "areas": [Area("Black Lotus Goes Here", "WIN: Black Lotus here", "win"),
                  Area("Player Near Bridge", "Alarm zone", "alarm")],
    },
    "China07": {
        "lines": [
            '🎯 **Goal:** destroy every production building of all three GLA bases (the Outpost around F7, the '
            'City Base in the middle band, the Main Base in the north) **and** the Scud Storm at E1. Only when '
            'all of that is gone does the ending start and win; the check counts production buildings only, so '
            'defenses left standing do not block it (scripts Win_Condition, ENDING ENABLED, ENDVictory).',
            '⚠️ **The lose check is gentle:** you lose only when you have nothing left at all, no unit and no '
            'building. Your two starting dozers (B7) are real Tank General dozers, so building works normally '
            '(scripts The ON Switch, ON_Lose Condition, INTROReturnToPlayerControl).',
            '☢️ **Scud Storm clock (E1):** its timer starts hidden and frozen at 15:00. Three minutes after the '
            'Outpost wakes, EVA reports the Scud Storm, the timer shows and starts 3 seconds later, so the first '
            'strike comes about 18 minutes after the Outpost wakes (roughly 20 minutes into the mission). It '
            'fires only while you hold **more than $5,000**, aimed where it does the most damage, and again every'
            ' time it reloads (scripts Setup Scud Storm, User Enters Outpost Area, Enable Scud Storm, Resume Scud'
            ' Countdown, Use Scud Storm, Pause for Scud Reset, Reset Scud Storm).',
            '🚨 **The Outpost (D5-H8) wakes within a minute:** when any unit of yours enters its area, when you '
            'shoot its Defenders, or 60 seconds after you get control, whatever comes first. Then the Outpost '
            'Defenders (up to 1 Marauder, 3 Rocket Buggies, 4 Scorpions) hunt you, the Outpost may build units '
            'and buildings, and the City Base and Scud Storm clocks start (scripts INTROReturnToPlayerControl, '
            'User Enters Outpost Area).',
            '🏙️ **City Base alarm (band A4-H6):** the City Base gets $50,000 at the start; the script switches on'
            ' its unit building 10 minutes after the Outpost wakes, or at once when any unit of yours enters the '
            'City Base area. Its teams on the map are Rebels, Terrorists, Angry Mobs, Scorpions, Quad Cannons, '
            'Rocket Buggies, Technicals, Toxin and Bomb Trucks (scripts User Enters City Area, User Enters '
            'Outpost Area, Give GLA City Base +50K).',
            '🏰 **Main Base alarm (A1-H4, the whole north):** the Main Base gets **$250,000** at the start. The '
            'script lets it build units and new buildings 20 minutes after the mission starts (the intro counts),'
            ' or at once when any unit of yours enters the Main Base area, so scouting north of row 4 wakes it '
            'early. Its teams add Hijackers, Marauders, RPG troopers and a Scud Launcher (scripts Set '
            'Variables/Counters, User Enters Main Area, Give GLA Main Base +250000K).',
            '🔭 **Jarmen Kell sits in the city at D4:** he hides in the nearest building and uses his '
            'vehicle-snipe shot. 30 seconds after he hits one of your units he steps out, re-arms and hides in '
            'the nearest building again (a few seconds in the open), over and over. The game plays a warning when'
            ' you get near (B3-H5) and another line inside C3-F4 (scripts Jarmen Kell 1.0_Uses Vehicle Snipe, '
            '1.1_Garrisons Nearest, 1.2_Kell Vehicle Snipes, 1.3_Exit Garrison, Audio_XO_Jarmen Kell Warning, '
            'Audio_XO_Jarmen Kell in Area).',
            '🎬 **The start is a fight:** the intro kills two of your Overlord tanks by script and sets the '
            'Outpost Raiders (Scorpions, Rocket Buggies, a Marauder) hunting your convoy; you get control about a'
            ' minute in. The 4 Scud Launchers (C8-D7) and the Jarmen Kell at D6 near your start are intro props '
            'the script removes. When every raider is dead, objective 1 shows and your two dozers drive from B7 '
            'toward D7 (scripts INTROOverlordDeath01, INTROOverlordDeath02, INTROSetOffTheMadness, '
            'INTROCameraMove06, INTROKillPointMan, INTROReturnToPlayerControl, Text_Objective 1, Player_Dozers '
            'Move).',
            "🗺️ **When the Main Base's production buildings are all gone** the whole map is revealed and "
            'objective 2 shows. No difficulty changes anything here: every script is the same on Easy, Normal and'
            ' Hard (script Main Base_All Destroyed-->Reveal Map; all 97 scripts are d=111).',
        ],
        "areas": [Area('GLA City Base', 'City Base wakes', 'alarm'),
                  Area('GLA Main Base', 'Main Base wakes', 'alarm')],
    },
    "China08": {
        "lines": [
            "🎯 **Goal: wipe out the GLA's production buildings.** You win the moment the main GLA side has no "
            'building left that can make units (its base at C2-F2 starts with a Command Center, 2 Barracks and 4 '
            'Arms Dealers, and it may build more). '
            'There is no spot to walk to, and the town garrisons, Demo Traps and leftover defenses do not count '
            '(script Win Condition).',
            '⚠️ **You lose only when you have nothing left:** the lose check waits until every unit and building '
            'of yours is gone, so losing your base is not the end while anything survives (script Lose '
            'Condition).',
            '⏱️ **Attack teams from minute 3 (Easy: minute 5):** right after the intro the GLA starts building '
            'with 100,000 cash. First come small teams (2 Scorpions, 2 Quad Cannons, Technicals, a Rocket Buggy, '
            'Tunnel Defenders, Rebels). At 12 minutes those stop and bigger ones take over (4 Technicals, 3 '
            'Scorpions, ...). At 20 minutes the biggest arrive (up to 4 Scorpions + 2 Quads, or 3 Quads + 2 '
            'Marauders), and nothing ever switches that last level off. They come down the middle (D3-D7 to your '
            'base at B8), round the east through the town (F2-F5, H5, G7, E8, C7) and, on Normal and Hard only, '
            'down the west side (C4-B4-B7). On Hard one more team per level takes the middle road (scripts Set '
            'Timers, Start Building Teams, Attack Wave 1-3 Condition, Attack Wave 1 Condition - EASY, Level 1-3 '
            'Attack 1-7).',
            '🏚️ **Town garrisons (C6, E5, F5):** right after the intro, three squads of 4 Tunnel Defenders move '
            'into the office at C6, the house at E5 and the townhouse at F5. Once all of a squad is forced out, '
            'it hunts you. Driving into the town (C5-E6 or F4-G5) only flashes and reveals those 3 buildings. '
            'Freeing the town (the 7 "Occupy" tanks dead + the 3 buildings empty) only plays a voice line; you do'
            ' not need it to win (scripts Create Garrison Teams, Garrison Building 1-3 then Hunt, City Occupied '
            'Audio, City has been freed).',
            '💣 **Demo Traps depend on difficulty:** Hard keeps all 24, including ones right by your start (B6, '
            'C7, D8) and on the east road (G7, H5, H6). Normal removes those six. Easy also removes the six at '
            'the GLA base edge (D3, D4, F3, F4). The ones in town at C6, D6, E6 and G5 stay on every level. '
            'Destroying a trap brings a hint about your Listening Outposts: 2 of them drive into your base (B8) '
            'about 34 seconds after the intro (scripts JDG_Remove_Town_DemoTraps, JDG_Remove_GLABase_Defenses, '
            'Demo Trap Hint - E/N/H, Briefing 1-3 Audio, Bring in Listening Posts).',
            '💰 **Money and Easy-only help:** you start with 30,000 (Easy), 18,000 (Normal) or 10,000 (Hard); the '
            'GLA gets 100,000 on every level. Only on Easy the GLA stops rebuilding its base, for good, once any '
            'unit of yours sets foot in the base area (A2-H4), and walking in reveals the base; on Normal and '
            'Hard it keeps rebuilding. Easy deletes the Stinger Sites called "Stinger 1" to "Stinger 4", Normal '
            'only "Stinger 1" and "2", Hard keeps all 11 (scripts Set Money - E/N/H, '
            'JDG_Easy_TurnOff_BaseRebuild, Reveal GLA Base, Delete Stingers (E), Delete Stingers (N)).',
            '🔒 **Your toolbox is trimmed:** no Nuclear Missile silo on your Dozer; the Uranium Shells and Nuclear'
            ' Tanks upgrades sit on your Power Plant instead. Tank Drop, Artillery Barrage, V4 drop, EMP, Cash '
            "Hack, Frenzy 2-3 and Emergency Repair 2-3 are hidden from your general's powers (scripts Remove them"
            ' nukers, Limit China Technology).',
            '🎁 **Free stuff:** right after the intro Jarmen Kell (not your enemy) pops up at H7, snipes the crews'
            ' out of 2 Quad Cannons and 2 Scorpions parked there, and vanishes. The game also gives you the '
            'building-capture upgrade: the US War Factory and Power Plant at E8 and the Barracks at F8 switch on '
            'once they are yours (their Avenger, Paladin, Tomahawk, Microwave, ambulance, drone, Burton and '
            'Pathfinder buttons are removed) (scripts Spawn GLA Start Teams, Kell Snipe, Give Infantry Capture, '
            'Enable War Factory, Enable Power Plant, Enable Barracks, Remove buttons from War factory, Remove '
            'buttons from Barracks).',
            '🤖 **Template traps:** the GLA\'s "shoot this first" list names the plain China units and buildings '
            '(ChinaTankBattleMaster, ChinaBarracks, ...), not your Tank_ ones, so that order most likely does '
            'nothing; only its "tech buildings: 0" part fits, meant to make GLA teams ignore Oil Derricks and '
            'Artillery Platforms. The "base is built" voice waits for a plain ChinaWarFactory and the derrick tip'
            ' for plain Red Guards, so you will likely never hear them (scripts Define_Units, Set_GLA_Priorities,'
            ' JDG_GLA_Ignore_TechBuildings, Base has been built, Red Guard Derrick Audio).',
        ],
        "areas": [],
    },
    "China09": {
        "lines": [
            '🎯 **Goal: wipe out the four GLA bases.** The game wins when none of the four GLA sides has a Command'
            ' Center, Barracks, Arms Dealer or Supply Stash left (bases: top-left A1-C3, top-right F1-H3, '
            'bottom-left B6-D8, bottom-right F6-H8). Stinger Sites, palaces and the rest do not have to die '
            '(script Win Start).',
            '⚠️ **Lose one nuclear building and you lose:** if the Reactor (E5) or EITHER of the two Storage '
            'Bunkers (E5, F5) is destroyed, the mission is lost 2 seconds later; losing everything you own also '
            'loses. The three flash at the start and belong to a friendly side, not to you (scripts Lose (Bunkers'
            ' and Reactor Lost) Start 1-3, Lose (KIA) Start, Lose Final).',
            '📈 **The GLA attacks harder as the clock runs:** each of the four bases starts with $30,000 and a '
            'huge supply pile (100,000; bottom-right 2 x 50,000) and builds attack teams from the end of the '
            'intro. Each base starts at step 1, goes to step 2 and 3 during the countdown (top-left at minutes 4 '
            'and 8, top-right 3 and 6, bottom-left 5 and 10, bottom-right 6 and 10), to step 4 when your '
            'reinforcements come, and to step 5 (biggest teams) later: bottom-left 4.5 min, top-left 6.5 min, '
            'top-right 9.5 min, bottom-right 13.5 min after the countdown ends (scripts BG1-BG4 Attack Level 1-5 '
            'Set, Post Reinforcement Timers Start, BG1-BG4 Build Units On, BG1-BG4 Start Cash, Supply Pile '
            'Size(s)).',
            '🚁 **Hold out 12 minutes for help:** an on-screen 12-minute countdown starts after the intro (voice '
            'warnings at 10 minutes left on Easy/Normal and at 5 minutes left). At zero, Helixes fly in from the '
            'south edge (E8-F8) and drop 4 Battlemasters, 5 Tank Hunters and a dozer at your base on every '
            'difficulty, plus 2 Gattling Tanks and a second dozer on Easy/Normal; the Helixes themselves '
            '(Gattling or Propaganda upgrade) become yours too (scripts Reinforcement Timer Start, Send In the '
            'Reinforcements (H), Send In the Reinforcements (E N), Spawn Buzz Dusty Cooky n Riders (E), Spawn '
            'Buzz Dusty Cooky n Riders (N), Reinforcements Upgrade, Helix Transfers).',
            '🕵️ **Spy Posts give the Carpet Bomb (red outlines A4-B6, G5-H7, A7-B8):** when any of your units '
            'enters the area around a Chinese Spy Post (A5, H6, A8), a GLA squad (Rebels, Tunnel Defenders, '
            "sometimes a Terrorist) appears close by (A3, H7, A8) and attacks the post's five guards, who become "
            'yours. Kill the squad and the post most likely becomes yours as well; the Carpet Bomb button sits on'
            ' the Spy Post. Owning a post brings spy-hunter teams from the two northern bases (from step 2). The '
            'game reveals the posts 3 minutes in (scripts Spawn Spy Fighters 01-03, TS Spy Fighters 01-03, Spy '
            'Fighters 01-03 Destroyed, Set Skillset & limit Science level, C BG01 Anti-Spy B-E, C BG02 Anti-Spy '
            'B-E, Reveal Spyposts).',
            '🎚️ **Difficulty:** on Hard, 11 hidden Demo Traps stay in place (C2, C3, C7, D7, D8, E8, F1, F7, G8; '
            'Easy and Normal delete them after the intro), and you get no $12,000 cash from the script, no 3 '
            'extra helicopters and no 10-minute warning. Easy also gets an extra China Bunker at D5 (scripts '
            'Delete Demo Traps, Give player money, Send In the Reinforcements (H), Reinforce in 10m '
            '(MisCHI02xBrf07b), JDG_Easy_Give_Bunker).',
            '🤖 **The GLA\'s "answer what you build" rules count plain China things:** its anti-infantry (6+ '
            'infantry), anti-tank (4+ tanks) and anti-factory teams count only the original China units and '
            'buildings, so your Tank General infantry, tanks and factories most likely do not count (the bunker '
            'crews and spy-post guards are plain China and do). What does set teams off: having power (anti-power'
            ' teams, from step 2), the placed plain China Bunkers (anti-defense teams), and the four placed Nuke '
            'Cannons while 3 or more live (anti-artillery teams, from step 3) (scripts Armor List Create, '
            'Infantry List Create, Factory List Create, Artillery List Create, Defenses List Create, C BG01-BG04 '
            'Anti-...).',
            "🛡️ **No teams aimed at the reactor:** the GLA's capture-the-reactor and destroy-the-reactor teams "
            'are built only when YOU own a reactor or storage bunker, but those three belong to the separate '
            'friendly side, so these teams most likely never come. Careful anyway: the other teams still shoot '
            'them (last on their list), and one anti-power plan puts the reactor first (scripts C BG01-BG04 Obj '
            'Capture A-D, C BG01-BG04 Obj Destroy D-E, Objective Structures List Create, Power B Priority '
            'Create).',
            '🚜 **Lost dozers are most likely not replaced:** on Easy/Normal the script sends a new dozer by Helix'
            ' (from E8) when you lose a dozer, but it watches the plain China dozer, while the helicopters bring '
            'Tank General dozers (Tank_ChinaVehicleDozer), so keep yours safe (script Reinforce Dozer).',
        ],
        "areas": [Area('Spy 01 Reveal Area', 'Spy post: GLA ambush', 'alarm'),
                  Area('Spy 02 Reveal Area', 'Spy post: GLA ambush', 'alarm'),
                  Area('Spy 03 Reveal Area', 'Spy post: GLA ambush', 'alarm')],
    },
    "China10": {
        "lines": [
            '🎯 **Goal: topple all six GLA victory statues.** Five stand in the town at C6, E5, E7, F6 and G5, the'
            ' sixth up north at E1 next to the houses the Rebels hold (E1-F2). The sixth statue down starts the '
            'ending and wins; nothing else has to die. All six are shown on the map from the start and pinged on '
            'the radar every minute (scripts Victory Condition, STATUE-00 ... STATUE-05 Destroyed, Show '
            'Buildings, Ping-Statue-00 ... 05).',
            '⏳ **The opinion meter is your clock:** "International Opinion" starts at 40 and keeps falling by '
            'itself: 1 point every 7 s at 40-49, every 9 s in the 30s, every 12 s in the 20s, slower below that '
            '(every 60 s under 5). At 0 you lose. Only statues push it up: +15 each (+25 more on Easy, +7 more on'
            ' Normal), +10 extra for the north one, and on Easy +45 once the five town statues are down. A high '
            'meter drains faster (every 3 s at 70+). With no statue down it runs dry in roughly 13 minutes '
            '(scripts When INTRO_DONE is TRUE, Set Degradation Rate>40 ... <5, Score Degradation-7, STATUE-00 ...'
            ' 05 Destroyed, Lose Condition-IO<=0-01 ... 03).',
            '⚠️ **Your old Command Center keeps you in the mission:** the second lose check is "you own nothing '
            'from the China list", and that list holds only the plain China kinds (ChinaCommandCenter, '
            'ChinaBarracks, ChinaTankBattleMaster, ...), not your Tank General ones. Your only plain piece is the '
            'original Command Center (on Easy also the 5 free Battle Masters). It stands just past the west edge '
            'of the map at A7 (cyan ring), most likely where no enemy can reach it, so while it stands this check '
            'cannot end the mission; if it ever falls, the mission most likely ends even with your army alive '
            '(scripts Lose Condition-All destroyed, Set China Dead Criteria, EASY-Extra Units; its spot read from '
            'the map, x -184).',
            '🫥 **Invisible Stinger Sites on the way in:** right at the start the GLA throws camo netting over 7 '
            'Stinger Sites at C6 (two), C7, D7, E6, F6 and G5, along the roads into town and next to the statues.'
            ' Take a Listening Outpost along (you start with two). On Easy only one at C6 and one at C7 are left '
            '(scripts Camouflage Stinger Sites, EASY-Remove Stinger Sites).',
            '🚨 **Alarm zones (red outlines):** whenever any of your units is in the north band (B1-H3, which '
            'holds the north statue at E1) or the west band (A2-C6), the GLA gathers a response team (up to 4 '
            'Scorpions; in the north also 3 Angry Mobs once your units there are worth $2000+) that attacks the '
            'zone, then drives back to its pool at E1-F2 and comes again next time. The first time that team is '
            'wiped out, a backup (2 Scorpions, a Marauder, 3 Technicals) takes its place (scripts '
            'Respond-Initial-Cond-01-A, Respond-Initial-Cond-02-A, Respond-Initial-Cond-01-B, '
            'SEQ-SUB-Deploy-TEAM-Task-A/B, ReturnToPool-TEAM-Task-A, Deploy-Emergency-Task-A/B).',
            '📈 **Each statue makes the GLA hit back harder:** a count goes up by one per statue (it starts at 0 '
            'on Hard, -1 on Normal, -3 on Easy). At 2 the third GLA side is ordered to build Squad-02 (2 Quad '
            'Cannons, a Scud Launcher, 2 Scorpions); at 3 Squad-03 (7 bikes) plus a Technical transport with '
            'Rebels and Terrorists from C1 down to your base (around B7); at 4 Squad-04 and the Assault-01 group '
            'parked at D2 drives at you; at 5 the big Squad-05 (4 Scorpions, 9 bikes, 2 Quad Cannons) and '
            'Assault-02 (also at D2) hunt you. So it starts with your 2nd statue on Hard, the 3rd on Normal, the '
            '5th on Easy. Squads drive the squad routes and hunt you 10 s after they spot you (scripts Controlled'
            ' >= 2 ... 5 Regions, EASY/NORM/HARD-Set COUNTER-Regions Controlled, Initial Spawn Transport-01, '
            'Launch TEAM-Assault-01, Launch TEAM-Assault-02, SUB-OnEnemySighted-Squad-02).',
            '⏱️ **Five-minute countdown:** once the five town statues (C6, E5, E7, F6, G5) are down, a message '
            'pops up and a 5-minute timer starts; when it ends, or earlier if the main GLA is down to 12 '
            'buildings, all three GLA sides send their unassigned units to hunt you. Topple the north statue (E1)'
            ' before the last town one and you win before this matters (scripts Destroyed 5 Statues, All Statues '
            'Destroyed, Last Ditch Effort).',
            '💰 **Difficulty:** you get $30,000 on Easy, $15,000 on Normal, $10,000 on Hard. Easy also gives 5 '
            'Battle Masters and 2 Hackers, removes the GLA demo-trap team, 5 of the 7 camo Stinger Sites and the '
            'GLA Workers, and stops the GLA rebuilding; Normal removes the demo-trap team too, so those traps '
            'stay only on Hard. The north houses (E1-F2) get 2 Rebels on Easy, 11 small Rebel/Tunnel Defender '
            'teams on Normal, 21 on Hard; the Assault groups at D2 are 2 bikes each on Easy, 5-6 vehicles on '
            'Normal, 8 on Hard. No Air Field or Newclear Missile for you. The Tank Drop and Artillery Barrage '
            'powers are hidden, and so are the napalm strike, cash hack and early carpet bomb on your old Command '
            'Center; your own Carpet Bomb (rank 8) and Lend Lease Artillery stay. Cluster Mines are given free, '
            'but neither of your Command Centers nor your power bar has a button to fire them (scripts '
            'EASY/NORM/HARD-Set Player Money, EASY-Extra Units, EASY/NORM-Remove Demo Traps, EASY-Remove Stinger '
            'Sites, EASY-Remove Workers, EASY-Prevent Rebuilding, EASY/NORM/HARD-Spawn Garrison, '
            'EASY/NORM/HARD-Spawn TEAM-Assault-01/02, Set Abilities - ThePlayer; Chaos command sets).',
            '🪂 **Rebel Ambush into your base:** the GLA Command Center at H1 (STRUCTURE-AIOpponent-CC) fires '
            'Rebel Ambush at B7, A8, C8 or A7 (on Easy always B7). The first comes 4-5 min after the map starts '
            '(on Hard 1-2 min, with 3 drops at once), then again every 20-27 min on Normal and every 4-6 min on '
            'Hard; on Easy it comes only once. It stops when that Command Center is no longer the GLA\'s (scripts '
            'Set RebelAmbush, HARD-Set RebelAmbush, EASY/NORM/HARD-LaunchAmbush-A, LaunchAmbush-B1 ... B4, '
            'HARD-LaunchAmbush-B1 ... B4, RebelAmbush-Capture).',
            '🤖 **Most likely never happens:** Task Force C (attacks your base once you have 3 China buildings in '
            'A6-F8) and the Marauder "Dragon Hunters" (go after your Dragon Tanks) count only the plain China '
            'kinds, not your Tank ones, so they most likely never move (scripts Respond-Initial-Cond-01-C, '
            'Hunt-DragonHunters).',
        ],
        "beat": [
            '**The opinion meter is your clock.** It starts at 40 and falls by itself; at 0 you lose (about 13 '
            'minutes from 40). Each statue you topple gives +15 on Hard (+22 Normal, +40 Easy) and the E1 statue '
            '10 more, so you cannot sit in your base. Your money is $10,000 on Hard ($15,000 Normal, $30,000 '
            'Easy). The intro already bought Capture Building at your Barracks and mines at six of your buildings '
            'from your starting money, before the script sets those sums, so nothing comes off them. First build a '
            'Supply Center by the Supply Docks at A7 and B8, then a War Factory and a Propaganda Center (scripts '
            'Set Degradation Rate>40, Set Degradation Rate>30, Lose Condition-IO<=0-01, STATUE-01 Destroyed, '
            'STATUE-05 Destroyed, HARD-Set Player Money, NORM-Set Player Money, EASY-Set Player Money and '
            'CINE_Setup; Worth Taking; roster).',
            '**Guard your base against the Rebel Ambush.** The GLA Command Center at H1 drops Rebels into your '
            'base at B7, A8, C8 or A7 (on Easy always B7). On Hard 3 drops come at once, first 60 to 120 seconds '
            'after the map starts (the intro takes about 40 of them), then every 240 to 340 seconds; on Normal one '
            'drop, first after 240 to 300 seconds, then every 1,200 to 1,640 seconds; on Easy only one. On Easy keep '
            'your 2 **Dragon Tanks** (best against Rebels) and 3 Gattling Tanks at B7. On Normal and Hard the drops '
            'can land at A8, C8 or A7 too, 420 to 506 from B7, farther than those tanks shoot, and 8 seconds after '
            'landing the Rebels go to capture your buildings: keep the tanks together as a quick group in the middle '
            'of the base and send them to each drop at once. Your Conscripts and Tank Hunters already sit in the 3 '
            'Listening Posts. The drops stop when the H1 Command Center is no longer the '
            "GLA's (scripts Set RebelAmbush, HARD-Set RebelAmbush, EASY-LaunchAmbush-A, NORM-LaunchAmbush-A, "
            'HARD-LaunchAmbush-A, LaunchAmbush-B1, HARD-LaunchAmbush-B1, Delay-RebelAmbush, RebelAmbush-Capture '
            'and CINE_Setup; group 24 at H1; Your Answers).',
            '**Only the E1 statue sits in a Scorpion alarm zone.** Any ground unit of yours in the north (B1-H3) '
            'or the west (A2-C6) brings up to 4 Scorpions from E1-F2, in the north also 3 angry mobs once your '
            'units there are worth $2,000 or more; the first time that team dies away from its pool, a backup of 2 '
            'Scorpions, a Marauder Tank and 3 Technicals comes. The five town statues (C6, E5, E7, F6, G5) lie '
            'outside both zones. The east zone (F5-H8) counts only aircraft; the map gives you no Air Field, so it '
            'stays quiet unless a plane of yours flies in (the Lend Lease drop comes by plane). The base check (3 China buildings in A6-F8) counts only plain China buildings, so '
            'most likely nobody comes for your base just because you build (scripts Respond-Initial-Cond-01-A, '
            'Respond-Initial-Cond-02-A, Respond-Initial-Cond-01-B, Deploy-Emergency-Task-A, '
            'Respond-Initial-Cond-03-D, Respond-Initial-Cond-01-C and Set Abilities - ThePlayer; places).',
            '**Money and tank upgrades.** The Supply Docks at A7 and B8 and the Supply Piles at B8 are inside your '
            'base; mine them first. The Supply Piles at B4 are in the west alarm zone, so take them with an '
            'escort; the Oil Derrick and Oil Refinery at E3 lie just outside the north zone. Uranium Shells '
            '($2,000) and Nuclear Tanks ($1,500) normally come from the Newclear Missile, which the map locks; '
            'instead it adds both buttons to the Newclear Reactor. Your starting Reactor lost them when the intro '
            'bought its mines (that changes its buttons), so build a second **Newclear Reactor** ($1,000) and buy '
            'both there before you buy its mines. They help your Battlemasters, Emperor Overlords, IS-7s and '
            'Command Tanks (scripts Set Abilities - ThePlayer and CINE_Setup; Worth Taking; places; catalog).',
            '**First target: the C6 statue**, the closest. At the start the GLA puts camo netting on 7 Stinger '
            'Sites (on Easy only one at C6 and the one at C7 are left) and on its Tunnel Networks at B3, B5, H7 and '
            'G1, so you cannot see them without a detector. Take one of your 2 **Listening Outposts** with your '
            'tanks: it sees hidden things up to 300 away, farther than a Stinger Site shoots at the ground (225). '
            'Main Battle Tanks and Command Tanks (250) outrange them too. On Hard Demo Traps wait at B7, C6 and '
            'C7; one at C7 and one at C8 stay on every difficulty (scripts Camouflage Stinger Sites, EASY-Remove '
            'Stinger Sites, NORM-Remove Demo Traps and EASY-Remove Demo Traps; groups 1, 2 and 4; Hidden Traps; '
            'catalog).',
            '**Every statue makes the GLA stronger**, so build your defense before the next one. On Hard, after '
            'your 2nd statue come 2 Quad Cannons, a SCUD Launcher (550) and 2 Scorpions, plus a Toxin Tractor; after '
            'the 3rd 7 Combat Cycles and a Technical with Rebels and Terrorists '
            'from C1; after the 4th the D2 group (3 Combat Cycles, 4 Marauder Tanks, a Quad Cannon) drives to your '
            'base, the tunnel group comes out of the **B5 Tunnel Network** (group 3) at your base, and one more '
            'squad comes (a SCUD Launcher, 4 Combat Cycles, 2 Scorpions); after the 5th a squad of 15 vehicles and '
            'the second D2 group (8) hunt you. On Normal all of it comes one statue later (no tunnel attack), on '
            'Easy three later. On Hard kill the B5 tunnel before your 4th statue (that stops only the tunnel '
            'attack, not the other two) and keep AP Gattling Cannons and your Emperor Overlords at B6-C7 (scripts '
            'Controlled >= 2 Regions, Controlled >= 3 Regions, Controlled >= 4 Regions, Controlled >= 5 Regions, '
            'Launch TEAM-Assault-01, Launch TEAM-Assault-02, Launch Tunnel Attack-01, NORM-Remove Tunnel Network, '
            'HARD-Spawn TEAM-Assault-01 and HARD-Spawn TEAM-Assault-02; group 3 at B5; teams TEAM-Squad-02, '
            'TEAM-Squad-03, TEAM-Squad-04, TEAM-Squad-05 and TEAM-Toxic-01; catalog).',
            '**Then E7, E5 and F6, but leave G5 standing.** On Hard the town patrols (C4 to H8) hold 5 SCUD '
            'Launchers (550, farther than your tanks shoot), Toxin Tractors and Marauder Tanks, so go for the SCUDs '
            'first; once you have Lend Lease Artillery, its **V4 Launchers** (800) outrange them. Groups 5 to 8 '
            '(D5 to E6) hold Rebels, Rocket Buggies, Technicals and Quad Cannons, and Advanced Demo Traps wait at '
            'F5, G5 and G6 on every difficulty. In the east a GLA side with China tanks waits at H6, east of the G5 '
            'statue: an Inferno Cannon (500) with 3 tanks on Easy, with 6 on Normal, and on Hard 2 Inferno Cannons with 9. '
            'Meet it with your **whole army** (scripts HARD-Spawn Town Defenders, EASY-Spawn TEAM-DemolitionSquad, '
            'NORM-Spawn TEAM-DemolitionSquad, HARD-Spawn TEAM-DemolitionSquad and Guard TEAM-DemolitionSquad; '
            'groups 5, 6, 7 and 8; Hidden Traps; catalog).',
            '**Finish: E1, then G5.** With only G5 left in town, go north and topple the E1 statue, then G5: that '
            'is your sixth statue and it starts the ending, which you win. If all five town statues fall before '
            'E1 instead, a 5-minute timer starts and then all three GLA sides hunt you; if the main GLA has 12 or '
            'fewer buildings left, that hunt starts at once. E1 stands in the north alarm zone by the houses the '
            'Rebels hold (E1-F2), with an E-100 and a Heavy Mortar (490, farther than your tanks shoot; V4 '
            'Launchers outrange it) at E2 and another E-100 at F2. Go with Emperor Overlords in front and Command '
            'Tanks (best against the E-100) behind. The GLA base does not have to die (scripts Destroyed 5 '
            'Statues, All Statues Destroyed, Last Ditch Effort, STATUE-05 Destroyed and Victory Condition; groups '
            '17 and 19; Your Answers).',
        ],
        "areas": [Area('AREA-Perimeter-A', 'North alarm: Scorpions', 'alarm'),
                  Area('AREA-Perimeter-B', 'West alarm: Scorpions', 'alarm')],
        # the statues are a civilian side, so only these rings show them on the picture
        "targets": [Target('STATUE-00', 'WIN: 5 statues', 'win'), Target('STATUE-01', '', 'win'),
                    Target('STATUE-02', '', 'win'), Target('STATUE-03', '', 'win'), Target('STATUE-04', '', 'win'),
                    Target('STATUE-05', 'WIN: statue', 'win'),
                    Target('STRUCTURE-PlayerCC', 'KEEP: Command Ctr', 'keep')],
    },
    "China11": {
        "lines": [
            '🎯 **Goal: stop six GLA convoys, there is no base to kill.** The GLA only sends waves from the south '
            'and west edges (A6, A8, C8, E8). You win after wave 6, the last one: once the script has counted 8 '
            '(Easy), 15 (Normal) or 18 (Hard) wave 6 kills, the victory starts 10 seconds later and four allied '
            'China columns (Emperors, Nuke Cannons, Inferno Cannons) roll in for show. Most likely only kills in '
            "wave 6's last two groups count (see Unsure) (scripts Wave 6 Complete (e)/(n)/(h), Winning Condition "
            '1, END_Start_, END_Final_, Wave 6 Team Member Destroyed).',
            '⚠️ **One leaker loses the mission:** if even one GLA unit (tank, truck, bike or soldier) reaches an '
            'escape zone, C2-D3 (end of waves 1 and 6), F3-F5 (waves 2, 4, 5) or F6-F7 (wave 3), the mission is '
            'lost 11 seconds later. Losing everything you own also loses (scripts Losing Condition 1, 3, 4, '
            'Losing Condition 2, Lose Mission & Finale).',
            '⏱️ **The waves run on a fixed clock** that starts when the opening film ends and does not wait for '
            'you: wave 1 at 1:50 (11 groups until 5:20), wave 2 at 7:10 (5 groups until 8:50), wave 3 at 10:10, '
            'wave 4 at 15:00 (until 17:05), wave 5 at 18:40 (until 20:50), wave 6 at 23:40 (two columns at once, '
            '5 pairs until 25:45). Each wave comes once. 20-30 seconds before each a siren sounds; for waves 1-5 '
            'radar pings also trace its road, again every 20 seconds (scripts Timer Starts, Timer 2-6 Starts, '
            'Wave 1-6 Warning Begins, Wave 1-6 Start and their a-j follow-ups, Path 1-5 Warning 1, Restart '
            'Warning 1-5).',
            '🛣️ **Where they drive:** wave 1 starts at A6 and passes right by your base (A5, B4-B5) to C3-D3; '
            'waves 2 (from C8), 4 (from E8) and 5 (from A8) all squeeze through D5-E5 and E4 to F3; wave 3 runs '
            'A8, B7, C7, the oil depot E7, F6; wave 6 comes as two columns, A6, B7-B4, C4, D3 and C8, D6, D4, D2.'
            ' Wave 3 opens with 4 Quad Cannons that wait about 10 seconds at each of three spots in A7-A8 and B7 '
            'before driving on; its next group starts once they reach the third spot (scripts Wave 1 Team 1-11, '
            'Wave 2 Team 1-5, Wave 3 Team 1a/1b, Wave 4 Team 1-5, Wave 5 Team 1-5, Wave 6a/6b Team 1-5).',
            '🚀 **Scud Storm strike at 15:00:** as wave 4 starts, the script orders the four Scud Storms at H7-H8 '
            'to fire at D6, D7 and E7 (the town park and the oil depot). Keep your units out of there at that '
            'moment. 30 seconds later the storms are deleted, so there is nothing to hunt (scripts Scud Attack, '
            'Scud Attack C).',
            '💥 **The oil depot (E7-F7) blows up as a chain:** destroy an oil tank, the refinery or the tanker '
            'truck there and the rest explode within 1-7 seconds; the script then hits the "Fire Destruction '
            'Area" (E6-F7, script group "Fire Blocks Path 3") with 5000 damage, meant to burn whatever stands on '
            "wave 3's road to F6. It works once: time it on a wave 3 group and keep your own units out (scripts "
            'Blow up the Oil Factory, Blow up Oil Tank 1-6, Blow up Oil Tanker, Explosion 1-8, Fire Destruction).',
            '🚌 **A lone Scud Launcher waits at C8 from the start** (script name "Wave 2 Battle Bus"): at about '
            "7:35 wave 2's infantry group with Jarmen Kell is told to board it, and then the launcher itself "
            "drives wave 2's road to F3. If it gets there you lose, so kill it early. At 7:10 the game also warns"
            ' that Jarmen Kell rides in one of the waves (scripts Wave 2 Team 2, Wave 2 Team 2a, Wave 2 Start, '
            'Wave 2a Start).',
            '💰 **Difficulty:** you get $25,000 on Easy, $18,000 on Normal, $10,000 on Hard. Easy and Normal also '
            'get Cluster Mines and see the seven Tech Artillery Platforms (B4, B7, C7, D3, E5, E6, E8) from the '
            'start; capturing one reveals a wide circle around it on every level. Hard swaps several groups for '
            'fast Combat and Rocket Bikes, the likeliest leakers; Easy groups are smaller (scripts Beginning '
            'Money & Start Radar (e)/(n)/(h), JDG_Easy_Give_MineDrop, Reveal Artillery Positions, Artillery '
            'Reveal 1-7, Wave 1b Start (h), Wave 3a Start(h), Wave 5a Start(h)).',
            '🔧 **The tech limits mostly miss you:** the script takes the Nuke Silo button off your Tank Dozer, '
            'but its other limits (War Factory, Speaker Tower, Black Lotus, Propaganda Center upgrades) are set '
            'on the plain China Dozer, Barracks and Propaganda Center, not your Tank_ ones, so they most likely '
            'do not apply. Your Power Plant gets Uranium Shells and Nuclear Tanks buttons. The free starting '
            'upgrades (Neutron Shells, Chain Guns, Helix armor, infantry capture) use the plain China button '
            'names, so they may not take on your Tank General army: check before counting on capture (scripts '
            'Limit Tech, Upgrade Nuke Launcher to Neutron Shells, Upgrade infantry to have capture).',
        ],
        "areas": [Area('Path 1 Escape Area', 'LOSE: escape, waves 1+6', 'lose'),
                  Area('Path 2, 4 & 5 Escape Area', 'LOSE: escape, waves 2,4,5', 'lose'),
                  Area('Path 3 Escape Area', 'LOSE: escape, wave 3', 'lose')],
    },
    "China12": {
        "lines": [
            '🎯 **Goal: wipe out both bases.** You win only when the GLA base (south-west, inside A5-E8) and the '
            'US base (north-west, inside A1-C4) both count as dead; then the ending film plays and you win. GLA: '
            'no Arms Dealer, Barracks, Black Market, Command Center, Palace, Scud Storm or Supply Stash left. US:'
            ' no Airfield, Command Center (A3), Supply Drop Zone, Particle Cannon (A1), Power Plant, Strategy '
            'Center or Supply Center, and all three Barracks and three War Factories gone. Capturing a US '
            'building counts like destroying it (your Red Guard get the capture upgrade at the start), and each '
            'kind only has to be cleared once: one rebuilt later does not undo it (scripts CINE_ENDSetup, '
            'FLAG_GLA_Base_Destroyed, FLAG_US_Base_Destroyed, GLABase_*_LOST, USABase_*_LOST, '
            'Player_Captured_US_*, EXPO_GivePlayerRadar C).',
            '⚠️ **Lose check:** the mission is lost only when everything you own is destroyed; there is no hero '
            'or building you must keep alive (scripts LoseCondition, INIT_GLA_Base_Alive).',
            '🧱 **The decoy GLA base must die too, and Jarmen Kell guards it:** the GLA check also needs the fake '
            'Arms Dealer, Barracks, Black Market, Command Center and Supply Stash gone; they stand in the '
            'south-east, on your side of the map (around H8, area F6-H8). The fake Command Center is '
            'booby-trapped, and so is the Repair Bay at E3: expect a blast if you capture or enter them. On '
            'Normal/Hard, as soon as one of your units enters F6-H8 the map around G7 opens and 10 s later Jarmen'
            ' Kell starts hunting your vehicles with his crew-killing snipe (on Easy he is deleted). The hint '
            'shown then is about the 37 crewless US vehicles on the map (Paladins, Tomahawks, Microwave tanks, '
            'Avengers, Crusaders, Humvees) that your infantry can climb into (scripts GLABase_*_LOST, '
            'BoobyTrap_CommandCenter, BoobyTrap_RepairBay, INTRO_JarmenKell_TimerExpired, '
            'FakeBase_JarmenKell_Script, EASY_DeleteJarmenKell, HINT_CaptureNeutralVehicles_TimerExpired, '
            'Make_Sniped_US_Vehicles).',
            '⚡ **Particle Cannon (A1) on a clock:** 15 min (Easy) / 5 min (Normal) / 2 min (Hard) after you get '
            'control, a 3-minute countdown appears on screen and the US sees the whole map; the first shot comes '
            'at about 18 / 8 / 5 min, aimed where your stuff is worth the most, and it fires again every time it '
            'is ready until you kill it (scripts ENEMYUSA_TurnOff_PCannon_Timers, '
            'EXPO_ReturnControl_TimerExpired, INTRO_ParticleCannons_TimerExpired_EASY/_MED/_HARD, '
            'INTRO_ParticleCannon_FIRE).',
            '🚀 **What lets the GLA build again (Scud Storm):** at the start the GLA may not build. When any unit '
            'of yours steps onto the bridge zones at E7-E8 or C5-C6, it may build again 20 s later (Easy: 10 '
            'min); killing the US Particle Cannon or the last US Airfield allows it at once. The script group is '
            'named after its Scud Storm, which the script fires at your most valuable spot whenever it is ready. '
            'And once the GLA base is dead, the US drops a MOAB on your most valuable spot whenever one is ready,'
            ' checked again every 100-300 s (Normal/Hard) (scripts INIT_GLA_Base_Alive, '
            'PLAYER_HasCrossedBridge_EnableSCUD(_Easy), ENEMYGLA_ScudStorm_ENABLE_TimerExpired, '
            'ENEMYGLA_ScudStorm_FIRE, USABase_AirFields_LOST, USABase_ParticleCannons_LOST, Use MOAB).',
            '🌊 **Attack waves on a stop-go timer:** the US starts building attack teams 2 min after you get '
            'control, the GLA at 3 min (each side has 50 million cash, so they never run dry). Then one shared '
            "timer switches both sides' unit building on and off: Easy 3 min on, then 30 s on every 5½ min; "
            'Normal 1 min on / 3 min off / 1 min on / 5 min off; Hard 30 s on, then 2 min off / 2 min on / 2 min '
            'off / 1 min on, over and over. Each team walks a set road toward your base (G2-G3, H4) and then '
            'hunts you (scripts USA_StartBuilding_TimerExpired, GLA_StartBuildingVehilce01_TimerExpired, '
            'Stop_Building_* / Start_Building_*, GLA_*_Script, USA_*_Script, INIT_USA_Funds, INIT_GLA_Funds).',
            '🛡️ **Guards appear right after the intro:** GLA guard teams at B6, C6, D7 plus a tunnel guard team '
            '(Quad Cannons, Marauders, a Scud) at A6; US guard teams at B4, C2, A2; six Scud launchers in the US '
            "base (A2, B1, B2, B4, C1). The GLA's own Scuds and the US-base Scuds are set to Anthrax warheads. On"
            ' Normal/Hard the guard towers at C1, C2 and C3 are also filled with nine stealth GLA infantry each '
            '(with a Sniper or Jarmen Kell) (scripts GLABASE_Spawn_Guards, GLA_TunnelGuarders_Spawn, '
            'SPAWN_USBase_GuardTeams01/02, US_Spawn_Scuds, USBase_Scuds_Script, ENEMYGLA_ScudGuarders_Script, '
            'US_GuardTower0*_Team_Script).',
            '🤖 **Many punishments most likely never come:** the script\'s list of "your units" holds plain China '
            'ones (ChinaTankBattleMaster, ChinaTankOverlord, ChinaVehicleDozer, ...), not your Tank_ ones, and '
            'the nuke checks count the plain China Nuke Silo (ChinaNuclearMissileLauncher). So these most likely '
            'never fire: the US Leaflet + Spectre / A10 / MOAB strikes on units standing in the choke zones '
            '(Normal/Hard), both bases\' "base breached" rally, the US Hold the Line plan, the GLA nuke-hunter '
            'bikes, Sneak Attack, Rebel Ambush and the "approaching the base" voice hints (scripts '
            'PLAYER_Define_Trap_Units, Check_For_Player_ChokeZONE*, Attack_ChokeZone*_NOW, '
            'GLA_Base_Breached_True, US_Base_Breached_True, Strat_Goto_HoldTheLine_TimerExpired, '
            'GLA_NukeKiller_Team_ConditionTrue, Use Sneak Attack, Use_Rebel_Ambush, PLAYER_Approching_*).',
            '💰 **Difficulty and money:** on Easy you keep bonus forces (four Emperor tanks, two ECM tanks, two '
            'Helix, three supply trucks, a Propaganda Center, an Airfield with four MiGs at G1 and an oil derrick'
            ' at H1), your cash is set to 30,000 and the 23 hidden demo traps are removed. Normal deletes the '
            'bonus and sets 15,000; Hard deletes it and gives no top-up beyond 3,600 at the start (scripts '
            'Remove_Easy_Bonus_Units, Easy_Cash, Med_Cash, Remove_DemoTraps_EASY, EXPO_GivePlayerRadar C).',
        ],
        "areas": [Area('FakeBase_JarmenKell_Area', 'Jarmen Kell + decoys', 'alarm'),
                  Area('ChokeZone_07', 'Bridge: GLA rebuilds', 'alarm'),
                  Area('ChokeZone_02', 'Bridge: GLA rebuilds', 'alarm')],
    },
}

# Generals Challenge (keyed by map folder): from the 2026-11-18 script read (docs/challenge-maps-analysis.md), the
# Private Tweaks add-on's own changes (docs/private-tweaks-install.md), the user's own report on Thrax, and checks of
# the maps on 2026-12-04 (build lists, named objects, trigger areas).
_TWEAKS = ("🕊️ **With your Private Tweaks add-on:** you start with $50,000, the enemy with $30,000 and no refills, and "
           "nobody fights for the first 20 minutes (he builds his base, no army). His attack clocks start at 20:00, "
           "so add 20 minutes to the times below; superweapons first strike about 48-52 minutes in, each with a "
           "30-second warning and a red ring (Private Tweaks).")
_SCRIPT = "script read 2026-11-18"
NOTES.update({
    "GC_ChemGeneral": {"lines": [
        _TWEAKS,
        f"⏱️ **First attack (script times):** about 1 minute in on Hard, 3 on Normal, 12 on Easy; Hard sends "
        f"Scourges from the first wave ({_SCRIPT}).",
        "🧭 **Where from:** north first, then north-west, then east (your own report). North brings the worst, the "
        "Hand of Nurgle, a missile launcher that outranges most defenses (shoot its missiles down or hunt it); the "
        "north-west Kirov comes only if you own a superweapon; east is the easy army (Defense Checklist).",
        "☣️ **His superweapons are built later, not standing at the start:** a Toxin Scud Storm at E2 and a Karl "
        "Gerät at G1 wait in his build list (map build list).",
        "📖 More: [[Dr. Thrax - what sets off his attacks]]. Your Defense Checklist (Objectives window) runs on this "
        "map.",
    ], "areas": []},
    "GC_NukeGeneral": {"lines": [
        _TWEAKS,
        f"☢️ **Six neutron missile silos:** E2, B2, C2, G3 (two) and G1. By the script the first fires about 6 "
        f"minutes in at the north side of your base, then every ~6 minutes; the others come online every ~3 minutes "
        f"after that, aimed at the west choke, the east choke, the mountain and the south village. A captured silo "
        f"is blown up by the script ({_SCRIPT}; silo spots from the map).",
        f"⏱️ **Attacks (script times):** infantry at 2 minutes, tanks and strong infantry at 3; Normal and Hard add "
        f"air, Overlords and Nuke Launchers at 7; Hard adds Gattlings and a Nuke Launcher siege at 10. Have anti-tank "
        f"ready by 3 and anti-air by 7 ({_SCRIPT}).",
        f"🎯 **Siege teams outrange most defenses** (a Nuke Launcher with heavy artillery or a Nuke Cannon): hunt "
        f"them before they set up ({_SCRIPT}).",
    ], "areas": []},
    "GC_DemolitionGeneral": {"lines": [
        _TWEAKS,
        f"🌊 **Waves come one at a time:** wave 2 starts only after wave 1 is dead, and so on up to wave 7, so you "
        f"set the pace: do not wipe a wave until you are ready for the next. Hard adds extra attacks on a clock of "
        f"their own ({_SCRIPT}).",
        f"👥 **Two GLA bases and a mostly infantry army:** up to 96-132 Tunnel Defenders, lots of Rebels, Quad "
        f"Cannons and Scorpions. Bring anti-infantry and splash damage ({_SCRIPT}).",
        f"💣 **Traps everywhere** (see Hidden Traps). Normal and Hard raise his demo-trap para-bombing and "
        f"terrorist ambushes; mortar strikes come every 4-5 minutes ({_SCRIPT}).",
        "☢️ **Superweapons are built later:** a Scud Storm at G7 and a Karl Gerät at H6 (map build list). His "
        "dirty nuke can never fire, nothing on the map carries it (Private Tweaks). With the add-on his production "
        "stays off past 20:00 until his own clock turns it on (Private Tweaks).",
    ], "areas": []},
    "GC_TankGeneral": {"lines": [
        _TWEAKS,
        f"🛢️ **His money is not endless** (no refill script, a one-time top-up when he runs low; $30,000 with the "
        f"add-on): killing his supply line starves him ({_SCRIPT}).",
        f"🚜 **Hard is a tank flood:** he may build 27 / 77 / 127 attack teams (Easy / Normal / Hard); on Hard that "
        f"is about 69 Battle Masters, 63 Gattlings and 39 MiGs in total. Mass anti-tank ({_SCRIPT}).",
        "☢️ **Nuke silo at H2 from the start:** it starts charging when you own a superweapon or park $15,000 of "
        "units near his base; with the add-on not before 20:00 (Private Tweaks).",
        f"⚡ Normal and Hard give him EMP Pulse and stronger artillery and repair, plus neutron shells, chain guns "
        f"and nationalism ({_SCRIPT}). His cluster mines and carpet bomb can never fire (Private Tweaks).",
    ], "areas": []},
    "GC_Stealth": {"lines": [
        _TWEAKS,
        "🏠 **Normal and Hard: your own base calls his first waves.** The first comes as soon as your inner base "
        "(red outline around your start) holds $5,000 of stuff, the second when it holds 2 power plants; otherwise "
        "each still comes later on his escalation clock (scripts _FIRST_WAVE_N, _SECOND_WAVE_N).",
        f"☣️ **Superweapons (script times):** Anthrax bomb at 25 / 10 / 8 minutes and the Scud Storm at A3 at 30 / "
        f"12 / 10 minutes (Easy / Normal / Hard). Kill the Scud Storm early ({_SCRIPT}).",
        f"🚗 **Hard:** Hijackers come when you have 4 or more heavy tanks in the main fight area, so keep tanks "
        f"escorted by infantry; lots of Leech tanks; extra late waves ({_SCRIPT}).",
        f"🥷 **Two GLA bases, sneaky powers:** GPS scrambler, sneak attacks, barrel bombing every ~6-7 minutes and "
        f"skydivers every ~5 minutes on every difficulty ({_SCRIPT}).",
    ], "areas": [Area("PlayerBase-InnerPerimeter", "Your inner base: $5k = waves", "alarm")]},
    "GC_LaserGeneral": {"lines": [
        _TWEAKS,
        f"🔆 **Three particle cannons** at D4, D3 and E4 (PCannon_1-3). By the script Easy's first fires at 60 "
        f"minutes, Normal and Hard about 12, then every ~12; a destroyed one stops for good. Targets in order: your "
        f"superweapon, places with $1,000+ of your stuff, your tanks (if 2 or more), defenses, airfield, factories, "
        f"command center ({_SCRIPT}).",
        f"🛡️ **His units shoot down your missiles** (laser point defense from the start): prefer guns and artillery "
        f"({_SCRIPT}).",
        f"✈️ **Only 3 attack teams, the same on every difficulty:** 2 air teams (Auroras, Raptors, drones) and a Big "
        f"Laser Tank team that comes only when YOU build a superweapon. They rebuild 20 s after dying (5 minutes on "
        f"Easy), and if his power goes out every team hunts you ({_SCRIPT}).",
        "🗼 **Turrets everywhere:** his 10 turret sides hold most of his defenses and keep the truce too. With the "
        "add-on his Rail Artillery has to come within about 350 to hit your buildings (Private Tweaks).",
    ], "areas": []},
    "GC_SuperWeaponsGeneral": {"lines": [
        _TWEAKS,
        f"⚡ **Her powers are the danger and grow with difficulty** (script times, Easy / Normal / Hard): A-10 "
        f"strike none / 2 / 7.5 minutes, Daisy Cutter 30 / 15 / 7.5, Spectre none / 10 / 13.7, particle cannon 12 "
        f"on all. On Normal an air strike comes almost at once: spread your first buildings ({_SCRIPT}). Her MOAB "
        f"and cruise missile can never fire (Private Tweaks).",
        "🔆 **Particle cannons** at G8, H3 and F1 (map).",
        f"🪖 **Her army is about the same on every difficulty:** CIA officers, Crusaders, Comanches, Marines; on Easy "
        f"the Comanche team comes only after you build a Tech Center ({_SCRIPT}).",
    ], "areas": []},
    "GC_AirGeneral": {"lines": [
        _TWEAKS,
        f"📶 **He reacts to you:** his alert level starts at 5, drops to 4 when you destroy his teams and to 1 when "
        f"units of yours worth $1,600+ get inside his inner base (on Easy it resets when you leave). Build up "
        f"quietly, then hit hard and fast; poking him slowly only raises his guard ({_SCRIPT}).",
        f"💵 **His 5 Supply Drop Zones are his income** (E1, F2, E3, G3, H3): each pays him every 25 s ($500 with "
        f"the add-on). Destroy them to cut his money ({_SCRIPT}; spots from the map).",
        f"🛩️ **Normal and Hard:** huge Ranger and Missile Defender pools (about 130 / 90), Comanches and gattling "
        f"drones. Hard: extra cash as his alert drops, and stealth fighters if you own aircraft ({_SCRIPT}).",
        "🔆 **Hard:** he builds a Particle Cannon with his Sky Crane around minute 30 (Private Tweaks).",
    ], "areas": []},
    "GC_ChinaBoss": {"lines": [
        _TWEAKS,
        f"⏩ **Hard escalates 3 times as fast:** his attack clock ticks every 60 / 40 / 20 seconds (Easy / Normal / "
        f"Hard) ({_SCRIPT}).",
        f"🏯 **Two superweapons at C1** (Chaos calls them Temple of Gaia), plus temple strikes every 6-7 minutes, "
        f"Phoenix bombers, artillery and napalm on every difficulty ({_SCRIPT}; spots from the map).",
        f"🧨 **Normal and Hard:** Hammer Cannon, Grinder mines, elite artillery, Ravager armor and Stingray "
        f"missiles; Hard adds napalm level 3 and the MOAB. His ledge artillery (Grinder, Hammer and Buritano "
        f"cannons) sets up at B7, right next to your start ({_SCRIPT}; waypoint Ledge Artillery Setup Point).",
        f"🚜 **Own 8 tanks and a Battle Master counter-team comes** ({_SCRIPT}). On Hard his production used to "
        f"switch off for good once you own a Strategy Center, Propaganda Center or Palace; the add-on pauses that "
        f"switch until 20:00 (Private Tweaks).",
    ], "areas": []},
})


# The China index's At a Glance table, shortened from the lines above.
GLANCE = {
    "China01": Glance("Destroy the Nuclear Bunker at F2; the rest of the GLA can live", (
        "The first time you enter B4-C5, two car bombs rush your bunkers at B5 and C5.",
        "Step into the bridge zone (C6-D7) and 5 free Battle Masters appear at C7.",
        "No timers and no repeating waves: every attack is set off by where you walk.")),
    "China02": Glance("Destroy the Convention Center and the two parking garages (F4, G4)", (
        "While the Convention Center stands, dead guard squads come back 20-60 s later; hurting it sends more "
        "Rebels.",
        "Hurting a garage sends suicide cars.",
        "Walking into the north (B1-F3) wakes the Toxin Tractors at the Arms Dealer (D1).")),
    "China03": Glance("Destroy every GLA production building, plus Stinger Site 3 at F7", (
        "Once the Three Gorges Dam (E3) drops below a quarter health, a cutscene floods the valley; when the water "
        "drains, the big counter-attacks come.",
        "Shooting Stinger Site 3 brings every GLA garrison out to hunt you.",
        "The GLA starts with $100,000; a free extra Dozer waits at B2.")),
    "China04": Glance("Destroy Stinger Site 04 at H2", (
        "Sites 01, 02, 02A and 03 are optional, but each drops free Red Guards and Tank Hunters when it falls.",
        "Capturing the GLA-held War Factory at A5 pays $5,000 plus 6 Red Guards, 4 Tank Hunters and a Hacker (and "
        "wakes the GLA).",
        "Kill the sites in order (E7, G5, E4) or a dead Black Lotus may not come back.")),
    "China05": Glance("Destroy (or capture) 11 buildings in four camps", (
        "Trap clearing runs only on Hard, so Easy and Normal may have up to three Demo Traps per spot.",
        "The Carpet Bomb is ready at once; most likely fire it from the power shortcut bar.",
        "Standing in the north-west corner (A1-D4) brings Terrorists every 30 s.")),
    "China06": Glance("Walk your Black Lotus onto the west end of the train bridge (D1)", (
        "Clear the Stinger Sites at D1-D2 first, and keep the Black Lotus alive: losing her most likely ends the "
        "mission.",
        "While any unit of yours is in A1-D3, every GLA patrol hunts you.",
        "Each train that stops at H5 drops a GLA team 8 s later.")),
    "China07": Glance("Destroy every production building of all three GLA bases, plus the Scud Storm at E1", (
        "The Scud Storm fires only while you hold more than $5,000; the first strike comes about 20 minutes in.",
        "Going north of row 4 wakes the Main Base (with $250,000) early.",
        "Jarmen Kell hides in the city at D4 and snipes your vehicles.")),
    "China08": Glance("Destroy every GLA building that makes units (base at C2-F2)", (
        "Attack teams start at minute 3 (Easy: 5) and get bigger at 12 and 20 minutes.",
        "After the intro Jarmen Kell (not your enemy) empties 2 Quad Cannons and 2 Scorpions at H7; the US War "
        "Factory, Power Plant (E8) and Barracks (F8) work once you capture them.",
        "Hard keeps Demo Traps right by your start (B6, C7, D8).")),
    "China09": Glance("Destroy the Command Centers, Barracks, Arms Dealers and Supply Stashes of all four GLA bases", (
        "If the Reactor or either Storage Bunker (E5, F5) is destroyed, you lose.",
        "Hold out 12 minutes: Helixes bring 4 Battlemasters, 5 Tank Hunters and a dozer.",
        "Beat the GLA squad at a Spy Post (A5, H6, A8) and the post most likely becomes yours, with the Carpet "
        "Bomb.")),
    "China10": Glance("Topple all six GLA victory statues (five in town, one at E1)", (
        "The opinion meter runs dry in about 13 minutes with no statue down; each statue buys time.",
        "7 camouflaged Stinger Sites line the roads into town: bring a Listening Outpost.",
        "Topple E1 before the last town statue to skip the 5-minute all-out hunt.")),
    "China11": Glance("Stop six GLA convoys; you win after wave 6", (
        "One GLA unit reaching an escape zone (red fill) loses the mission.",
        "The waves run on a fixed clock: the first at 1:50, the last at 23:40.",
        "Scud Storms hit D6-E7 at 15:00; kill the Scud Launcher waiting at C8 early.")),
    "China12": Glance("Wipe out the GLA base (south-west, plus its decoy near H8) and the US base (north-west)", (
        "The Particle Cannon (A1) first fires at about 18 / 8 / 5 minutes (Easy / Normal / Hard).",
        "37 crewless US vehicles wait for your infantry to climb in.",
        "Stepping onto the bridges (E7-E8, C5-C6) lets the GLA build again 20 s later.")),
}


# udr's China Chaos Artillery campaign (keyed by note title), read 2026-12-05 from each main map's script by
# reader agents with exact evidence, the key claims (goal, lose check, biggest dangers, which team each build
# check makes) checked by Claude against the dumps; China 01 from the spec's read. Versions: hand lines per
# version map, by its label in build_scout_report.ARTILLERY.
NOTES.update({
    "China 01 Artillery": {
        "lines": [
            '🎯 **Goal:** destroy the GLA Nuclear Bunker at F2 (the script calls it BigNuke), or own it. The rest '
            'of the GLA does not have to die (script WinCondition).',
            '⚠️ **Lose check:** you lose only when everything you own is gone. The check also counts plain China '
            'tanks and soldiers you never own, so those parts are always true (script LoseCondition).',
            '💥 **The big red button:** the first time you attack the Nuclear Bunker, an air raid siren sounds, '
            'the GLA Command Center (E3) fires Rebel Ambush, Anthrax Bomb, Skydivers and Sneak Attack at A4, '
            'right next to your Command Center (about 85 away), and every GLA unit hunts you. Be ready at home '
            'before you shoot the bunker (script big red button).',
            '💰 **The GLA is rich and strong from the start, on every difficulty:** it gets $75,000, Rank 10, '
            'Technical Training, Cash Bounty 3, Marauder and Scud Launcher, its Black Market (H1) buys sniper '
            'rifles, AP bullets, AP rockets, camouflage, buggy ammo, extra salvage, junk repair and worker shoes,'
            ' its Palace (H1) buys Fortified Structures, Anthrax Beta, Arm the Mob and Toxin Shells, and the '
            'whole team gets camo netting (script add power ups).',
            '🎖️ **New GLA units are born Heroic:** the map.ini makes about 40 GLA kinds (Scud Launcher, Marauder,'
            ' Quad Cannon, Toxin Tractor, Rebels, airships...) born Heroic when their owner has Technical '
            'Training, and the GLA gets it at the start. Units already standing on the map at the start are most '
            'likely not Heroic (script add power ups; map.ini).',
            '🏗️ **Your own buildings start the waves:** when you build a Nuclear Missile Launcher, or a '
            'Propaganda Center and an Internet Center, the GLA starts building its base and units and sends three'
            ' teams that hunt you, one of each alive at a time, built again when they die: a tank team (2 '
            "Marauders, 2 Quad Cannons, Rocket Buggy, Toxin Tractor and the map's only Scud Launcher, range 550),"
            ' an infantry team and an air team (4 airships). Without those buildings these waves never come '
            '(scripts build up, !player built shit trigger, !fuck em !).',
            '💣 **Car bombs at your door:** the first time your units enter B4-C5 (right at your base), GLA car '
            'bombs rush your two bunkers; a bunker and the troops inside blow up the moment the GLA hits it '
            '(scripts BunkerAttackStart, BlowUpBunker1, BlowUpBunker2).',
            '🎁 **Free tanks:** the first time you enter the bridge zone (C6-D7), 5 Battle Masters of your own '
            'appear at C7. Two hidden groups flash and become yours when your units find them (scripts '
            'ExtraTanksStart, ExtraTanks2Found, ExtraTanks3Found).',
            '🛡️ **The GLA base is a fortress:** 35 Flak Stations (anti-air), 11 anti-tank sites, 7 mortar sites, '
            '12 demo traps, 10 Mega Marauders, 7 airships, 13 Angry Mobs and 4 Jarmen Kell are placed at the '
            'start, plus a Command Center, Palace, Barracks, 2 Arms Dealers, Black Market and 3 Airpads (places).',
            '💵 **Your money and tech:** you get $20,000 on Easy and $15,000 on Normal, about a second after the '
            'intro; on Hard no script sets it, so you keep the money the game starts you with, most likely '
            '$10,000 (Chaos\'s default). "Fully Unlocked": the script that would lock your tech never runs,'
            ' so you can build everything, including the buildings that start the waves (scripts EasySetup, '
            'MediumSetup, TechSetup).',
        ],
        "areas": [Area('CarBomb_TriggerArea', 'Car bombs launch', 'alarm'),
                  Area('BridgeAttackArea', 'Bridge: 5 free tanks', 'alarm')],
        "targets": [Target('BigNuke', 'WIN: Nuclear Bunker', 'win')],
        "versions": {'Soft (our copy)': [
            '🕊️ **Soft (our copy, made with build_artillery01_soft.py on your ask):** the big red button and the '
            '"build up" script are switched off, and the wave check runs on no difficulty, so the three GLA wave '
            'teams are never built and the GLA base never starts building. The tank team has no Scud Launcher. '
            'Everything else (the money, ranks, upgrades, Heroic units and the fortress) is as udr made it '
            '(scripts big red button, build up, !player built shit trigger).',
        ]},
        "beat": [
            '**Opening.** You start with a ready base: a Command Center at A4, a Supply Center at B5, a War Factory, '
            'a Barracks, 8 Coal Power Plants, 2 Sentinel Cannons, 3 Dragon Tanks and 34 MG Red Guards. About a '
            'second after the intro the game sets your money to $20,000 on Easy or $15,000 on Normal; on Hard no '
            'script sets it, so you keep the money the game starts you with, most likely $10,000 (the default '
            'start money in Chaos v49). Nothing is locked here. First get a Supply Helicopter working the Supply '
            'Dock at B6, '
            'then put a **Hellstorm Cannon** (range 500, it needs only the Coal Power Plant and War Factory you '
            'have) on the east side near C5. There is no time limit: you lose only when everything you own is gone '
            '(scripts EasySetup, MediumSetup, TechSetup and LoseCondition; places; roster; Worth Taking).',
            '**Car bombs at your door.** The first time your units move inside B4-C5, two Scrap Cars drive at your '
            'two Bunkers at B5 and C5, and a Bunker blows up with everyone inside the moment the GLA hits it. So '
            '**never put troops in those two Bunkers**, and shoot the Scrap Cars early with the Dragon Tanks and '
            'Sentinel Cannons. As soon as one Scrap Car is dead, a second group comes from D6 and hunts you: on Hard '
            '2 Scrap Cars, 2 ALLAHU ACKBAR, 4 Rebels and 2 Technicals; on Normal 2 Rebels and 2 Technicals; on Easy '
            'nothing. Keep the Dragon Tanks near C5 for it (scripts BunkerAttackStart, BlowUpBunker1, BlowUpBunker2, '
            'BaseAttack1_RealAttack, EasySetup and MediumSetup; team NewBaseAttack1; places).',
            '**The one big rule: what starts the waves.** The GLA builds no attack waves until you have built a '
            '**Temple Of Gaia**, or a Weapon Research Plant and an **Internet Cafe**. The game checks this every 45 '
            'seconds, on every difficulty. Then the GLA starts building its base and three teams that hunt you, one '
            'of each alive at a time and built again when it dies: a tank team with the SCUD Launcher (range 550, '
            'farther than your Hellstorm Cannon), an infantry team and an air team of 4 Balloooooon. They are born '
            'Heroic and the GLA has $75,000 to pay for them. A Weapon Research Plant alone is safe, and you need it '
            'for the Gun Battery, Burrito, Wurfrahmen 40 and Hammer Cannon. Never build the Internet Cafe or the '
            'Temple Of Gaia on this map (scripts build up, !player built shit trigger, !fuck em ! and add power ups; '
            'teams !tank team, !inf team and !air team; map.ini; roster).',
            '**Money.** Work the Supply Dock at B6 first; it is right next to your Supply Center. Later take the Oil '
            'Derrick at B2 (careful: the 2 Heavy Mortars of group 4 at C2 reach 490), the Oil Derrick at F5 and the '
            'Oil Refinery at H8. Nothing locks Cash Hack: at rank 3 you can steal from the GLA, which starts with '
            '$75,000. The GLA has **Cash Bounty 3**: it gets money for everything of yours it kills, so do not throw '
            'away units or cheap defenses (scripts add power ups and TechSetup; group 4 at C2; Worth Taking; roster).',
            '**Free tanks, then the near groups.** When your units enter the bridge zone C6-D7, **5 Ravage** tanks '
            'of your own appear at C7; the same step sends a small GLA team from D6 (Hard 2 Rebels and 2 Technicals, '
            'Normal 1 Technical, Easy none). Two Anvils appear at A8 and B8 after the intro and become yours when '
            'your units find them, and a hidden group most likely joins you the same way. With them and your Dragon '
            'Tanks, clear group 1 at C6, group 6 at C7 and groups 2 and 5 at D6; the Dragon Tank is your best answer '
            'to Rebels and Technicals (scripts ExtraTanksStart, BridgeTeam_Start, ExtraTanks2Found and '
            'ExtraTanks3Found; groups 1, 2, 5 and 6; places; Your Answers).',
            '**Build up before you push.** At home: Hellstorm Cannons (range 500) and **Gun Batteries** (air only, '
            '420; they need the Weapon Research Plant) against the 7 Assault Airships. For the attack: Wurfrahmen 40 '
            "or Burrito (range 500) shoot farther than the GLA's longest gun, the Heavy Mortar (490). At rank 3 buy "
            'the Hammer Cannon science: the **Hammer Cannon** reaches 750, farther than every GLA defense here '
            '(roster; catalog; Enemy at the Start; Your Answers).',
            '**The way to the bunker.** Go north-east by C2 and then E2. That way meets the weakest groups first: '
            'group 3 (angry mobs and a hidden Jarmen Kell) and group 4 (2 Heavy Mortars), both at C2; shell group 4 '
            'from 500. **12 hidden Demo Traps** lie at C2, C3, D2, D3 and D4, so let your long guns lead. Then break '
            'group 8 at E2 (Heavy Mortar, 3 Mega Marauders, an Assault Airship) from range. Stay away from E3 and '
            'F3: groups 7 and 9 are the strongest on the map (groups 3, 4, 7, 8 and 9; Hidden Traps).',
            '**The big red button and the win.** You win only by destroying the **Nuclear Bunker at F2**; the '
            'map.ini makes it impossible to capture. The first time anything of yours hits it, the GLA Command '
            'Center at E3 fires Rebel Ambush, Anthrax Bomb, Skydivers and Sneak Attack at A4, next to your Command '
            'Center, and every GLA unit hunts you. Before the first shot: Gun Batteries and Hellstorm Cannons ready '
            'at home and your Dragon Tanks next to the Command Center. Killing the GLA Command Center at E3 first '
            'most likely stops the four strikes, but the hunt still comes. Shoot the bunker from as far as you can '
            '(Hammer Cannon) and do not stop until it falls (scripts big red button and WinCondition; waypoint !fuck '
            'you vrig; map.ini; group 7 at E3; group 10 at F2).',
        ],
    },
    "China 02 Artillery": {
        "lines": [
            '🎯 **Goal:** destroy the Convention Center (G4), both parking garages (F4 and G4), and also every '
            'Arms Dealer and every Mega Marauder of the Terror Cell (it starts with 4 Arms Dealers, two of them '
            "named at H3 and G5, and 3 Mega Marauders). The Toxin base's Arms Dealer at D1 belongs to another "
            'side and does not count (script Win_Condition (Destroyed)).',
            '⚠️ **Lose check:** you lose only when everything you own is destroyed (script ON_Loss Condition).',
            '💰 **Big enemy gifts at the start:** the Terror Cell and the Toxin base each get $100,000, the Terror'
            ' Cell gets rank 10 and the Marauder, Scud, Anthrax Gamma and Cash Bounty 3 sciences, and the palace,'
            ' black market and arms dealer buy many upgrades (toxin shells, AP bullets, AP rockets, camouflage, '
            'fortified buildings and more). Same on every difficulty (script Get money for all).',
            '🎖️ **New enemy units are born Heroic:** every GLA side gets Technical Training, and the map.ini '
            'makes new Rebels, Terrorists, Technicals, Quad Cannons, Toxin Trucks, Scorpions, Marauders, Scuds, '
            'Rocket Buggies, Tunnel Defenders and Balloons born Heroic when their owner has it (script Get money '
            'for all; map.ini).',
            '💥 **Big hunting attack after 5.5 and 7 minutes:** a heavy group (4 Scorpions, 4 Marauders, 4 Quad '
            'Cannons, 2 Rocket Buggies, 1 Scud, 2 Tunnel Defenders, 2 Rebels) is most likely built after 330 '
            'seconds and 4 Balloons after 420 seconds (and again each time they die, one group at a time); they '
            'come sooner if you build a Nuclear Missile Launcher or hit the Convention Center, and they hunt you '
            '(scripts Script 959, !Boom 1 condition build, !Boom 2 condition build, !Go hunt!).',
            '🏗️ **Your own buildings call the waves:** 3 minutes after the intro, building a Barracks starts '
            'Terrorist and Rebel waves from the Convention Center; a Supply Center adds one more, and holding more'
            ' than $999 (with both buildings) adds two more. A wave comes back 1 to 3 minutes after the last one '
            'died, until the '
            'Convention Center falls (scripts Terror_Con Center Startup, Terror_Build Conditions_Terrorist(1), '
            'Terror_Build Conditions_Terrorist(2), Terror_Build Conditions_Terrorist(3), Terror_Build '
            'Conditions_Ter(2)/Rebel(5), Terror_Terrorist(1)_OnDestroyed).',
            '🚗 **Car bombs come with your War Factory:** you start with one Battlemaster, so your first War '
            'Factory (after those 3 minutes) sends suicide cars from the left garage; more than 1, 2 or 3 '
            'Battlemasters or Dragon tanks add more car groups. Each garage stops sending cars when it is '
            'destroyed (scripts Terror_Build Conditions_Car Bomb(1), Terror_Build Conditions_SUV Bomb(1), '
            'Terror_Build Conditions_Car Bomb(2), Terror_Build Conditions_SUV Bomb(2), Terror_Car Bomb(1)_Spawn).',
            '☣️ **Toxin trucks and the Terror Cell base wake up:** Toxin trucks from D1 start hunting you when '
            'your units enter B1-F3, or 10 minutes after you build a Command Center, or when you have more than 1'
            ' Battlemaster or Dragon tank; they keep coming back while the Toxin Arms Dealer (D1) lives. 5 '
            'minutes later (or at once when your units enter the big area E1-H7) the Terror Cell is allowed to '
            'build (scripts Toxin_Begin Building if..., Toxin_Build Toxin Tractor (1), GLAMain_Set Startup Delay '
            'Timer, GLAMain_Perimeter Breached_Start Build, GLAMain_Base Startup).',
            '🛡️ **Hitting the targets calls defenders:** the first damage, 50% and 25% on the Convention Center '
            '(5000 health) each bring Rebel and Terrorist squads, and the garages send suicide cars. When the '
            'Convention Center dies its guards hunt you; when all Terror Cell build buildings are gone, every GLA'
            ' unit of all three sides hunts you (scripts Terror_Con Center_Attacked, Terror_Con Center_@ 50%, '
            'Terror_Con Center_@ 25%, Terror_Garage Left_Attacked, Terror_Rebel Left_ToHunt, GLAMain_Send All to '
            'Hunt).',
            '🚂 **Your help:** you start with $10,000. After your first base building, a train brings 6 Red '
            'Guards, 2 Flamethrowers and 2 Tank Hunters to the station (A2-B3) every 100 to 150 seconds, and the '
            "ferry at D6 becomes yours when your units go into C5-D6 (scripts Set User's Initial Cash , "
            'Enable_Trans Train_Timer, Trans Train_Timer, Trans Train_Player Units Spawn, Ferry1.0_Player Enters '
            'Area, Ferry1.1a_Give Ferry to Player).',
        ],
        "areas": [Area('Convention Center Area', 'Terror Cell wakes', 'alarm'),
                  Area('Toxin Tractor Build', 'Toxin trucks start', 'alarm')],
        "targets": [Target('Terror_Convention Center/Barracks', 'Convention Center', 'win'),
                    Target('Terror_Park Struct Left', 'Left garage', 'win'),
                    Target('Terror_Park Struct Right', 'Right garage', 'win'),
                    Target('TerrorArmsDealer', 'Arms Dealer', 'win')],
        "versions": {'Fully Unlocked EASY': [
            '💰 **Fully Unlocked EASY:** the only change is your start money: about one billion dollars instead of'
            ' $10,000. The enemy still gets the same $100,000, rank 10, sciences, upgrades and Heroic units, and '
            "all waves are the same (script Set User's Initial Cash ).",
        ]},
        "beat": [
            '**Opening.** You start at A5 with $10,000 (every difficulty), 2 Construction Dozers, 6 MG Red Guards, 4 '
            'Grenadier Tank Hunters and 1 Ravage, but **no Command Center**, so keep both Dozers safe. Nothing is '
            'locked. Build a Coal Power Plant, then a Supply Center next to the Supply Dock at A4, then a War '
            'Factory. Your first building also starts the train: 6 MG Red Guards, 2 Pyros and 2 Grenadier Tank '
            'Hunters come to the station (A2-B3) 100 to 150 seconds later and walk to B4, most likely again and '
            "again (scripts Set User's Initial Cash, Enable_Trans Train_Timer, Trans Train_Timer and Trans "
            "Train_Player Units Spawn; team Player's Reinforcement Horde; places; roster).",
            "**Hold B4 and C5.** The Terror Cell's attack roads end at B4, B3, C5 and A3, next to your base. Its "
            'small groups (Technicals, Rebels, ALLAHU ACKBAR, Quad Cannons and more) have a build check that is '
            'always true, so most likely they start early, one of each alive at a time, and come again after they '
            'die. Put **2 Hellstorm Cannons** (range 500) and a Sentinel Cannon (range 225) at B4 and C5. With the '
            'Coal Power Plant, Supply Center and War Factory that is $8,800 of your $10,000 (script GLAMain_Build '
            'Conditions_All Teams; teams GLAMain_Atk_Frontdoor and GLAMain_Atk_Sidedoor; roster).',
            '**Never build a Barracks** while the Convention Center (G4) stands. From 3 minutes after the intro, a '
            'Barracks starts waves of 4 ALLAHU ACKBAR and 4 Rebels from the Convention Center, each back 1 to 3 '
            'minutes after it dies; with a Supply Center one more wave starts, and with more than $999 two more. You '
            'do not need a Barracks: the Hellstorm Cannon, War Factory and Weapon Research Plant do not ask for it, '
            'and the train brings infantry (scripts ON_Terror_Con Center Delay, Terror_Con Center Startup, '
            'Terror_Build Conditions_Terrorist(1), Terror_Build Conditions_Terrorist(2) and Terror_Build '
            'Conditions_Terrorist(3); roster).',
            '**Car bombs, and no more tanks.** Your War Factory and your one Ravage already call 4 Scrap Cars from '
            'the left garage (F4), 90 to 180 seconds after the 3-minute mark, and again after each group dies; the '
            'Sentinel Cannon and your MG Red Guards stop them. **Do not build more Ravage or Dragon Tanks:** a '
            'second one adds a car group and wakes the Toxin trucks (step 6), a third and fourth add car groups from '
            'the right garage (G4). Build artillery instead (scripts Terror_Build Conditions_Car Bomb(1), '
            'Terror_Build Conditions_SUV Bomb(1), Terror_Build Conditions_Car Bomb(2), Terror_Build Conditions_SUV '
            'Bomb(2) and Toxin_Begin Building if...; catalog).',
            '**The big attack at 330 seconds** (counted from the mission start, the intro too): most likely the big '
            'hunting group comes, 4 Scorpions, 4 Marauder Tanks, 4 Quad Cannons, 2 Rocket Buggies, a SCUD Launcher, '
            'RPG Troopers and Rebels, all born Heroic. At 420 seconds 4 Balloooooon come with RPG Troopers inside. '
            'Each group is made again when it is all dead. Building a Temple Of Gaia or shooting the Convention '
            'Center calls both at once. Your Hellstorm Cannons (500) outrange everything in it except the **SCUD '
            'Launcher** (550): kill it first (scripts Script 959, !Boom 1 condition  build, !Boom 2 condition build, '
            '!Go hunt! and Get money for all; teams !team boom 1 and !team boom 2; map.ini; catalog).',
            '**Toxin trucks and the Command Center.** The Toxin base at D1 (group 3) wakes when your units go into '
            'B1-F3, when you have more than 1 Ravage or more than 1 Dragon Tank, or 600 seconds after you build a '
            'Command Center. Then Toxin Tractors and Toxin Rebels hunt you while the Toxin Arms Dealer (D1) lives. '
            'You need a Command Center for your general powers, so build it when B4 and C5 hold, then kill that Arms '
            'Dealer from range. **Hidden traps** wait at D2, E1, C1 and D1 (scripts Toxin_Begin Building if..., '
            'Timers_GLA Build Timers, Toxin_Build Toxin Tractor (1) and Toxin_Build Toxin Tractor (2); group 3 at '
            'D1; Hidden Traps).',
            '**Money.** No more money comes from the script. Use the Supply Dock at A4 first (the dock at A2 has 3 '
            'hidden traps in its cell). The Supply Piles at C5 and C6 are close, and driving into C5-D6 gives you '
            "the ferry at D6. With a Command Center, buy **Cash Hack** and use it on the Terror Cell's Supply Stash "
            'at G5: the Terror Cell got $100,000. The enemy has Cash Bounty 3, so every unit you lose pays it '
            "(scripts Set User's Initial Cash, Get money for all, Ferry1.0_Player Enters Area and Ferry1.1a_Give "
            'Ferry to Player; Worth Taking; Hidden Traps; roster).',
            '**Break the Terror Cell.** Build a Weapon Research Plant, buy the Hammer Cannon (range 750) and add '
            'Burritos or Immolator Cannons (500): they outrange the Heavy Mortars (490), Stinger Sites (225) and '
            'Mega Marauders (190). Work from near to far: group 1 at E4, group 4 at F3, group 6 at G5 (an Arms '
            'Dealer and the Supply Stash), then group 9 at H4 (3 Arms Dealers and the Airpad). **Keep one Barracks** '
            '(group 8 at G3) for the end: when every Terror Cell building that builds is gone, every unit of all '
            'three GLA sides hunts you (script GLAMain_Send All to Hunt; groups 1, 4, 6, 8 and 9; catalog; roster).',
            '**The finish.** You win when the Convention Center (G4), the left garage (F4), the right garage (G4), '
            'every Terror Cell Arms Dealer and every Mega Marauder are destroyed; the Toxin Arms Dealer does not '
            'count. Kill the garages first from range: each sends 4 Scrap Cars when hit and again at half and a '
            'quarter health. Hit the Convention Center **last**, from far: its first damage brings Rebels and ALLAHU '
            'ACKBAR on each side, again at half and a quarter, and when it falls its 4 guard groups hunt you. There '
            'is no time limit (scripts Win_Condition (Destroyed), Terror_Garage Left_Attacked, Terror_Garage '
            'Right_Attacked, Terror_Con Center_Attacked, Terror_Con Center_@ 50%, Terror_Con Center_@ 25% and '
            'ON_Loss Condition; places).',
        ],
    },
    "China 03 Artillery": {
        "lines": [
            '🎯 **Goal:** destroy every GLA factory building: the main base (F6-H8: barracks, arms dealers, black '
            'markets, airpads, command center) and the Stronghold (barracks D6, arms dealer D7). You must also '
            'kill the Stinger Site "GLAMain_StingerSite3" (F7). You win 13 seconds later. The dam does not have '
            'to die (scripts Condition_Win, Run To Win, winthegame 4).',
            "⚠️ **Lose check:** you lose only when everything you own is gone. udr's lists use plain China names "
            'that never count your Spec_ units and buildings, but the check also needs "all your things '
            'destroyed", so it works normally (scripts Lose Condition_Init, Condition_Lose_A, Lose_Condition).',
            '💰 **Big GLA gift at start, on every difficulty:** the GLA main force gets its money set to $200,000 '
            '(the script says 100K). It also gets rank 10, Cash Bounty 3, Technical Training, Rebel Ambush 3, '
            'Anthrax Bomb, Scud Launcher and Marauder, plus Camo Netting and Black Market / Palace / Arms Dealer '
            'upgrades (AP bullets, AP rockets, junk repair, Anthrax Beta, Fortified Structure, Toxin Shells, '
            'Scorpion rockets). Jarmen Kell, flying tanks, Dragonflies, airships and rocket buggies are also '
            'unlocked for it (script Give GLA 100K).',
            '⭐ **Born Heroic:** with Technical Training, almost every GLA unit made after the start is born '
            'Heroic (Rebels, Terrorists, Scorpions, Marauders, Quad Cannons, Toxin trucks, Scud launchers, air '
            'units) (script Give GLA 100K; map.ini VeterancyGainCreate).',
            '☢️ **Nuke trap:** if you build your own Nuclear Missile Launcher, an air raid siren sounds. While '
            'you still have one, the GLA fires a Rebel Ambush at your most valuable spot (checked every 30 s) and'
            ' an Anthrax Bomb (checked every 60 s) each time the power is ready. It also builds big "when nuke is'
            ' built" teams (Marauders, Quad Cannons, Scud launchers, rocket buggies, Jarmen Kell, tunnel '
            'defenders, balloons, airships, Dragonflies, flying tanks) that drive to your base and hunt (scripts '
            '!oh its on!, !reberls ambusssssh, !anthraaax go, !Build team for Nuke FU, !land team MOVE path, '
            '!hunt them down!).',
            '📡 **Propaganda trap:** having both a Propaganda Center and an Internet Center starts the "when propa'
            ' is built" teams (Marauders, Quad Cannons, Toxin trucks, Rebels, tunnel defenders, balloons) (script'
            ' !Build team for propa).',
            '⏱️ **Right after the intro:** as soon as you get the dozer, every GLA Stronghold unit (D6-D7) hunts '
            'you. The Stronghold starts making units while its barracks or arms dealer stands, and the GLA main '
            'base is allowed to build and sends a Dam Demo Team (3 Scorpions) to attack the dam (E3) (scripts If '
            "User's Dozer is selected, If First Dozer is selected, Start Scene, GLAStrong_Build AI Teams if..., "
            'Build Dam Demo Team (User has Dozer), GLA_Attack the Dam!).',
            '🌊 **When the dam breaks (E3, at 25% health):** a film plays and the GLA main base starts production '
            'again (units 2 minutes later). The Stronghold hunts you again, and 5 s later the south bridge guard '
            '(5 Rebels + 5 Scorpions) hunts you too. Then the river drains, and 4 minutes later the sandbar '
            'opens: 20 Rebels walk to your base and hunt, 3 more Rebels hunt, and this starts the GLA attack '
            'teams (scripts Dam1.1_Detect_Dam At 25%, GLA_Begin Production, GLA_Delay_Team Building, '
            'Dam2.8_End_Cinematic, Send Southern Teams, Upper Water Level Drains, Upper Water Clears Sandbar, '
            'Build Condition -- Immediate).',
            '🚨 **Alarm zones:** if your units enter "Backdoor Alarm" (C7-D7), the GLA starts building, sends 2 '
            'Scorpions and 2 x 3 Rebels, and its attack teams hunt you directly. Your units at the Tsing Long '
            'Dojo (F2-G2) most likely start the attack teams. The "GLA Main Base Area" hunt script is switched '
            'off and never switched on (scripts GLA_Protect the back door, If Player Crossed Land Bridge, Build '
            'Condition -- Immediate, GLA_Hunt_Main Base Attacked).',
            '💵 **Money and extras:** on Easy and Normal the supply dock "User\'s Supplies" (D2) holds $45,000; on '
            'Hard it does not. Drive any unit to B2 to get an extra dozer. "Fully Unlocked": the script that '
            'hides your tech is switched off (scripts *** Money Money ***, If dozer B is selected, '
            'Setup_Upgrades).',
        ],
        "areas": [Area('Backdoor Alarm', 'Back door alarm', 'alarm'),
                  Area('Tsing Long Dojo Area', 'Dojo: attacks start', 'alarm')],
        "targets": [Target('GLAMain_StingerSite3', 'Stinger Site 3', 'win'),
                    Target('GLAStronghold_Barracks', 'Stronghold barracks', 'win'),
                    Target('GLAStronghold_ArmsDealer', 'Stronghold arms dealer', 'win')],
        "versions": {'Fully Unlocked - Easy': [
            '💰 **Fully Unlocked - Easy gives you money:** on Easy and Normal you get $1,000,000,000 extra at the '
            'start (script *** Money Money ***).',
            '🎁 **Most GLA gifts removed:** the GLA still gets $200,000 and Scud Launcher / Marauder, but no rank '
            '10, no Technical Training (and the born-Heroic part of map.ini is gone), no Cash Bounty, Rebel '
            'Ambush, Anthrax, Camo Netting or bought upgrades. Its base is smaller too: missile stations 35 -> '
            '14, mortar sites 4 -> 1, black markets 3 -> 1, barracks 3 -> 2, arms dealers 4 -> 3, airpads 3 -> 2,'
            ' no power plants (script Give GLA 100K; places).',
            '☢️ **Nuke trap mostly off:** the siren, Rebel Ambush and Anthrax scripts are switched off. The "when'
            ' nuke is built" teams still come (the game does not look at the switch of a build check), but they '
            'are small (4 tunnel defenders, 1 balloon, 1 Dragonfly, 1 flying tank) (scripts !oh its on!, !reberls'
            ' ambusssssh, !anthraaax go, !Build team for Nuke FU).',
        ]},
        "beat": [
            '**Hold at D3 first.** When the intro ends you get a Construction Dozer at D2, a Bunker at D3, 6 '
            'Grenadier Tank Hunters and your start force: 2 Ravage, 2 Dragon Tanks, a Support Crawler, 10 MG Red '
            'Guards and Black Lotus. At that same moment every Stronghold unit hunts you: the Scorpions and Rebels '
            'of group 7 at B6, group 8 at C7 and group 10 at D7, from the south-west and south. Keep the **whole '
            'army together** by the Bunker and let them come; Dragon Tanks for the Rebels, Ravage and Grenadier Tank '
            'Hunters for the Scorpions. Nothing is locked here (scripts Start Scene, Replace Cinematic Units and '
            'Setup_Upgrades; groups 7, 8 and 10; places; catalog).',
            '**First build and money.** Build a Coal Power Plant, a Supply Center next to the supply dock at D2, '
            'then a War Factory. On Easy and Normal that dock holds **$45,000**; on Hard the script does not fill '
            'it. Drive any unit into A2-B2 for a free second Dozer at B2. Send Black Lotus west to capture the Oil '
            'Refinery at A2 and the Oil Derrick at A1 ($1,500 when you take it, then $200 every 12 seconds). The '
            'Reinforcement Pad at E1 gives you a free vehicle now and then once you own it. The GLA starts with '
            '$200,000, so Cash Hack is worth it (scripts *** Money Money ***, If dozer B is selected and Give GLA '
            '100K; places; catalog; roster).',
            '**Never build a Temple Of Gaia or an Internet Cafe.** While you own a Temple Of Gaia, the GLA fires '
            'Rebel Ambush and Anthrax Bomb at your most costly spot and sends big teams with SCUD Launchers, Jarmen '
            'Kell and Assault Airships. An Internet Cafe together with a Weapon Research Plant starts other hunting '
            'teams. You need the Weapon Research Plant for your artillery, so **skip the Internet Cafe**. If you '
            'build one by mistake, sell it: the checks stop as soon as you own none (scripts !oh its on!, !reberls '
            'ambusssssh, !anthraaax go, !Build team for Nuke FU, !Build team for propa and !hunt them down!; roster).',
            '**Break the Stronghold early.** It is the closest enemy base: group 10 at D7, with its Barracks at D6 '
            'and its Arms Dealer at D7. Both must die for the win, and once the sandbar opens (step 6) they keep '
            'sending Scorpions and Rebels. Kill them **before the dam falls**, with Burritos or Wurfrahmen 40 (range '
            '500) from outside the back-door alarm area (C7-D7). Then take the Supply Dock at B6 and the Oil Derrick '
            'at A8 (scripts GLAStrong_Build AI Teams if..., GLA_Protect the back door and Build Condition -- '
            'Immediate; group 10 at D7; places; roster).',
            '**You choose when the big fight starts.** Right after the intro the GLA main base sends Dam Demo Teams '
            '(3 Scorpions each) to F4 to shoot the Dam at E3. Most likely nothing else from the main base comes '
            'while the dam stands, unless your units enter the Dojo area at F2-G2: that starts the GLA waves at '
            'once, so **stay out of F2-G2**. Every Dam Demo Team you kill buys more quiet time; Hellstorm Cannons '
            '(500) by the dam at E3 most likely reach F4. Build your defense now (scripts Build Dam Demo Team (User '
            'has Dozer), GLA_Attack the Dam!, If Player Crossed Land Bridge and Build Condition -- Immediate; team '
            'Dam Demo Team; group 1 at E3; catalog).',
            '**When the dam drops below a quarter of its health**, a film plays; then the Stronghold hunts you again '
            'and the Bridge Guard (5 Rebels, 5 Scorpions) comes from C7. **240 seconds** after the dam dies the '
            'sandbar opens: the 20 Rebels of group 2 (G4) walk by G3, F2 and E2 into your base at D3, and from then '
            'on the GLA builds attack teams without end (Rebels, Scorpions, ALLAHU ACKBAR), all born Heroic. Hold '
            'the east side (E2-E3) with Hellstorm Cannons and Sentinel Cannons, Dragon Tanks behind them; these '
            'waves have no aircraft (scripts Dam1.1_Detect_Dam At 25%, Upper Water Clears Sandbar, Set to '
            'Hunt_Bridge Rebels and Build Condition -- Immediate; group 2 at G4; map.ini).',
            '**Go in by the back door, on the ground.** Do not use aircraft: the GLA has 35 Flak Emplacements and 8 '
            'Stinger Sites. Go in from the south-west, past the dead Stronghold, to the back gate at F7-F8, with a '
            '**Listening Outpost**: Demo Traps lie at E8, D8, E7, D7 and E6. Burritos, Wurfrahmen 40 and Immolator '
            'Cannons (500) outrange the Stinger Sites and the Mega Marauders of group 13 at F8; only the Hammer '
            'Cannon (750) outranges the SCUD Positions (500) of group 12 at G6 and group 4 at H3 (groups 4, 12 and '
            '13; Hidden Traps; catalog; roster).',
            '**The finish.** You win 13 seconds after every GLA factory and the Stinger Site at F7 '
            '(GLAMain_StingerSite3) are dead; shooting that site sets nothing off. The factories stand in groups 12 '
            "to 19 (F8 to H8, the **Command Center** in group 12 at G6) plus the Stronghold's Barracks and Arms "
            'Dealer; most likely the 10 Command Buses count too, so kill them as well. When the last factory falls '
            'every GLA unit left hunts you. There is no time limit (scripts Condition_Win, Run To Win, GLA_Hunt_All '
            'GLA Buildings Dead and Condition_Lose_A; groups 12, 13, 14, 15, 16, 17, 18 and 19; places).',
        ],
    },
    "China 04 Artillery": {
        "lines": [
            '🎯 **Goal:** destroy Stinger Site 04 in the far north-east (H2). That starts the ending film: MiGs '
            'fly in, the Chemical Plant (F3) is blown up, and you win about 9 seconds later. You cannot hurt the '
            'Chemical Plant yourself before that, because the game makes it unbreakable when the mission starts. '
            'The other stinger sites are not needed to win (scripts ENDING 2_ScreenSetup, '
            'ENDING_Chemicalfactory_explosion C, ChemPlantDestroyed C, Chem Plant Explode Rotate C, AnnounceWin, '
            'MissionBegin).',
            '⚠️ **Lose check:** you lose only when nothing of yours is left. NormalLose waits for everything you '
            'own to be destroyed. Mission_Fail_No_Units (on once the mission begins) fires when nothing of yours, '
            'units or buildings, is left on the map, so your buildings keep it quiet too; its other check counts '
            'the plain China names (`ChinaBarracks`, `ChinaCommandCenter`), not your `Spec_` buildings, and never '
            'fires (scripts NormalLose, Mission_Fail_No_Units, MissionBegin).',
            '💰 **Enemy gifts at the start:** the GLA gets $75,000 and right away buys Camo Netting, Scorpion '
            'Rocket, KVSK Rifle, AP Bullets, AP Rockets, Camouflage, Extra Salvage, Junk Repair, Worker Shoes, '
            'Anthrax Beta, Arm the Mob, Fortified Structure and Toxin Shells. It also gets the sciences Technical'
            ' Training, Cash Bounty 3, Marauder Tank, Scud Launcher, Anthrax Bomb and Anthrax Gamma. When the '
            'intro ends, its money is set to $20,000 (scripts in de bennninnging, GiveStartingUnitsRedGuard).',
            '⭐ **Born Heroic:** because of Technical Training, almost every GLA unit made after the start is born'
            ' Heroic: Rebels, Terrorists, Tunnel Defenders, Technicals, Rocket Buggies, Toxin Trucks, Quad '
            'Cannons, Marauders, Scuds, Dragonflies, airships. That includes the patrols that appear when the '
            'mission begins (map.ini VeterancyGainCreate; scripts in de bennninnging, BeginGLAPatrols).',
            '🚨 **Killing stinger sites sends waves:** the GLA cannot build units until Stinger Site 01 (E7) dies '
            'or you take the outpost. After that its waves are: 10 Rebels once Site 01 is dead; 2 Technicals and '
            '2 Quad Cannons once Sites 02 and 02A (G5, H5) are dead; a Radar Van, 2 Marauders, 2 Quad Cannons, 2 '
            'Toxin Trucks and a Rocket Buggy once Site 03 (E4) is dead and the outpost is yours. Destroying the '
            'GLA Command Center (D1) brings 20 Rebels and 10 Tunnel Defenders. These waves most likely walk a '
            'route from C2 down to C7, next to your base, or hunt you (scripts gogo, OutpostCaptured, !stinger 1 '
            'condition build, !stinger 2 condition build, !stinger 3 condition build, !CC build condition, !To '
            'move, !To Hunt).',
            '☣️ **Oil derrick trap:** if you capture the oil derrick at A4, the GLA Command Center drops an '
            'Anthrax Bomb at F7 (script !oil capped go boom).',
            '💣 **Car bombs keep coming:** after the first suicide car (from C4) is destroyed, a new one appears '
            'at C4 every 25-50 seconds (the first one after 60-120 seconds) and hunts your buildings. This only '
            'stops when the Car Bomb Factory hangar (C4) is destroyed (scripts EnableCarBombs, SpawnCarBomb, '
            'DisableCarBombFactroy).',
            '🏭 **The outpost (A5):** the GLA holds a China War Factory at A5 (it slowly heals itself). Send '
            'infantry into F4-F5 and a short film shows it to you. Capturing it gives you $5,000, 6 Red Guards '
            'and 4 Tank Hunters, but it also lets the GLA build, fills 4 town buildings (C3-D4) with Rebels, '
            'sends the car bombs at the outpost after 20-80 seconds, and sends a Toxin Tractor with 5 Rebels '
            'after 160-220 seconds (scripts TriggerEvesdrop, OutpostCaptured, CarBomb01Attack, CarBomb02Attack, '
            'ToxinTractorAttack; map.ini BaseRegenerateUpdate).',
            '🔒 **Locked tech (this Hard & Locked map):** you cannot build a Dozer, Howitzer, Nuke Cannon, '
            'Silkworm, Walking Stuka, Bullfrog, Command Tank or Black Lotus. Most general powers are hidden '
            '(Phoenix, Flame Troopers, Hammer Cannon, Artillery Barrage, Napalm Strike, EMP Pulse, Concussion '
            'Bombs); Red Army Veteran Training, Artillery Training, Grinder Mines, Shadow Warfare, Cash Hack and '
            'Emergency Aid stay. The capture button is removed '
            'from Red Guards and from the Barracks. You start with $5,000 and no War Factory, so the captured '
            'outpost is your only factory (scripts TechSetup, GiveStartingUnitsRedGuard).',
            '🦸 **Help you get:** every stinger site you destroy (01, 02, 02A, 03) drops 3 Red Guards and 2 Tank '
            'Hunters nearby. When Black Lotus dies, she comes back at the start or near the last stinger site you'
            ' killed (scripts StingerSite01Destroyed, StingerSite02Destroyed, StingerSite02ADestroyed, '
            'StingerSite03Destroyed, ReinforceBlackLotus@NewPosition, BlackLotusReinforce@Site01).',
        ],
        "areas": [Area('StingerSite04Area', 'Stinger 4: kill = WIN', 'win'),
                  Area('ToxinGarrisonArea', 'Tunnel troops come out', 'alarm'),
                  Area('GLABasePerimeter', 'Base guards wake up', 'alarm')],
        "targets": [Target('StingerSite04', 'Kill to win', 'win')],
        "versions": {'Easy & Unlocked': [
            '🎁 **Easy & Unlocked: no gifts:** the start script that gives the GLA $75,000, the upgrades and the '
            'sciences is switched off, and the map.ini part that makes GLA units born Heroic is gone. The Anthrax'
            ' trap on the oil derrick is switched off too. The GLA still gets its money set to $20,000 when the '
            'intro ends, and the waves for killed stinger sites and the Command Center are still there (scripts '
            'in de bennninnging, !oil capped go boom, GiveStartingUnitsRedGuard; map.ini).',
            '🔓 **Tech unlocked:** Dozer, Howitzer, Nuke Cannon, Silkworm, Walking Stuka, Bullfrog, Command Tank, '
            'the general powers and the capture buttons are all back. Black Lotus still cannot be built (script '
            'TechSetup).',
            '🚐 **Different start:** you also start with 9 Hacker Vans, and the GLA has fewer placed things: no '
            'Demo Traps, Mortar Sites, Angry Mobs, Radar Vans, Hand of Nurgle, Mega Marauder or airship, and 1 '
            'Command Truck instead of 4 (places diff).',
        ]},
        "beat": [
            '**Know your start.** When the film ends you get $5,000 and 5 MG Red Guards at B7, then 5 Grenadier Tank '
            'Hunters; Black Lotus appears at B7 during the film. On this map you can never build a **Construction '
            'Dozer**, so you can never build a new building, and you have no War Factory yet. Your Barracks can '
            'train MG Red Guard, Grenadier Tank Hunter, Pyro, l33t Hacker, Siege Soldier, Officer, Sharpshooter, '
            'Flame Trooper and Pangolin right away. This lock script runs on every difficulty (scripts '
            'GiveStartingUnitsRedGuard, GiveStartingUnitsTankHunter and TechSetup; roster).',
            '**Hold your base.** No timed attack comes at the start. Put Siege Soldiers into your four Bunkers (the '
            'map.ini lets them go inside) where they shoot to 400. Clear group 2 at D5 (2 Machine Gun Nests, range '
            '250) with Siege Soldiers and Sharpshooters from outside their reach. Because you own MG Red Guards, '
            'once the GLA can build it keeps sending **one Toxin Tractor with 5 Rebels** to hunt you (scripts '
            'China_Has_Infantry and MissionBegin; team ToxinTractor&Rebels_Anti-Infantry; map.ini; group 2 at D5; '
            'roster).',
            '**Take the War Factory at A5 with Black Lotus.** She is the only unit that can capture here: the '
            'capture button is gone from MG Red Guards and the Barracks. Kill the Rocket Buggy of group 3 with '
            'Grenadier Tank Hunters first, then capture it. You get $5,000, 6 MG Red Guards and 4 Grenadier Tank '
            'Hunters, and the War Factory heals itself. But now the GLA builds: Rebels fill the town buildings at '
            'C3, B4 and D4, a **Scrap Car** comes at the War Factory after 20 to 40 seconds and another after 50 to '
            '80, then a Toxin Tractor with Rebels. Keep Grenadier Tank Hunters by the War Factory (scripts '
            'TechSetup, OutpostCaptured, CarBomb01Attack, CarBomb02Attack and ToxinTractorAttack; group 3; map.ini).',
            '**Build the right tanks.** At the War Factory build **Burrito** (range 500, your longest reach here), '
            'Main Battle Tank, Grinder Cannon (400), Support Crawler (it shoots aircraft) and Listening Outpost; on '
            'this map Burrito, Main Battle Tank and ECM Tank need no Weapon Research Plant. Hammer Cannon and '
            'Wurfrahmen 40 are locked. Do NOT build a **Dragon Tank, Advanced Gattling Tank or Ravage**: any of them '
            'lets the GLA send rush teams of Rebels, Technicals and Rocket Buggies that hunt you (scripts TechSetup '
            'and China_Is_Building_Condition; roster; catalog).',
            '**Stop the car bombs.** When the Scrap Car that waits at C3 dies, a new one appears at C4 after 60 to '
            '120 seconds and then every 25 to 50 seconds, and it goes for your buildings. This stops only when the '
            '**hangar at C4** (group 5) dies, so kill it with Burritos from 500 (scripts EnableCarBombs, '
            'SpawnCarBomb and DisableCarBombFactroy; group 5; catalog).',
            '**Money.** You get only the two gifts of $5,000; a Supply Center needs a Dozer. Train l33t Hackers at '
            'the Barracks and let them hack for steady money. Black Lotus can capture the Hospital at B4 and steal '
            'from GLA buildings. Do NOT capture the **Oil Derrick at A4**: that makes the GLA Command Center drop an '
            'Anthrax Bomb at F7. Most general powers are hidden here, but Cash Hack stays. The GLA has Cash Bounty, '
            'so do not feed it units (scripts OutpostCaptured, !oil capped go boom, in de bennninnging and '
            'TechSetup; waypoint !hit here toxic; places; roster).',
            '**Leave the other Stinger Sites alone.** Only Stinger Site 04 matters. Each other one you kill gives '
            'you 3 MG Red Guards and 2 Grenadier Tank Hunters but also sends a wave down from C2 to C7, right '
            'next to your base (Site 03 brings Marauder Tanks, Quad Cannons and Toxin Tractors). Never kill the '
            '**GLA Command Center** at D1: that sends 20 Rebels and 10 RPG Troopers to hunt you (scripts !stinger 1 '
            'condition build, !stinger 2 condition build, !stinger 3 condition build, !CC build condition, !To Hunt '
            'and StingerSite01Destroyed; catalog).',
            '**The finish: Stinger Site 04 at H2** (group 13: a Mortar Pit with range 420, a Tunnel Network and '
            'Toxin Grenadiers). Come from the south (H3) and keep out of F1-G2: any unit there makes the tunnel '
            'troops come out into the buildings at G1-H2. Burritos (500) outrange the Mortar Pit. The Hand of Nurgle '
            'of group 14 at G1 shoots to 550, so stay away from G1. When Stinger Site 04 dies the ending film starts '
            'and you win. You lose only when nothing of yours, units or buildings, is left on the map (scripts '
            'AnnounceWin, ToxinGarrisonExitTunnel, GarrisonToxinStructures, NormalLose, Mission_Fail_No_Units and '
            'MissionBegin; group 13 at H2; group 14 at G1; catalog).',
        ],
    },
    "China 05 Artillery": {
        "lines": [
            '🎯 **Goal:** destroy (or capture) 11 named GLA buildings: NE camp Arms Dealer NEAD (G1) and Barracks '
            'NEBA (G2); SO camp Arms Dealer SOAD and Barracks SOBA (both B6); WE camp Arms Dealer WEAD (D4) and '
            'Barracks WEBA (C4); main base Black Market MBBM1 (B1), Command Center MBCC (A1), Supply Stash MBSS '
            '(A1), Palace MBPA (B2) and Barracks MBBM2 (A3). On top of that the main GLA (PlyrGLA) must have no '
            'Mega Marauder, no Airship and no Command Truck left; the map starts it with 28 Mega Marauders, 12 '
            'Airships and 3 Command Trucks, so you must hunt every one. The win comes 13 seconds later (scripts '
            'Win_Condition, Win_Condition_D to Win_Condition_O, mission obj NE, mission obj SO, mission obj WE, '
            'mission obj BASE, Run To Win, winthegame 4).',
            '⚠️ **Lose check:** you lose only when you have no buildings, no units and no dozer left (script '
            'Lose_Condition).',
            '💰 **Huge enemy money, every difficulty:** at the start GLA_NE, GLA_SO and GLA_WE each get $100,000 '
            'plus $50,000, and PlyrGLA gets $75,000 plus $50,000. Each timed attack team adds $2,000 more '
            '(scripts Setup_World, !initial upgrades for gla, Build Team 1, Build Team 2).',
            '⭐ **Born Heroic, rank 10, upgrades:** all four GLA sides get Technical Training, and map.ini makes '
            'almost every GLA unit born Heroic when its owner has it (Marauders, Quad Cannons, Technicals, Rocket'
            ' Buggies, Scorpions, Scud Launchers, Rebels, Terrorists, Tunnel Defenders, Airships, '
            'Dragonflies...). PlyrGLA also gets Rank 10, Rebel Ambush 3, Scud Launcher, Anthrax Bomb, and all '
            'sides get Cash Bounty 3. udr also buys AP Bullets, AP Rockets, Camouflage, Junk Repair, Toxin '
            'Shells, Fortified Structures, Arm the Mob, Anthrax Beta, Scorpion Rockets and free Camo Netting '
            '(scripts Setup_World, !initial upgrades for gla; map.ini VeterancyGainCreate).',
            '🏗️ **Your own buildings start waves:** building a Barracks plus a War Factory, a Propaganda Center '
            'plus an Internet Center, or a Nuclear Missile Launcher makes PlyrGLA build its "!p1", "!p2" and '
            '"!p3" teams (the last one has an Airship, a Dragonfly, a Scud Launcher, Jarmen Kell and Bomb '
            'Trucks). Once you own a Nuclear Missile Launcher the GLA fires its Rebel Ambush at your most '
            'valuable spot every time it is ready (scripts !p1 condition build, !p2 condition build, !p3 '
            'condition build, !fire ambus,).',
            '🌊 **Waves on timers that never stop:** Attack Team 1 (GLA_NE: a Technical and 5 Tunnel Defenders) '
            'comes 160 seconds after the intro and Attack Team 2 (GLA_SO, same units) at 240 seconds; each is '
            'built again 2-3 minutes (team 1) or 4-5 minutes (team 2) after it dies. A second chain builds 2 '
            'Marauders (GLA_NE), 2 Quad Cannons (GLA_WE), 2 Marauders (GLA_SO) and 3 Terrorists (PlyrGLA) one '
            'after another, a new group every 130-160 seconds, forever. Five Technical patrols are rebuilt when '
            'killed (scripts Start Timers, If Attack One Is Ready, If Attack Two Is Ready, Attack One Is Dead, '
            'Attack Two Is Dead, Setup_MOBs, Build_At_NE, Build_At_WE, Build_At_SO, Build_At_GLA, Setup_Patrols, '
            'B_NE_Patrol).',
            '🚨 **Main base alarm (A1-D4):** while any of your units is inside the "Enemy_Base" area, PlyrGLA '
            'builds 2 Terrorists and sends them at you every 30 seconds (script MBBM2_Build).',
            '🧨 **Demo traps stay on Easy too:** the scripts that delete the Normal and Hard demo traps and kill 5'
            ' Quad Cannons (ee1-ee5) on Easy/Normal are switched off and nothing switches them on, so all three '
            'sets of traps (over 100) and the 5 Quad Cannons are there on every difficulty. Your money: $15,000 '
            "on Easy, $7,500 on Hard, the map's normal amount on Normal (scripts Delete HARD Demo Traps, Delete "
            'NORMAL Demo Traps, EASY & NORMAL Kill some guys, EASY Give Money, HARD Take Money).',
            '🚂 **Terror train and car bombs:** a train comes 30 seconds after the intro and then every 30 '
            'minutes, with a caboose full of terrorists; 105 seconds after it appears its riders hunt you. Seven '
            'car bombs (CB_A to CB_G) drive at you when your units enter their areas (scripts Start Train, '
            'The_Train, Attack_Playa, Car_Bomb_A to Car_Bomb_G; map.ini TrainEngine).',
            '✈️ **A Carpet Bomb you most likely never get, and two raids that most likely never come:** the '
            'script readies a Carpet Bomb on your Air Field (H8), but it and the map.ini add the power and its '
            'button only to the plain China Air Field, not to your Artillery one, so most likely you never see '
            'it. The Rocket Buggy raid counts "ChinaGattlingCannon" and the Scud patrols'
            ' count "ChinaTankOverlord", but your things are "Spec_..." (you start with '
            'Spec_ChinaGattlingCannon), so most likely neither ever starts. The script that would lock your tech '
            'is switched off, so you can build the Nuclear Missile Launcher (scripts Start_Scene_2, '
            'When_Carpet_Bombs_Attack, Start_Scuds, Setup_CommandBar; map.ini).',
        ],
        "areas": [Area('Enemy_Base', 'Terrorists every 30s', 'alarm'),
                  Area('Area_CB_A', 'Car bomb CB_A', 'alarm')],
        "targets": [Target('MBCC', 'GLA Command Center', 'win'),
                    Target('NEBA', 'NE camp Barracks', 'win'),
                    Target('SOBA', 'SO camp Barracks', 'win'),
                    Target('WEBA', 'WE camp Barracks', 'win')],
        "versions": {'Easy Mode': [
            '💰 **Easy Mode money:** you get $95,000 on Easy and on Normal (main map: $15,000 on Easy only); Hard '
            'stays $7,500 (script EASY Give Money).',
            '🎁 **Fewer enemy gifts:** the extra $50,000 per GLA side, all bought upgrades and the Anthrax Bomb '
            'science are gone, the Rebel Ambush script is switched off, and map.ini no longer makes GLA units '
            'born Heroic. Still there: $100,000 / $75,000 start money, Technical Training, Rank 10, Rebel Ambush '
            '3 and Cash Bounty 3 (scripts !initial upgrades for gla, !fire ambus,, Setup_World; map.ini).',
            '🎯 **Less to kill, but bigger build-triggered teams:** no Airships are placed, Mega Marauders drop '
            'from 28 to 17 and Missile Stations from 11 to 6. The "!p" teams get bigger (4 Bomb Trucks, 2 '
            'Dragonflies, 2 Scud Launchers, 4 Mob Nexus, 3 Balloons) (places diff).',
        ]},
        "beat": [
            '**Opening.** You start at F7 with a Command Center, a Supply Center, an Air Field, 4 Coal Power Plants, '
            '3 Sentinel Cannons, 2 Bunkers, 2 Dozers, 2 Dragon Tanks, 2 Support Crawlers and 10 Grenadier Tank '
            'Hunters, but no Barracks and no War Factory. Your money is $15,000 on Easy and $7,500 on Hard (no '
            'script sets it on Normal). Nothing you build is locked. Build a **War Factory** first. The script fills '
            'the **Supply Dock at G6**, next to your base, with $45,000, so that is your first money (scripts '
            'Setup_World, EASY Give Money and HARD Take Money; places; roster).',
            '**Clear your doorstep.** The closest enemy is group 1 at E8: a Stinger Site, a Scrap Car and a GLA '
            'Barracks. Kill it early with the Dragon Tanks (your best answer to the Stinger Site). Rebels move into '
            'the houses at C7, D7, D8 and E7 in the first seconds. A Scrap Car at D8 drives at you as soon as your '
            'units enter D7-E8, so **shoot it from range** before you walk there (scripts Car_Bomb_D, '
            'Setup_Garrisons_1to5 and Garrison1to5; group 1 at E8; places; Your Answers).',
            '**The waves, and what holds them.** All attack teams hunt you, forever. About 120 seconds after the '
            'intro 2 Marauder Tanks come, then 2 Quad Cannons, 2 more Marauder Tanks and 3 ALLAHU ACKBAR, one group '
            'every 130 to 160 seconds. At 160 seconds a Technical with 5 RPG Troopers comes, and at 240 seconds '
            'another; each is built again 2 to 5 minutes after it dies. A train comes 30 seconds after the intro and '
            'then every 30 minutes, and 105 seconds after it appears its riders hunt you. The camps are north '
            '(G1-G2) and west (B6, C4-D4), so put **Hellstorm Cannons** (range 500, they need a Coal Power Plant and '
            'the War Factory) on the north and west sides behind your Sentinel Cannons (scripts Setup_MOBs, '
            'Build_At_NE, Build_At_WE, Build_At_SO, Build_At_GLA, Start Timers, Attack One Is Dead, Attack Two Is '
            'Dead, The_Train and Attack_Playa; teams NE_MobNexus, WE_MobNexus, SO_MobNexus, GLA_MobNexus, Regular '
            'Attack Team 1 and Regular Attack Team 2; roster).',
            '**What NOT to build.** Never build a **Barracks**: a Barracks and your War Factory make the GLA send 5 '
            'Rebels with an RPG Trooper and 2 Technicals with 2 Toxin Tractors, again and again. You may build a '
            'Weapon Research Plant, but then never an **Internet Cafe**: the two together bring ALLAHU ACKBAR, Flak '
            'Troopers, Scorpions, Quad Cannons, a Rocket Buggy and 2 Balloooooon. Never build a Temple Of Gaia: it '
            'brings angry mobs, Jarmen Kell, Marauder Tanks, a SCUD Launcher, Bomb Trucks and an Assault Airship '
            '(which must then die before you can win), and the GLA fires Rebel Ambush at your most costly spot each '
            'time it is ready. Every GLA side has Cash Bounty 3, so every unit you lose pays them (scripts !p1 '
            'condition build, !p2 condition build, !p3 condition build, !fire ambus, and !initial upgrades for gla; '
            'roster).',
            '**Money after the Dock.** Next take the Supply Pile at E7, close to home. More supply waits at G2-H4 '
            '(Supply Dock H3) and oil at A8-B8 (Oil Refinery A8, 2 Oil Derricks B8; a derrick gives $1,500 when you '
            'take it, then $200 every 12 seconds). But group 4 at H3 (4 Mega Marauders, hidden Flak Emplacements) '
            'guards the north-east supply and group 10 at B8 (3 Mega Marauders) guards the oil, so take them only '
            'after those groups are dead (scripts hint at supply dock and hint at tech buildings; group 4 at H3; '
            'group 10 at B8; Worth Taking; catalog).',
            "**Break the camps, closest first.** Each camp's Arms Dealer and Barracks are its factories and part of "
            'the win. Go west first (Arms Dealer WEAD at D4, Barracks WEBA at C4; on the way group 2 at E5 and group '
            '6 at D5), then south-west (Arms Dealer SOAD and Barracks SOBA at B6, group 16), then north-east (Arms '
            "Dealer NEAD at G1, Barracks NEBA at G2). Killing a camp's buildings most likely ends that camp's waves. "
            'Heavy Mortars reach 490, so use **Burrito or Immolator Cannon** (500) or the Hammer Cannon (750). Demo '
            'traps stay on every difficulty, so let your artillery lead (scripts Win_Condition_D, Win_Condition_E, '
            'Win_Condition_F, Win_Condition_G, Win_Condition_H and Win_Condition_I; groups 2, 6 and 16; places; '
            'roster).',
            '**The main base.** While any of your units is inside the main base (A1-D4), the GLA sends 2 ALLAHU '
            'ACKBAR at you **every 30 seconds**, so go in only with a full army. Kill the Barracks MBBM2 at A3 '
            'early. The 12 Assault Airships sit in groups 19, 22, 23, 25, 26, 27 and 28; bring Listening Outposts '
            '(your best answer to them) after your artillery has killed the Stinger Sites and Flak Emplacements '
            '(scripts MBBM2_Build and Setup_Terrorists; groups 19, 22, 23, 25, 26, 27 and 28; Your Answers).',
            '**The finish.** You win 13 seconds after all 11 camp and base buildings are gone (destroyed or yours): '
            'the Black Market MBBM1 (B1), Command Center MBCC (A1), Supply Stash MBSS (A1), Palace MBPA (B2), '
            'Barracks MBBM2 (A3) and the six camp buildings, and the main GLA also has **no Mega Marauder, no '
            'Assault Airship and no Command Bus** left (Command Buses in groups 18, 26 and 27). Nothing fires at you '
            'when these buildings die, and there is no time limit (scripts Win_Condition, Win_Condition_J, '
            'Win_Condition_K, Win_Condition_L, Win_Condition_M, Win_Condition_O, Run To Win and Lose_Condition; '
            'groups 18, 26 and 27; places).',
        ],
    },
    "China 06 Artillery": {
        "lines": [
            '🎯 **Goal:** walk your one Black Lotus onto the west end of the train bridge (D1, green WIN mark). '
            'That starts the ending film (she blows the bridge under a train) and then you win; you do not have '
            'to kill the GLA base (scripts End_TriggerEvent, Win Condition).',
            '⚠️ **Keep the Black Lotus alive:** the mission is lost the moment you have no Black Lotus (or when '
            'everything you own is gone). She cannot be rebuilt here, because the script makes her unbuildable '
            '(scripts Lose Condition, ON_Set Buildables).',
            '💰 **The GLA is rich and strong on every difficulty:** at the start the GLA gets $50,000, Camo '
            'Netting for all its units, the Black Market and Palace upgrades (AP bullets, AP rockets, Toxin '
            'Shells, Anthrax Beta, Arm the Mob, Fortified Structures and more) and the science Technical '
            'Training. With that science, the map file makes every GLA unit made during the game (patrols, train '
            'waves, angry mobs, Jarmen Kell) born Heroic (script GLA begin; map.ini VeterancyGainCreate).',
            '🚨 **Alarm zone (red outline, A1-E3):** on Normal and Hard, while any of your units is inside, every '
            'GLA patrol, the radar van group, two Scorpion guards and 8 waiting quad cannons and technicals at '
            'the station (C1) hunt you; when you all leave, they go back. The win spot D1 is inside this zone, so'
            ' the Lotus will set it off at the end (scripts GLA_Bridge Alarm_*).',
            '🚂 **Train waves that never stop:** a train comes every 30 to 120 seconds. Each time it stops at the '
            'Side City station (H5), 8 seconds later two GLA infantry teams get off, bigger each time (3 to 9 '
            'men, rebels, terrorists, tunnel defenders), and walk toward your base, one group by the back road '
            'into D7-E8. The Capital City station (C1) drops its teams only the first time (scripts '
            'Civ_Spawn_Train, Civ_Train_@ SideCity Station, GLA_SideCity_Team 1-4, Civ_Train_@ CapitalCity '
            'Station).',
            '⚽ **Stadium trap (A3-F5):** the first time any of your units enters this big area, a short film '
            'plays and six angry mobs pour out of the stadium (A3-B4) and hunt you; mob cars, some of them car '
            'bombs, come alive when mobs reach them. Each stand keeps sending mobs only while it stands, so '
            'destroying the 8 stands stops them (scripts Soccer_Player enters area, Soccer_Spawn_Angry Mobs, '
            'Angry Mob * _Spawn, Angry Mob Car_Area *).',
            '🎯 **Jarmen Kell guards:** when the Black Lotus herself walks into the bridge area (C1-E2) or the '
            'supply area (F2-H4), a Jarmen Kell team there turns aggressive and guards that area. Jarmen Kell is '
            'a sniper and the Lotus is a foot soldier, so keep her away from him (scripts team jarmen 1, team '
            'jarmen 2).',
            '🔒 **No artillery in the Artillery General mission:** Howitzer, Silkworm, Firestorm, Inferno, Nuke '
            'Cannon and Walking Stuka cannot be built, and most general powers (artillery barrage, napalm, EMP and'
            ' more) are hidden; Cash Hack 1 and Emergency Aid 1 stay. You get Battlemaster-type tanks, ECM, '
            'Grinder, Troop Crawler and infantry. At the start the script buys Redguard capture ($1,000) and '
            'System Hack ($1,500) for you with your own money (see the money line). It also presses Chain Guns '
            'and Black Napalm on your War Factory, but its command set has no such buttons, so those two do '
            'nothing (scripts ON_Set Buildables, Remove Generals Powers, Remove/Grant Upgrades).',
            '🏭 **More tanks, more enemy tanks:** on Normal and Hard the GLA may build. The build checks of its '
            'attack teams (1 Technical and 1 Quad Cannon, then 2 and 2, built again when they die) count your '
            'Battlemasters, Dragons, Gattlings, Troop Crawlers, Grinders, MBTs and ECM tanks: more than 4, then '
            'more than 5 (scripts GLA_Set_Able to Build Units, GLA_Build if Player has > 4 Tanks, GLA_Build if '
            'Player has > 5 Tanks).',
            '💵 **Your money:** Easy keeps the starting money; Normal takes $5,000 away and Hard takes $7,500 away'
            " (udr's names say you end with $5,000 and $2,500). Right after that the script buys capture and "
            'System Hack ($2,500 together) with what is left, so with the default $10,000 start money you most '
            'likely have $7,500 on Easy, $2,500 on Normal and $0 on Hard. The GLA\'s own starting money is taken '
            'away on Normal and Hard, but the $50,000 gift comes on top. Two GLA supply stashes (H2, G3) can be '
            'captured for cash (scripts Initial Cash_Normal ($5000), Initial Cash_Hard ($2500), Remove/Grant '
            'Upgrades, Initial Cash(Norm&Hard)_GLA ($0), Audio_Supply North Captured 1).',
        ],
        "areas": [Area('Black Lotus Goes Here', 'Lotus goes here', 'win'),
                  Area('Player Near Bridge', 'Alarm: all GLA hunt', 'alarm'),
                  Area('Gooooaaaaallll!!!', 'Stadium mobs', 'alarm')],
        "targets": [Target('Black Lotus', 'Keep the Lotus alive', 'keep')],
        "versions": {'Easy & Unlocked': [
            '💀 **Easy & Unlocked: losing the Lotus is not the end:** you lose only when everything you own is '
            'gone and the Lotus is dead. On Normal you get $60,000 more instead of losing $5,000 (scripts Lose '
            'Condition, Initial Cash_Normal ($5000)).',
            '🔓 **Tech unlocked:** the script that locks artillery, the Lotus and other units is switched off, and'
            ' the general powers are not hidden, so Howitzers, Infernos, Nuke Cannons and the rest can most '
            'likely be built. You also start with extra buildings and 2 dozers (scripts ON_Set Buildables, Remove'
            ' Generals Powers; places).',
            '🎁 **No gifts for the GLA:** no $50,000, no upgrades, no Technical Training, and the map file no '
            'longer makes GLA units born Heroic. The GLA also starts with fewer units (no placed rebels, toxin '
            'trucks, quad cannons or mobs) (script GLA begin; map.ini; places).',
        ]},
        "beat": [
            '**Know what you have.** You start at C8 with a War Factory, a Barracks, a Coal Power Plant, 2 Sentinel '
            'Cannons, 4 MG Red Guards, 4 l33t Hackers and Black Lotus, but **no Dozer**; your Command Center stands '
            'past the map edge. At the start the script takes $5,000 (Normal) or $7,500 (Hard) and then buys '
            'capture for your MG Red Guards ($1,000) and System Hack ($1,500) with what is left, so you most likely '
            'start with $7,500 on Easy, $2,500 on Normal and $0 on Hard. System Hack researches in the off-map '
            'Internet Cafe, which the intro deletes after about 63 seconds; it needs 55, so it most likely '
            'finishes. Chain Guns and Black Napalm do nothing, as your War Factory has no such buttons. **No '
            'artillery here**, on every '
            'difficulty: Kobra Howitzer, Silkworm Launcher, Immolator Cannon, Burrito, Hammer Cannon, Wurfrahmen 40, '
            'Hack Van and a second Black Lotus are locked. Your longest guns are Siege Soldier, Grinder Cannon and '
            'Sharpshooter (400), and they need no other building here (scripts ON_Set Buildables, Remove/Grant '
            'Upgrades, Remove Generals Powers, Initial Cash_Normal ($5000), Initial Cash_Hard ($2500) and '
            'INTRO_End_Letterbox (Enable User); places; roster).',
            "**Get money going.** Set the 4 l33t Hackers to hack inside your base. Use your MG Red Guards' "
            'capture to take the **Oil Derrick at D8**, right next to your start; the Hospital at C6 is close too. '
            'The GLA Supply Stashes at H2 and G3 can be captured later. Money crates vanish 149 seconds after they '
            'appear, so do not count on them. Cash Hack 1 is still allowed (scripts Remove/Grant Upgrades, '
            'Audio_Funds Low_Reveal/Ping Supplies and Remove Generals Powers; places; roster).',
            '**Hold the train waves.** 30 to 120 seconds after the intro a train comes, and again 30 to 120 seconds '
            'after each one leaves. At the Side City station (H5) two Heroic GLA infantry teams get off and hunt you '
            'from E5-F5; every few trains they take the **back road** and come from D7-E8, right beside your base. '
            'Hold the east and south-east with your Sentinel Cannons, Dragon Tanks (best against Rebels) and Pyros, '
            'and kill ALLAHU ACKBAR before they reach your buildings (scripts ON_Civ_Train_Initial Startup, '
            'Civ_Random Hold_for Train Spawn, Civ_Train Exits Map, Civ_Train_@ SideCity Station and '
            'GLA_SideCity_Team Counter; places).',
            '**Do not build too many tanks.** On Normal and Hard, keep **4 or fewer** Ravage, Dragon Tanks, Advanced '
            'Gattling Tanks, Support Crawlers, Grinder Cannons, Main Battle Tanks and ECM Tanks together. With more '
            'than 4 the GLA builds a Heroic Technical and Quad Cannon that hunt you, again each time they die; with '
            "more than 5, more. Infantry is not counted. The GLA's only factory is the **Arms Dealer** (group 2 at "
            'G8) and it cannot be rebuilt, so killing it most likely stops these for good; Demo Traps hide at G7 and '
            'G8 (scripts GLA_Create Player Unit Object List, GLA_Build if Player has > 4 Tanks, GLA_Build if Player '
            'has > 5 Tanks and ON_Set Buildables; group 2 at G8; places).',
            '**Set off the stadium on your terms.** The stadium area covers A3-F5, the middle of the map. The first '
            'time any unit of yours enters it, six Heroic angry mobs come out of the stadium (A3-B4) and hunt you, '
            'and each stand keeps sending its mob while it stands. Set it off on purpose with **one cheap MG Red '
            'Guard** when your defense is ready, never with Black Lotus, and destroy the stands from range with '
            'Siege Soldiers, Grinder Cannons or Sharpshooters (scripts Soccer_Player enters area, Soccer_Spawn_Angry '
            'Mobs and Angry Mob 1_Startup; group 9 at B3; group 5 at A4; places).',
            '**Thin out the patrols.** Four Heroic tank patrols start after the intro (Scorpions, Marauder Tanks, a '
            'Quad Cannon), and the **N/S Road and Outer Ring** loops come south to C5 and D5. Kill them there one at '
            "a time; no script brings them back. Then break group 1 at C5 and group 6 at C3; group 6's Mortar Pit "
            'reaches 420, farther than your 400 guns, so rush it with tanks (scripts ON_Spawn Initial Patrols and '
            'Outer Ring Patrol_OnDestroyed; group 1 at C5; group 6 at C3; catalog).',
            '**Clear the bridge with your army.** The alarm zone covers A1-E3 and the win spot is inside it. On '
            'Normal and Hard, while any unit of yours is in it, every patrol still alive, the radar van group and '
            'the units waiting at C1 hunt you. Break group 12 at C2, group 17 at C1 and group 16 at D1. Kill **every '
            'Company Radar Van** there: each one sees hidden units, and Black Lotus stays hidden only when none is '
            "near. Group 13's Heavy Mortar at F2 reaches 490 (scripts GLA_Bridge Alarm_Player Near Bridge, "
            'ON_Spawn_Radar Van Patrol and ON_Spawn_Initial Garrison Teams; groups 12, 13, 16 and 17; catalog).',
            '**Walk Black Lotus to D1 to win.** When the area is clear, walk her onto the west end of the train '
            'bridge at **D1**: the ending plays and you win; the GLA base does not have to die. When she enters '
            'C1-E2 a Jarmen Kell team (group 12 at C2, hidden, range 300) guards that area, so kill him first with '
            'tanks. If Black Lotus dies you lose at once, and she **cannot be rebuilt** (scripts End_TriggerEvent, '
            'Win Condition, Lose Condition and ON_Set Buildables; group 12 at C2; places).',
        ],
    },
    "China 07 Artillery": {
        "lines": [
            '🎯 **Goal: wipe out all three GLA bases and their big units:** every building that can make things '
            'for the main GLA (north, C1-F1 and D3 area), the City base (C3-D3) and the Outpost (F7-G8) must die,'
            ' plus the Scud Storm (E1), and the main GLA must have no Mega Marauder, no Command Truck, no '
            'Airship, no Karl Gerat cannon and no Worker left (script Win_Condition).',
            '⚠️ **You lose only when everything of yours is gone:** no hero or building has to stay alive (script'
            ' ON_Lose Condition).',
            '💰 **Huge enemy gifts at the start, on every difficulty:** the main GLA gets $250,000 and the City '
            'base $70,000 (the script name says +50K). The main GLA also gets Rank 10, Technical Training, Cash '
            'Bounty 3, Rebel Ambush 3, Anthrax Bomb, Sandworm, Marauder and Scud Launcher; the City gets '
            'Technical Training, Cash Bounty 3, Marauder and Scud Launcher. Free upgrades are bought at both '
            'bases: Scorpion rockets, AP bullets, AP rockets, Camouflage, Junk Repair, Toxin Shells, Fortified '
            'Structures, Arm the Mob, Anthrax Beta, KVSK rifle, Worker Shoes, Extra Salvage, and Camo Netting for'
            ' the main team. All scripts run the same on Easy, Normal and Hard (scripts Give GLA Main Base '
            '+250000K, Give GLA City Base +50K).',
            '🎖️ **Almost every GLA unit is born Heroic:** map.ini makes rebels, RPG troops, hijackers, '
            'terrorists, Jarmen Kell, Scorpions, Marauders, Technicals, Quad Cannons, Rocket Buggies, Toxin and '
            'Bomb Trucks, Scud Launchers, and air units like Airships, Flying Tanks and Dragonflies born Heroic '
            'when the owner has Technical Training, and both GLA bases get it at the start (script Give GLA Main '
            'Base +250000K; map.ini VeterancyGainCreate blocks).',
            '☢️ **Your own Nuclear Missile Launchers call the worst waves and powers (once the main base is '
            'awake):** 1 launcher: phase 2 wave (Marauders, Quads, Technicals, Terrorists, 2 Flying Tanks), Karl '
            'Gerat 1 starts its countdown, Rebel Ambush. 2 launchers: phase 3 wave (Cameleons, Quads, Buggies, '
            'Flak and RPG troops, Dragonfly, Balloon), Karl Gerat 2, Anthrax Bomb. 3 launchers: phase 4 wave '
            '(Jarmen Kell, 2 Scud Launchers, 2 Battle Buses, 4 Bomb Trucks, 2 Flying Scuds, 2 Airships), '
            'Sandworm. The phase 1 wave (10 rebels, 4 Scorpions, 2 Toxin Trucks) comes when you own an Internet '
            'Center and a Propaganda Center (scripts !Phase 1 Build, !Phase 2 Build, !Phase 3 Build, !Phase 4 '
            'Build, Enable Karl 1, Enable Karl 2, !Fire Ambush, !Fire Anthrax, !Fire Sand worm).',
            '🚀 **Scud Storm (E1) wakes early and fires again and again:** it shows up 3 minutes after the Outpost'
            ' wakes (at the latest 60 seconds after you get control, so about 4 minutes in), then fires at your '
            'most valuable spot each time it is ready, but most likely only while you have more than $7,250. The '
            'Karl Gerat cannons (D1, E1) fire the same way while you have more than $6,969 (scripts User Enters '
            'Outpost Area, Enable Scud Storm, Use Scud Storm, Reset Scud Storm, !Fire Karl !).',
            '⏰ **When each base wakes:** the Outpost (D5-H8) wakes 60 seconds after you get control, or sooner if'
            ' you enter it or hit the Outpost Defenders; the Defenders then hunt you. The City (A4-H6) starts '
            'making units 10 minutes after the Outpost wakes, or when you enter it. The main base (A1-H4, the '
            'whole north half) starts building base and units after 20 minutes from the start, or as soon as any '
            'of your units enters it; its attack teams wait for this (scripts Set Variables/Counters, User Enters'
            ' Outpost Area, User Enters City Area, User Enters Main Area, Build Condition-->Main Breached).',
            '🎯 **Jarmen Kell (D4) snipes your vehicle crews:** he kills the driver of a vehicle, then hides in '
            'the nearest building; 30 seconds after he hits you he walks out and does it again. Entering D4 area '
            'plays a warning (scripts Jarmen Kell 1.0_Uses Vehicle Snipe, Jarmen Kell 1.1_Garrisons Nearest, '
            'Jarmen Kell 1.2_Kell Vehicle Snipes, Jarmen Kell 1.3_Exit Garrison, Audio_XO_Jarmen Kell Warning).',
            '👷 **Workers keep coming back:** the main GLA makes new Workers whenever it has fewer than 3, and the'
            ' win needs zero Workers, so kill the buildings that make them first, then hunt the last units '
            '(scripts Need workers !, Win_Condition).',
        ],
        "areas": [Area('GLA Main Base', 'Main base wakes (rows1-4)', 'alarm'),
                  Area('GLA Outpost', 'Outpost wakes', 'alarm'),
                  Area('GLA City Base', 'City base wakes', 'alarm')],
        "targets": [Target('Scud Storm', 'Scud Storm', 'win'),
                    Target('!karl 1', 'Karl Gerat 1', 'win'),
                    Target('!karl 2', 'Karl Gerat 2', 'win')],
        "versions": {'Easy': [
            '🧹 **Easy map: far fewer enemy units and no Karl Gerats:** the two Karl Gerat cannons, all 26 Mega '
            'Marauders and all 11 Airships are gone, Command Trucks go from 5 to 1, missile stations 18 to 4, '
            'mortar sites 11 to 4, Scud positions 7 to 3, and the Outpost has fewer buggies and Marauders. The '
            'Karl, Anthrax and Sandworm firing scripts are switched off and nothing turns them back on; the Rebel'
            ' Ambush still fires (versiondiff scripts and places).',
            '🎁 **Easy map: no free upgrades and no born-Heroic units:** all the bought upgrades and the Camo '
            'Netting are removed and the map.ini Heroic list is gone. But the $250,000, the $70,000, Rank 10 and '
            'the other sciences stay (versiondiff, script Give GLA Main Base +250000K).',
            '⚠️ **Easy map: waves 3 and 4 most likely still come:** the phase 3, phase 4 and worker scripts are '
            'only switched off, and the game does not check that switch for wave conditions, so building 2 or 3 '
            'Nuclear Missile Launchers most likely still calls those waves, and Workers are still rebuilt '
            '(scripts !Phase 3 Build, !Phase 4 Build, Need workers !).',
        ]},
        "beat": [
            '**Opening.** After the short film you get your army near B8 and 2 Construction Dozers, but the scripts '
            'give you **no money and no buildings**. Most likely you keep 2 Main Battle Tanks, 4 Ravage, 4 Dragon '
            'Tanks, 3 Advanced Gattling Tanks, 2 Immolator Cannons, 6 MG Red Guards and 5 Pangolins. A GLA raid '
            'group already hunts you, so finish them around C6-D7 first. Then build in your corner (A6-C8): Coal '
            'Power Plant, Supply Center, War Factory. Nothing is locked, and there is no time limit (scripts '
            'INTROReturnToPlayerControl, Player_Dozers Move and ON_Lose Condition; team Outpost Raiders; places; '
            'roster).',
            '**The outpost (D5-H8) attacks first.** It wakes 60 seconds after you get control, or sooner if your '
            'units enter it. Then its defenders hunt you and it keeps building Rebels, Scorpions and Rocket Buggies. '
            'Meet them at your base, then push east and **kill the outpost**: the Barracks in group 5 at G7 and the '
            'Arms Dealer in group 3 at F7. Your Immolator Cannons (range 500) outrange its Tunnel Networks and '
            'Rocket Buggies (scripts User Enters Outpost Area, Build Condition-->Outpost Breached and To Hunt; teams '
            'Outpost Defenders, Outpost Rebel Atk, Outpost Scorpion Atk and Outpost Rocket Buggy Atk; groups 3 and '
            '5; catalog).',
            '**Money.** Take what the outpost guarded: the Supply Piles at G7, G8 and H6 and the Oil Refinery at H8. '
            'Buy Capture Building at the Barracks ($1,000 on this map) so your MG Red Guards can capture. The Oil '
            'Derricks at A5 and G5, the Supply Dock at B5 and the Tech Repair Bay at C5 sit inside the City area '
            '(rows 4 to 6): going there **wakes the City** at once (step 6). The main GLA and the City have Cash '
            'Bounty 3, so every unit you lose pays them (scripts User Enters City Area, Give GLA Main Base +250000K '
            'and Give GLA City Base +50K; map.ini; places).',
            '**Keep less than $7,250 in the bank.** The SCUD Storm at E1 appears 3 minutes after the outpost wakes '
            'and then loads (300 seconds). It fires at **your most costly spot** each time it is loaded, most likely '
            'only while you have more than $7,250. So spend money as it comes in, and do not pick up all the crates '
            'at E3 and F3 at once (together $7,500). The Mega Man Cannons at D1 and E1 most likely fire the same way '
            'while you have more than $6,969 (scripts User Enters Outpost Area, Enable Scud Storm, Use Scud Storm, '
            'Reset Scud Storm and !Fire Karl !; places; catalog).',
            '**What NOT to build.** Never build a **Temple Of Gaia**: each one you own brings a bigger GLA wave, '
            'starts a Mega Man Cannon loading and lets the GLA fire Rebel Ambush, then Anthrax Bomb, then the '
            'Sandworm at your most costly spot. Also never own an **Internet Cafe** and a Weapon Research Plant '
            'together: that calls the first wave. You need the Weapon Research Plant for the Gun Battery, Hammer '
            'Cannon and Burrito, so skip the Internet Cafe. These checks start when the main base wakes, at 20 '
            'minutes at the latest (scripts !Phase 1 Build, !Phase 2 Build, !Phase 3 Build, !Phase 4 Build, Enable '
            'Karl 1, Enable Karl 2, !Fire Ambush, !Fire Anthrax and !Fire Sand worm; roster).',
            '**The City attacks second.** It wakes 10 minutes after the outpost, or at once when your units enter '
            'rows 4 to 6. Then it builds Rebels, ALLAHU ACKBAR, Scorpions, Quad Cannons, Technicals, Toxin Tractors '
            'and a Bomb Truck, all **born Heroic**, paid from its $70,000, and they hunt you from the north. Hold a '
            'line north of your base with Hellstorm Cannons (range 500) and Sentinel Cannons in front to stop ALLAHU '
            'ACKBAR and Bomb Trucks (scripts User Enters City Area, Build Condition-->City Breached and Give GLA '
            'City Base +50K; map.ini; roster).',
            '**The main base wakes at 20 minutes** after the mission starts, or at once when your units enter rows 1 '
            'to 4. Then it builds 12 attack groups with its $250,000, and they never stop until its factories die. '
            'Its SCUD Launcher (550) outranges your Hellstorm Cannon (500); the **Hammer Cannon** (750) outranges '
            'it. Try to break the City buildings (group 10 at C3) before 20 minutes, killing Jarmen Kell (D4, range '
            '300) first with Sharpshooters (400) or Hammer Cannon fire, because he kills vehicle crews (scripts User '
            'Enters Main Area, Build Condition-->Main Breached, Jarmen Kell 1.0_Uses Vehicle Snipe and Jarmen Kell '
            '1.2_Kell Vehicle Snipes; group 10 at C3; catalog; roster).',
            '**The finish.** You win when every factory building of all three GLA sides and the **SCUD Storm at E1** '
            'are dead, and the main GLA has no Mega Marauder, Command Bus, Assault Airship, Mega Man Cannon or '
            'Worker left. Kill the Command Center in group 25 at D1 early, because the GLA rebuilds Workers while it '
            "has fewer than 3. When the main GLA's last factory falls the whole map is shown. Hunt the Assault "
            'Airships with Advanced Gattling Tanks and Gun Batteries, and the Mega Marauders (190) from far with '
            'Immolator Cannons and Hammer Cannons. Nothing fires back when the SCUD Storm dies (scripts '
            'Win_Condition, Need workers ! and Main Base_All Destroyed-->Reveal Map; group 25 at D1; catalog).',
        ],
    },
    "China 08 Artillery": {
        "lines": [
            '🎯 **Goal:** wipe out the GLA_Enemy base in the north (A2-H4; Command Center E2, Arms Dealer F2, '
            'Black Market H2). You win when the GLA has no building left that can build AND no Mega Marauder, no '
            'Black Market and no War Factory. A second way also wins: no Black Market, War Factory, Arms Dealer '
            'and Barracks left AND no GLA_Enemy unit inside the big north area B2-H3. About 8 seconds of ending '
            'film, then victory (scripts Win Condition, END_Start_, END_Cheer_, END_Audio_, END_Final_).',
            '⚠️ **Lose check:** you lose only when everything you own is destroyed (script Lose Condition, then '
            'Lose_END_Start_ to Lose_END_Final_).',
            '💰 **The GLA gets $100,000 on every level** when the opening film ends (once). You get 30,000 on '
            'Easy, 18,000 on Normal, 10,000 on Hard (scripts Set Money - E, Set Money - N, Set Money - H).',
            '🎖️ **GLA gifts at the start:** rank 10, Scud Launcher, Anthrax Bomb, Marauder, Technical Training, '
            'Sandworm, Cash Bounty 3, Skydiver Bomb and Rebel Ambush 3, plus free upgrades (Camo Netting, '
            'Scorpion Rocket, AP Bullets, AP Rockets, Junk Repair, Fortified Structure, Anthrax Beta, Toxin '
            'Shells and more). With Technical Training, the map makes almost every GLA unit made after that born '
            'Heroic (Rebels, Tunnel Defenders, Scorpions, Marauders, Quad Cannons, Technicals, Scuds, E100, '
            "MAUS...), and the GLA Command Center's bounty is 100%, so the GLA earns cash for every unit of yours"
            ' it kills (script !GLA PWERUPS; map.ini).',
            "🏗️ **Your own buildings call the big GLA groups:** udr's checks count your real Artillery buildings "
            '(Spec_ names), so they work. Barracks + War Factory (you start with a Barracks, so your first War '
            'Factory does it): up to 10 Rebels, 2 anti-tank soldiers, 2 Technicals, 2 Toxin Trucks. Airfield: 5 '
            'Flak Troopers, 5 Quad Cannons. Propaganda Center + Internet Center: 2 anti-tank guns, 2 Tunnel '
            'Defenders, 2 Scorpions, 2 Cameleons. 8 Hackers or 4 Hacker Vans: 6 Terrorists, 4 Rebels, Jarmen '
            'Kell, 2 Marauders, 2 King Cobras, 3 Rocket Buggies. These are the build checks of the "! p1" to "! '
            'p4" teams, and the teams hunt you once built (scripts !phase 1 condition, !phase 2 condition, !phase'
            ' 3 condition, !phase 4 condition, !hunt).',
            '☢️ **Do NOT build a Nuclear Missile Launcher:** the China tech lock is switched off, so you can '
            'build it, but the moment you have one (and the GLA Command Center !cc at E2 still stands) the GLA '
            'drops a Skydiver Bomb, two Anthrax Bombs and a Rebel Ambush on your base (B7-C8), fires the Sandworm'
            ' at your most valuable spot and sends EVERY GLA unit to hunt you. It also starts the huge "! p5" '
            'group: 20 Rebels, 20 Tunnel Defenders, 5 anti-tank guns, 5 Scuds, 5 Rocket Buggies, 5 Quads, an '
            'E100, a MAUS and 4 Mortar Tanks. Killing !cc first stops the bomb part (scripts !FU vrig!, !phase '
            'NUKE, Limit China Technology).',
            '⏱️ **Timed waves:** when the film ends the game sets wave timers: 3 minutes (Normal, Hard), 5 '
            'minutes (named "EASY" but it runs on every level), 12 minutes and 20 minutes (Normal, Hard). They '
            'start the "Level 1/2/3 Attack" teams (Scorpions, Quad Cannons, Rocket Buggies, Technicals, Tunnel '
            'Defenders, Rebels; Level 3 adds Marauders) that drive down three roads to your base (west B4-B8, '
            'middle D3-D7, east F2-G7-E8). The script switches off the older wave check when the next starts, but'
            ' the game does not look at that switch for team building, so older waves most likely keep coming too'
            ' (scripts Set Timers, Attack Wave 1 Condition, Attack Wave 1 Condition - EASY, Attack Wave 2 '
            'Condition, Attack Wave 3 Condition, Level 1 Attack 1 to Level 3 Attack 4).',
            "🧨 **Traps and defences stay on every level:** udr's scripts that would remove demo traps (Easy, "
            'Normal) and Stinger Sites (Easy, Normal) are switched off and nothing turns them on, so all 24 demo '
            'traps (e.g. B6, C6, C7, D6, E6, G5, H5, D3, F3, F4) and all 4 Stinger Sites (D3, E3, F2) stay. The '
            'base also has 47 Missile Stations, 12 Mortar Sites, 13 Mega Marauders and 20 Angry Mob nests placed '
            '(scripts JDG_Remove_GLABase_Defenses, JDG_Remove_Town_DemoTraps, Delete Stingers (N), Delete '
            'Stingers (E)).',
            '🏘️ **Town and base guards:** when the film ends, 4 Tunnel Defenders go into each of three town '
            'buildings (C6, E5, F5) and hunt you when pushed out; two Scorpion pairs and two groups of 3 Tunnel '
            'Defenders patrol the base at C2-D3 and E2-G3 (scripts Create Garrison Teams, Garrison Building 1 '
            'then Hunt, Garrison Building 2 then Hunt, Garrison Building 3 then Hunt, Spawn GLA Start Teams, '
            'Guard Team 1 to Guard Team 4).',
            '🎁 **Help for you:** about 34 seconds after the film, 2 Listening Outposts arrive at B8. The script '
            '"Give Infantry Capture" orders the capture upgrade with an AI action, which does nothing for a human '
            'player, so buy Capture Building at your Barracks ($1,000) yourself; then the empty American Barracks '
            '(F8), Power Plant and War Factory (E8) work for you once captured. Jarmen Kell appears at H7 and snipes the drivers of 2 Quad '
            'Cannons there, most likely leaving them empty for you to grab. On Easy only, the GLA stops building '
            'new base buildings once any unit of yours is in A2-H4 (scripts Briefing 1 Audio, Briefing 2 Audio, '
            'Briefing 3 Audio, Bring in Listening Posts, Give Infantry Capture, Enable War Factory, Enable Power '
            'Plant, Enable Barracks, Kell Snipe, JDG_Easy_TurnOff_BaseRebuild).',
        ],
        "areas": [Area('!area final', 'Clear GLA units to win', 'win')],
        "targets": [Target('!cc', 'GLA Command Center', 'win'),
                    Target('!ad', 'GLA Arms Dealer', 'win'),
                    Target('!bm', 'GLA Black Market', 'win')],
        "versions": {'Easy': [
            '🎁 **"Easy" version, no GLA gifts and no nuke punishment:** udr switched off the gift script and the '
            'Nuclear Missile Launcher revenge script, so the GLA gets no rank 10, no Sandworm, Scud, Anthrax or '
            'other powers, no free upgrades, and no bombs fall when you build a nuke. The map.ini part with the '
            'born-Heroic units, the stealthy bomb truck and the 100% bounty is removed too (scripts !GLA PWERUPS,'
            ' !FU vrig!; map.ini).',
            '🏰 **Much thinner base:** the 47 Missile Stations, 13 Mega Marauders, 12 Mortar Sites, 20 Angry Mob '
            'nests and 2 Command Trucks are gone from the map. The GLA still gets $100,000 and the demo traps and'
            ' Stinger Sites still stay (places; script Set Money - E).',
            '🏗️ **Build-triggered groups most likely still come:** udr only switched off the Hackers check and '
            'the nuke check, but the game does not look at that switch for team building, so the "! p4" and "! '
            'p5" groups most likely still come; the War Factory, Airfield and Propaganda/Internet Center groups '
            'are unchanged (scripts !phase 4 condition, !phase NUKE).',
        ]},
        "beat": [
            '**Right after the film** you get $10,000 on Hard ($18,000 on Normal, $30,000 on Easy), a Command '
            'Center, a Barracks, a Coal Power Plant, 2 Dozers, 2 Immolator Cannons, a Main Battle Tank, 2 Dragon '
            'Tanks and 2 Advanced Gattling Tanks. First build a **Supply Center** by the Supply Dock at C8, then two '
            'Sentinel Cannons at B7. About 34 seconds after the film 2 Listening Outposts drive in at B8; they see '
            'hidden things, so send one to B7-C7 first: demo traps hide at C7, B6 and D8 (scripts Set Money - E, Set '
            'Money - N, Set Money - H and Bring in Listening Posts; places; roster).',
            '**Capture early.** First buy Capture Building at your Barracks ($1,000, 30 seconds): the script\'s '
            'own order for it is an AI action that does nothing for you. Then take the Missile Artillery Platform '
            'at E8 (ground '
            'and air, range 400) on the east road the attacks use, the Oil Derrick at D7, the empty American War '
            'Factory and Power Plant at E8 and the American Barracks at F8; the game switches them on once they are '
            'yours. The platform at B5 is close to groups 1 and 4 at A5, so take it after step 6 (scripts Give '
            'Infantry Capture, Enable War Factory, Enable Power Plant and Enable Barracks; groups 1 and 4; places; '
            'catalog).',
            '**Sell your Barracks, then build the War Factory.** The GLA sends a big hunting group (10 Rebels, '
            'Technicals, Toxin Tractors, all born Heroic) while you own a Barracks AND a War Factory, and it counts '
            'only your own Barracks, not the captured American one. So when your MG Red Guards are out, **sell the '
            'Barracks**, then build the War Factory and **Hellstorm Cannons** (range 500) at B7 (scripts !phase 1 '
            'condition, !hunt and !GLA PWERUPS; teams ! p1 Infantry and ! p1 Tank; map.ini; roster).',
            '**Timed attacks.** On Normal and Hard the first wave starts 3 minutes after the film, a smaller one at '
            '5 minutes on every level, and bigger waves at 12 and 20 minutes (Normal and Hard). They come by three '
            'roads (west by B4 and B6, middle by D5 and D7, east by H5 and E8), and all three end at **B7-B8**, so '
            'keep your cannons and tanks there. They bring Scorpions, Quad Cannons, Rocket Buggies, Technicals, RPG '
            'Troopers and Rebels, all born Heroic (script Set Timers; scripts Attack Wave 1 Condition, Attack Wave 1 '
            'Condition - EASY, Attack Wave 2 Condition, Attack Wave 3 Condition and !GLA PWERUPS; waypoints Attack '
            'Path 1, Attack Path 2 and Attack Path 3).',
            '**Never build these:** an **Air Field** (it brings Flak Troopers and Quad Cannons), an Internet Cafe '
            'while you have a Weapon Research Plant (Recoilless Riflemen, RPG Troopers, Scorpions, Chameleons), and '
            '8 l33t Hackers or 4 Hack Vans (ALLAHU ACKBAR, Rebels, Jarmen Kell, Marauder Tanks and more). All these '
            'groups hunt you. A Weapon Research Plant alone is safe, so build it for Hammer Cannons and Burritos '
            '(scripts !phase 2 condition, !phase 3 condition, !phase 4 condition and !hunt; roster).',
            '**Money.** The big Supply Pile at B6 is close to groups 1 and 4 at A5, whose Heavy Mortars reach 490. '
            'Your Immolator Cannons reach 500, so kill those mortars from the longest range first, then mine B6. '
            'More money: the Supply Dock at C8, the Supply Pile and Oil Derrick at D7, the Supply Dock at F6 and the '
            'oil and supply at H6. At rank 3 take **Cash Hack**: the GLA starts with $100,000. Every unit you lose '
            'pays the GLA (scripts Set Money - H and !GLA PWERUPS; groups 1 and 4; Worth Taking; roster).',
            '**Clear the way north.** Buy the **Hammer Cannon** science when you can: it reaches 750, farther than '
            'any GLA defense here (Heavy Mortar 490). In the town let a Listening Outpost go first, because demo '
            'traps hide at C6, D6, E6, F4 and F5. RPG Troopers sit in the town buildings at C6, E5 and F5 and come '
            'out to hunt you. Then break group 5 at C4 and group 2 at D5 (scripts Create Garrison Teams, Garrison '
            'Building 1 then Hunt, Garrison Building 2 then Hunt and Garrison Building 3 then Hunt; groups 2 and 5; '
            'catalog).',
            '**Never build a Temple Of Gaia.** The GLA fires nothing on a timer here. But the moment you own a '
            'Temple Of Gaia while the GLA Command Center (!cc at E2) stands, the GLA drops a Skydiving Team, Anthrax '
            'Bombs and an Ambush on your base (B7-C8), fires the **Sandworm** at your most costly spot, and sends '
            'every unit to hunt you; the Temple also starts a huge group with SCUD Launchers, an E-100 and a Maus '
            '(scripts !FU vrig! and !phase NUKE; waypoints !FU1, !FU2, !FU3 and !FU4; places).',
            '**The win.** Destroy every GLA building that can make units, both Black Markets, both War Factories and '
            'all 13 Mega Marauders (groups 15 to 24, from C2-C3 to G2; the Command Center is group 23 at F2); the 2 '
            'Command Buses (groups 22 and 24) most likely count too. Come in from the **west side** (groups 12, 16, '
            '18 and 20 have no Heavy Mortar) and shell the base with Hammer Cannons from 750; Mega Marauders reach '
            'only 190. Nothing fires when you enter the base or kill !cc (script Win Condition; groups 12, 16, 18, '
            '20, 22, 23 and 24; catalog).',
        ],
    },
    "China 09 Artillery": {
        "lines": [
            '🎯 **Goal:** kill the "factory" buildings of all four GLA bases: every Arms Dealer, Barracks, Command'
            ' Center, Supply Stash and Airpad of BG1 (top left, A1-C3), BG2 (top right, F1-H3), BG3 (bottom left,'
            ' B6-D8) and BG4 (bottom right, F6-H8). Other buildings do not count (scripts Win Start, Factory List'
            ' Create).',
            '⚠️ **Keep the nuclear plant alive:** if the Nuclear Reactor (E5) or either Storage Bunker (E5, F5) '
            'is destroyed, you lose about 2 seconds later. Losing everything you have also loses (scripts Lose '
            '(Bunkers and Reactor Lost) Start 1-3, Lose (KIA) Start, Lose Final).',
            "⏱️ **12-minute countdown:** after the film a 12:00 timer runs. The film's bomb trucks most likely "
            'blow up your Command Center, War Factory, Airfield and two Power Plants, and you start with no '
            'dozer. At 0:00 six helicopters bring 4 BattleMasters, 5 Tank Hunters and a dozer. Easy and Normal '
            'get 3 more helicopters (Gattling tanks, plus a Dragon tank on Normal), Hard does not (scripts '
            'Reinforcement Timer Start, Send In the Reinforcements (H), Send In the Reinforcements (E N), Spawn '
            'Buzz Dusty Cooky n Riders (E), Spawn Buzz Dusty Cooky n Riders (N), TruckBoom04).',
            '🎖️ **At 12:00 the GLA gets stronger too:** BG1, BG2 and BG4 get Technical Training (map.ini then '
            'makes almost every GLA unit born Heroic), Cash Bounty 3 (map.ini makes the Command Center bounty '
            '100%) and Scorpion rockets. BG4 also gets Rebel Ambush 3 and the Anthrax Bomb (scripts !get tech!, '
            '!get scorpion missle all).',
            "☢️ **Do not build a Nuclear Missile or a Propaganda Center:** your Nuclear Missile makes BG1's "
            "worker build a Scud Storm at A1 and BG2's worker build a Karl Gerat at H1. A Propaganda Center alone"
            ' does it too while you hold more than $40,000 / $35,000. Each one fires at your most valuable spot '
            'whenever it is ready, but only while you hold more than $20,000, so spending your money keeps them '
            'quiet (Scud Storm reloads in 7 minutes, Karl Gerat in 8) (scripts !Build Scud for BG1, !Build karl '
            'for BG2, !Fire ScudStorm! bg1, !Fire Karl! bg 2).',
            '🧪 **Nuclear Missile, or Propaganda + Internet Center:** BG4 fires the Anthrax Bomb and Rebel Ambush '
            'at your most costly spot whenever they are ready; the Propaganda + Internet Center way fires Rebel '
            'Ambush only while you hold more than $20,000 and the Anthrax Bomb only above $30,000. BG1, BG2 and '
            'BG4 get Scud Launcher and Marauder sciences and can '
            'build flying tanks, Dragonflies and flying Scuds. It also starts the big "!Nuke" hunt teams of BG1, '
            'BG2 and BG4 (the Propaganda + Internet Center way only while you hold more than $30,000) (15 '
            'infantry, 5 hijackers, 13-vehicle groups, 5 bomb trucks, balloons, Dragonflies and a flying Scud) '
            '(scripts !Fire Anthrax BG4, !Fire rebels BG4, !Give Science to Nuke, !Build Nuke team, !hunt then '
            'down, !hunt With Style).',
            '💰 **Money:** each GLA base starts with $30,000 and a supply pile of 100,000 (BG4 has two of 50,000),'
            ' on every difficulty. Each time BG1, BG2 or BG4 builds a Palace or a Black Market it gets another '
            '$30,000 and buys upgrades (Anthrax Beta, Fortified Structures, Toxin Shells, AP Bullets, AP Rockets,'
            ' Camouflage, Junk Repair...). At the very start, during the film, the script buys Capture Building '
            '($1,000) for you with your start money; its Chain Guns order is refused because Chaos\'s buildings '
            'already gave you Chain Guns, and Neutron Shells do not exist. You get $12,000 on Easy and Normal '
            'after the film; on Hard the script does not set your money, so with the default $10,000 you most '
            'likely have $9,000 (scripts BG1-BG4 Start Cash, Supply Pile Size(s), !Get upgrades bg1/bg2/bg4 '
            'palace, !Get upgrades bg1/bg2/bg4 BM, Give upgrade to Nuke Cannon, Give player money).',
            '🫥 **Hidden dangers:** at the start BG1, BG2 and BG4 put Camo Netting (free in map.ini) on their '
            "buildings, so defences are hidden. GLA bomb trucks are always stealthed (map.ini). BG1's 32 demo "
            'traps stay on the map, because the script that deletes them is switched off (C2, C3, C7, D7, D8, E8,'
            ' F1, F7, G8) (scripts Hide defences for all GLA, Delete Demo Traps).',
            '🚨 **What wakes the GLA:** at the start the bases build nothing. Units start right after the film, '
            'buildings after 4 minutes, or earlier when one of your units enters that base\'s "Extended '
            'Perimeter". Attacks grow with time. The last level starts 3 minutes (BG3), 5 (BG1), 8 (BG2) or 12 '
            '(BG4) after the helicopters. What they send depends on your army: 6+ infantry, 4+ tanks, 3+ '
            'artillery or 2+ defences each bring a matching counter-team, and rebel squads try to capture the '
            'nuclear plant (scripts BG1-BG4 Build Units On, Build Structures On, Attack Level 1-5 Set, Post '
            'Reinforcement Timers Start, C BG01 Anti-*).',
            '📡 **Spy posts (A5, H6, A8):** when your unit goes near one, its 5 defenders join you and a BG1 squad'
            ' appears to attack them. When the squad dies, the spy post becomes yours, and spy posts give a '
            'Carpet Bomb button (map.ini). The posts are shown on the map at 3:00 (scripts Spawn Spy Fighters '
            '01-03, TS Spy Fighters 01-03, Spy Fighters 01-03 Destroyed, Reveal Spyposts, Set Skillset & limit '
            'Science level).',
        ],
        "areas": [Area('Spy 01 Reveal Area', 'Spy post: GLA squad', 'alarm'),
                  Area('Spy 02 Reveal Area', 'Spy post: GLA squad', 'alarm'),
                  Area('Spy 03 Reveal Area', 'Spy post: GLA squad', 'alarm')],
        "targets": [Target('Nuclear Reactor 01', 'Nuclear Reactor', 'keep'),
                    Target('Storage Bunker 01', 'Storage Bunker 1', 'keep'),
                    Target('Storage Bunker 02', 'Storage Bunker 2', 'keep')],
        "versions": {'Easy': [
            "🟢 **Easy version: udr's extra scripts are switched off.** No Scud Storm or Karl Gerat is built or "
            'fired, BG4 does not fire Anthrax or Rebel Ambush, no $30,000 gifts for Palaces and Black Markets, no'
            ' free upgrades, no Camo Netting. Still on: the 12:00 sciences, the Nuclear Missile sciences and the '
            'Scorpion rockets. The "!Build Nuke team" script is switched off too, but it is the build check of '
            'the big "!Nuke" teams and the game does not look at that switch, so they still come (scripts !Build '
            'Scud for BG1, !Fire ScudStorm! bg1, !Fire Karl! bg 2, !Build karl for BG2, !Fire Anthrax BG4, !Build'
            ' Nuke team, !Fire rebels BG4, Hide defences for all GLA, !Get upgrades ...).',
            '🟢 **Easy map.ini: no Heroic units.** GLA units are no longer born Heroic, bomb trucks are not '
            'stealthed, the 100% Command Center bounty is gone, and Arms Dealers cannot build Marauders or Scud '
            'Launchers (map.ini).',
            '🟢 **Easy map: far less on the GLA side.** BG1, BG2 and BG4 lose their 12 Mega Marauders. The bases '
            'lose their Missile Stations (BG1 had 10), Scud Positions, Mortar Sites, Power Plants, Airships, '
            "Command Trucks and BG1's Airpad. You get 3 Hacker Vans. The 32 demo traps stay (places).",
        ]},
        "beat": [
            '**After the film** you most likely have no Command Center, no War Factory, no Air Field and no Dozer. '
            'You still have a Barracks, a Supply Center, 4 Hammer Cannons (range 750), Sentinel Cannons, 4 Listening '
            'Posts, tanks and many MG Red Guards. You get $12,000 on Easy and Normal; on Hard the script does not '
            'set your money, and it has bought Capture Building ($1,000) during the film, so you most likely have '
            '$9,000. First buy a **Supply Helicopter** for the Supply Docks at D5 and E5. Your Barracks can '
            'build Siege Soldier (range 400), Sharpshooter, Pangolin and Officer without their other buildings, so '
            'add **Siege Soldiers** (scripts Scene End, Give player money, Give upgrade to Nuke Cannon and Set '
            'Skillset & limit Science level; '
            'places; roster).',
            '**Attacks start right after the film.** Your army already passes the checks, so all four GLA bases send '
            'anti-infantry, anti-tank and anti-defense teams from the start: from BG1 by B4 to C4, from BG2 by G4 to '
            'F3, from BG3 by D7 to D6 and from BG4 by G6 to F6, then they hunt. Hold those four ways with Sentinel '
            'Cannons (225, more than Rebels and RPG Troopers) and keep the Hammer Cannons behind them. Anti-defense '
            'teams go for your **Coal Power Plants** first, so guard them (scripts BG1 Build Units On, C BG01 '
            'Anti-Infantry A, C BG01 Anti-Armor A, C BG01 Anti-Defense A and Artillery Priority Create; waypoints '
            'BG01 Attack Waypath, BG02 Attack Waypath, BG03 Attack Waypath and BG04 Attack Waypath; catalog).',
            '**The 12:00 countdown.** The bases get stronger at set times while it runs. At 0:00 helicopters bring 4 '
            'Ravage, 5 Grenadier Tank Hunters and your only **Construction Dozer** to E5 (Easy and Normal add a few '
            'tanks, Hard adds nothing). At 0:00 the bases go up a level: Scorpions with Marauder Tanks, and two '
            'stealthed Bomb Trucks that drive at your Coal Power Plants. Keep your Listening Posts (they see hidden '
            'units) next to the power plants (scripts Reinforcement Timer Start, Reinforcement Inbound Timer Start, '
            'Send In the Reinforcements (H), Send In the Reinforcements (E N) and TS BG01 Anti-Power A; map.ini; '
            'catalog).',
            "**Never build a Temple Of Gaia.** It makes BG1's Worker build a SCUD Storm at A1 and BG2's Worker a "
            'Mega Man Cannon at H1, and after 0:00 BG4 fires Anthrax Bomb and Rebel Ambush at you. A Weapon Research '
            'Plant starts the same two builds while you hold more than $35,000 or $40,000, so **keep your money '
            'under $35,000**. Never add an Internet Cafe to a Weapon Research Plant: with both, BG4 fires Rebel '
            'Ambush at your most costly spot while you hold more than $20,000, and above $30,000 the Anthrax Bomb '
            'and the big hunting teams come too (scripts !Build Scud for BG1, !Build karl for BG2, !Fire Anthrax BG4, '
            '!Fire rebels BG4, !Give Science to Nuke and !Build Nuke team; roster).',
            '**After 0:00 the GLA gets stronger.** BG1, BG2 and BG4 get Technical Training, so most units they build '
            'from then on are born Heroic, and Cash Bounty 3, which the map.ini sets to the full cost of each unit '
            'of yours they kill: lose as few units as you can. Keep the Dozer safe; most likely no new one comes. '
            'With it build a War Factory, then **Hellstorm Cannons** (500) at C4, F4, D6 and F6. The script sets you '
            'to rank 1, so keep your four Hammer Cannons alive (scripts !get tech!, Reinforce Dozer and Set Skillset '
            '& limit Science level; map.ini; roster).',
            '**Money.** Your Supply Helicopter gathers at D5 and E5. The script buys Capture Building ($1,000 of '
            'your money) for you at the start; if your start money was under $1,000 it could not, so then buy it '
            'at the Barracks. Then let MG Red Guards take the **Missile '
            "Artillery Platforms** at C4 and E7 (ground and air, 400), on BG1's and BG3's ways in, and enemy Oil "
            "Derricks such as BG3's at B7 and C8. Spend what you gather, because of step 4 (scripts Give upgrade to "
            'Nuke Cannon and BG3 Supply Pile Sizes; places; catalog).',
            '**Break BG3 (bottom left) first.** It reaches its last level soonest after 0:00 and has no Mega '
            'Marauder. Kill the Tunnel Networks (175) of group 5 at C6, group 4 at D7 and group 15 at D8 with Hammer '
            'Cannons from out of their reach, then group 17 at C8 and group 18 at B7. Send one cheap MG Red Guard '
            'first: Demo Traps lie at C7, D7 and D8. Then BG4 (bottom right): group 6 at G7 (Heavy Mortar, 490) and '
            'group 13 at G8. Late teams go for power, and the **Nuclear Reactor** at E5 counts as power (scripts BG3 '
            'Attack Level 5 Set and Power B Priority Create; groups 4, 5, 6, 13, 15, 17 and 18; catalog).',
            '**Strikes.** Nothing fires at you unless step 4 wakes it. If it does, the SCUD Storm (every 7 minutes) '
            'and the Mega Man Cannon (every 8 minutes) fire at your most costly spot each time they are ready while '
            "you hold more than $20,000, and BG4's Anthrax Bomb and Rebel Ambush aim there too. To be safe, kill the "
            'two **Workers** early: the one in group 27 at A1 builds the SCUD Storm, the one in group 20 at H1 the '
            'Mega Man Cannon (scripts !Fire ScudStorm! bg1, !Fire Karl! bg 2, !Fire Anthrax BG4 and !Fire rebels '
            'BG4; groups 20 and 27; map.ini).',
            '**The win.** Destroy every Arms Dealer, Barracks, Command Center, Supply Stash and Airpad of all four '
            'bases; other buildings do not count. BG1: groups 22, 25, 26 and 27 (A1-B1); BG2: groups 14, 16 and 20 '
            '(G1-H2); BG3: groups 17 and 18; BG4: groups 13 and 23 (G8-H8). Nothing extra fires when they die. '
            '**Never let the Nuclear Reactor** (E5) or a Storage Bunker (E5, F5) die: you lose at once (scripts Win '
            'Start, Factory List Create and Lose Final; groups 13, 14, 16, 17, 18, 20, 22, 23, 25, 26 and 27; '
            'places).',
        ],
    },
    "China 10 Artillery": {
        "lines": [
            '🎯 **Goal:** destroy all six GLA statues: STATUE-00 (E5), STATUE-01 (C6), STATUE-02 (E7), STATUE-03 '
            '(F6), STATUE-04 (G5) and STATUE-05 (E1, next to the GLA base). When the sixth one falls, the ending '
            'starts and you win; the GLA base does not have to die (scripts Victory Condition, STATUE-00 '
            'Destroyed ... STATUE-05 Destroyed).',
            '⏳ **The opinion meter is your clock:** the "International Opinion" number goes down by itself all '
            'the time, and when it reaches 0 you lose (you also lose if all your things are destroyed). It most '
            'likely starts at 40 on every difficulty, and from 40 it takes about 13 minutes to reach 0. Each '
            'statue gives +15 (Easy +25 more, Normal +7 more, the E1 statue +10 more), so you must keep killing '
            'statues (scripts When INTRO_DONE is TRUE, Set Degradation Rate>40 ... Set Degradation Rate<5, Lose '
            'Condition-IO<=0-01, Lose Condition-IO<=0-03, Lose Condition-All destroyed, STATUE-00 Destroyed).',
            '💰 **Enemy gifts:** the main GLA (AIOpponent) gets $100,000 and the Marauder science; the third GLA '
            '(AIOpponent03) gets $100,000 and the Scud Launcher science. The main GLA also gets Rebel Ambush and '
            'starts buying the Capture Building and Camouflage upgrades. There are no born-Heroic units in this '
            'map.ini (scripts Set Attributes, Set Attributes (AIOpponent03), Set RebelAmbush, HARD-Set '
            'RebelAmbush).',
            '🚨 **Your own base sets off an attack at once:** the script counts your China buildings in the base '
            'area (A6-F8). Your starting Command Center, Barracks and Power Plant already make 3, so a GLA group '
            '(up to 4 Scorpion tanks) is sent to attack your base from the start, and again each time it gets '
            'back to its waiting place (E1-F2) (scripts Respond-Initial-Cond-01-C, Set China Structure List, '
            'SEQ-SUB-Deploy-TEAM-Task-C, ReturnToPool-TEAM-Task-C).',
            '🎭 **Rebel Ambush in your base:** the GLA command center (H1) fires Rebel Ambush at your base (A7, '
            'A8, B7 or C8). Easy: once only. Normal: after 4-5 minutes, then every 20-27 minutes. Hard: after 1-2'
            ' minutes, then every 4-6 minutes, and each time 3 ambushes at once plus a group of 20 rebels. On '
            'Normal and Hard the rebels then try to capture your buildings. It stops when that command center is '
            "no longer GLA's (scripts Set RebelAmbush, HARD-Set RebelAmbush, NORM-LaunchAmbush-A, "
            'LaunchAmbush-B1, HARD-LaunchAmbush-A, HARD-LaunchAmbush-B1, RebelAmbush-Capture).',
            '📈 **Every statue makes the GLA stronger:** a "regions" count starts at -3 (Easy), -1 (Normal) or 0 '
            '(Hard) and goes up 1 per statue. At 2: Squad-02 is built (Quad Cannons, Scud, Scorpions). At 3: '
            'Squad-03 (bikes) and truck attacks. At 4: Squad-04, the Assault-01 group marches to your base, and '
            'on Hard a tunnel group from B5 attacks your base. At 5: the big Squad-05 (15 vehicles), Assault-02 '
            'hunts you and the third GLA may build again. On Hard this starts with your 2nd statue, on Normal '
            'with your 3rd (scripts EASY/NORM/HARD-Set COUNTER-Regions Controlled, Controlled >= 2 Regions ... '
            'Controlled >= 5 Regions, Launch TEAM-Assault-01, Launch TEAM-Assault-02, Launch Tunnel Attack-01, '
            'Launch Tunnel Attack-02).',
            '⏰ **Last stand:** when the five town statues (00-04) are down, a 5-minute timer starts. When it '
            'ends, or when the main GLA has 12 or fewer buildings left, all three GLA sides hunt you. Be ready to'
            ' finish the E1 statue fast (scripts Destroyed 5 Statues, All Statues Destroyed, Last Ditch Effort).',
            '🛡️ **Alarm zones:** your units in the north band (B1-H3) bring Scorpions, and also Angry Mobs if '
            'your force there is strong (value 2000 or more); in the west (A2-C6) they bring Scorpions; in the '
            'north, west or east (F5-H8) they bring 3 Quad Cannons (scripts Respond-Initial-Cond-01-A, '
            'Respond-Initial-Cond-02-A, Respond-Initial-Cond-01-B, Respond-Initial-Cond-03-D).',
            '🔥 **GLA with China tanks (H6):** the second GLA (AIOpponent02) gets an Inferno Cannon squad with '
            'Battlemaster and Gattling guards (Hard: 2 Inferno, 2 Dragon, 5 Battlemaster, 2 Gattling). The guards'
            ' hunt you when they see you; the squad shells the town buildings (scripts EASY-Spawn '
            'TEAM-DemolitionSquad, NORM-Spawn TEAM-DemolitionSquad, HARD-Spawn TEAM-DemolitionSquad, '
            'SUB-EnemySighted-DemoSquadGuard, SUB-Check Pub01-01).',
            '💵 **Difficulty:** your money is $30,000 / $15,000 / $10,000. Easy gives you 5 more Battlemasters and'
            ' 2 Hackers, removes 5 Stinger Sites, the B5 tunnel and the demo traps; Normal removes the demo traps'
            ' and the B5 tunnel; Hard keeps all of them. The Stinger Sites and tunnels are hidden under '
            'camouflage nets (scripts EASY/NORM/HARD-Set Player Money, EASY-Extra Units, EASY-Remove Stinger '
            'Sites, EASY-Remove Demo Traps, NORM-Remove Demo Traps, NORM-Remove Tunnel Network, Camouflage '
            'Stinger Sites).',
        ],
        "areas": [Area('AREA-PlayerBase', '3 buildings = attack', 'alarm'),
                  Area('AREA-Perimeter-A', 'North alarm', 'alarm'),
                  Area('AREA-Perimeter-B', 'West alarm', 'alarm')],
        "targets": [Target('STATUE-05', 'Statue E1 (near base)', 'win'),
                    Target('STATUE-04', 'Statue G5', 'win'),
                    Target('STATUE-03', 'Statue F6', 'win'),
                    Target('STATUE-00', 'Statue E5', 'win'),
                    Target('STATUE-01', 'Statue C6', 'win'),
                    Target('STATUE-02', 'Statue E7', 'win')],
        "beat": [
            '**The opinion meter is your clock.** It starts at 40 and falls by itself; at 0 you lose (about 13 '
            'minutes from 40). Each statue you destroy gives +15 on Hard (+22 Normal, +40 Easy), so you cannot sit '
            'in your base. Your money is $10,000 on Hard ($15,000 Normal, $30,000 Easy). First build a **Sentinel '
            'Cannon** (it needs only your Coal Power Plant) by your Command Center, then a Supply Center between the '
            'Supply Docks at B7 and B8, then a War Factory (scripts Set Degradation Rate>40, Set Degradation '
            'Rate>30, Lose Condition-IO<=0-01, STATUE-01 Destroyed, HARD-Set Player Money, NORM-Set Player Money and '
            'EASY-Set Player Money; Worth Taking; roster).',
            "**Your base is attacked from the start.** Your starting buildings already pass the GLA's check, so up "
            'to 4 Scorpions come from E1-F2 as soon as the GLA has them. The GLA Command Center at H1 also fires '
            '**Rebel Ambush** into your base: on Hard 3 at once, first after 60 to 120 seconds, then every 240 to '
            '340 seconds; on Normal one, first after 240 to 300 seconds; on Easy only once. Keep your 2 Dragon Tanks '
            '(best against Rebels) and 3 Advanced Gattling Tanks at B7. The ambushes stop when the H1 Command Center '
            "is no longer the GLA's (scripts Respond-Initial-Cond-01-C, HARD-Set RebelAmbush, HARD-LaunchAmbush-A, "
            'NORM-LaunchAmbush-A, EASY-LaunchAmbush-A and RebelAmbush-Capture; group 21 at H1; Your Answers).',
            '**Go into the alarm zones only with your whole group.** Your units in the north (B1-H3), the west '
            '(A2-C6) or the east (F5-H8) bring Scorpions, Quad Cannons and, in the north, angry mobs. The C6 statue '
            'is in the west zone and the F6 and G5 statues in the east zone, so never send one tank alone. On Hard '
            'do not build **4 or more MiGs**: then the GLA keeps building Combat Cycles too (scripts '
            'Respond-Initial-Cond-01-A, Respond-Initial-Cond-02-A, Respond-Initial-Cond-01-B, '
            'Respond-Initial-Cond-03-D and HARD-Bolster-AntiAircraft; places).',
            '**Money.** The Supply Docks at B7 and B8 and the Supply Piles at B8 are inside your base; mine them '
            'first. The Supply Piles at B4, the Supply Dock at F5, the Oil Derricks at E3 and H7 and the Oil '
            'Refinery at E3 are in alarm zones, so take them only with an escort. Five $1,000 crates disappear 149 '
            'seconds after the start, so grab any you see early. The GLA gets no money for its kills here (script '
            'Set Attributes; Worth Taking; places).',
            '**First target: the C6 statue**, the closest. Camouflaged Stinger Sites guard it (group 1 at C7, groups '
            '2 and 4 at C6) and you cannot see them without a detector; on Hard hidden Demo Traps wait at B7, C6, C7 '
            'and C8. Take one of your 2 **Listening Outposts** with your tanks. Stinger Sites reach 225, so Burritos '
            'or a Hellstorm Cannon (500) can shell them from outside. Then kill the statue with your Main Battle '
            'Tanks and Ravage (scripts Camouflage Stinger Sites, NORM-Remove Demo Traps and EASY-Remove Demo Traps; '
            'group 1 at C7; groups 2 and 4 at C6; catalog).',
            '**Every statue makes the GLA stronger**, so build your defense before the next one. On Hard, after your '
            '2nd statue come Quad Cannons, a SCUD Launcher (550) and Scorpions; after the 4th a march group drives '
            'from D2 by B4 to B7 and the tunnel group comes out of the **B5 Tunnel Network** (group 3) at your base; '
            'after the 5th a squad of 15 vehicles comes. On Normal this all comes one statue later (no tunnel '
            'attack). On Hard kill the B5 tunnel before your 4th statue and keep two Hellstorm Cannons at B6-C7 '
            '(scripts Controlled >= 2 Regions, Controlled >= 4 Regions, Controlled >= 5 Regions, Launch '
            'TEAM-Assault-01, Launch Tunnel Attack-01 and NORM-Remove Tunnel Network; group 3 at B5; catalog).',
            '**Then E7, E5 and F6.** On Hard extra town guards patrol C4 to H5, among them 5 SCUD Launchers (550, '
            'farther than your Hellstorm Cannon); catch them with fast Ravage. Groups 5 to 8 (D5 to E6) hold Rebels, '
            'Rocket Buggies and Quad Cannons. In the east a GLA side with China tanks waits at H6, on Hard with 2 '
            'Inferno Cannons (500), so meet it near F6 with your **whole army** (scripts HARD-Spawn Town Defenders, '
            'HARD-Spawn TEAM-DemolitionSquad and Guard TEAM-DemolitionSquad; groups 5, 6, 7 and 8; catalog).',
            '**Finish: kill the E1 statue before your last town statue.** When the five town statues (C6, E7, E5, '
            'F6, G5) are down, a 5-minute timer starts and then all three GLA sides hunt you; if the main GLA has 12 '
            'or fewer buildings left, that hunt starts right away. But if the E1 statue is already down, your last '
            'town statue is the sixth one and you **win at once**. E1 stands by the GLA '
            'base in the north alarm zone, so hit it from range with your army in front: Hammer Cannon (750), '
            'Burrito or Wurfrahmen 40 (500). Leave one town statue (for example G5) for last. The GLA base does not '
            'have to die (scripts Destroyed 5 Statues, All Statues Destroyed, Last Ditch Effort, STATUE-05 Destroyed '
            'and Victory Condition; places; roster).',
        ],
    },
    "China 11 Artillery": {
        "lines": [
            '🎯 **Goal:** stop six GLA convoys that drive across the map. You win when 8 (Easy), 15 (Normal) or '
            '18 (Hard) units of the LAST pair of wave 6 groups are dead. Only that pair counts (Wave 6a Team 5 and'
            ' Wave 6b Team 5, or their Easy / Normal copies), and those numbers are its whole size on each '
            'difficulty (6 + 2, 11 + 4, 11 + 7), so every unit of it must die. Ten seconds later the ending '
            'starts, a Chinese army drives in and you win. Wave 6 starts about 23:40 after the intro and the last '
            'pair comes about 25:45 (scripts Wave 6 Complete (e), Wave 6 Complete (n), Wave 6 Complete (h), Wave 6 '
            'Team Member Destroyed, Wave 6d Start, Winning Condition 1).',
            '⚠️ **Not one may escape:** if even ONE GLA unit reaches an exit, you lose 11 seconds later. The '
            'exits are C2-D3 (very close to your base in A4), F3-F5 and F6-F7. You also lose if all your things '
            'are destroyed (scripts Losing Condition 1, Losing Condition 3, Losing Condition 4, Losing Condition '
            '2).',
            '⏱️ **The waves run on a clock:** they come at fixed times after the intro, even if the last wave is '
            'still alive: wave 1 at 1:50, wave 2 at 7:10, wave 3 at 10:10, wave 4 at 15:00, wave 5 at 18:40, wave'
            ' 6 at 23:40. A siren warns you 30 seconds before each one. Each wave comes as 5 to 11 groups, one '
            'every 5 to 35 seconds (scripts Timer Starts, Timer 2 Starts, Timer 3 Starts, Timer 4 Starts, Timer 5'
            ' Starts, Timer 6 Starts, Wave 1 Start ... Wave 6d Start).',
            '🛣️ **Roads:** wave 1 comes from the west edge (A6) and drives right past your base (B5, C4) to the '
            'C2-D3 exit. Wave 2 comes from the south (C8) and goes north through D6 and E5 to F3. Wave 3 comes '
            'from A8 and goes east through B7, C7 and E7 to F6. Wave 4 comes from E8 through D7, D6 and E5 to F3.'
            ' Wave 5 comes from A8 through B7, C7, D6 and E5 to F3. Wave 6 comes from A6 AND C8 at the same time,'
            ' and both halves go to the C2-D3 exit (scripts Wave 1 Team 1 ... Wave 6b Team 5, Wave 1 Start, Wave '
            '2 Start, Wave 3 Start, Wave 4 Start, Wave 5 Start, Wave 6 Start).',
            '🚀 **Scud Storm strike at 15:00:** when wave 4 starts, the four GLA Scud Storms in H7-H8 all fire at '
            'the middle of the city (D6, D6, D7, E7). 30 seconds later the game removes them. Nothing guards them'
            ' (the GLA only has the 4 Scud Storms and 1 Scud Launcher on the map), so you can most likely kill '
            'them first, or move off D6-E7 before 15:00 (scripts Scud Attack, Scud Attack C).',
            '🏍️ **Hard is faster and bigger:** on Hard, several groups are swapped for fast Combat Bikes and '
            'Rocket Bikes (waves 1, 2, 3, 4 and 5) that race to the exits. Wave 6 on Hard is 10 groups with about'
            ' 72 units (about 58 on Normal, 44 on Easy). You also get the least money on Hard (scripts Wave 1b '
            'Start (h), Wave 1e Start(h), Wave 1j Start(h), Wave 2c Start(h), Wave 3a Start(h), Wave 4b Start(h),'
            ' Wave 5a Start(h), Wave 6 Start ... Wave 6d Start).',
            '💰 **Money and gifts:** you get $25,000 on Easy, $18,000 on Normal and $10,000 on Hard. At the very '
            'start the script buys Helix armor ($1,500, at your Air Field) and capture for your infantry ($1,000, '
            'at the Barracks) with your start money; your money is set again after the intro, so in the end they '
            'cost you nothing. It also presses '
            'Neutron Shells and Chain Guns, but none of your things has those buttons (Chaos has no Neutron Shells '
            'upgrade at all), so those two do nothing. On Easy and Normal you also '
            'get Cluster Mines and the artillery spots are shown on the map. The GLA gets no money, no sciences '
            'and no upgrades in the scripts, and the tech lock is switched off, so you can build everything '
            '(scripts Beginning Money & Start Radar (e)/(n)/(h), Upgrade Nuke Launcher to Neutron Shells, Upgrade'
            ' infantry to have capture, JDG_Easy_Give_MineDrop, Reveal Artillery Positions, Limit Tech).',
            '🎯 **Seven artillery platforms to take:** there are civilian artillery platforms in B4, B7, C7, E5, '
            'E6, D3 and E8. Capture them with infantry; each one you take shows a big area of the map around it '
            '(scripts Artillery Reveal 1 ... Artillery Reveal 7, Upgrade infantry to have capture).',
            '🔥 **Oil depot trap (E7-F7):** if the refinery, the tanker or any oil tank is destroyed, all of them '
            'blow up one after the other and the area E6-F7 turns into fire. udr named this "Fire Blocks Path 3",'
            " so it most likely blocks wave 3's road to the F6 exit (scripts Blow up the Oil Factory, Blow up Oil"
            ' Tank 1 ... Blow up Oil Tanker, Fire Destruction).',
            '🛡️ **Wave 3 opens with anti-air:** wave 3 starts with 4 Quad Cannons. They first stand guard at '
            'A7-A8, about 10 seconds at each spot, before they drive east. The next wave 3 group only comes once '
            'one of them reaches its third guard spot (scripts Wave 3 Start, Wave 3 Team 1a, Wave 3 Team 1b, Wave'
            ' 3a Start).',
        ],
        "areas": [Area('Path 1 Escape Area', 'Exit: wave 1 and 6', 'lose'),
                  Area('Path 2, 4 & 5 Escape Area', 'Exit: waves 2, 4, 5', 'lose'),
                  Area('Path 3 Escape Area', 'Exit: wave 3', 'lose')],
        "targets": [],
        "beat": [
            '**Build a War Factory first.** You start at A4 with $10,000 on Hard ($18,000 on Normal, $25,000 on '
            'Easy), a Command Center, a Supply Center, a Barracks, an Air Field and two Coal Power Plants, but no '
            'War Factory. Your army: 2 Main Battle Tanks, 2 Ravage, 4 Advanced Gattling Tanks, 3 Hammer Cannons, 3 '
            'Blacksharks, 2 Support Crawlers and 5 Grenadier Tank Hunters. Nothing is locked. After the War Factory, '
            'put two **Hellstorm Cannons** (range 500) at C4, between the road and the C2-D3 exit. All times here '
            'count from the end of the intro: you have **1:50** before the first group comes (scripts Beginning '
            'Money & Start Radar (h), Beginning Money & Start Radar (n), Beginning Money & Start Radar (e), Timer '
            'Starts and Limit Tech; places; roster).',
            '**Capture early.** At the very start the script buys the capture upgrade ($1,000) with your start '
            'money, which the intro then replaces; if the Barracks still offers it, buy it. Take the Oil Derrick '
            'at B3 first ($1,500 at once, then $200 every 12 '
            'seconds). Then take the **Missile Artillery Platforms** at B4 and D3 (they hit ground and air, range '
            '400), right on the wave 1 road. Later take the platforms at E5, C7 and B7 and the Oil Derrick at D5. '
            'Each platform you own shows a big part of the map around it (scripts Upgrade infantry to have capture, '
            'Artillery Reveal 1 and Artillery Reveal 6; places; Worth Taking; catalog).',
            '**Wave 1 at 1:50 drives right past your base.** A siren sounds at 1:30. Eleven groups come from the '
            'west edge at A6, one every 5 to 30 seconds until 5:20, by A5, B5, B4, C4 and C3 to the exit at C2-D3. '
            'If even one GLA unit gets into C2-D3, **you lose** 11 seconds later. Put your tanks across the road at '
            'B4-C4, keep the Hammer Cannons (range 750) behind them and kill the SCUD Launchers (range 550) first. '
            'On Hard three groups are fast Combat Cycles; keep the Advanced Gattling Tanks near C4 for them (scripts '
            'Timer Starts, Wave 1 Warning Begins, Wave 1 Start and Losing Condition 1; places; catalog).',
            '**Wave 2 at 7:10 comes from the south (C8)** and goes north by C7, C6, D6, D5, E5 and E4 to the F3-F5 '
            'exit. Waves 4 and 5 also reach F3-F5 through E5, so make **E5 your second defense**: the platform there '
            'and two Hellstorm Cannons. Five groups come, one every 25 seconds. A lone SCUD Launcher already waits '
            'at C8; hit it early with the Hammer Cannons (scripts Timer 2 Starts, Wave 2 Start and Losing Condition '
            '3; places; catalog).',
            '**Wave 3 at 10:10 comes from A8** and goes east by B7, C7, D7, E7 and F7 to the F6-F7 exit. It opens '
            'with 4 Quad Cannons, which shoot aircraft, so keep your Blacksharks away. Hold it at **B7-C7** with the '
            'platforms there and a Hellstorm Cannon; C7 is also on the roads of waves 2, 5 and 6. Do not shoot the '
            'oil tanks at E7-F7: if one dies they all blow up and fire fills E6-F7 (scripts Timer 3 Starts, Wave 3 '
            'Start, Losing Condition 4, Blow up the Oil Factory and Fire Destruction; places).',
            '**At 15:00 the four SCUD Storms fire.** They stand at H7-H8 (groups 1 to 4) and all fire at once, at D6 '
            '(twice), D7 and E7; 30 seconds later the game removes them. Nothing guards them, but the easy way is to '
            'keep your units and buildings **out of D6-E7** at 15:00. Wave 4 starts at the same moment from E8 and '
            'drives by D7, D6, E5 and E4 to F3-F5; your E5 defense holds it (scripts Scud Attack, Scud Attack C and '
            'Timer 4 Starts; groups 1, 2, 3 and 4; places).',
            '**Wave 5 at 18:40 comes from A8 again**, by B7, C7, D6, D5 and E5 to F3-F5, so both your B7-C7 and E5 '
            'defenses get a turn. Five groups come, 30 to 35 seconds apart. The last one (Normal and Hard) is the '
            'biggest: Bomb Trucks, ALLAHU ACKBAR, RPG Troopers, Scorpions, Quad Cannons and SCUD Launchers. **Repair '
            'and add** Hellstorm Cannons before it (scripts Timer 5 Starts and Wave 5 Start; team Wave 5 Team 5; '
            'places).',
            '**Wave 6 at 23:40 is the finish.** Five pairs of groups come, 30 to 35 seconds apart: one from A6 by '
            'B6, B5, B4 and C4, the other from C8 by C7, D6, D5 and D4. Both go to the **C2-D3 exit** next to your '
            'base, so before 23:40 bring your army back to C4-D4 and the D3 platform and hold both ways in. Only '
            'kills from the **last pair**, about 25:45, count for the win, and you need all of it: 18 on Hard, 11 '
            'plus 7 (Marauder Tanks, Quad Cannons, Scorpions, Bomb Trucks, Rocket Buggies, Combat Cycles); 15 on '
            'Normal, 11 plus 2 Rocket Buggies and 2 Battle Buses; 8 on Easy, 4 Marauder Tanks, 2 Quad Cannons and '
            '2 SCUD Launchers. The first four pairs do not count but must not escape either. 10 seconds after the '
            'last kill the ending starts; keep holding, a GLA unit that reaches an exit still loses the mission '
            '(scripts Timer 6 Starts, Wave 6 Start, Wave 6d Start, Wave 6d Start (n), Wave 6d Start (e), Wave 6 Team '
            'Member Destroyed, Wave 6 Complete (h), Wave 6 Complete (n), Wave 6 Complete (e), Winning Condition 1 '
            'and Losing Condition 1; teams Wave 6a Team 5 and Wave 6b Team 5; places).',
        ],
    },
    "China 12 Artillery": {
        "lines": [
            '🎯 **Goal: wipe out both bases.** GLA (B6-C8): every Arms Dealer, Barracks, Black Market, Command '
            'Center, Palace and Supply Stash, and the FAKE ones count too (Fake_CommandCenter in H8). USA '
            '(A1-C3): every Airfield, Command Center, Supply Drop Zone, the Particle Cannon, all 20 Power Plants,'
            ' Strategy Center, Supply Center, plus the 3 named Barracks and 3 named War Factories (destroy or '
            'capture them). Patriots, artillery and walls do not count. When both bases are done, the ending '
            'starts and you win (scripts FLAG_GLA_Base_Destroyed, FLAG_US_Base_Destroyed, GLABase_*_LOST, '
            'USABase_*_LOST, CINE_ENDSetup).',
            '⚠️ **You lose only when you lose everything:** no building or unit left (script LoseCondition).',
            '💰 **Money:** after the intro the game SETS both enemies to $50,000,000, on every difficulty. You get'
            ' $30,000 on Easy and $15,000 on Normal after the intro; on Hard the script does not set your money: '
            'at the start it adds $3,600 and then buys the Command Center radar ($500) and capture ($1,000) with '
            'it (its Chain Guns order does nothing), so with the default $10,000 you most likely have $12,100 to '
            'spend at the start. On Normal and Hard your Easy bonus army (2 Overlords, 2 ECM tanks, 2 Nuke '
            'Cannons, Helixes, Airfield with 4 MiGs, supply choppers, Propaganda Center, oil derrick) is deleted '
            '(scripts INIT_USA_Funds, INIT_GLA_Funds, Easy_Cash, Med_Cash, EXPO_GivePlayerRadar C, '
            'Remove_Easy_Bonus_Units).',
            '☢️ **Particle Cannon (A1):** it wakes up 15 min (Easy) / 5 min (Normal) / 2 min (Hard) after you get'
            ' control, then counts down 3 more minutes and fires at your most valuable spot, and again every time'
            ' it is ready, until you destroy it (scripts INTRO_ParticleCannons_TimerExpired_EASY / _MED / _HARD, '
            'INTRO_ParticleCannon_FIRE).',
            '✈️ **Choke zones (Normal and Hard):** when one of your vehicles enters ChokeZone_01 (C1-C2), _02 '
            '(C5-C6), _03 (D5), _04 (F7), _06 (C2-C3) or _07 (E7-E8), the US Command Center drops leaflets plus a'
            ' Spectre gunship, A-10 strike or MOAB on that spot. Ready about 2-3 min after the start. It comes at '
            'most once in the whole game, for all zones together: every strike needs the leaflets mark and turns '
            'it off, and the only script that turns it back on runs once. None at all once US_CommandCenter (A3) '
            'is dead (scripts Check_For_Player_ChokeZONE*, Attack_ChokeZone*_NOW, ENEMYUSA_Start_*, '
            'ENEMYUSA_Start_Leaflets_Timer2Expired).',
            '🚀 **Scud Storm and MOAB revenge:** the GLA may not build at the start, but its build list has a Scud'
            ' Storm (B8). It is allowed to build when your units reach ChokeZone_07 or ChokeZone_02 (20 s later; '
            '10 min on Easy), when all US Airfields or the Particle Cannon die, or 30 s after the US base dies '
            'while the GLA still stands (10 min on Easy). Then it fires at your most valuable spot every time it '
            'is ready. If the GLA base dies first, the USA (Normal/Hard) throws a MOAB at your most valuable spot'
            ' every 100-300 s (scripts PLAYER_HasCrossedBridge_EnableSCUD, _Easy, '
            'ENEMYGLA_ScudStorm_ENABLE_TimerExpired, USABase_AirFields_LOST, USABase_ParticleCannons_LOST, '
            'Check_If_GLA_BaseStillAlive, ENEMYGLA_ScudStorm_FIRE, Use MOAB).',
            '🎓 **Free tech for the enemy:** GLA gets Technical Training, Marauders, GPS Scrambler, Scuds, Sneak '
            'Attack, Hijacker, Rebel Ambush 1-2, Cash Bounty 1-3, Emergency Repair 1-3, Anthrax Bomb, Paladin and'
            ' Pathfinder, plus AP Rockets, AP Bullets, Junk Repair and Rebel capture. USA gets Paladin, Stealth '
            'Fighter, Pathfinder, Paradrop 1-2, A-10 1-3, Emergency Repair 1-3, Fuel Air Bomb, Leaflets, Spectre, '
            'plus MOAB, Composite Armor, Advanced Training, Laser Missiles, Countermeasures, Rocket Pods and '
            'Control Rods on all 20 Power Plants. The script also presses Buggy Ammo, Booby Traps, Elite Guard, '
            'TOW Missile and Supply Lines, but those buildings have no such buttons, so they do nothing. The '
            'Strategy Center starts Bombardment after 4 min (scripts '
            'ENEMYGLA_GiveScience_*, ENEMYGLA_BuyBase_Upgrades, ENEMYUSA_GiveScience_*, '
            'ENEMYUSA_Base_UpgradeOther, ENEMYUSA_Base_UpgradePowerPlants_TimerExpired, '
            'Strat_Goto_Bombardment_TimerExpired).',
            '⏱️ **Waves:** the USA starts building at 2 min and the GLA at 3 min; their teams walk the roads to '
            'your base and hunt you. After that both factories are switched on and off in bursts: Easy 30 s on '
            'every 5.5 min, Normal 1 min on then 3 or 5 min off, Hard 1-2 min on then 2 min off, forever. At the '
            'start the game also places base guard teams, 6 Scuds with Anthrax at the US base, tunnel guards and '
            '(Normal/Hard) 3 squads in the guard towers C1, C2, C3 (scripts USA_StartBuilding_TimerExpired, '
            'GLA_StartBuildingVehilce01_TimerExpired, Stop_Building_* / Start_Building_*, '
            'SPAWN_USBase_GuardTeams01, SPAWN_USBase_GuardTeams02, US_Spawn_Scuds, GLABASE_Spawn_Guards, '
            'GLA_TunnelGuarders_Spawn).',
            '🚨 **Base alarms:** while 2 or more of your vehicles are inside US_BasePerimeter (A1-C4), every US '
            'unit attacks that area; with 3 or more there the Strategy Center switches to Hold the Line. The same'
            ' alarm works for GLA_BasePerimeter (A5-E8). It calms down when you all leave (scripts '
            'US_Base_Breached_True, US_Base_Breached_False, US_BaseGuards_Script, '
            'Strat_Goto_HoldTheLine_TimerExpired, GLA_Base_Breached_True, GLA_Base_Breached_False, '
            'GLABase_GuardTeam_Script).',
            '💣 **Fake base and traps (F6-H8):** on Normal and Hard, when any of your units (ground or air) gets '
            'into FakeBase_JarmenKell_Area, Jarmen Kell is shown and 10 s later he hunts your vehicles and snipes the '
            'drivers. Fake_CommandCenter (H8) and the Repair Bay (E3) are booby-trapped, and the fake buildings '
            'are needed for the win. Easy removes Jarmen Kell, the demo traps and the train (scripts '
            'INTRO_JarmenKell_TimerExpired, FakeBase_JarmenKell_Script, BoobyTrap_CommandCenter, '
            'BoobyTrap_RepairBay, EASY_DeleteJarmenKell, Remove_DemoTraps_EASY, EASY_Remove_Train).',
        ],
        "areas": [Area('US_BasePerimeter', 'US base alarm', 'alarm'),
                  Area('GLA_BasePerimeter', 'GLA base alarm', 'alarm'),
                  Area('ChokeZone_07', 'Air strike + Scud Storm', 'alarm')],
        "targets": [Target('US_CommandCenter', 'Stops air strikes', 'win'),
                    Target('US_ParticleCannon', 'Particle Cannon', 'win'),
                    Target('GLA_CommandCenter', 'GLA Command Center', 'win'),
                    Target('Fake_CommandCenter', 'Fake CC, booby-trapped', 'win')],
        "beat": [
            '**Opening.** On Normal and Hard the game deletes your Easy bonus army at the start, including your '
            '**Weapon Research Plant**, the Air Field, the MiGs and the Supply Helicopters. You keep the Command '
            'Center, Barracks, War Factory, Supply Center, 2 Coal Power Plants, 3 Construction Dozers, 2 Hammer '
            'Cannons, 2 Main Battle Tanks, 2 ECM Tanks, 3 Blacksharks and some infantry. Money: Easy $30,000, Normal '
            '$15,000; on Hard the script adds $3,600 and buys radar ($500) and capture ($1,000) for you with it, so '
            'you most likely have **$12,100** to spend. First '
            'a Supply Helicopter for the Supply Dock at G2, '
            'then a Hellstorm Cannon (range 500), then a new Weapon Research Plant (scripts Remove_Easy_Bonus_Units, '
            'Easy_Cash, Med_Cash and EXPO_GivePlayerRadar C; places; roster).',
            '**First attacks.** Timers start the basic production: the USA builds from 2 minutes after you get '
            'control and the GLA from 3 minutes; both have $50,000,000, and only their on/off timers slow them. US '
            'teams (Comanche, Ranger, Humvee, '
            'Crusader, Paladin) come from the west by C2 to F2, G1 and G2; the GLA sends Rocket Buggies, then RPG '
            'Troopers, Rebels, ALLAHU ACKBAR and **Hijackers** from the south to G3. Put Hellstorm Cannons on the '
            'west road at F2 and the south road at G3, Advanced Gattling Tanks and later Gun Batteries against the '
            'Comanches, and keep your tanks behind the guns (scripts USA_StartBuilding_TimerExpired, '
            'GLA_StartBuildingVehilce01_TimerExpired, GLA_StartBuildingInfantry_TimerExpired, INIT_USA_Funds and '
            'INIT_GLA_Funds; catalog; roster).',
            '**What not to do.** Only your Ravage, Dragon Tanks, Advanced Gattling Tanks, Main Battle Tanks, Dozers, '
            'Grinder Cannons, Hammer Cannons, Supply Helicopters and Support Crawlers set off the alarms. On Normal '
            'and Hard one of them in a **choke zone** (C1-C2, C2-C3, C5-C6, D5, F7, E7-E8) makes the US Command '
            'Center drop a strike on that spot, at most once in the whole game for all zones together. Two of them '
            'in the US base (A1-C4) or the GLA '
            'base (A5-E8) make that whole side attack. Any ground unit of yours at E7-E8 or C5-C6 lets the GLA build '
            'its Scud Storm. Do not capture the Tech Repair Bay at E3: it is booby-trapped (scripts '
            'PLAYER_Define_Trap_Units, Check_For_Player_ChokeZONE01, Attack_ChokeZone01_Spectre_NOW, '
            'ENEMYUSA_Start_Leaflets_Timer2Expired, US_Base_Breached_True, GLA_Base_Breached_True, '
            'PLAYER_HasCrossedBridge_EnableSCUD and BoobyTrap_RepairBay; places).',
            '**Money.** Safe income is the Supply Docks at G2 and F2; leave the D5 dock until the US Command Center '
            'is dead (D5 is a choke zone). Send infantry to take the Oil Derricks at H1 and H2 and the **Missile '
            'Artillery Platforms** at E2, D2, D3, E4 and E5 (range 400, ground and air); E2 and E4 sit on the attack '
            'roads. Five $2,500 crates lie on the map. Cash Hack works well here: the enemies have $50,000,000 '
            '(scripts Remove_Easy_Bonus_Units, INIT_USA_Funds and INIT_GLA_Funds; places; catalog).',
            '**Break the close groups.** Groups 1 and 2 at E1 and group 3 at D1 are nearest your base, with Rocket '
            'Buggies and, in group 3, a SCUD Launcher (550). Shell them with your 2 **Hammer Cannons** (750) from F1 '
            'or F2, out of their reach; they are outside every choke zone (group 1 at E1; group 2 at E1; group 3 at '
            'D1; catalog).',
            '**The Particle Cannon (A1).** It wakes 2 minutes after you get control on Hard (5 on Normal, 15 on '
            'Easy), loads 3 more minutes, then fires at **your most costly spot**: about 5 minutes in on Hard, 8 on '
            'Normal, 18 on Easy, and again each time it is ready (4 minutes). Spread out your costly things. Only '
            'destroying it (group 18) stops it, and killing it (or all 3 US Air Fields) lets the GLA build its Scud '
            'Storm at B8 (scripts INTRO_ParticleCannons_TimerExpired_HARD, INTRO_ParticleCannons_TimerExpired_MED, '
            'INTRO_ParticleCannons_TimerExpired_EASY, INTRO_ParticleCannon_FIRE, USABase_ParticleCannons_LOST and '
            'USABase_AirFields_LOST; group 18 at A2; catalog).',
            '**The US base first, but get ready.** Before the last US production building dies, add Hellstorm '
            'Cannons on the south road at G3: once the USA has no production building left, or 2 of your alarm '
            'vehicles are in the GLA base, the GLA also builds stronger raids with Jarmen Kell, SCUD Launchers, 5 '
            'Hijackers, Scorpions and Toxin Tractors. Kill the **US Command Center** at A3 (group 20) first: no '
            'choke-zone strike comes after it dies. Then the Particle Cannon. Burritos and Wurfrahmen 40 (500) '
            'outrange the '
            "Missile Artillery Platforms at A4 and B4 (400); the US base's SCUD Launchers (550) need the Hammer "
            'Cannons (750). Keep fewer than 2 alarm vehicles inside A1-C4. On Normal and Hard the guard towers at '
            'C1, C2 and C3 hold hidden squads (a Jarmen Kell at C2), so break them from range (scripts '
            'GLA_StartBuildingInfantry03, GLA_Base_Breached_True, Check_For_No_USCommandCenter, US_Spawn_Scuds and '
            'SPAWN_USBase_GuardTeams02; teams GLA_InfantryTeam10 and GLA_VehicleTeam08; group 20 at A3; group 26 at '
            'A4; group 16 at B4; catalog).',
            '**Scud Storm and the GLA base.** Once the GLA may build it, the Scud Storm goes up at B8 and fires at '
            'your most costly spot each time it is ready; kill it as soon as it rises. If the US base dies while the '
            'GLA still stands, that comes 30 seconds later (Normal and Hard), so have Burritos or Immolator Cannons '
            'near the GLA base first. The GLA base (B6-C8) has Stinger Sites, Tunnel Networks whose guards come out '
            'of any tunnel, and on Normal and Hard **23 Demo Traps**, so siege from range (scripts '
            'Check_If_GLA_BaseStillAlive, ENEMYGLA_ScudStorm_ENABLE_TimerExpired, ENEMYGLA_ScudStorm_FIRE, '
            'GLA_TunnelGuarders_Spawn and Remove_DemoTraps_EASY; group 17 at C6; places).',
            '**The finish.** You win when both bases are gone. GLA: every Arms Dealer, Barracks, Black Market, '
            'Command Center, Palace and Supply Stash, the fake base too (groups 5 and 10 at G7, groups 15 and 19 at '
            'H8; shoot the Fake_CommandCenter, it is booby-trapped). Any one unit of yours, ground or air, in F6-H8 '
            'wakes **Jarmen Kell** (group 10 at G7), who snipes drivers (Normal and Hard), so go in with infantry. '
            'USA: every Air Field, Command Center, Supply Drop Zone, Power Plant, the Particle Cannon, the Strategy '
            'Center, the Supply Center and the named Barracks and War Factories (scripts FLAG_GLA_Base_Destroyed, '
            'FLAG_US_Base_Destroyed, BoobyTrap_CommandCenter, FakeBase_JarmenKell_Script and LoseCondition; groups '
            '5, 10, 15 and 19; places).',
        ],
    },
})

GLANCE.update({
    "China 01 Artillery": Glance(
        'Destroy the Nuclear Bunker at F2; the rest of the GLA can live.', (
        'Hitting the bunker fires four GLA powers at A4, next to your Command Center, and sends every GLA '
        'unit at you.',
        'Building a Nuclear Missile Launcher, or a Propaganda Center plus an Internet Center, starts the GLA '
        'waves (with a Scud Launcher).',
        'The GLA has $75,000, rank 10 and Heroic new units on every difficulty.')),
    "China 02 Artillery": Glance(
        'Destroy the Convention Center, both garages and every Terror Cell Arms Dealer and Mega Marauder.', (
        'A heavy Heroic attack group most likely comes after 5.5 minutes even if you do nothing.',
        'Your Barracks starts the terrorist waves and your War Factory starts the car bombs, so build '
        'defenses first.',
        'Kill the garages early to stop the car bombs; killing the Convention Center stops the infantry '
        'waves.')),
    "China 03 Artillery": Glance(
        'Destroy every GLA factory building (main base F6-H8 and Stronghold D6-D7) and Stinger Site 3 at F7.', (
        'Do not build a Nuclear Missile Launcher: the GLA answers with Rebel Ambush and Anthrax Bomb and big '
        'attack teams.',
        'The GLA has $200,000, rank 10 and Heroic units, and the Stronghold attacks right after the intro.',
        'On Easy and Normal the supply dock at D2 holds $45,000, and there is a free extra dozer at B2.')),
    "China 04 Artillery": Glance(
        'Destroy Stinger Site 04 (H2); the ending film then blows up the Chemical Plant and you win.', (
        'No Dozer and no artillery on this map; use Black Lotus to capture the War Factory outpost at A5.',
        'Every stinger site and the GLA Command Center you kill sends a Heroic GLA wave.',
        'Destroy the Car Bomb Factory hangar at C4 early, or suicide cars keep hunting your buildings.')),
    "China 05 Artillery": Glance(
        'Destroy the 11 named camp and base buildings and every Mega Marauder, Airship and Command Truck of '
        'the main GLA.', (
        'A Nuclear Missile Launcher brings Rebel Ambushes and the big !p3 team with an Airship, so build it '
        'late or not at all.',
        'Demo traps are not removed on Easy; sweep roads before driving through.',
        'Units inside the main base area (A1-D4) pull 2 Terrorists every 30 seconds.')),
    "China 06 Artillery": Glance(
        'Walk the Black Lotus onto the bridge end at D1.', (
        'Losing the Black Lotus loses the mission, and Jarmen Kell snipers guard the bridge area.',
        'Any unit in A1-E3 sends every GLA patrol to hunt you on Normal and Hard.',
        'Trains to H5 bring Heroic infantry waves forever, so defend the east and back road.')),
    "China 07 Artillery": Glance(
        'Destroy all three GLA bases, the Scud Storm, both Karl Gerats and every Mega Marauder, Command '
        'Truck, Airship and Worker.', (
        'Do not build Nuclear Missile Launchers or an Internet Center plus Propaganda Center; they call the '
        'big waves and the Karl Gerat, Ambush, Anthrax and Sandworm.',
        'The Scud Storm (E1) is ready about 4 minutes in and most likely fires only while you hold more than '
        '$7,250, so spend your money.',
        'Any unit in rows 1-4 wakes the main base early (otherwise at 20 minutes).')),
    "China 08 Artillery": Glance(
        'Destroy every GLA building that can build, both Black Markets, both War Factories and all Mega '
        'Marauders.', (
        'Never build a Nuclear Missile Launcher; it brings bombs, the Sandworm and every GLA unit onto your '
        'base.',
        'Your first War Factory, Airfield and Propaganda plus Internet Center each call a bigger GLA group, '
        'so be ready first.',
        'The GLA has 100000 cash, rank 10 and Heroic units on every level, and waves start after 3 or 5 '
        'minutes.')),
    "China 09 Artillery": Glance(
        'Destroy every Arms Dealer, Barracks, Command Center, Supply Stash and Airpad of all four GLA bases.', (
        'Do not build a Nuclear Missile or a Propaganda Center. They bring the Scud Storm, the Karl Gerat, '
        'Anthrax and big hunt teams.',
        'Kill the workers !bob1 (A1) and !bob 2 (H1) and they cannot build the Scud Storm and Karl Gerat.',
        'At 12:00 your helicopters and first dozer arrive, but from then on most GLA units are born Heroic.')),
    "China 10 Artillery": Glance(
        'Destroy all six GLA statues (E5, C6, E7, F6, G5, E1) before the opinion meter reaches 0.', (
        'The meter falls by itself, about 13 minutes from 40 to 0; every statue gives +15 or more.',
        'Each statue brings bigger GLA attack groups (Hard from the 2nd statue, Normal from the 3rd).',
        'Five minutes after the five town statues fall, all GLA hunt you, so plan the E1 statue.')),
    "China 11 Artillery": Glance(
        'Let no GLA unit reach an exit for six waves, then kill 8/15/18 units of wave 6 (Easy/Normal/Hard).', (
        'One GLA unit in C2-D3, F3-F5 or F6-F7 loses at once, and wave 1 drives right past your base to '
        'C2-D3.',
        'At 15:00 four Scud Storms in H7-H8 hit D6-E7; nothing guards them, so kill them first or move off '
        'before then.',
        'Capture the seven artillery platforms (B4, B7, C7, D3, E5, E6, E8) early; waves come on a clock and '
        'do not wait.')),
    "China 12 Artillery": Glance(
        'Destroy the whole GLA base (B6-C8 and the fake base in H8) and the US base core (A1-C3).', (
        'On Normal and Hard kill US_CommandCenter (A3) early; it is the one that sends Spectre, A-10 and MOAB'
        ' at the choke zones.',
        'The Particle Cannon (A1) fires 8 min (Normal) or 5 min (Hard) after you start, and then again and '
        'again.',
        'Only your vehicles and dozers set off the choke zones and base alarms; infantry, Helixes and MiGs do'
        ' not.')),
})


def for_mission(short_name):
    """{"lines": [...], "areas": [Area], "targets": [Target], "glance": Glance or None, "versions": {version label:
    [line]}, "beat": [step]} of a mission, empty when there are no notes; beat: the How to Beat It steps of the main
    map, in the order the player meets them (Artillery missions only)."""
    got = NOTES.get(short_name, {})
    return {"lines": list(got.get("lines", [])), "areas": list(got.get("areas", [])),
            "targets": list(got.get("targets", [])), "glance": GLANCE.get(short_name),
            "versions": {k: list(v) for k, v in got.get("versions", {}).items()},
            "beat": list(got.get("beat", []))}
