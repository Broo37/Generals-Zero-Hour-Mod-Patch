"""Chaos Heavy Weapons Plant: the Tank General (Kwai) gets a "Heavy Weapons Plant", a renamed copy of his War Factory
($2000, 30 s, needs the Industrial Plant, one per player) that builds Chaos's V4 Launcher ($900, 15 s, range 800), so
he has an answer to the 550-range SCUD Launchers. More units later = one more Unit line in UNITS.

The exe the user runs (GenLauncher's modded.exe, retail 1.04 code) reads button lists and buttons only from the single
files Data\\INI\\CommandSet.ini and Data\\INI\\CommandButton.ini (EA ControlBar.cpp ControlBar::init; the folder loading
is TheSuperHackers' engine only; 2026-12-08 final review). So the add-on carries copies of both: Chaos's CommandSet.ini
with the plant on slot 12 of Kwai's dozer list plus the plant's two lists, and Chaos's CommandButton.ini plus the
plant's two buttons. That CommandSet.ini also carries Tao's and plain China's dozer menus tidied into Kwai's two pages
(tools/dozer_tidy.py, 2026-12-19); with the add-on off, Chaos's order comes back. Cameo Names ships CommandButton.ini too and sorts first, so every Cameo Names look always carries
the same two buttons (a set naming a missing button stops the game: INI_INVALID_DATA). The plant object and its
pictures are new files in folders the exe loads whole (Data\\INI\\Object, MappedImages\\TextureSize_512). The plant's
picture is its own sheet, Art\\Textures\\PRIVHWP_Plant.tga, drawn from tools\\pictures\\heavy_weapons_plant.png
(Codex's drawing, the user's pick, 2026-12-08). The text labels go into Cameo Names' and Tooltip Marks' Generals.str
(only one Generals.str wins). Design: docs/superpowers/specs/2026-12-08-heavy-weapons-plant-design.md
"""
import collections
import os
import re

from PIL import Image

from tools import bigfile
from tools import cameo_names as cn
from tools import crazy_mod
from tools import dozer_tidy
from tools import hwp_missile
from tools import hwp_parked
from tools import tooltip_marks

COMMAND_SET_INI = "Data\\INI\\CommandSet.ini"
COMMAND_BUTTON_INI = "Data\\INI\\CommandButton.ini"
WAR_FACTORY_INI = "Data\\INI\\Object\\China\\Tank\\Buildings\\WarFactory.ini"
PLANT_INI = "Data\\INI\\Object\\PRIVHeavyWeaponsPlant.ini"
IMAGES_INI = "Data\\INI\\MappedImages\\TextureSize_512\\PRIVHeavyWeaponsPlant.ini"

CHAOS_DOZER_SET = "Tank_ChinaDozerCommandSet"
CHAOS_FACTORY = "Tank_ChinaWarFactory"
PLANT = "PRIV_Tank_ChinaHeavyWeaponsPlant"
PLANT_SET = "PRIV_Tank_HeavyWeaponsPlantCommandSet"
PLANT_SET_UPGRADE = "PRIV_Tank_HeavyWeaponsPlantCommandSetUpgrade"
PLANT_BUTTON = "PRIV_Command_ConstructHeavyWeaponsPlant"
PIC_PLANT = "PRIVHWP_Plant"
PIC_PLANT_PORTRAIT = "PRIVHWP_Plant_L"

NAME_LABEL, NAME_TEXT = "OBJECT:PRIVHeavyWeaponsPlant", "Heavy Weapons Plant"
# hotkey V (the user's pick, 2026-12-08): H is the game's "jump to Command Center" key (Chaos's CommandMap.ini)
BUTTON_LABEL, BUTTON_TEXT = "CONTROLBAR:PRIVConstructHeavyWeaponsPlant", "Hea&vy Weapons Plant"
# hotkey Y where V is taken on the dozer page (the 3 GLA worker pages, slots 1-14; 2026-12-19 recon)
BUTTON_LABEL_Y, BUTTON_TEXT_Y = "CONTROLBAR:PRIVConstructHeavyWeaponsPlantY", "Heav&y Weapons Plant"
TIP_LABEL = "CONTROLBAR:PRIVTooltipHeavyWeaponsPlant"
TIP_TEXT = "Builds heavy long-range weapons. \\n \\n Power Required: 1"   # \n as the 2 characters, Chaos's format
# the other plants' tooltips; the power line follows the copied factory (GLA Arms Dealers use no power)
TIP_POWER_LABEL = "CONTROLBAR:PRIVTooltipHeavyWeaponsPlantPower"
TIP_POWER_TEXT = "Builds heavy weapons. \\n \\n Power Required: 1"
TIP_NO_POWER_LABEL = "CONTROLBAR:PRIVTooltipHeavyWeaponsPlantNoPower"
TIP_NO_POWER_TEXT = "Builds heavy weapons."

COST = 2000
BUILD_TIME = 30.0
MAX_PLANTS = 1
REQUIRES = "Tank_ChinaIndustrialPlant"
DOZER_SLOT = 12
VISIBLE_SLOTS = 14          # Chaos's ControlBar.wnd has ButtonCommand01-14 only: slots 15-18 never show

# One line per unit the plant builds: its key (the plants' `units` name it; its place there is its slot), our build
# button, the unit, the button's name label (Chaos's), the Chaos tooltip label whose text we copy, our tooltip label,
# our picture name and the Chaos picture it copies (and a rebuild of this add-on, Cameo Names and Tooltip Marks).
Unit = collections.namedtuple("Unit", "key button object text_label tip_from tip_label picture picture_from")
UNITS = (
    Unit("V4", "PRIV_Command_ConstructV4Launcher", "Spec_ChinaVehicleV4Launcher", "CONTROLBAR:ConstructChinaVehicleV4",
         "CONTROLBAR:TooltipChinaBuildV4", "CONTROLBAR:PRIVTooltipV4Launcher", "PRIVHWP_V4", "SACTomahawk"),
)

# Crazy super tanks (2026-12-18, docs/superpowers/specs/2026-12-18-crazy-super-tanks-design.md): two units from Crazy
# Mod, read from its archives in the git-ignored sources folder (private use only). The unit, its button's text and
# tooltip labels and its picture are Crazy's own names; tools/crazy_mod.py copies the blocks and files they need.
CRAZY_DIR = r"D:\PROJECTFILE\Project_AI\cnc-generals\sources\crazy-mod"
# Since 2026-12-19 (plan Task 4) every general's plant builds Crazy units: one row per unit, each copied once.
# key; the unit; our build button (PRIV_Command_Construct<key>); its text label and the Crazy label whose text it shows
# (= the same label, or None: a text of ours in OUR_TEXTS, or Chaos's own label, which is never added); the same for
# the tooltip; our picture and the Chaos/Zero Hour picture it copies (None: Crazy's own picture); its portrait is
# picture + "_L" copied from picture_from + "_L", or the picture itself when it is Crazy's; limit: Crazy's
# MaxSimultaneousOfType = 1 goes (crazy_mod.unlimit); tip_limit: Crazy's tooltip line " Build Limit: 1 \n" goes
CrazyUnit = collections.namedtuple("CrazyUnit", "key object button text_label text_from tip_label tip_from picture "
                                                "picture_from limit tip_limit")


def _cu(key, obj, text, text_from, tip, tip_from, picture, picture_from, limit=False, tip_limit=False):
    same = lambda label, src: label if src == "=" else src       # noqa: E731
    return CrazyUnit(key, obj, f"PRIV_Command_Construct{key}", text, same(text, text_from), tip, same(tip, tip_from),
                     picture, picture_from, limit, tip_limit)


