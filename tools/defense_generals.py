"""Defense Checklist: the 12 Generals Challenge generals and, per role, the one defense building the plan names.

GENERALS is hand-picked from candidates() (print them with `python -m tools.defense_generals` from the repo root):
per role the general's usual basic defense, available without a General's promotion where one exists. Names are
Chaos's own Generals.str text.
"""
import collections
import os
import re
import sys

from tools import cameo_names as cn

ROLES = ("anti_air", "anti_tank", "anti_infantry", "detector", "anti_missile")
Building = collections.namedtuple("Building", "key name templates")
General = collections.namedtuple("General", "index key template cc dozer roles")

_ANTI_MISSILE = ("AntiSmallMissile", "AntiBallisticMissile", "AntiProjectile")


def _b(name, *templates):
    return Building(templates[0], name, templates)


def _roles(anti_air, anti_tank, anti_infantry, detector, anti_missile):
    return dict(zip(ROLES, (anti_air, anti_tank, anti_infantry, detector, anti_missile)))


# Hand pick, 2026-12-02, from candidates(). anti_missile is a building whose weapon has AntiBallisticMissile: the
# Hand of Nurgle's missiles are KindOf BALLISTIC_MISSILE, which point-defense lasers (AntiSmallMissile and
# AntiProjectile only, such as the Laser General's Aegis Point Defense System) cannot target. No pick has an upgraded
# copy or BuildVariations, so each Building has one template.
GENERALS = (
    # Advanced Patriot: hits air + ground, detects, downs ballistic missiles; Fire Base the explosive ground gun;
    # Sentinel Tower small arms.
    General(1, "AirF", "FactionAmericaAirForceGeneral", "AirF_AmericaCommandCenter", "AirF_AmericaVehicleDozer",
            _roles(_b("Advanced Patriot Missile System", "AirF_AmericaPatriotBattery"),
                   _b("Fire Base", "AirF_AmericaFireBase"),
                   _b("Sentinel Tower", "AirF_AmericaGuardTower"),
                   _b("Advanced Patriot Missile System", "AirF_AmericaPatriotBattery"),
                   _b("Advanced Patriot Missile System", "AirF_AmericaPatriotBattery"))),
    # Stinger Site: GLA's basic air + ground site (Flak needs an Arms Dealer, Bunker too); Toxin Network: poison gun
    # that detects.
    General(2, "Chem", "FactionGLAToxinGeneral", "Chem_GLACommandCenter", "Chem_GLAInfantryWorker",
            _roles(_b("Stinger Site", "Chem_GLAStingerSite"),
                   _b("Stinger Site", "Chem_GLAStingerSite"),
                   _b("Toxin Network", "Chem_GLATunnelNetwork"),
                   _b("Toxin Network", "Chem_GLATunnelNetwork"),
                   _b("Stinger Site", "Chem_GLAStingerSite"))),
    # Gattling Cannon: air + ground gattling that detects and downs ballistic missiles; Nuke Site: the only explosive
    # ground gun.
    General(3, "Nuke", "FactionChinaNukeGeneral", "Nuke_ChinaCommandCenter", "Nuke_ChinaVehicleDozer",
            _roles(_b("Gattling Cannon", "Nuke_ChinaGattlingCannon"),
                   _b("Nuke Site", "Nuke_ChinaNukeSite"),
                   _b("Gattling Cannon", "Nuke_ChinaGattlingCannon"),
                   _b("Gattling Cannon", "Nuke_ChinaGattlingCannon"),
                   _b("Gattling Cannon", "Nuke_ChinaGattlingCannon"))),
    # EMP Patriot: the general's own Patriot slot (cheaper than the pop-up Patriot), detects; Fortified Fire Base the
    # ground gun, and the anti_infantry stand-in: explosive, no small-arms defense (its 90-damage howitzer beats the
    # Patriots' 15-damage ground missiles).
    General(4, "SupW", "FactionAmericaSuperWeaponGeneral", "SupW_AmericaCommandCenter", "SupW_AmericaVehicleDozer",
            _roles(_b("EMP Patriot System", "SupW_AmericaPatriotBattery"),
                   _b("Fortified Fire Base", "SupW_AmericaFireBase"),
                   _b("Fortified Fire Base", "SupW_AmericaFireBase"),
                   _b("EMP Patriot System", "SupW_AmericaPatriotBattery"),
                   _b("EMP Patriot System", "SupW_AmericaPatriotBattery"))),
    # AP Gattling Cannon: air + ground, detects; Ramjet Turret: armour-piercing ground gun.
    General(5, "Tank", "FactionChinaTankGeneral", "Tank_ChinaCommandCenter", "Tank_ChinaVehicleDozer",
            _roles(_b("AP Gattling Cannon", "Tank_ChinaGattlingCannon"),
                   _b("Ramjet Turret", "Tank_ChinaSentryTower"),
                   _b("AP Gattling Cannon", "Tank_ChinaGattlingCannon"),
                   _b("AP Gattling Cannon", "Tank_ChinaGattlingCannon"),
                   _b("AP Gattling Cannon", "Tank_ChinaGattlingCannon"))),
    # Laser Defense Turret: the Patriot slot, air + ground, detects, and the anti_infantry stand-in: explosive, no
    # small-arms defense; Advanced Laser Turret (Strategy Center): the 250-damage ground laser.
    General(6, "Lazr", "FactionAmericaLaserGeneral", "Lazr_AmericaCommandCenter", "Lazr_AmericaVehicleDozer",
            _roles(_b("Laser Defense Turret", "Lazr_AmericaPatriotBattery"),
                   _b("Advanced Laser Turret", "Lazr_CelebrusTurret"),
                   _b("Laser Defense Turret", "Lazr_AmericaPatriotBattery"),
                   _b("Laser Defense Turret", "Lazr_AmericaPatriotBattery"),
                   _b("Laser Defense Turret", "Lazr_AmericaPatriotBattery"))),
    # Stinger Site: air + ground; Machine Gun Nest: vulcan anti-infantry; Tunnel Network: the detector.
    General(7, "Slth", "FactionGLAStealthGeneral", "Slth_GLACommandCenter", "Slth_GLAInfantryWorker",
            _roles(_b("Stinger Site", "Slth_GLAStingerSite"),
                   _b("Stinger Site", "Slth_GLAStingerSite"),
                   _b("Machine Gun Nest", "Slth_GLAMachineGunSite"),
                   _b("Tunnel Network", "Slth_GLATunnelNetwork"),
                   _b("Stinger Site", "Slth_GLAStingerSite"))),
    # Fortified Gattling Cannon: air + ground, detects; Mortar Pit: the only explosive ground gun.
    General(8, "Infa", "FactionChinaInfantryGeneral", "Infa_ChinaCommandCenter", "Infa_ChinaVehicleDozer",
            _roles(_b("Fortified Gattling Cannon", "Infa_ChinaGattlingCannon"),
                   _b("Mortar Pit", "Infa_ChinaMortarPit"),
                   _b("Fortified Gattling Cannon", "Infa_ChinaGattlingCannon"),
                   _b("Fortified Gattling Cannon", "Infa_ChinaGattlingCannon"),
                   _b("Fortified Gattling Cannon", "Infa_ChinaGattlingCannon"))),
    # Stinger Site: air; Anti-Tank Redoubt (needs a Palace, no promotion): armour-piercing; Tunnel Network: sniper
    # rockets, detects.
    General(9, "Demo", "FactionGLADemolitionGeneral", "Demo_GLACommandCenter", "Demo_GLAInfantryWorker",
            _roles(_b("Stinger Site", "Demo_GLAStingerSite"),
                   _b("Anti-Tank Redoubt", "Demo_GLAATSite"),
                   _b("Tunnel Network", "Demo_GLATunnelNetwork"),
                   _b("Tunnel Network", "Demo_GLATunnelNetwork"),
                   _b("Stinger Site", "Demo_GLAStingerSite"))),
    # Gun Battery: the only anti-air site; Hellstorm Cannon: explosive ground gun; Sentinel Cannon: gattling, detects;
    # nothing downs ballistic missiles, so anti_missile is None.
    General(10, "Spec", "FactionChinaSpecialWeaponsGeneral", "Spec_ChinaCommandCenter", "Spec_ChinaVehicleDozer",
            _roles(_b("Gun Battery", "Spec_ChinaGunBattery"),
                   _b("Hellstorm Cannon", "Spec_ChinaHellStorm"),
                   _b("Sentinel Cannon", "Spec_ChinaGattlingCannon"),
                   _b("Sentinel Cannon", "Spec_ChinaGattlingCannon"),
                   None)),
    # SA2 Sam Site: anti-air, downs ballistic missiles; Pak-43: armour-piercing; Flame Network: flame, detects.
    General(11, "Salv", "FactionGLASalvageGeneral", "Salv_GLACommandCenter", "Salv_GLAInfantryWorker",
            _roles(_b("SA2 Sam Site", "Salv_SA2Samsite"),
                   _b("Pak-43", "Salv_GLAPakGunSite"),
                   _b("Flame Network", "Salv_GLATunnelNetwork"),
                   _b("Flame Network", "Salv_GLATunnelNetwork"),
                   _b("SA2 Sam Site", "Salv_SA2Samsite"))),
    # Phalanx: anti-air, downs ballistic missiles; Guardian Defence Turret: armour-piercing; Vaporiser Vulcan Turret:
    # fast sniper rounds; no gun detects, so the Gazer turret (a detector without a real weapon) stands in.
    General(12, "Armor", "FactionAmericaArmorGeneral", "Armor_AmericaCommandCenter", "Armor_AmericaVehicleDozer",
            _roles(_b("Phalanx", "Armor_AmericaPatriotBattery"),
                   _b("Guardian Defence Turret", "Armor_AmericaGuardianDefenceTurret"),
                   _b("Vaporiser Vulcan Turret", "Armor_AmericaVulcanTurret"),
                   _b("Gazer Aircraft Detection Turret", "Armor_AmericaGazerTurret"),
                   _b("Phalanx", "Armor_AmericaPatriotBattery"))),
)


