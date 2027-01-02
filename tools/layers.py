"""Where each piece of our work belongs: the engine, the base every pack gets, or the Chaos pack.

The one place homes are written (docs/superpowers/specs/2027-01-02-base-plus-chaos-design.md, step 0).
build_layers.py prints it as docs/layers.md; tests/test_layers.py fails when something new has no home.

The rule: would it still make sense with plain Zero Hour loaded? Yes = engine (code in the exe only) or base (code
plus files of ours that every pack gets). Does it name a Chaos unit, general, file or map? = chaos. Does it work on
any data but hold a list of the mod's names? = base+list. Made for another mod or for the old exe = other.
"""
import os

HOMES = ("engine", "base", "base+list", "chaos", "other")
HOME_NOTES = {
    "engine": "code in our exe; works on any Zero Hour data",
    "base": "our rework every pack gets: code plus our own pictures, fonts or settings",
    "base+list": "works on any data, but holds a list of the mod's names that must move into the pack",
    "chaos": "only makes sense with Shockwave Chaos loaded",
    "other": "made for another mod or for the old exe; not part of our game",
}

_E, _B, _L, _C, _O = "engine", "base", "base+list", "chaos", "other"
_FX = "picks blasts by effect name; Chaos's names are in the code beside the plain game's"
_ART = "draws pictures of ours"
_PORTRAIT = "the portrait table knows Chaos's generals"


def _all(home, note, names):
    return {name: (home, note) for name in names.split()}


SWITCHES = {}
SWITCHES.update(_all(_E, "", """
    AimCircles AutoSaveMinutes FactoryPictures FogOrders PatrolRoutes PhotoMode PickTypes Subtitles SubtitlesEva
    PlayerHudInSoloMaps PlayerPowerBar PlayerShowStrip PlayerShowTabBoard SpectatorUI SpectatorHideDead NetStats
    BetterSnow BlowingSand CameraShake GlowTracers GroundDust NewFire PlaneSkid Ragdolls SmokeShadows WaterWakes Wind
    SmoothFog Rain BusierEnemyAI GuardEscort GuardNoChase GuardHoldGround PromotionSpeed GroupsAllFire
    PassengersOffGrid AiDozerSearchOnce RadarShroudBatch
    UnitEyes PlaySoldier PlaySoldierAtOnce SoldierAlwaysRuns SoldierGun SoldierGunMoves SoldierGunKicks SniperScope
    SoldierCross SoldierHealth FirstPersonHelp MouseUpsideDown CloserStays DriveTanks DriveTanksBehind DriveTanksLook
    SceneSkip CaptureBar OnlinePlay WrecksStay FairEyes RebuildLost RepeatBuild QuickSave RallyRemove SupplyWarn
    NewsFeed UnlimitedMoney MapCounts ShiftBuild OrderQueue RallyAll GroupStrip BuilderLines AirLines AirLineLook
    OrderLines SubtitleBox RallyInside UnitStances FillBuildings FixHurtUnits CopyBuilding CheerOffline PlacePower
    PlaceCover BetterSound LiveSwitches EscCancels BoxArmy StanceSymbols AutoRepair HealthBars
"""))
SWITCHES.update(_all(_B, _ART, """
    PlayerHudIcons PlayerHudTheme PlayerLogoLook PlayerPictureLogo PlayerMedalLook PlayerHonorLook
    TooltipCard TooltipGirl TooltipCardSize BuildTabs
"""))
SWITCHES.update(_all(_L, _FX, "BattleScars Craters ShockwaveRings BigBlasts BigNukes SmallNukes FireTrucks"))
SWITCHES.update(_all(_L, "tints Chaos's grey fire pictures", "BurningWrecks TankDeaths"))
SWITCHES.update(_all(_L, "knows which particle systems are poison fields, Chaos's too", "ToxinFog"))
SWITCHES.update(_all(_L, "knows helicopters by name, Chaos's too", "HelicopterDust"))
SWITCHES.update(_all(_L, _PORTRAIT, "PlayerGeneralLook PlayerPortraitLook PlayerBothGenerals"))
SWITCHES["FullSalvageUpgrade"] = (_E, "names command sets by general: check them against Chaos's in step 3")