_C = "CONTROLBAR:"
CRAZY_UNITS = (
    # Kwai's two first (2026-12-18); Crazy's Gattlinglord used SNEmpTank, a name of our own keeps Chaos's cells
    _cu("LeadBeam", "ChinaTankUberGattling", _C + "ConstructChinaTankLeadBeam", "=", _C + "ToolTipChinaBuildLeadBeam",
        "=", "LeadBeam", None, True, True),
    _cu("Gattlinglord", "Tank_ChinaTankUberGattling", _C + "ConstructChinaTankGattlinglord", "=",
        _C + "ToolTipChinaBuildGattlinglord", "=", "PRIVHWP_Gattlinglord", "SNEmpTank", True, True),
    _cu("Battletank", "AmericaTankSuper", _C + "ConstructAmericaTankSuper", "=", _C + "ToolTipUSABuildSuperTank", "=",
        "PRIVHWP_Battletank", None, tip_limit=True),
    _cu("BuzzsawPaladin", "AmericaTankPaladinBuzzSaw", _C + "ConstructAmericaTankBuzzsawPaladin", "=",
        _C + "ToolTipUSABuildBuzzsawPaladin", "=", "PRIVHWP_BuzzsawPaladin", None),
    _cu("FanTruck", "AmericaVehicleFanTruck", _C + "ConstructAmericaFanTruck", "=", _C + "ToolTipUSABuildFanTruck", "=",
        "PRIVHWP_FanTruck", "SAPowTruck"),
    # a unit of ours made from the built Fan Truck (DERIVED, crazy_mod.typhoon_truck), on a picture of its own
    _cu("TyphoonTruck", crazy_mod.TYPHOON, _C + "PRIVConstructTyphoonTruck", None, _C + "PRIVToolTipTyphoonTruck", None,
        "PRIVHWP_TyphoonTruck", None),
    _cu("NunchakuTank", "ChinaTankNunchaku", _C + "PRIVConstructNunchakuTank", None, _C + "PRIVToolTipNunchakuTank",
        _C + "ToolTipChinaBuildGattlingTank", "PRIVHWP_NunchakuTank", "SNGatlingTank"),
    _cu("MRLS", "Infa_ChinaVehicleMRLS", _C + "PRIVConstructMRLS", None, _C + "ToolTipChinaBuildMRLS", "=", "SNMLRS",
        None),
    _cu("PropagandaTruck", "Infa_ChinaVehiclePropagandaTruck", _C + "Infa_ConstructChinaVehiclePropagandaTruck", "=",
        _C + "Infa_ToolTipChinaBuildPropagandaTruck", "=", "NVPOWTruck", None, limit=True),
    _cu("GattlingNukeCannon", "Nuke_ChinaVehicleGattlingNukeLauncher", _C + "ConstructChinaVehicleGattlingNukeLauncher",
        "=", _C + "ToolTipChinaBuildGattlingNukeLauncher", "=", "SNGattNuke", None, True, True),
    _cu("MajorNuker", "Nuke_ChinaInfantryMajorNuker", _C + "ConstructMajorNuker", "=",
        _C + "ToolTipChinaBuildMajorNuker", "=", "MajorNuker", None, limit=True),
    _cu("Terromahawk", "Demo_GLAJetTerromahawk", _C + "ConstructGLAInfantryTerromahawk", "=",
        _C + "ToolTipGLABuildTerromahawk", "=", "PRIVHWP_Terromahawk", "SUTerrorist"),
    _cu("CombatCycleSquad", "Slth_GLAVehicleBikeSquad", _C + "ConstructGLAVehicleCombatBikeSquad", "=",
        _C + "ToolTipGLABuildBikeSquad", "=", "SUBikeSquad", None),
    _cu("AngryMob", "Slth_GLAInfantryAngryMobNexus", _C + "ConstructGLAInfantryAngryMob", None,
        _C + "PRIVToolTipAngryMob", _C + "ToolTipGLABuildAngryMob", "PRIVHWP_AngryMob", "SUAngryMob"),
    _cu("CFO", "Cook_GLAVehicleCFO", _C + "PRIVConstructCFO", None, _C + "PRIVToolTipCFO", None, "CFO", None),
    _cu("QuadCookie", "Cook_GLAVehicleQuadCannon", _C + "ConstructGLAVehicleQuadCookie", "=",
        _C + "PRIVToolTipQuadCookie", _C + "ToolTipGLABuildQuadCannon", "PRIVHWP_QuadCookie", "SUQuadCannon"),
    _cu("CookieCrawler", "Cook_GLAVehicleBattleBus", _C + "ConstructGLAVehicleCookieCrawler", "=",
        _C + "ToolTipGLABuildCookieCrawler", "=", "PRIVHWP_CookieCrawler", "SUbattlebus"),
    _cu("Jordan", "Cook_GLAInfantryJarmenKell", _C + "PRIVConstructJordan", None, _C + "PRIVToolTipJordan",
        _C + "ToolTipGLABuildJarmenKell", "PRIVHWP_Jordan", "SUJermanKell1"),
)
_CRAZY = []
# our texts for the units whose Crazy label is missing, clashes or reads wrong (a hotkey Chaos's panel already uses)
OUR_TEXTS = {
    "CONTROLBAR:PRIVConstructNunchakuTank": "&Nunchaku Tank",
    "CONTROLBAR:PRIVConstructMRLS": "M.&R.L.S.",          # R: Chaos's "E&MP Mines" takes M on the Infantry plant
    "CONTROLBAR:PRIVConstructCFO": "&C.F.O.",
    "CONTROLBAR:PRIVToolTipCFO": "Hovering gunship with an autocannon and a twin-shot railgun. \\n \\n Strong vs. "
                                 "vehicles, infantry \\n Weak vs. anti-air",
    "CONTROLBAR:PRIVConstructJordan": "&Jordan",
    # the Typhoon Truck (2026-12-24): Crazy's Fan Truck texts have no hotkey, ours neither; its strong / weak lines kept
    crazy_mod.TYPHOON_NAME: "Typhoon Truck",
    # its two attack modes (2026-12-27, OWN_BUTTONS)
    "CONTROLBAR:PRIVTyphoonArcMode": "Blow Away",
    "CONTROLBAR:PRIVToolTipTyphoonArcMode": "In this mode the fan throws enemy units away from the truck in a long arc.",
    "CONTROLBAR:PRIVTyphoonLiftMode": "Blow Up",
    "CONTROLBAR:PRIVToolTipTyphoonLiftMode": "In this mode the fan lifts enemy units straight up, like the Fan Truck's.",
    "CONTROLBAR:PRIVConstructTyphoonTruck": "Typhoon Truck",
    "CONTROLBAR:PRIVToolTipTyphoonTruck": "A Fan Truck with its fan aimed low: blows enemy units away from it in a long "
                                          "arc.  Cannot damage structures.\\n \\n Strong vs. tanks, light vehicles, "
                                          "infantry \\n Weak vs. buildings, aircraft",
    # the Major Nuker's strike beacons (Crazy's Nuke_NuclearStrikeBeacon / ...Fake) name a text no Generals.str has,
    # not even Crazy's: it showed MISSING on hover there too
    "OBJECT:NuclearStrikeBeacon": "Nuclear Strike Beacon",
}
# Chaos button lists a Crazy unit names that carry a Chaos-only button the unit can't use: {Chaos's list: (our copy,
# the buttons it leaves out)}. Chaos's Paladin list has IR Smoke, a power Chaos gave its Paladin; Crazy's Battletank
# and Buzzsaw Paladin don't have it (a dead button), so they get the list without it, Battle Drone kept
LIST_TRIMS = {"AmericaTankPaladinCommandSet": ("PRIV_HWP_AmericaTankPaladinCommandSet",
                                               ("Command_AmericaActivateIRSmoke",))}
# Crazy's requirement building -> plain GLA's (the Cookie General's Airfield has no plain-GLA twin: the C.F.O. comes
# with the Arms Dealer, like the other Cookie units)
REQUIRE_SWAPS = {"GLAAirfield": "GLAArmsDealer"}
GENERAL_PREFIXES = ("AirF_", "SupW_", "Lazr_", "Armor_", "Infa_", "Nuke_", "Tank_", "Spec_", "Demo_", "Slth_", "Chem_",
                    "Salv_", "Cook_")
# buttons the copied unit lists name that go from them: the Crawler's Doughball Wheels come built in; Chaos points its
# Scout and Hellfire Drone buttons at the Battle Drone upgrade (it removed those drones), so on the Fan Truck they
# would read "Scout Drone" / "Hellfire Drone" and buy the package again: it keeps the Battle Drone button only, like
# Chaos's Paladin (the one button brings all three drones: crazy_mod.drone_package)
DROP_BUTTONS = ("Cook_Command_UpgradeGLADoughballWheels", "Command_ConstructAmericaVehicleScoutDrone",
                "Command_ConstructAmericaVehicleHellfireDrone")