# ---------------------------------------------------------------- candidates (for the hand pick)

def _sets(chaos, obj):
    """Lower-case CommandSets of an object: its own and every set a CommandSetUpgrade switches it to."""
    OB = chaos.ini["Object"]
    out, o, depth = [], OB.get(obj.lower()), 0
    while o and depth < 5:
        for line in o["lines"]:
            m = re.match(r"\s*(CommandSet|CommandSetAlt)\s*=\s*(\S+)", line)
            if m and m.group(2).lower() not in out:
                out.append(m.group(2).lower())
        o, depth = OB.get((o["parent"] or "").lower()), depth + 1
    return out


def buildable(chaos, dozer):
    """Object names of the dozer's DOZER_CONSTRUCT buttons, in CommandSet order."""
    CS, CB = chaos.ini["CommandSet"], chaos.ini["CommandButton"]
    out = []
    for s in _sets(chaos, dozer):
        for _k, button in cn._fields(CS.get(s, {"lines": []})["lines"]):
            d = dict(cn._fields(CB.get(button.lower(), {"lines": []})["lines"]))
            obj = d.get("Object", "")
            if d.get("Command") == "DOZER_CONSTRUCT" and obj and obj not in out:
                out.append(obj)
    return out


def variations(chaos, obj):
    """The objects a build button really places: its BuildVariations, else the object itself."""
    return (cn._first(chaos.ini["Object"], obj, "BuildVariations") or "").split() or [obj]