ADDONS = {  # by add-on folder or archive name, lower case
    "chaos avenger reach": (_C, "changes Chaos's Avenger"),
    "chaos cameo names": (_C, "names and numbers of Chaos's units"),
    "chaos cameo names classic": (_C, "names and numbers of Chaos's units"),
    "chaos cameo names tactical": (_C, "names and numbers of Chaos's units"),
    "chaos cameo names live": (_C, "names and numbers of Chaos's units"),
    "chaos tip font": (_C, "the font of Cameo Names' tooltip icons"),
    "chaos heavy weapons plant": (_C, "a new building made of Chaos's units"),
    "chaos private tweaks": (_C, "Chaos's Generals Challenge maps"),
    "chaos range rings test": (_C, "old test; the engine draws the rings now"),
    "chaos tooltip marks": (_C, "rewrites Chaos's tooltip text"),
    "chaos zoom out": (_B, "a camera setting; on our game Options.ini sets it, the add-on is not needed"),
    "ctrl bar pro": (_B, "the look of the bottom bar; the copy in use is the one fitted to Shockwave"),
    "chaos faction logos": (_L, "our own logos, filed under Chaos's picture names"),
    "chaos vanguard bar": (_L, "our bar and its themes per side, built from Chaos's bar files"),
    "tooltipemoji": (_B, "our colour pictures for tooltips and the HUD"),
    "chaosloosefiles": (_C, "Chaos's intro and generals' videos"),
    "vanguardfixes": (_E, "the bends; each one is a row under Fixes"),
}

BUILDERS = {}
BUILDERS.update(_all(_C, "a copy of a Chaos mission", """
    build_artillery01_soft.py build_china10_no_drain.py build_gla04_win.py build_usa07_win.py build_usa11_soft.py
    build_usa12_soft.py build_lend_lease_fix.py build_play_as_air_force.py build_play_as_armor.py
    build_play_as_demolition.py build_play_as_infantry.py build_play_as_salvage.py build_play_as_super_weapon.py
    build_play_as_tao.py build_play_as_toxin.py
"""))
BUILDERS.update(_all(_C, "an add-on to Chaos's units or text", """
    build_avenger_reach.py build_cameo_names.py build_heavy_weapons_plant.py build_pilot_dummies.py
    build_private.py build_tooltip_marks.py
"""))
BUILDERS.update(_all(_C, "reads Chaos's units or missions for a page", """
    build_scout_report.py build_udr_diff.py build_unit_lookup.py
"""))
BUILDERS["build_vanguard_chaos.py"] = (_C, "builds the pack; its base half splits off in step 4")
BUILDERS["build_game_logos.py"] = (_L, "our own logos, filed under Chaos's picture names")
BUILDERS["build_vanguard_bar.py"] = (_L, "our bar and its themes per side, built from Chaos's bar files")
BUILDERS["build_vanguard_ring_looks.py"] = (_B, "pictures for the engine's range rings")
BUILDERS["build_zoom_out.py"] = (_B, "a camera setting")
BUILDERS["build_contra_cameo_names.py"] = (_O, "for the mod Contra")
BUILDERS["build_exe_patch.py"] = (_O, "patches the old exe; our game has the fix in its code")
BUILDERS["build_overlord_asi.py"] = (_O, "a fix loaded into the old exe")

FIXES = {  # what tools/vanguard_mod.py bends today, and where the cure belongs
    "patch files emptied": (_E, "2,135 files of the community patch; the pack card turns the patch off"),
    "object files emptied and moved": (_E, "44 + 10 files so the unit subfolders are read; the card says so instead"),
    "second GameData file": (_E, "the rules are read before the mod is mounted; read them after"),
    "flat bullets": (_E, "36 projectiles; a hidden lob shows at 60 ticks a second, with any mod"),
    "number too big": (_E, "HellStorm's RecenterTime; read it as the old game did"),
    "intro film slot": (_E, "only EALogoMovie is played; play the mod's own intro"),
    "tooltip font": (_E, "the tooltip is forced to the language file's spare font"),
    "dead shortcut buttons": (_E, "not cured yet: a button for a power the object has no module for"),
    "caption font": (_B, "our font for captions"),
    "maps copied over": (_C, "Chaos's missions and our copies of them"),
}