KWAI_TANKS = ("ChinaTankUberGattling", "Tank_ChinaTankUberGattling")
# units of ours made from a Crazy unit's built block (2026-12-24, the Typhoon Truck): {our object: Crazy's}. What is
# read from Crazy for such a unit (requirements, button lists, their buttons) is the Crazy unit's; its blocks are
# added after the closure (crazy_blocks), so they carry everything done to the Crazy unit's (requirements, boost)
DERIVED = {crazy_mod.TYPHOON: crazy_mod.FAN_TRUCK}
# button lists of our own made from a Crazy unit's built list plus buttons of Chaos's: {ours: (Crazy's, {slot: button})}.
# The Typhoon Truck's (2026-12-27): the Fan Truck's + Chaos's Camo Netting (crazy_mod.TYPHOON_CAMO)
# and its two attack-mode buttons (slots 3 and 4: Blow Away = the arc gun, Blow Up = the Fan Truck's gun)
ARC_BUTTON, LIFT_BUTTON = "PRIV_Command_TyphoonArcMode", "PRIV_Command_TyphoonLiftMode"
OWN_LISTS = {crazy_mod.TYPHOON_SET[2]: (crazy_mod.TYPHOON_SET[1], {crazy_mod.CAMO_SLOT: crazy_mod.CAMO_BUTTON,
                                                                   3: ARC_BUTTON, 4: LIFT_BUTTON})}
# weapon-switch buttons of our own, as Chaos's Dragon Tank has them: (button, weapon slot, name label, tooltip label,
# picture). Their pictures are drawings of ours, one sheet each (OWN_BUTTON_PICTURES, PICTURE_SOURCES)
OWN_BUTTONS = ((ARC_BUTTON, "PRIMARY", "CONTROLBAR:PRIVTyphoonArcMode", "CONTROLBAR:PRIVToolTipTyphoonArcMode",
                "PRIVHWP_TyphoonArc"),
               (LIFT_BUTTON, "SECONDARY", "CONTROLBAR:PRIVTyphoonLiftMode", "CONTROLBAR:PRIVToolTipTyphoonLiftMode",
                "PRIVHWP_TyphoonLift"))
OWN_BUTTON_PICTURES = {"PRIVHWP_TyphoonArc": "TyphoonArc", "PRIVHWP_TyphoonLift": "TyphoonLift"}
# units whose picture is a drawing of our own on its own sheet, like the plants' (PICTURE_SOURCES): {picture: its key}
# (2026-12-27: + the Super Tank and the Buzzsaw Paladin, which showed Chaos's Paladin picture till then)
OWN_UNIT_PICTURES = {"PRIVHWP_TyphoonTruck": "TyphoonTruck", "PRIVHWP_Battletank": "Battletank",
                     "PRIVHWP_BuzzsawPaladin": "BuzzsawPaladin"}

# ---------------------------------------------------------------- one plant per general (2026-12-19)
# docs/superpowers/specs/2026-12-18-heavy-weapons-plant-every-general-design.md: each general's plant is a renamed copy
# of his own vehicle factory, like Kwai's. Kwai's row keeps every name it had; the others are PRIV_<key>_...
PIC_PLANT_USA, PIC_PLANT_GLA = "PRIVHWP_PlantUSA", "PRIVHWP_PlantGLA"   # the China plants share Kwai's PIC_PLANT
# (each on its own sheet, like Kwai's: PICTURE_SOURCES below)

# key, prefix (the general's Chaos name prefix), side, our object and dozer button, the Chaos factory it copies and
# its file, the dozer list + slot the button goes on (`replaces`: the Chaos button it takes the place of), the
# requirement, button label, tooltip label, picture (its portrait is picture + "_L") and the units' keys in slot order
Plant = collections.namedtuple("Plant", "key prefix side object button factory factory_ini dozer_set slot replaces "
                                        "requires label tip picture units")
_OBJECT_DIR = "Data\\INI\\Object\\"


def _plant(key, side, factory, ini, dozer_set, slot, requires, label, tip, picture, units, replaces=None):
    return Plant(key, "" if key == side else key + "_", side, f"PRIV_{key}_HeavyWeaponsPlant",
                 f"PRIV_{key}_Command_ConstructHeavyWeaponsPlant", factory, _OBJECT_DIR + ini, dozer_set, slot,
                 replaces, requires, label, tip, picture, units)


KWAI = Plant("Tank", "Tank_", "China", PLANT, PLANT_BUTTON, CHAOS_FACTORY, WAR_FACTORY_INI, CHAOS_DOZER_SET,
             DOZER_SLOT, None, REQUIRES, BUTTON_LABEL, TIP_LABEL, PIC_PLANT, ("V4", "LeadBeam", "Gattlinglord"))
_V, _Y, _P, _N = BUTTON_LABEL, BUTTON_LABEL_Y, TIP_POWER_LABEL, TIP_NO_POWER_LABEL
# the user's option 1 (2026-12-18): a general without Crazy units of his own gets his side's; plain GLA the Cookie
# General's
_USA_UNITS = ("Battletank", "BuzzsawPaladin", "FanTruck", "TyphoonTruck")
PLANTS = (
    KWAI,
    _plant("USA", "USA", "AmericaWarFactory", "USA\\Vanilla\\Buildings\\Warfactory.ini", "AmericaDozerCommandSet",
           12, "AmericaStrategyCenter", _V, _P, PIC_PLANT_USA, _USA_UNITS),
    _plant("AirF", "USA", "AirF_AmericaWarFactory", "USA\\Airforce\\Buildings\\WarFactory.ini",
           "AirF_AmericaDozerCommandSet", 12, "AirF_AmericaStrategyCenter", _V, _P, PIC_PLANT_USA, _USA_UNITS),
    _plant("SupW", "USA", "SupW_AmericaWarFactory", "USA\\SuperWeapon\\Buildings\\WarFactory.ini",
           "SupW_AmericaDozerCommandSet", 12, "SupW_AmericaStrategyCenter", _V, _P, PIC_PLANT_USA, _USA_UNITS),
    _plant("Lazr", "USA", "Lazr_AmericaWarFactory", "USA\\Laser\\Buildings\\WarFactory.ini",
           "Lazr_AmericaDozerCommandSet", 12, "Lazr_AmericaStrategyCenter", _V, _P, PIC_PLANT_USA, _USA_UNITS),
    _plant("Armor", "USA", "Armor_AmericaWarFactory", "USA\\Armor\\Buildings\\WarFactory.ini",
           "Armor_AmericaDozerCommandSet", 12, "Armor_AmericaStrategyCenter", _V, _P, PIC_PLANT_USA, _USA_UNITS),
    # plain China and Tao: slot 12 of the first dozer page, Kwai's spot, left free by the tidy (dozer_tidy.LAYOUTS,
    # 2026-12-20; before it, page 2: Chaos's page 1 has no free slot that shows)
    _plant("China", "China", "ChinaWarFactory", "China\\Vanilla\\Buildings\\WarFactory.ini",
           "ChinaDozerCommandSet", 12, "ChinaPropagandaCenter", _V, _P, PIC_PLANT, ("LeadBeam", "NunchakuTank")),
    _plant("Infa", "China", "Infa_ChinaWarFactory", "China\\Infantry\\Buildings\\WarFactory.ini",
           "Infa_ChinaDozerCommandSet", 12, "Infa_ChinaPropagandaCenter", _V, _P, PIC_PLANT, ("MRLS", "PropagandaTruck")),
    _plant("Nuke", "China", "Nuke_ChinaWarFactory", "China\\Nuke\\Buildings\\WarFactory.ini",
           "Nuke_ChinaDozerCommandSet", 12, "Nuke_ChinaPropagandaCenter", _V, _P, PIC_PLANT,
           ("GattlingNukeCannon", "MajorNuker")),
    _plant("GLA", "GLA", "GLAArmsDealer", "GLA\\Vanilla\\Buildings\\ArmsDealer.ini", "GLAWorkerCommandSet", 11,
           "GLAPalace", _Y, _N, PIC_PLANT_GLA, ("CFO", "QuadCookie", "CookieCrawler", "Jordan")),
    _plant("Demo", "GLA", "Demo_GLAArmsDealer", "GLA\\Demo\\Buildings\\ArmsDealer.ini", "Demo_GLAWorkerCommandSet",
           11, "Demo_GLAPalace", _Y, _N, PIC_PLANT_GLA, ("Terromahawk",)),
    _plant("Slth", "GLA", "Slth_GLAArmsDealer", "GLA\\Stealth\\Buildings\\ArmsDealer.ini", "Slth_GLAWorkerCommandSet",
           10, "Slth_GLAPalace", _Y, _N, PIC_PLANT_GLA, ("CombatCycleSquad", "AngryMob")),
)
# what each side's factory must look like before it is copied (the build stops otherwise): DisplayName, the
# requirement without the general's prefix, button picture (portrait = + "_L"), BuildCost
# the plants that show the V4's missile on the roof (2026-12-21, tools/hwp_missile.py): the 4 China ones, which all
# copy the China War Factory (model NBWarFact) and share the button picture with the missile on it
MISSILE_PLANTS = ("Tank", "China", "Infa", "Nuke")
# the plants that show a parked vehicle (2026-12-22, tools/hwp_parked.py): every USA plant (War Factory body
# ABWarFact, Crazy's Fan Truck on the crane pad) and every GLA plant (Arms Dealer body UBArmDeal, the SCUD Launcher
# under the shed); hwp_parked.PARKED gives each side's vehicle
PARKED_PLANTS = ("USA", "AirF", "SupW", "Lazr", "Armor", "GLA", "Demo", "Slth")
FACTORY_LOOK = {"USA": ("OBJECT:WarFactory", "AmericaSupplyCenter", "SACWeaponsfact", "2000"),
                "China": ("OBJECT:WarFactory", "ChinaSupplyCenter", "SNWarFact", "2000"),
                "GLA": ("OBJECT:ArmsDealer", "GLASupplyStash", "SUArmsDealer", "2500")}