def _weapons(chaos, obj):
    """Every weapon of the placed object's sets, its point-defense lasers (PointDefenseLaserUpdate WeaponTemplate),
    its built-in turret (a contain's PayloadTemplateName) and the units it spawns (SpawnTemplateName: a Stinger Site's
    soldiers are its weapons)."""
    OB = chaos.ini["Object"]
    out = []
    for placed in variations(chaos, obj):
        if placed.lower() not in OB:
            continue
        parts = [placed] + [f["PayloadTemplateName"].split()[0] for _m, f in cn.contains(chaos, placed)
                            if (f.get("PayloadTemplateName") or "").split()]
        parts += [v.split()[0] for k, v in cn._fields(OB[placed.lower()]["lines"])
                  if k == "SpawnTemplateName" and v.split()]
        out += [w for part in parts for s in cn.weapon_sets(chaos, part) for w in s.weapons.values()]
        out += [v.split()[0] for part in parts if part.lower() in OB for k, v in cn._fields(OB[part.lower()]["lines"])
                if k == "WeaponTemplate" and v.split()]
    return out


def _detects(chaos, obj):
    return bool(cn._own_or_parent(chaos, obj, lambda lines: any(
        re.match(r"\s*Behavior\s*=\s*StealthDetectorUpdate\b", line, re.I) for line in lines) or None))