ENGINE_SPOTS = {  # files of the fork that say Chaos by name (next-build-2027-01-02 2229993f); the list for step 3
    "GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/GXNukeCloudMath.h": "nuke effect names",
    "GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/GXFireTruckMath.h": "bomb truck and fire effect names",
    "GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/W3DRemasterFuelAirMath.h": "fuel air and MOAB effect names",
    "GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameClient/W3DRemasterBigBlast.cpp": "which blast gets a 3D cloud",
    "GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/W3DRemasterShockwavesSim.h": "blast kinds by effect name",
    "Core/GameEngine/Include/GameClient/RemasterBattleScars.h": "scar sizes by effect name",
    "GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/W3DRemasterGasMath.h": "poison field names",
    "GeneralsMD/Code/GameEngineDevice/Include/W3DDevice/GameClient/W3DRemasterRotorWashSim.h": "helicopter names",
    "GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameClient/W3DRemasterWrecks.cpp": "tint for Chaos's grey fire picture",
    "GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameClient/W3DRemasterTankDeaths.cpp": "tint for Chaos's pale fire pictures",
    "GeneralsMD/Code/GameEngineDevice/Source/W3DDevice/GameClient/W3DScene.cpp": "Chaos's airpad repair sheet left out of a draw pass",
    "Core/GameEngine/Source/GameClient/System/Image.cpp": "two Chaos generals with one picture for every pose",
    "Core/GameEngine/Include/GameClient/GXPortrait.h": "poses by Chaos's ChallengeMode.ini names",
    "GeneralsMD/Code/GameEngine/Include/GameClient/GXIdleJets.h": "says Chaos by name: read in step 3",
    "GeneralsMD/Code/GameEngine/Source/GameLogic/Object/Update/AIUpdate/GXStrikePlan.inl": "says Chaos by name: read in step 3",
}

TABLES = (("Switches (GXHud.ini)", "SWITCHES"), ("Add-ons and archives", "ADDONS"), ("Builders", "BUILDERS"),
          ("Fixes the pack builder makes today", "FIXES"))


def switch_keys(text):
    """Keys of a switches.txt text: lines of exactly key, off value, on value."""
    keys = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) == 3 and not fields[0].startswith("#") and fields[0] != "skip":
            keys.append(fields[0])
    return keys


def unsorted(found, homes):
    """Names in found that have no home, compared without case."""
    have = {name.lower() for name in homes}
    return sorted({name for name in found if name.lower() not in have})


def bad_homes():
    out = []
    for _, table in TABLES:
        for name, (home, _note) in globals()[table].items():
            if home not in HOMES:
                out.append("%s: %s -> %s" % (table, name, home))
    return out


def main_root(root):
    """The main checkout's folder, also when root is a worktree in its .claude\\worktrees."""
    parent = os.path.dirname(os.path.abspath(root))
    if os.path.basename(parent).lower() == "worktrees" and os.path.basename(os.path.dirname(parent)).lower() == ".claude":
        return os.path.dirname(os.path.dirname(parent))
    return os.path.abspath(root)


def switches_file(root):
    return os.path.join(main_root(root), ".claude", "skills", "vanguard-hidden-test", "scripts", "switches.txt")


def counts():
    total = dict.fromkeys(HOMES, 0)
    for _, table in TABLES:
        for home, _note in globals()[table].values():
            total[home] += 1
    return total


def page():
    out = ["# Layers: where each piece of our work belongs", "",
           "Printed by `python build_layers.py` from `tools/layers.py`. Change that file, not this page.", "",
           "The rule: would it still make sense with plain Zero Hour loaded? Then it is engine or base. Does it name a "
           "Chaos unit, general, file or map? Then it is the Chaos pack. Does it work on any data but hold a list of the "
           "mod's names? Then it is base + list, and the list moves into the pack.", "",
           "| Home | Count | Means |", "|---|---|---|"]
    total = counts()
    for home in HOMES:
        out.append("| %s | %d | %s |" % (home, total[home], HOME_NOTES[home]))
    for title, table in TABLES:
        out += ["", "## " + title, "", "| Name | Home | Note |", "|---|---|---|"]
        rows = globals()[table]
        for name in sorted(rows, key=lambda n: (HOMES.index(rows[n][0]), n.lower())):
            out.append("| %s | %s | %s |" % (name, rows[name][0], rows[name][1]))
    out += ["", "## Names of Chaos in the game code", "",
            "Files of the fork that say Chaos by name. Many more name Zero Hour's own generals (Lazr_, Demo_, Nuke_ ...); "
            "those are the base game's names and stay.", "", "| File | What it holds |", "|---|---|"]
    for path in sorted(ENGINE_SPOTS):
        out.append("| `%s` | %s |" % (path, ENGINE_SPOTS[path]))
    return "\n".join(out) + "\n"