SELL_BUTTONS = ("Command_Sell", "Command_SellGLA")


def plant_ini(plant):
    """The plant's own Object file: Kwai's keeps its 2026-12-08 name."""
    return PLANT_INI if plant.key == KWAI.key else f"{_OBJECT_DIR}PRIVHeavyWeaponsPlant_{plant.key}.ini"


def unit(key):
    """The unit row (UNITS or CRAZY_UNITS) with that key."""
    for u in UNITS + CRAZY_UNITS:
        if u.key == key:
            return u
    raise PlantMismatch(f"no unit {key}")


_TWIN = re.compile(r"(?:WarFactory|ArmsDealer)(.*)$")


PAGE_TWO = "_Down"     # Chaos's second page of a list (the page button switches to it through a CommandSetUpgrade)


def twin_set(plant, factory_set):
    """The plant's twin of one of its factory's button lists: PRIV_<key>_HeavyWeaponsPlant + the part after
    WarFactory / ArmsDealer (Kwai's: PRIV_Tank_HeavyWeaponsPlantCommandSet[Upgrade], as before)."""
    m = _TWIN.search(factory_set)
    if not m:
        raise PlantMismatch(f"{factory_set} is not a War Factory / Arms Dealer list")
    rest = m.group(1)
    if rest.endswith(PAGE_TWO):        # a page-2 list: the twins keep no page button, so it folds into page one
        rest = rest[:-len(PAGE_TWO)]
    return f"PRIV_{plant.key}_HeavyWeaponsPlant{rest}"


def factory_sets(text):
    """The distinct button lists a factory's Object text names (CommandSet and CommandSetAlt lines), in order."""
    out = []
    for line in text.splitlines():
        m = re.match(r"^\s*CommandSet(?:Alt)?\s*=\s*(\S+)", _code(line))
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def factory_button(chaos, plant):
    """Chaos's one dozer button that builds the plant's factory (the plant's button copies its fields)."""
    hits = [b["name"] for b in chaos.ini["CommandButton"].values()
            if dict(cn._fields(b["lines"])).get("Command") == "DOZER_CONSTRUCT"
            and dict(cn._fields(b["lines"])).get("Object", "").lower() == plant.factory.lower()]
    if len(hits) != 1:
        raise PlantMismatch(f"dozer buttons that build {plant.factory}: {hits}, expected one")
    return hits[0]


def _crazy(crazy=None):
    """The given Crazy reader, else one for CRAZY_DIR (read once); CrazyMismatch when its archives are missing."""
    if crazy is not None:
        return crazy
    if not _CRAZY:
        _CRAZY.append(crazy_mod.Crazy(CRAZY_DIR))
    return _CRAZY[0]


def _crazy_fields(block):
    """[(field, value)] of a Crazy block's own lines (between its header and its End)."""
    out = []
    for line in block.text.splitlines()[1:-1]:
        code = _code(line)
        if "=" in code:
            k, v = code.split("=", 1)
            out.append((k.strip(), v.strip()))
    return out


def plants_of(unit_key):
    """The plants whose panel has that unit, in PLANTS order."""
    return [p for p in PLANTS if unit_key in p.units]


def _crazy_object(crazy, obj):
    """Crazy's Object block of a unit; for a unit of ours made from one (DERIVED), that Crazy unit's."""
    obj = DERIVED.get(obj, obj)
    key = ("object", obj.lower())
    if key not in crazy.blocks:
        raise PlantMismatch(f"Crazy Mod has no Object {obj}")
    return crazy.blocks[key]


def _requirement_names(text):
    """The names on the Prerequisites `Object =` lines of an Object block (comments left out)."""
    m = re.search(r"(?ms)^\s*Prerequisites\s*$(.*?)^\s*End\b", text)
    return [n for line in (m.group(1).splitlines() if m else [])
            for v in re.findall(r"^\s*Object\s*=\s*(.+)$", _code(line)) for n in v.split()]


def unit_requirements(chaos, crazy, unit):
    """{Crazy's requirement, lower-case: our names}: each building without its general's prefix (REQUIRE_SWAPS applied),
    under the prefix of every plant the unit is on, space-separated (any one of them will do). PlantMismatch when a name
    is not in Chaos."""
    plants = plants_of(unit.key)
    out = {}
    for name in _requirement_names(_crazy_object(crazy, unit.object).text):
        base = next((name[len(p):] for p in GENERAL_PREFIXES if name.startswith(p)), name)
        base = REQUIRE_SWAPS.get(base, base)
        ours = []
        for p in plants:
            if p.prefix + base not in ours:
                ours.append(p.prefix + base)
        for n in ours:
            if n.lower() not in chaos.ini["Object"]:
                raise PlantMismatch(f"{unit.key} would need {n} (from Crazy's {name}), which Chaos lacks")
        out[name.lower()] = " ".join(ours)
    return out


def crazy_unit_sets(chaos, crazy):
    """(Crazy's button lists the units' objects name that Chaos lacks, without slots naming DROP_BUTTONS; Crazy's buttons
    those lists name that Chaos lacks), as Crazy wrote them. PlantMismatch for a button in neither."""
    sets, buttons = [], []
    drop = {b.lower() for b in DROP_BUTTONS}
    for u in CRAZY_UNITS:
        text = _crazy_object(crazy, u.object).text
        for name in re.findall(r"^\s*CommandSet(?:Alt)?\s*=\s*(\S+)", "\n".join(_code(l) for l in text.splitlines()),
                               re.M):
            key = ("commandset", name.lower())
            if name.lower() in chaos.ini["CommandSet"] or any(b.name.lower() == name.lower() for b in sets):
                continue
            if key not in crazy.blocks:
                raise PlantMismatch(f"{u.object} names the button list {name}, in neither Chaos nor Crazy Mod")
            block = crazy.blocks[key]
            lines = block.text.splitlines(keepends=True)
            kept = [line for line in lines if not ("=" in _code(line)
                                                   and _code(line).split("=", 1)[1].strip().lower() in drop)]
            sets.append(block._replace(text="".join(kept)))
    for s in sets:
        for _slot, button in _crazy_fields(s):
            if button.lower() in chaos.ini["CommandButton"] or any(b.name.lower() == button.lower() for b in buttons):
                continue
            key = ("commandbutton", button.lower())
            if key not in crazy.blocks:
                raise PlantMismatch(f"Crazy's {s.name} names {button}, in neither Chaos nor Crazy Mod")
            buttons.append(crazy.blocks[key])
    return sets, buttons


def _portrait(u):
    return u.picture + "_L" if u.picture_from or u.picture in OWN_UNIT_PICTURES else u.picture