def copies(chaos, obj):
    """Other Objects that may stand for this building on the map, for the hand pick to check: its BuildVariations,
    and Objects with the same DisplayName and template prefix (a placeholder that turns into the real one, as the
    Aegis Point Defense System does, or an upgraded copy). Unused leftovers and vehicles also match."""
    OB = chaos.ini["Object"]
    label = (cn._first(OB, obj, "DisplayName") or "").lower()
    prefix = obj.split("_", 1)[0].lower() + "_" if "_" in obj else None
    same = [o["name"] for o in OB.values() if label and prefix and o["name"].lower() != obj.lower()
            and o["name"].lower().startswith(prefix) and (cn._first(OB, o["name"], "DisplayName") or "").lower() == label]
    return [v for v in variations(chaos, obj) if v.lower() != obj.lower()] + same


def candidates(chaos, general):
    """The dozer's buildable structures that carry a real weapon (their own, a turret's, their spawned units' or a
    structure copy's) or a stealth detector: {"template", "name", "air", "ground", "damage_type", "anti_missile",
    "detector"}. air / ground are can_hit's "now" / "later" / "off", or, where can_hit has none (spawned crews,
    placeholders), "now" / "off" from those weapons."""
    OB, W = chaos.ini["Object"], chaos.ini["Weapon"]
    out = []
    for obj in buildable(chaos, general.dozer):
        if "STRUCTURE" not in (cn._first(OB, obj, "KindOf") or "").split():
            continue
        damage_types, anti_missile, air, ground = [], [], False, False
        kin = [obj] + [c for c in copies(chaos, obj) if "STRUCTURE" in (cn._first(OB, c, "KindOf") or "").split()]
        for w in [w for k in kin for w in _weapons(chaos, k)]:
            a, g = cn.hits(chaos, w)
            f = dict(cn._fields(W[w.lower()]["lines"])) if w.lower() in W else {}
            am = [key for key in _ANTI_MISSILE if (f.get(key) or "").lower().startswith("yes")]
            if not (a or g or am):
                continue
            air, ground = air or a, ground or g
            dt = (f.get("DamageType") or "EXPLOSION").split()[0].upper()
            damage_types += [dt] if dt not in damage_types else []
            anti_missile += [key for key in am if key not in anti_missile]
        detector = any(_detects(chaos, v) for k in kin for v in [k] + variations(chaos, k))
        if not damage_types and not detector:
            continue
        hit = cn.can_hit(chaos, obj) or ("now" if air else "off", "now" if ground else "off")
        label = cn._first(OB, obj, "DisplayName") or ""
        out.append({"template": obj, "name": cn._clean(chaos.strings.get(label.lower(), "")), "air": hit[0],
                    "ground": hit[1], "damage_type": " ".join(damage_types), "anti_missile": " ".join(anti_missile),
                    "detector": detector})
    return out


def main():
    from tests.paths import CHAOS_GIB, GAME_DIR
    chaos = cn.Chaos(os.path.dirname(CHAOS_GIB), GAME_DIR)
    for g in GENERALS:
        print(f"== {g.index} {g.key} ({g.template})")
        for c in candidates(chaos, g):
            more = copies(chaos, c["template"])
            print(f"  {c['template']:40} {c['name']!r:40} air={c['air']} ground={c['ground']} dmg={c['damage_type']}"
                  f" am={c['anti_missile'] or '-'} det={c['detector']}" + (" copies=" + ",".join(more) if more else ""))


if __name__ == "__main__":
    sys.exit(main())