def crazy_blocks(chaos, crazy):
    """Every Crazy block the units need, ready for the Object file: the closure over the units (and the SpecialPowers
    their copied buttons fire), each unit's requirements swapped to its plants' buildings, the Crawler's Doughball
    Wheels built in, upgrades Chaos lacks dropped; then Kwai's tanks toughened and unheroed, the Fan Truck boosted
    (3x push, range and vision 300, only enemies fly: 2026-12-22) and copied as the Typhoon Truck (2026-12-24), every unit on our pictures and the limited ones
    without their limit."""
    _sets, buttons = crazy_unit_sets(chaos, crazy)
    powers = [v for b in buttons for k, v in _crazy_fields(b) if k.lower() == "specialpower"]
    roots = {u.object.lower(): u for u in CRAZY_UNITS if u.object not in DERIVED}
    for ours, theirs in DERIVED.items():            # one requirement swap serves both: they must share their plants
        a, b = (next(u for u in CRAZY_UNITS if u.object == o) for o in (ours, theirs))
        if plants_of(a.key) != plants_of(b.key):
            raise PlantMismatch(f"{a.key} and {b.key} are not on the same plants")
    known = set(chaos.ini["Upgrade"])

    def fix(block):
        if block.kind.lower() == "object" and block.name.lower() in roots:
            block = crazy_mod.swap_prerequisites(block, unit_requirements(chaos, crazy, roots[block.name.lower()]))
            if block.name.lower() == crazy_mod.CRAWLER.lower():
                block = crazy_mod.doughball_built_in(block)       # before the drop: it removes the upgrade's modules
        if block.kind.lower() == "object":
            block = crazy_mod.drone_package(block)                # before the drop: it keeps the other two drones
        return crazy_mod.drop_unknown_upgrades(block, known)

    blocks = crazy_mod.closure(crazy, chaos, roots=[u.object for u in CRAZY_UNITS if u.object not in DERIVED],
                               fix=fix, powers=powers)
    blocks = crazy_mod.typhoon_truck(crazy_mod.boost_fan_truck(crazy_mod.toughen(blocks)))
    by = {b.name.lower(): i for i, b in enumerate(blocks) if b.kind.lower() == "object"}
    for u in CRAZY_UNITS:
        i = by[u.object.lower()]
        blocks[i] = crazy_mod.set_pictures(blocks[i], u.picture, _portrait(u))
        blocks[i] = _trim_lists(blocks[i])
    blocks = crazy_mod.unlimit(blocks, objects=[u.object for u in CRAZY_UNITS if u.limit])
    return crazy_mod.unhero(blocks, objects=KWAI_TANKS)


def _trim_lists(block):
    """A unit's block with each CommandSet / CommandSetAlt naming a LIST_TRIMS list pointed at our copy."""
    lines = block.text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        m = re.match(r"^(\s*CommandSet(?:Alt)?\s*=\s*)(\S+?)(?=[\s;]|$)", line)
        if m and m.group(2) in LIST_TRIMS:
            lines[i] = m.group(1) + LIST_TRIMS[m.group(2)][0] + line[m.end():]
    return block._replace(text="".join(lines))


def _crazy_pictures(chaos, crazy):
    """Crazy's MappedImage blocks of the pictures Chaos lacks that we use: the units' own Crazy pictures and the
    copied Crazy buttons' pictures (their sheets ship through crazy_mod.assets)."""
    names = [u.picture for u in CRAZY_UNITS if not u.picture_from and u.picture not in OWN_UNIT_PICTURES]
    names += [v for b in crazy_unit_sets(chaos, crazy)[1] for k, v in _crazy_fields(b) if k == "ButtonImage"]
    out = []
    for name in names:
        if name.lower() in chaos.ini["MappedImage"] or any(b.name.lower() == name.lower() for b in out):
            continue
        b = crazy.blocks.get(("mappedimage", name.lower()))
        if b is None:
            raise PlantMismatch(f"picture {name} is in neither Chaos nor Crazy Mod")
        out.append(b)
    return out


def _crazy_unit_buttons(crazy):
    """Crazy's buttons on the button lists the units' objects name, read from Crazy alone (labels() has no Chaos
    reader): Chaos's own buttons have their labels in Chaos's text, so only the copied ones bring new labels
    (_check_names checks every copied button's labels are there)."""
    drop, out = {b.lower() for b in DROP_BUTTONS}, []
    for u in CRAZY_UNITS:
        text = _crazy_object(crazy, u.object).text
        for name in re.findall(r"^\s*CommandSet(?:Alt)?\s*=\s*(\S+)", "\n".join(_code(l) for l in text.splitlines()),
                               re.M):
            block = crazy.blocks.get(("commandset", name.lower()))
            for _slot, button in (_crazy_fields(block) if block else []):
                b = crazy.blocks.get(("commandbutton", button.lower()))
                if b is not None and button.lower() not in drop and b not in out:
                    out.append(b)
    return out


# each plant's button and portrait show its own picture: a 120 x 96 cut (Cameo Names' cell size) at the top left of a
# 128 x 128 sheet (power-of-two, like every game texture), drawn from a 5:4 master in the repo. Three pictures: Kwai's
# (the China plants share it), the USA plants' and the GLA plants' (Codex drawings, the user's picks, 2026-12-19).
# Picture "PRIVHWP_<name>" (+ "_L", the portrait) sits on sheet "PRIVHWP_<name>.tga".
_PICTURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pictures")
PICTURE_SOURCES = {"Plant": os.path.join(_PICTURES_DIR, "heavy_weapons_plant.png"),
                   "PlantUSA": os.path.join(_PICTURES_DIR, "heavy_weapons_plant_usa.png"),
                   "PlantGLA": os.path.join(_PICTURES_DIR, "heavy_weapons_plant_gla.png"),
                   "TyphoonTruck": os.path.join(_PICTURES_DIR, "typhoon_truck.png"),    # a unit's (OWN_UNIT_PICTURES)
                   "Battletank": os.path.join(_PICTURES_DIR, "super_tank.png"),
                   "BuzzsawPaladin": os.path.join(_PICTURES_DIR, "buzzsaw_paladin.png"),
                   "TyphoonArc": os.path.join(_PICTURES_DIR, "typhoon_arc.png"),        # buttons' (OWN_BUTTON_PICTURES)
                   "TyphoonLift": os.path.join(_PICTURES_DIR, "typhoon_lift.png")}
TEXTURES = {name: "PRIVHWP_" + name + ".tga" for name in PICTURE_SOURCES}
TEXTURE_PATHS = {name: "Art\\Textures\\" + t for name, t in TEXTURES.items()}
PICTURE_SOURCE, TEXTURE, TEXTURE_PATH = PICTURE_SOURCES["Plant"], TEXTURES["Plant"], TEXTURE_PATHS["Plant"]   # Kwai's
TEXTURE_SIZE = 128
COMMENT = "; Chaos Heavy Weapons Plant: generated by build_heavy_weapons_plant.py from Chaos v49 (do not edit)"
EOL = "\r\n"


class PlantMismatch(ValueError):
    """Chaos is not as this add-on expects (a Chaos update changed it): nothing is written."""


def _code(line):
    """The line without its comment (';' or '//') and line end."""
    return re.split(r";|//", line.rstrip("\r\n"), maxsplit=1)[0]


def _swap(lines, field, old, new, count=1):
    """Lines whose code part is `<field> = <old>` get `new` as their value (spacing, comment and line end kept);
    PlantMismatch unless exactly `count` lines match. Changes `lines` in place."""
    pattern = re.compile(r"^(\s*" + re.escape(field) + r"\s*=\s*)" + re.escape(old) + r"(?=\s|;|//|$)")
    hits = [i for i, line in enumerate(lines) if pattern.match(_code(line)) and _code(line).split("=", 1)[1].strip() == old]
    if len(hits) != count:
        raise PlantMismatch(f"{field} = {old}: found {len(hits)} time(s), expected {count}")
    for i in hits:
        m = pattern.match(lines[i])
        lines[i] = m.group(1) + new + lines[i][m.end():]


_SLOT = re.compile(r"^(\s*)(\d+)(\s*=\s*)\S+")


def dozer_slot(text, plant=KWAI):
    """Chaos's CommandSet.ini text with the plant's button on its slot of its dozer list: added (before the first
    higher slot, else before the list's End, spaced like its neighbour), or put in place of `plant.replaces`; every
    other byte unchanged. PlantMismatch unless the list is there once, the slot shows on screen (1-14) and is empty
    (or holds exactly `plant.replaces`)."""
    name, slot = plant.dozer_set, plant.slot
    if not 1 <= slot <= VISIBLE_SLOTS:
        raise PlantMismatch(f"{name} slot {slot}: only slots 1-{VISIBLE_SLOTS} show on screen")
    lines = text.splitlines(keepends=True)
    heads = [i for i, line in enumerate(lines) if _code(line).split() == ["CommandSet", name]]
    if len(heads) != 1:
        raise PlantMismatch(f"CommandSet {name}: found {len(heads)} time(s), expected 1")
    end = next((j for j in range(heads[0] + 1, len(lines)) if _code(lines[j]).strip().lower() == "end"), None)
    if end is None:
        raise PlantMismatch(f"CommandSet {name} has no End")
    slots = {j: _SLOT.match(_code(lines[j])) for j in range(heads[0] + 1, end)}
    slots = {j: m for j, m in slots.items() if m}
    taken = [j for j, m in slots.items() if int(m.group(2)) == slot]
    if plant.replaces:
        held = [_code(lines[j]).split("=", 1)[1].strip() for j in taken]
        if held != [plant.replaces]:
            raise PlantMismatch(f"{name} slot {slot}: holds {held}, expected {plant.replaces}")
        m = _SLOT.match(lines[taken[0]])
        lines[taken[0]] = m.group(1) + m.group(2) + m.group(3) + plant.button + lines[taken[0]][m.end():]
        return "".join(lines)
    if taken:
        raise PlantMismatch(f"{name} slot {slot} is taken")
    at = next((j for j, m in slots.items() if int(m.group(2)) > slot), end)
    near = slots.get(at) or (slots[max(slots)] if slots else None)
    pad, sep = (near.group(1), near.group(3)) if near else ("  ", " = ")
    width = len(near.group(2)) if near else 0
    eol = lines[at][len(lines[at].rstrip("\r\n")):] or EOL
    lines.insert(at, f"{pad}{str(slot).rjust(width)}{sep}{plant.button}{eol}")
    return "".join(lines)


def append_blocks(text, blocks):
    """A Chaos INI text with our blocks after it: a line end first when it ends without one, then a blank line."""
    if not text.endswith("\n"):
        text += EOL
    return text + EOL + blocks


_HEADER = re.compile(r"^(Object)(\s+)(\S+)(\s*)$")
# another top-level block after the factory's Object: Chaos's GLA ArmsDealer.ini ends with ObjectReskin GLAHoleArmsDealer
_OTHER_BLOCK = re.compile(r"^\s*(ObjectReskin|ChildObject)\s+\S+\s+\S+\s*$", re.I)


def plant_object(text, plant=KWAI):
    """A Chaos factory file's text (one Object, `plant.factory`) turned into the plant: name, DisplayName, BuildCost,
    BuildTime, Prerequisites, every CommandSet / CommandSetAlt (each to its twin_set) and both pictures, plus
    MaxSimultaneousOfType after the BuildTime line. Only the Object block is kept: a block after it (an ObjectReskin
    or ChildObject) is left out, with the comments and blank lines before it. Chaos's own file still defines it, and
    our copy would load before its source (Data\\INI\\Object's own files load before its subfolders', and
    ThingFactory throws for a reskin of an object not loaded yet: the game would not start; final review 2026-12-19).
    Then one more Draw module: the China plants' roof missile (hwp_missile) or the USA / GLA plants' parked vehicle
    (hwp_parked.on_plant: on the USA plants without the War Factory's crane, on the GLA plants with Fortified
    Structure's barricade hidden), each after a check of the factory's body. PlantMismatch when a value is not the
    side's FACTORY_LOOK, or a field is missing or doubled; MissileMismatch / ParkedMismatch for another body (or no
    crane / no fortified look where expected)."""
    lines = text.splitlines(keepends=True)
    heads = [i for i, line in enumerate(lines) if _HEADER.match(_code(line))]
    if len(heads) != 1 or _HEADER.match(_code(lines[heads[0]])).group(3) != plant.factory:
        raise PlantMismatch(f"Object header: expected one 'Object {plant.factory}', found "
                            f"{[_code(lines[i]).strip() for i in heads]}")
    cut = next((j for j in range(heads[0] + 1, len(lines)) if _OTHER_BLOCK.match(_code(lines[j]))), None)
    if cut is not None:
        lines = lines[:cut]
        while lines and not _code(lines[-1]).strip():
            lines.pop()
        text = "".join(lines)
    if any(re.match(r"^\s*MaxSimultaneousOfType\s*=", _code(line)) for line in lines):
        raise PlantMismatch(f"{plant.factory} already has a MaxSimultaneousOfType line")
    i = heads[0]
    m = _HEADER.match(lines[i])
    lines[i] = m.group(1) + m.group(2) + plant.object + lines[i][m.end(3):]
    name, stash, picture, cost = FACTORY_LOOK[plant.side]
    for field, old, new in (("DisplayName", name, NAME_LABEL),
                            ("BuildCost", cost, str(COST)),
                            ("BuildTime", "15.0", f"{BUILD_TIME:.1f}"),
                            ("Object", plant.prefix + stash, plant.requires),
                            ("SelectPortrait", picture + "_L", plant.picture + "_L"),
                            ("ButtonImage", picture, plant.picture)):
        _swap(lines, field, old, new)
    sets = factory_sets(text)
    if not sets:
        raise PlantMismatch(f"{plant.factory} names no CommandSet")
    for field in ("CommandSet", "CommandSetAlt"):
        for old in sets:
            n = sum(1 for line in lines if re.match(r"^\s*" + field + r"\s*=\s*" + re.escape(old) + r"\s*$",
                                                    _code(line)))
            if n:
                _swap(lines, field, old, twin_set(plant, old), count=n)
    at = next(j for j, line in enumerate(lines) if re.match(r"^\s*BuildTime\s*=", _code(line)))
    eol = lines[at][len(lines[at].rstrip("\r\n")):] or "\r\n"
    lines.insert(at + 1, f"  MaxSimultaneousOfType = {MAX_PLANTS}" + eol)
    text = "".join(lines)
    if plant.key in MISSILE_PLANTS:
        hwp_missile.check_body(text)
        return hwp_missile.add_draw(text)
    if plant.key in PARKED_PLANTS:
        return hwp_parked.on_plant(hwp_parked.PARKED[plant.side], text)
    return text


# ---------------------------------------------------------------- the new files, from the installed Chaos

def _block(chaos, kind, name):
    b = chaos.ini[kind].get(name.lower())
    if not b:
        raise PlantMismatch(f"{kind} {name} not found in Chaos")
    return b


def _slots(chaos, name):
    return {int(k): v for k, v in cn._fields(_block(chaos, "CommandSet", name)["lines"])}


def _file(blocks):
    """A generated INI file: our comment line, then each (kind, name, [(field, value)]) block; CRLF."""
    out = [COMMENT, ""]
    for kind, name, fields in blocks:
        out += [f"{kind} {name}"] + [f"  {k} = {v}" for k, v in fields] + ["End", ""]
    return EOL.join(out)


def kept_slots(chaos, plant, factory_set):
    """{slot: button} of a factory list that the plant's twin keeps: Sell (slot 14) always, and on the China plants
    the Mines upgrade (slot 13), as Kwai's does. PlantMismatch when the list doesn't have them there."""
    theirs = _slots(chaos, factory_set)
    if theirs.get(14) not in SELL_BUTTONS:
        raise PlantMismatch(f"{factory_set} slot 14 is {theirs.get(14)}, expected one of {SELL_BUTTONS}")
    kept = {14: theirs[14]}
    if plant.side == "China":
        if "Mines" not in (theirs.get(13) or ""):
            raise PlantMismatch(f"{factory_set} slot 13 is {theirs.get(13)}, expected a Mines upgrade")
        kept[13] = theirs[13]
    return kept


def own_sets(chaos, crazy):
    """Our OWN_LISTS lists: the Crazy list as built (crazy_unit_sets: without DROP_BUTTONS) plus our slots.
    PlantMismatch when the Crazy list is not among the built ones, a slot is taken, the button is not Chaos's or the
    upgrade it buys is not a per-object one."""
    built = {b.name.lower(): b for b in crazy_unit_sets(chaos, crazy)[0]}
    out = []
    for ours, (theirs, more) in OWN_LISTS.items():
        if theirs.lower() not in built:
            raise PlantMismatch(f"{theirs} is not among the Crazy units' built button lists")
        slots = {int(k): v for k, v in _crazy_fields(built[theirs.lower()])}
        for slot, button in more.items():
            if slot in slots or button in slots.values():
                raise PlantMismatch(f"{theirs}: slot {slot} is taken or {button} is already on it")
            if button in [b[0] for b in OWN_BUTTONS]:
                continue
            if button.lower() not in chaos.ini["CommandButton"]:
                raise PlantMismatch(f"{button} is not a Chaos button")
            fields = dict(cn._fields(chaos.ini["CommandButton"][button.lower()]["lines"]))
            upgrade = chaos.ini["Upgrade"].get((fields.get("Upgrade") or "").lower())
            if fields.get("Command") != "OBJECT_UPGRADE" or upgrade is None \
                    or dict(cn._fields(upgrade["lines"])).get("Type") != "OBJECT":
                raise PlantMismatch(f"{button} does not buy a per-object upgrade of Chaos's")
        out.append(("CommandSet", ours, sorted({**slots, **more}.items())))
    return out


def plant_sets(chaos, more=()):
    """Our comment and every plant's twin lists: its units (slot = place in `plant.units`, 1-12) + kept_slots; then
    the trimmed Chaos lists and `more` blocks (own_sets)."""
    blocks = []
    for plant in PLANTS:
        units = {i + 1: unit(k).button for i, k in enumerate(plant.units)}
        if len(units) > 12:
            raise PlantMismatch(f"{plant.key}: {len(units)} units, at most 12 fit before Mines and Sell")
        done = []
        for factory_set in factory_sets(_raw(chaos, plant.factory_ini)):
            twin = twin_set(plant, factory_set)
            if factory_set.endswith(PAGE_TWO):
                if twin not in done:
                    raise PlantMismatch(f"{factory_set} is a page-2 list without its page one on {plant.factory}")
                continue                                    # folded into page one's twin
            kept = kept_slots(chaos, plant, factory_set)
            blocks.append(("CommandSet", twin, sorted({**units, **kept}.items())))
            done.append(twin)
    return _file(blocks + trimmed_sets(chaos) + list(more))


def trimmed_sets(chaos):
    """Our copies of the Chaos lists in LIST_TRIMS: Chaos's slots without the buttons left out. PlantMismatch when
    Chaos's list no longer has one of them."""
    out = []
    for name, (ours, drop) in LIST_TRIMS.items():
        slots = _slots(chaos, name)
        gone = [b for b in drop if b not in slots.values()]
        if gone:
            raise PlantMismatch(f"Chaos's {name} no longer has {gone}")
        out.append(("CommandSet", ours, sorted((k, v) for k, v in slots.items() if v not in drop)))
    return out


def command_set_ini(chaos, crazy=None):
    """Chaos's CommandSet.ini with Tao's and plain China's dozer lists tidied like Kwai's (dozer_tidy; this file is
    the only CommandSet.ini the exe reads, so the tidy rides here), each plant's button on its dozer list, then the
    plants' lists and the Crazy units' own lists (Crazy's blocks as written). TidyMismatch / PlantMismatch when Chaos
    is not as expected."""
    dozer_tidy.check_chaos(chaos)
    text = dozer_tidy.tidy(_raw(chaos, COMMAND_SET_INI))
    for plant in PLANTS:
        text = dozer_slot(text, plant)
    crazy = _crazy(crazy)
    extra = "".join(EOL + b.text for b in crazy_unit_sets(chaos, crazy)[0])
    return append_blocks(text, plant_sets(chaos, own_sets(chaos, crazy)) + extra)


def _plant_button(chaos, plant):
    """The plant's dozer button: Chaos's button for its factory with our object, text and picture."""
    name = factory_button(chaos, plant)
    fields = cn._fields(_block(chaos, "CommandButton", name)["lines"])
    ours = {"Object": plant.object, "TextLabel": plant.label, "DescriptLabel": plant.tip, "ButtonImage": plant.picture}
    if set(ours) - set(dict(fields)):
        raise PlantMismatch(f"{name} lacks {sorted(set(ours) - set(dict(fields)))}")
    return ("CommandButton", plant.button, [(k, ours.get(k, v)) for k, v in fields])


def command_buttons(chaos, crazy=None):
    """Kwai's plant button, one build button per unit, the other plants' buttons, then Crazy's buttons the copied unit
    lists name (as Crazy wrote them)."""
    blocks = [_plant_button(chaos, KWAI)]
    for u in UNITS:
        blocks.append(("CommandButton", u.button, [
            ("Command", "UNIT_BUILD"), ("UnitSpecificSound", "MoneyWithdraw"), ("Object", u.object),
            ("TextLabel", u.text_label), ("ButtonImage", u.picture), ("ButtonBorderType", "BUILD"),
            ("DescriptLabel", u.tip_label)]))
    for u in CRAZY_UNITS:
        blocks.append(("CommandButton", u.button, [
            ("Command", "UNIT_BUILD"), ("UnitSpecificSound", "MoneyWithdraw"), ("Object", u.object),
            ("TextLabel", u.text_label), ("ButtonImage", u.picture), ("ButtonBorderType", "BUILD"),
            ("DescriptLabel", u.tip_label)]))
    blocks += [_plant_button(chaos, plant) for plant in PLANTS[1:]]
    for button, slot, text, tip, picture in OWN_BUTTONS:
        blocks.append(("CommandButton", button, [
            ("Command", "SWITCH_WEAPON"), ("WeaponSlot", slot), ("Options", "CHECK_LIKE OK_FOR_MULTI_SELECT"),
            ("TextLabel", text), ("ButtonImage", picture), ("ButtonBorderType", "ACTION"), ("DescriptLabel", tip)]))
    return _file(blocks) + "".join(EOL + b.text for b in crazy_unit_sets(chaos, _crazy(crazy))[1])


def command_button_ini(chaos, crazy=None):
    """Chaos's CommandButton.ini, then the plants' and units' buttons (the game's copy while no Cameo Names look is
    on)."""
    return append_blocks(_raw(chaos, COMMAND_BUTTON_INI), command_buttons(chaos, crazy))


def _portrait_copies():
    """(our portrait, the Chaos/Zero Hour portrait it copies) of every unit on a copied picture (crazy_blocks sets it)."""
    return [(_portrait(u), u.picture_from + "_L") for u in CRAZY_UNITS if u.picture_from]


def _pictures():
    return ([PIC_PLANT, PIC_PLANT_PORTRAIT] + [u.picture for u in UNITS + CRAZY_UNITS if u.picture not in OWN_UNIT_PICTURES]
            + [p for p, _ in _portrait_copies()]
            + [n for p in (PIC_PLANT_USA, PIC_PLANT_GLA) + tuple(OWN_UNIT_PICTURES) for n in (p, p + "_L")]
            + list(OWN_BUTTON_PICTURES))


def mapped_images(chaos, crazy=None):
    """Our picture names: each plant picture's two on our own sheet, each unit's a plain copy of a Chaos picture or a
    Crazy one (Cameo Names redraws them all with names)."""
    w, h = cn.CELL

    def ours(name):
        return [("Texture", TEXTURES[name]), ("TextureWidth", str(TEXTURE_SIZE)), ("TextureHeight", str(TEXTURE_SIZE)),
                ("Coords", f"Left:0 Top:0 Right:{w} Bottom:{h}"), ("Status", "NONE")]
    return _file([("MappedImage", p, ours("Plant")) for p in (PIC_PLANT, PIC_PLANT_PORTRAIT)] +
                 [("MappedImage", u.picture, cn._fields(_block(chaos, "MappedImage", u.picture_from)["lines"]))
                  for u in UNITS + tuple(u for u in CRAZY_UNITS if u.picture_from)] +
                 [("MappedImage", p, cn._fields(_block(chaos, "MappedImage", src)["lines"])) for p, src in _portrait_copies()] +
                 [("MappedImage", b.name, _crazy_fields(b)) for b in _crazy_pictures(chaos, _crazy(crazy))] +
                 [("MappedImage", "PRIVHWP_" + name + end, ours(name))
                  for name in ("PlantUSA", "PlantGLA") + tuple(OWN_UNIT_PICTURES.values()) for end in ("", "_L")] +
                 [("MappedImage", p, ours(name)) for p, name in OWN_BUTTON_PICTURES.items()])


def plant_picture(name="Plant"):
    """A plant picture (PICTURE_SOURCES key; Kwai's by default) at the 120 x 96 cell size, RGB."""
    with Image.open(PICTURE_SOURCES[name]) as im:
        return im.convert("RGB").resize(cn.CELL, Image.LANCZOS)


def texture(name="Plant"):
    """A plant picture's sheet: TEXTURE_SIZE square, the picture at the top left, black around it; a TGA like
    Chaos's sheets."""
    sheet = Image.new("RGB", (TEXTURE_SIZE, TEXTURE_SIZE))
    sheet.paste(plant_picture(name), (0, 0))
    return cn.tga_bytes(sheet)


# the tanks have no build limit (user, 2026-12-18; crazy_mod.unlimit): this line of both Crazy tooltips goes
CRAZY_TIP_DROP = " Build Limit: 1 \\n"


def labels(strings, crazy=None):
    """{label as written: text}: the plant's 3 texts and, per unit, Chaos's tooltip text under our tooltip label
    (Chaos's words kept). `strings`: {label lower-case: text} of a Generals.str."""
    out = {NAME_LABEL: NAME_TEXT, BUTTON_LABEL: BUTTON_TEXT, TIP_LABEL: TIP_TEXT}
    for u in UNITS:
        if u.tip_from.lower() not in strings:
            raise PlantMismatch(f"Generals.str has no {u.tip_from}")
        out[u.tip_label] = strings[u.tip_from.lower()]
    crazy = _crazy(crazy)
    for u in CRAZY_UNITS:
        name = re.search(r"^\s*DisplayName\s*=\s*(\S+)", _crazy_object(crazy, u.object).text, re.M)
        pairs = ([(name.group(1), name.group(1))] if name else []) + [(u.text_label, u.text_from), (u.tip_label, u.tip_from)]
        for label, src in pairs:
            if src is None or label.lower() in strings:          # a text of ours, or Chaos's own label: not added
                continue
            if src.lower() not in crazy.strings:
                raise PlantMismatch(f"Crazy Mod's Generals.str has no {src}")
            text = crazy.strings[src.lower()]
            if label == u.tip_label:
                if text.count(CRAZY_TIP_DROP) != (1 if u.tip_limit else 0):
                    raise PlantMismatch(f"Crazy Mod's {src}: '{CRAZY_TIP_DROP}' found {text.count(CRAZY_TIP_DROP)} "
                                        f"time(s), expected {1 if u.tip_limit else 0}")
                text = text.replace(CRAZY_TIP_DROP, "")
            out[label] = text
    for b in _crazy_unit_buttons(crazy):                # the copied Crazy buttons' texts, Crazy's words
        for k, label in _crazy_fields(b):
            if k in ("TextLabel", "DescriptLabel") and label.lower() not in strings and label not in out:
                if label.lower() not in crazy.strings:
                    raise PlantMismatch(f"Crazy Mod's Generals.str has no {label} (button {b.name})")
                out[label] = crazy.strings[label.lower()]
    out.update(OUR_TEXTS)
    out.update({BUTTON_LABEL_Y: BUTTON_TEXT_Y, TIP_POWER_LABEL: TIP_POWER_TEXT, TIP_NO_POWER_LABEL: TIP_NO_POWER_TEXT})
    return out


def append_labels(text, crazy=None):
    """A Generals.str text with our labels appended (texts read from that same text, so Tooltip Marks' marks stay)."""
    entries = cn.str_entries(text)
    ours = labels(entries, crazy)
    there = [label for label in ours if label.lower() in entries]
    if there:
        raise PlantMismatch(f"Generals.str already has {there}")
    return cn.append_tips(text, ours)


def _check_names(chaos, crazy):
    twins = [twin_set(p, s) for p in PLANTS for s in factory_sets(_raw(chaos, p.factory_ini))]
    ours = {"Object": [p.object for p in PLANTS] + [u.object for u in CRAZY_UNITS], "CommandSet": twins + [o for o, _drop in LIST_TRIMS.values()] + list(OWN_LISTS),
            "CommandButton": [p.button for p in PLANTS] + [u.button for u in UNITS + CRAZY_UNITS] + [b[0] for b in OWN_BUTTONS],
            "MappedImage": _pictures()}
    taken = [f"{kind} {n}" for kind, names in ours.items() for n in names if n.lower() in chaos.ini[kind]]
    taken += [label for label in labels(chaos.strings, crazy) if label.lower() in chaos.strings]
    taken += [p for p in [plant_ini(p) for p in PLANTS] + [IMAGES_INI, crazy_mod.OBJECT_INI]
              if p.lower() in chaos.ini_files]
    for p in PLANTS:
        if p.replaces and p.dozer_set.endswith("_Down") and p.replaces not in _slots(chaos, p.dozer_set[:-5]).values():
            raise PlantMismatch(f"{p.replaces} is not on {p.dozer_set[:-5]}: replacing it on {p.dozer_set} would "
                                f"take it away")
    for name, sheet in TEXTURES.items():    # a sheet of that name in Chaos or the game: the picture reader finds it
        try:
            chaos.picture({"Texture": sheet})
            taken.append(TEXTURE_PATHS[name])
        except KeyError:
            pass
    if taken:
        raise PlantMismatch(f"already in Chaos or Zero Hour: {taken}")
    for obj in [p.requires for p in PLANTS] + [u.object for u in UNITS]:
        _block(chaos, "Object", obj)
    missing = [u.text_label for u in UNITS if u.text_label.lower() not in chaos.strings]
    if missing:
        raise PlantMismatch(f"Generals.str has no {missing}")
    ours = {k.lower() for k in labels(chaos.strings, crazy)}
    blank = [f"{b.name} {v}" for b in crazy_unit_sets(chaos, crazy)[1] for k, v in _crazy_fields(b)
             if k in ("TextLabel", "DescriptLabel") and v.lower() not in ours and v.lower() not in chaos.strings]
    if blank:
        raise PlantMismatch(f"copied Crazy buttons without their text: {blank}")


def _raw(chaos, path):
    if path.lower() not in chaos.ini_files:
        raise PlantMismatch(f"{path} not found in Chaos")
    return bigfile.read_file(*chaos.ini_files[path.lower()]).decode("latin-1")


def build_files(chaos, crazy=None):
    """{archive path: bytes}: the button lists and buttons (Chaos's files + ours), the plant object and its pictures
    (INI in Latin-1), the plant's picture sheet, and the Crazy tanks (their INI file, models, textures, sounds)."""
    crazy = _crazy(crazy)
    _check_names(chaos, crazy)
    texts = {COMMAND_SET_INI: command_set_ini(chaos, crazy),
             COMMAND_BUTTON_INI: command_button_ini(chaos, crazy),
             **{plant_ini(p): COMMENT + EOL + plant_object(_raw(chaos, p.factory_ini), p) for p in PLANTS},
             IMAGES_INI: mapped_images(chaos, crazy)}
    blocks = crazy_blocks(chaos, crazy)
    art = crazy_mod.assets(crazy, blocks, crazy_mod.game_paths(chaos), pictures=_crazy_pictures(chaos, crazy))
    return {**{p: t.encode("latin-1") for p, t in texts.items()}, **{TEXTURE_PATHS[n]: texture(n) for n in TEXTURES},
            crazy_mod.OBJECT_INI: crazy_mod.object_ini(blocks), **art,
            hwp_missile.MODEL_PATH: hwp_missile.missile_model(hwp_missile.chaos_source(chaos)),
            **{p.path: hwp_parked.parked_model(p, hwp_parked.source(p, chaos, crazy))
               for p in hwp_parked.PARKED.values()}}


def overlay(chaos, crazy=None):
    """(files, labels) for Cameo Names' reader (Chaos.add_overlay): the plant's INI files and text labels, the texts
    copied from Tooltip Marks' marked Generals.str (Chaos's V4 tooltip has Strong/Weak lines), as its own copy has."""
    str_files, _counts = tooltip_marks.build_files(chaos.generals_str(),
                                                   inline_ok=getattr(chaos, "INLINE_STRONG_WEAK_OK", False))
    return build_files(chaos, crazy), labels(cn.str_entries(str_files[tooltip_marks.STR_NAME].decode("latin-1")), crazy)
