"""Unit Wiki: the Full details part of every Unit Lookup card, the Ranges explained examples and the Excel sheet of
every unit (docs/superpowers/specs/2026-12-09-unit-wiki-design.md).

Every number is read from the INI field the engine reads, through the shared Chaos reader in tools.cameo_names
(inheritance as there), for the object as built (a build stub's first variation): no upgrades, veterancy or
General's Powers. What each range does in a match was checked in the released game source (GeneralsMD / Core), see
docs/superpowers/plans/2026-12-09-unit-wiki.md. Something the build relies on that Chaos changes stops it with
WikiMismatch.
"""
import re

from tools import cameo_names as cn
from tools import unit_lookup as ul


class WikiMismatch(ValueError):
    """Chaos holds something the wiki has no rule for: decide one rather than show a guess."""


SLOT_NAMES = {"PRIMARY": "Primary", "SECONDARY": "Secondary", "TERTIARY": "Tertiary"}
# damage types of weapons that do no harm (cameo_names.NO_HARM, and every SUBDUAL_*): the page's word for each
NO_HARM_LABELS = {"STATUS": "Status", "HAZARD_CLEANUP": "Cleanup", "HEALING": "Healing", "DEPLOY": "Deploy",
                  "DISARM": "Disarm", "SURRENDER": "Surrender", "HACK": "Hack"}
SUBDUAL_LABEL = "Disable"


def _round(x):
    return int(x + 0.5)


def _num(value):
    return cn._number(value)


_SCAN_REAL = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")


def _given(who, key, value):
    """A field's number as the engine reads it: the number its first word starts with (INI::scanReal is sscanf "%f",
    so Chaos's "AttackRange = 175.0." is 175), None when the field is absent (the caller uses the engine default);
    WikiMismatch when the word starts with no number (the game would stop loading)."""
    if value is None:
        return None
    m = _SCAN_REAL.match((value.split() or [""])[0])
    if not m:
        raise WikiMismatch(f"{who}: {key} = {value!r} is no number")
    return float(m.group(0))


def _wnum(chaos, weapon, key):
    """_given of a Weapon field (the last line wins, cn._weapon)."""
    return _given(weapon, key, cn._weapon(chaos, weapon, key))


def _weapon_known(chaos, who, weapon):
    """WikiMismatch for a weapon name (not NONE) the INI has no Weapon block for: a misspelled weapon would otherwise
    look like no weapon at all."""
    if weapon and weapon.upper() != "NONE" and weapon.lower() not in chaos.ini["Weapon"]:
        raise WikiMismatch(f"{who}: weapon {weapon} is not in the INI")


# ---------------------------------------------------------------- ranges

def _detector(chaos, o):
    """(range, later) of the first StealthDetectorUpdate that can reveal a unit (cn._sees_units: not the mine-only
    ones of dozers and workers), or None. Range: its DetectionRange when above 0, else the object's VisionRange
    (StealthDetectorUpdate.cpp). Later: it starts disabled (InitiallyDisabled), so an upgrade turns it on."""
    for f in (dict(m) for m in cn.modules(chaos, o, "StealthDetectorUpdate")):
        if not cn._sees_units(f):
            continue
        reach = _given(o, "DetectionRange", f.get("DetectionRange")) or 0.0
        if reach <= 0:
            reach = _given(o, "VisionRange", cn._first(chaos.ini["Object"], o, "VisionRange")) or 0.0
        return _round(reach), cn._yes(f, "InitiallyDisabled", False)
    return None


# KindOf words of the auras' filters (AutoHealBehavior KindOf / ForbiddenKindOf, PointDefenseLaserUpdate
# PrimaryTargetTypes / SecondaryTargetTypes); a kind with no word stops the build (WikiMismatch)
KIND_WORDS = {"INFANTRY": "infantry", "VEHICLE": "vehicles", "AIRCRAFT": "aircraft", "STRUCTURE": "buildings",
              "PRODUCED_AT_HELIPAD": "units built at a helipad", "BOAT": "boats",
              "BALLISTIC_MISSILE": "missiles", "SMALL_MISSILE": "missiles"}


def _kind_words(chaos_obj, text):
    words = []
    for k in (text or "").upper().split():
        if k not in KIND_WORDS:
            raise WikiMismatch(f"{chaos_obj}: kind {k} in an aura has no word in tools/unit_wiki.py KIND_WORDS")
        if KIND_WORDS[k] not in words:
            words.append(KIND_WORDS[k])
    return words


def _radius(x):
    """An aura radius as shown: whole, or as given under 1 (Chaos's Sky Crane heals at 0.01: only what sits on it)."""
    return _round(x) if x >= 1 else float(f"{x:g}")


def _auras(chaos, o):
    """The radii around the object that change a fight, in module order:
    ["heal", radius, HP a second, later, who] for an AutoHealBehavior with a Radius above 0: every HealingDelay (whole
    logic frames, at least one) it heals friendly units in the radius (PartitionFilterRelationship ALLOW_ALLIES) that
    are any of its KindOf and none of its ForbiddenKindOf ("who": "infantry", "vehicles, not aircraft"; "units" without
    a KindOf), AutoHealBehavior.cpp update(); Radius 0 only heals itself; later = not StartsActive, an upgrade turns it
    on. ["propaganda", radius, heal percent a second] for a PropagandaTowerBehavior (friendly units within, not
    buildings, get the Enthusiastic weapon bonus and heal). ["pointdefense", range, what] for a
    PointDefenseLaserUpdate: the range of its WeaponTemplate (its ScanRange is only how far it looks), fired at enemies
    of its PrimaryTargetTypes / SecondaryTargetTypes ("missiles", "aircraft, boats")."""
    out = []
    for f in (dict(m) for m in cn.modules(chaos, o, "AutoHealBehavior")):
        radius = _given(o, "Radius", f.get("Radius")) or 0.0
        if radius > 0:
            frames = max(1, cn._frames(_num(f.get("HealingDelay")) or 0.0))
            per_second = (_num(f.get("HealingAmount")) or 0.0) * cn.LOGIC_FPS / frames
            per_second = _round(per_second) if per_second >= 10 else round(per_second, 1)
            who = ", ".join(_kind_words(o, f.get("KindOf")) or ["units"])
            never = _kind_words(o, f.get("ForbiddenKindOf"))
            if never:
                who += ", not " + " or ".join(never)
            out.append(["heal", _radius(radius), int(per_second) if per_second == int(per_second) else per_second,
                        not cn._yes(f, "StartsActive", False), who])
    for f in (dict(m) for m in cn.modules(chaos, o, "PropagandaTowerBehavior")):
        pct = _num((f.get("HealPercentEachSecond") or "").replace("%", " "))
        out.append(["propaganda", _round(_given(o, "Radius", f.get("Radius")) or 1.0), pct or 0.0])
    for f in (dict(m) for m in cn.modules(chaos, o, "PointDefenseLaserUpdate")):
        weapon = (f.get("WeaponTemplate") or "").split()[:1]
        if weapon:
            _weapon_known(chaos, o, weapon[0])
        reach = _wnum(chaos, weapon[0], "AttackRange") if weapon else None
        what = _kind_words(o, " ".join(f.get(k) or "" for k in ("PrimaryTargetTypes", "SecondaryTargetTypes")))
        if reach:
            out.append(["pointdefense", _round(reach), ", ".join(what) or "nothing"])
    return out


def _variations(chaos, obj):
    """The objects the factory may make for obj: its BuildVariations (it picks one at random), else [obj]."""
    variations = (cn._first(chaos.ini["Object"], obj, "BuildVariations") or "").split()
    for v in variations:
        if v.lower() not in chaos.ini["Object"]:
            raise WikiMismatch(f"{obj}: its build variation {v} is not in the INI")
    return variations or [obj]


def _shared(each):
    """The keys every dict in each gives the same value, plus "vary": the number of variations when some differ."""
    out = {k: v for k, v in each[0].items() if all(e.get(k, object()) == v for e in each)}
    if any(e != each[0] for e in each):
        out["vary"] = len(each)
    return out


def ranges(chaos, obj):
    """{"sight": VisionRange (engine default 0), "reveal": ShroudClearingRange (default -1: the VisionRange,
    Object.cpp Object::Object), "all": ShroudRevealToAllRange when above 0, "detect" (+ "detect_later": True) when a
    stealth detector can reveal units, "auras" when it has any (_auras)} of the object as built, rounded; {} for a
    missing object. A build stub whose variations differ (Chaos's Black Market Tank: one of many tanks at random) keeps
    only what they all share, with "vary": how many there are."""
    OB = chaos.ini["Object"]
    if (obj or "").lower() not in OB:
        return {}
    return _shared([_ranges(chaos, v) for v in _variations(chaos, obj)])


def _ranges(chaos, o):
    OB = chaos.ini["Object"]
    read = lambda key: _given(o, key, cn._first(OB, o, key))
    sight = read("VisionRange") or 0.0
    reveal = read("ShroudClearingRange")
    if reveal is None or reveal == -1:
        reveal = sight
    out = {"sight": max(0, _round(sight)), "reveal": max(0, _round(reveal))}
    if (read("ShroudRevealToAllRange") or 0) > 0:
        out["all"] = _round(read("ShroudRevealToAllRange"))
    detect = _detector(chaos, o)
    if detect:
        out["detect"] = detect[0]
        if detect[1]:
            out["detect_later"] = True
    auras = _auras(chaos, o)
    if auras:
        out["auras"] = auras
    return out


def _game_file(chaos, path):
    """A file's bytes as the game finds it: from the first archive that has the path, Chaos's archives (all of them:
    Chaos keeps its Default AIData.ini in !Shw_scripts.gib, not !Shw_ini.gib) before the game's; None when none has it."""
    archives = getattr(chaos, "_game_archives", None)
    if archives is None:
        archives = chaos._game_archives = cn._archives(chaos._dirs[:2])
    for arc, entries in archives:
        if path.lower() in entries:
            return cn.bigfile.read_file(arc, entries[path.lower()])
    return None


def guard_factor(chaos):
    """GuardOuterModifierHuman of AIData as the game reads it: Data\\INI\\Default\\AIData.ini, then
    Data\\INI\\AIData.ini over it (GameEngine.cpp loads both, the later wins), each from the first archive that has it
    (_game_file): a human player's idle unit looks for targets out to VisionRange times this (AI.cpp
    getAdjustedVisionRangeForObject). WikiMismatch when neither file sets it."""
    for path in ("Data\\INI\\AIData.ini", "Data\\INI\\Default\\AIData.ini"):
        data = _game_file(chaos, path)
        if data is None:
            continue
        for line in data.decode("latin-1").splitlines():
            code = re.split(r";|//", line, maxsplit=1)[0]
            if "=" in code and code.split("=", 1)[0].strip().lower() == "guardoutermodifierhuman":
                got = _num(code.split("=", 1)[1])
                if got:
                    return got
    raise WikiMismatch("AIData.ini sets no GuardOuterModifierHuman")


# AutoAcquireEnemiesWhenIdle's words in bit order (AIUpdate.h TheAutoAcquireEnemiesNames, AutoAcquireStates)
IDLE_FLAGS = ("YES", "STEALTHED", "NO", "NOTWHILEATTACKING", "ATTACK_BUILDINGS")
_AI_MODULE = re.compile(r"^\s*Behavior\s*=\s*\w*AIUpdate(?:Interface)?(?:\s|$)", re.I)


def _idle_values(lines):
    """The AutoAcquireEnemiesWhenIdle values of the AI modules (AIUpdateInterface, JetAIUpdate, ...) in lines, in
    order, nested blocks (Turret ... End) skipped over; None without an AI module."""
    out, inside, depth = None, False, 0
    for line in lines:
        s = line.strip()
        if not inside:
            if _AI_MODULE.match(line):
                inside, depth, out = True, 0, out or []
        elif s.lower() == "end":
            inside, depth = depth > 0, max(0, depth - 1)
        elif s and "=" not in s:
            depth += 1
        elif depth == 0 and s.split("=", 1)[0].strip().lower() == "autoacquireenemieswhenidle":
            out.append(s.split("=", 1)[1])
    return out


def _idle_bits(o, values):
    """The AutoAcquireStates bits of the values, as INI::parseBitString32 reads each line: NONE clears; plain words
    start from 0; +WORD / -WORD set or clear one bit of what is there. Engine default 0 (AIUpdateModuleData)."""
    bits = 0
    for value in values:
        plain = False
        for word in value.upper().split():
            if word == "NONE":
                bits = 0
                break
            name = word[1:] if word[0] in "+-" else word
            if name not in IDLE_FLAGS:
                raise WikiMismatch(f"{o}: AutoAcquireEnemiesWhenIdle {word} is no flag the engine knows")
            bit = 1 << IDLE_FLAGS.index(name)
            if word[0] == "-":
                bits &= ~bit
            elif word[0] == "+":
                bits |= bit
            else:
                bits = (bits if plain else 0) | bit
                plain = True
    return bits


def idle_attack(chaos, obj):
    """{"idle": it attacks enemies on its own when idle, "stealthed": also while stealthed} from its AI module's
    AutoAcquireEnemiesWhenIdle (its own or its parent's): AIUpdate.cpp getNextMoodTarget returns no target for an
    idle unit without YES (AAS_Idle; the field's default is 0), nor for a stealthed one without STEALTHED (unless it
    sits in a building). None without an AI module, a missing object, or a build stub whose variations differ."""
    if (obj or "").lower() not in chaos.ini["Object"]:
        return None
    each = []
    for o in _variations(chaos, obj):
        values = cn._own_or_parent(chaos, o, _idle_values)
        if values is None:
            each.append(None)
            continue
        bits = _idle_bits(o, values)
        each.append({"idle": bool(bits & 1), "stealthed": bool(bits & 2)})
    return each[0] if all(e == each[0] for e in each) else None


# ---------------------------------------------------------------- weapons

def type_label(kind, harm):
    """The page's word for a weapon's damage type: the card's LABELS for a weapon that does harm, NO_HARM_LABELS (or
    "Disable" for SUBDUAL_*) for one that does not; WikiMismatch for a type with no word."""
    if harm and kind in ul.LABELS:
        return ul.LABELS[kind]
    if not harm and kind in NO_HARM_LABELS:
        return NO_HARM_LABELS[kind]
    if not harm and kind.startswith("SUBDUAL_"):
        return SUBDUAL_LABEL
    if kind in ul.LABELS:
        return ul.LABELS[kind]
    raise WikiMismatch(f"damage type {kind} has no word in tools/unit_lookup.py LABELS or tools/unit_wiki.py")


def _weapon_row(chaos, slot, weapon, ordered):
    """[slot, tag, range, min, damage, per second, type, splash, on order] of one weapon. Splash: its
    PrimaryDamageRadius, or [that, SecondaryDamageRadius, SecondaryDamage as text] when the secondary radius is wider:
    the outer ring (Weapon.cpp dealDamageInternal searches the larger radius; a victim outside the primary one takes
    the secondary damage)."""
    air, ground = cn.hits(chaos, weapon)
    harm = air or ground
    reach = _wnum(chaos, weapon, "AttackRange")
    if reach is not None and reach >= cn.ANYWHERE:
        reach = -1
    elif reach is not None:
        reach = _round(reach)
    low = _round(_wnum(chaos, weapon, "MinimumAttackRange") or 0.0)
    inner, outer = (_wnum(chaos, weapon, k) or 0.0 for k in ("PrimaryDamageRadius", "SecondaryDamageRadius"))
    splash = _round(inner)
    if outer > inner:       # Weapon.cpp: hits within the wider radius, SecondaryDamage outside the primary one
        splash = [splash, _round(outer), cn._shot(_wnum(chaos, weapon, "SecondaryDamage") or 0.0)]
    info = cn.weapon_info(chaos, weapon, True) if harm and reach != -1 else None
    shot, per_second = (info.shot, info.per_second or "") if info and info.kind == "attack" else ("", "")
    tag = "Ground + Air" if air and ground else "Air" if air else "Ground" if ground else ""
    return [SLOT_NAMES[slot], tag, reach, low, shot, per_second, type_label(cn.damage_kind(chaos, weapon), harm),
            splash, ordered]


NOTHING_DAMAGE = 0.01     # a harmful weapon doing less than this a shot and carrying nothing does nothing in a match


def does_nothing(chaos, weapon):
    """Whether a weapon of a harmful damage type (not STATUS, HEALING, ...) does nothing: under NOTHING_DAMAGE
    primary + secondary damage and no shot that carries anything (FireOCL, ProjectileDetonationOCL /
    ProjectileDetonationWeapon, a ProjectileObject). Chaos's DummyWeapon (an empty block), E100DummyWeapon (0 damage
    at 250) and the Angry Mob holder's harmless 0.001 weapon; not its 0-damage Scud Storm whose missile does the harm."""
    kind = cn.damage_kind(chaos, weapon)
    if kind in cn.NO_HARM or kind.startswith("SUBDUAL_"):
        return False
    damage = sum(_num(cn._weapon(chaos, weapon, k)) or 0.0 for k in ("PrimaryDamage", "SecondaryDamage"))
    carries = [(cn._weapon(chaos, weapon, k) or "").split()[:1]
               for k in ("FireOCL", "ProjectileDetonationOCL", "ProjectileDetonationWeapon", "ProjectileObject")]
    return damage < NOTHING_DAMAGE and not any(c and c[0].upper() != "NONE" for c in carries)


def _set_rows(chaos, o, by):
    """The rows of the weapon set object o is built with (cn.now_set), see _rows_of."""
    return _rows_of(chaos, cn.now_set(chaos, o), by, o)


def _set_for(sets, flag):
    """The weapon set a rider's weapon set flag picks, like cn.now_set: the set with just that condition, else the
    set with none, else the first; None without sets."""
    for want in ((frozenset({flag}),) if flag else ()) + (frozenset(),):
        for s in sets:
            if s.conditions == want:
                return s
    return sets[0] if sets else None


def _start_sets(chaos, o):
    """The weapon sets object o may be built with: [cn.now_set], or for a rider unit whose InitialPayload is a random
    build stub (Chaos's Fundamentalist: FundamentalistDummyVarriator, one of three riders) the set of each rider it
    may get, in the stub's order. ThingFactory::newObject makes one of the stub's BuildVariations at random and
    RiderChangeContain sets that rider's weapon set flag."""
    for name, f in cn.contains(chaos, o):
        payload = (f.get("InitialPayload") or "").split()[:1]
        if name.lower() != "riderchangecontain" or not payload:
            continue
        riders = _variations(chaos, payload[0])
        if len(riders) < 2:
            break
        flags = {}
        for k, v in f.items():
            w = v.split()
            if re.fullmatch(r"Rider\d+", k, re.I) and len(w) >= 3:
                flags.setdefault(w[0].lower(), w[2].upper())
        sets = cn.weapon_sets(chaos, o)
        return [_set_for(sets, flags.get(r.lower())) for r in riders]
    return [cn.now_set(chaos, o)]


def _rows_of(chaos, s, by, who):
    """The rows of weapon set s in slot order, also those fired only on order, but not one that does nothing
    (does_nothing) nor one that can aim at nothing (cn._can_aim: Chaos's hold-fire button dummies); each row ends with
    `by`. A weapon the INI does not have stops the build (_weapon_known; `who`: the object, for the message)."""
    rows = []
    for slot in cn.SLOTS:
        if s and slot in s.weapons:
            weapon, ordered = s.weapons[slot], False
        elif s and slot in (s.ordered or {}):
            weapon, ordered = s.ordered[slot], True
        else:
            continue
        _weapon_known(chaos, who, weapon)
        if cn._can_aim(chaos, weapon) and not does_nothing(chaos, weapon):
            rows.append(_weapon_row(chaos, slot, weapon, ordered) + [by])
    return rows


def weapons(chaos, obj):
    """The weapons the object fights with as built, each [slot name, "Ground" / "Air" / "Ground + Air" / "" (no harm),
    range (-1 = anywhere, None = none given), minimum range, damage per shot, per second ("" when the card's rules give
    none: a stand-in, a suicide blast, a jet that flies home), damage type word, splash radius (its
    PrimaryDamageRadius), on order, who fires it ("" the object itself)]: its own set's (_set_rows), then its built-in
    turret's (who: "Turret"; Chaos's Avenger anti-air, the E-100's flak platform), then its crew's, the units its
    SpawnBehavior keeps replacing (cn._crew: Stinger Sites, an Angry Mob's members; who: the member's name and head
    count, same-named members with the same guns as one; only guns that do harm). A build stub whose variations' weapons differ shows none
    (the factory picks one at random). A unit that starts with one of several riders' weapon sets at random
    (_start_sets: Chaos's Fundamentalist) shows each set's rows, each with an 11th item [pick, picks]: "random pick 1
    of 3"."""
    if (obj or "").lower() not in chaos.ini["Object"]:
        return []
    each = [_weapons(chaos, v) for v in _variations(chaos, obj)]
    return each[0] if all(e == each[0] for e in each) else []


def _weapons(chaos, o):
    each = []                                     # the distinct sets it may start with (_start_sets), in order
    for got in (_rows_of(chaos, x, "", o) for x in _start_sets(chaos, o)):
        if got not in each:
            each.append(got)
    rows = each[0] if len(each) == 1 else [r + [[k, len(each)]] for k, got in enumerate(each, 1) for r in got]
    turret = cn._turret(chaos, o)
    if turret:
        rows += _set_rows(chaos, turret, "Turret")
    crews = {}
    for member, n in cn._crew(chaos, o).items():
        got = [r for r in _set_rows(chaos, member, "") if r[1]]     # harmful guns only: Chaos's Gazer keeps a power
        if got:                                                    # dummy (named Tank Trap) with a Status weapon
            key = (cn._object_name(chaos, member) or "Crew", repr(got))
            crews[key] = (crews.get(key, (0, got))[0] + n, got)
    for (name, _key), (n, got) in crews.items():
        rows += [r[:-1] + [f"{name} \u00d7{n}" if n > 1 else name] for r in got]
    return rows


# ---------------------------------------------------------------- range notes

def _fmt(x):
    return str(int(x)) if x == int(x) else f"{x:g}"


def _own(rows):
    """The rows of weapons the object fires itself (not its turret's or crew's, who look with their own sight)."""
    return [r for r in rows if len(r) < 10 or not r[9]]


def _targets(r):
    return r[1].split(" + ")


def _minimum_notes(rows, every):
    """The minimum range lines: one for the whole unit when every weapon that does harm (`every`) has a minimum range
    (an enemy closer than the smallest is safe from it), else one per weapon of its own that fires on its own and has
    one, naming the weapon and, per target it hits (Ground, Air), whether such an enemy that close is safe: only when
    every weapon that could hit it has a minimum range (the smallest counts)."""
    lows = [r for r in rows if r[1] and r[3] and not r[8]]
    if not lows:
        return []
    if all(r[3] for r in every):
        return [f"Can't hit anything closer than {min(r[3] for r in every)}: an enemy that gets that close is safe "
                f"from it."]
    out = []
    for r in lows:
        safe, hit = [], []
        for t in _targets(r):
            n = min(x[3] for x in every if t in _targets(x))
            if n:
                safe.append(f"{t.lower()} units {'that close' if n == r[3] else f'closer than {n}'} are safe from it")
            else:
                hit.append(t.lower())
        parts = safe + ([f"{' and '.join(hit)} units are not (its other weapons hit them)"] if hit and safe else
                        [f"{' and '.join(hit)} units that close are still hit by its other weapons"] if hit else [])
        out.append(f"Its {r[0]} weapon can't hit closer than {r[3]}: " + "; ".join(parts) + ".")
    return out


WAITS = "Doesn't attack on its own, even when an enemy is in range: it waits for your orders."
HIDDEN_WAITS = "While stealthed it doesn't attack on its own."


def range_notes(rng, rows, factor, idle=True, hides=False):
    """Plain lines made from the numbers (the page's "range notes"): what the weapon range, minimum range, sight,
    reveal, stealth detection and shown-to-all range mean for this unit. Its range is the longest of its own weapons
    (_own) that do harm and fire on their own (longest). `idle`: whether it attacks on its own when idle
    (idle_attack; None: no AI module, nothing said); `hides`: it can stealth and then doesn't."""
    every = [r for r in rows if r[1]]             # every weapon that does harm: its own, turret's, crew's, on order
    rows = _own(rows)
    reach = longest(rows)
    sight, reveal = rng.get("sight", 0), rng.get("reveal", 0)
    notes = []
    if reach:
        # you can only click an enemy unit you see; a spot on the ground is a Ground target any time (CommandXlat.cpp
        # canAnyForceAttack, WeaponSet.cpp: a position is WEAPON_ANTI_GROUND), so its ground guns fire that far
        ground = longest([r for r in rows if "Ground" in _targets(r)])
        spot = f" You can still order it to fire at a spot on the ground out to {ground}." if ground > reveal else ""
        if reveal <= 0:
            notes.append("Reveals nothing itself: to target an enemy unit, another unit or a scan must reveal it."
                         + spot)
        elif reach > reveal:
            notes.append(f"Shoots farther than it reveals ({reach} vs {reveal}): to target an enemy unit past "
                         f"{reveal}, another unit or a scan must reveal it." + spot)
        auto = _round(sight * factor)
        if idle is False:
            notes.append(WAITS)
        elif idle is None:
            pass
        elif sight <= 0:
            notes.append("Never picks targets on its own (sight 0): order it to attack.")
        elif auto < reach:
            notes.append(f"On its own it picks targets out to about {auto} (sight {sight} × {_fmt(factor)}); "
                         f"order it to attack farther ones.")
        if idle and hides:
            notes.append(HIDDEN_WAITS)
        if reveal >= reach + 100:
            notes.append(f"Reveals farther than it shoots ({reveal} vs {reach}): it can spot for longer-range units.")
    notes += _minimum_notes(rows, every)
    if rng.get("detect"):
        notes.append(f"Detects stealth units within {rng['detect']}"
                     + (" (after an upgrade)." if rng.get("detect_later") else "."))
    if rng.get("all"):
        notes.append(f"Enemies see the area within {rng['all']} around it.")
    return notes


# ---------------------------------------------------------------- armor

def armor_varies(chaos, obj):
    """Whether a build stub's variations wear different armor (Chaos's Black Market Tank: 17 tables over 43 tanks),
    so the wiki shows no armor table for it."""
    tables = [ul.armor_table(chaos, v) for v in _variations(chaos, obj)]
    return any(t != tables[0] for t in tables)


def armor_rows(table, dealt, crushable):
    """[[word, percent]] of every damage type some playable unit or defense deals (`dealt`; CRUSH only when the unit
    can be run over), highest percent first, then by word: the full table behind the card's armor chips."""
    kinds = set(dealt) - {"CRUSH"}
    if crushable:
        kinds.add("CRUSH")
    rows = [[ul.label(k), _round(ul.coefficient(table, k) * 100)] for k in kinds]
    return sorted(rows, key=lambda r: (-r[1], r[0]))


# ---------------------------------------------------------------- production and body

# buttons every unit or building has that say nothing about it (moving, guarding, selling, unloading)
GENERIC_COMMANDS = frozenset({"STOP", "GUARD", "GUARD_WITHOUT_PURSUIT", "GUARD_FLYING_UNITS_ONLY", "ATTACK_MOVE",
                              "SELL", "EXIT_CONTAINER", "EVACUATE", "SET_RALLY_POINT", "SELECT_ALL_UNITS_OF_TYPE",
                              "WAYPOINTS", "PLACE_BEACON", "SCATTER", "CANCEL_UNIT_BUILD", "CANCEL_UPGRADE",
                              "DOZER_CONSTRUCT_CANCEL", "CANCEL_DOZER_CONSTRUCT"})


def _button_name(chaos, d):
    return cn._clean(chaos.strings.get(cn._label(chaos, d).lower(), ""))


def buttons(chaos, obj):
    """{"builds": [object], "upgrades": [[name, cost, image]], "abilities": [[name, image]]} of the buttons in the
    object's command
    sets (every CommandSet field, its own or its parent's; a build stub without any: the buttons all its variations'
    sets share, the factory picks one at random), each once, in button order: the objects its shown build buttons make (Unit Lookup's rule: a name and a picture), the
    upgrades it researches (PLAYER_UPGRADE / OBJECT_UPGRADE with a name; cost = the Upgrade's BuildCost; one with
    neither cost nor BuildTime is a button trick, Chaos's build-list scroll and taunt buttons, left out) and every
    other named button but the ones all units have (GENERIC_COMMANDS). `image`: the button's ButtonImage (its first
    word, "" when it has none), for the picture beside its name on the page."""
    out = {"builds": [], "upgrades": [], "abilities": []}
    if (obj or "").lower() not in chaos.ini["Object"]:
        return out
    sets = ul._command_sets(chaos, obj)
    if not sets:                                   # a build stub: the buttons all its variations share
        each = [_buttons(chaos, ul._command_sets(chaos, v)) for v in _variations(chaos, obj)]
        return {k: [x for x in each[0][k] if all(x in e[k] for e in each)] for k in out}
    return _buttons(chaos, sets)


def _buttons(chaos, sets):
    OB, CB, CS = chaos.ini["Object"], chaos.ini["CommandButton"], chaos.ini["CommandSet"]
    out = {"builds": [], "upgrades": [], "abilities": []}
    for set_name in sets:
        for _slot, button in cn._fields((CS.get(set_name.lower()) or {"lines": []})["lines"]):
            b = CB.get(button.split()[0].lower()) if button.split() else None
            if not b:
                continue
            d = dict(cn._fields(b["lines"]))
            command = d.get("Command")
            if command in cn.BUILD:
                made = OB.get(((d.get("Object") or "").split() or [""])[0].lower())
                if made and ul._shown(chaos, d) and made["name"] not in out["builds"]:
                    out["builds"].append(made["name"])
                continue
            name = _button_name(chaos, d)
            if not name or command in GENERIC_COMMANDS:
                continue
            image = ((d.get("ButtonImage") or "").split() or [""])[0]
            if command in cn.UPGRADES:
                cost = int(_num(cn._first(chaos.ini["Upgrade"], d.get("Upgrade"), "BuildCost")) or 0)
                time = _num(cn._first(chaos.ini["Upgrade"], d.get("Upgrade"), "BuildTime")) or 0
                if not cost and not time:          # a button trick (Chaos's build-list scroll, taunts), no research
                    continue
                if all(u[:2] != [name, cost] for u in out["upgrades"]):
                    out["upgrades"].append([name, cost, image])
            elif all(a[0] != name for a in out["abilities"]):
                out["abilities"].append([name, image])
    return out


def body(chaos, obj, top_crusher):
    """{"speed": its normal locomotor's Speed or None, "crusher": CrusherLevel (default 0), "crushable":
    CrushableLevel (default 255), "crushed": something the generals build can run it over (ul.crushable), "stealth":
    cn.stealth_levels as a list or None, "seats": cn.capacity} of the object as built. The engine crushes when the
    crusher's level is above the other's crushable level (Object.cpp). A build stub whose variations differ: None
    where they do."""
    each = [_body(chaos, v, top_crusher) for v in _variations(chaos, obj)]
    out = {k: v if all(e[k] == v for e in each) else None for k, v in each[0].items()}
    stealth = cn.stealth_levels(chaos, obj)
    return dict(out, stealth=list(stealth) if stealth else None, seats=cn.capacity(chaos, obj))


def _body(chaos, o, top_crusher):
    OB = chaos.ini["Object"]
    loco = cn._own_or_parent(chaos, o, cn._normal_locomotor)
    speed = _num(cn._first(chaos.ini["Locomotor"], loco, "Speed")) if loco else None
    crusher, crushable = (_num(cn._first(OB, o, k)) for k in ("CrusherLevel", "CrushableLevel"))
    return {"speed": None if speed is None else _round(speed), "crusher": int(crusher or 0),
            "crushable": 255 if crushable is None else int(crushable), "crushed": ul.crushable(chaos, o, top_crusher)}


# ---------------------------------------------------------------- the card's wiki part and the page's examples

def _link(chaos, obj, index):
    """A card's index for an object that has one, else the object's own name as the game shows it, else None."""
    b = chaos.ini["Object"].get((obj or "").lower())
    if b and b["name"] in index:
        return index[b["name"]]
    return cn._object_name(chaos, obj) or None


def needs_links(chaos, obj, index):
    """ul.needs with each Object alternative as its card's index where it has a card (a name otherwise; a name Chaos
    does not give is left out), Science lines as the science's name."""
    reqs = []
    for key, names in cn._own_or_parent(chaos, obj, ul._prerequisites) or []:
        if key == "Object":
            shown = [x for x in (_link(chaos, o, index) for o in names) if x is not None]
        elif key == "Science":
            shown = [n for n in (cn._clean(chaos.strings.get(
                (cn._first(chaos.ini["Science"], s, "DisplayName") or "").lower(), "")) for s in names) if n]
        else:
            continue
        if shown:
            reqs.append(shown)
    return reqs


def card_wiki(chaos, obj, index, builders, armor, guard, top_crusher, seen=None, pic=None):
    """The wiki part of one card, compact for the page: "r" ranges (s sight, v reveal, a shown to all, d detect, dl
    detect after an upgrade, au auras; zero / missing ones left out), "n" range notes, "w" weapons rows, "a" the
    armor rows' index (`armor`: the index of armor_rows in the page's shared list), "p" production (t build time in
    seconds, pw power, at built at, nd needs, bd builds, up upgrades [name, cost, picture], ab abilities [name,
    picture]; card links are card indexes; picture = `pic`(the button's ButtonImage), None without `pic` or a picture),
    "b" body (sp speed, cr crusher level, cb crushable level, cd can be run over, st stealth, se seats).
    `builders`: the objects whose buttons build it (every general); `seen`: the object whose sight and reveal count,
    when not obj (a mob holder's members: ul.shot_at; the holder itself sees and reveals nothing, and is never hit or
    run over: the body is theirs too, the seats the holder's). "r" "x": a build stub's number of variations when they
    differ (what they don't share is left out)."""
    OB = chaos.ini["Object"]
    rng, rows = ranges(chaos, seen or obj), weapons(chaos, obj)
    r = {k: rng[n] for k, n in (("s", "sight"), ("v", "reveal"), ("a", "all"), ("d", "detect"), ("dl", "detect_later"),
                                ("au", "auras"), ("x", "vary")) if rng.get(n)}
    variations = _variations(chaos, obj)
    if len(variations) > 1 and any(_weapons(chaos, v) != _weapons(chaos, variations[0]) for v in variations):
        r["x"] = len(variations)                   # their weapons differ: none are shown
    at = []
    for b in builders:
        x = _link(chaos, b, index)
        if x is not None and x not in at:
            at.append(x)
    own = buttons(chaos, obj)
    look = pic or (lambda image: None)
    time, power = (_num(cn._first(OB, obj, k)) for k in ("BuildTime", "EnergyProduction"))
    p = {"t": time or 0, "pw": int(power or 0), "at": at, "nd": needs_links(chaos, obj, index),
         "bd": [index[o] for o in own["builds"] if o in index],
         "up": [[n, cost, look(image)] for n, cost, image in own["upgrades"]],
         "ab": [[n, look(image)] for n, image in own["abilities"]]}
    bd = body(chaos, seen or obj, top_crusher)
    if seen and seen != obj:
        bd["seats"] = cn.capacity(chaos, obj)
    b = {"sp": bd["speed"], "cr": bd["crusher"], "cb": bd["crushable"], "cd": bd["crushed"], "st": bd["stealth"],
         "se": bd["seats"]}
    idle = idle_attack(chaos, seen or obj)
    hides = bool(idle and not idle["stealthed"] and bd["stealth"] and bd["stealth"][1] != "off")
    notes = range_notes(rng, rows, guard, None if idle is None else idle["idle"], hides)
    return {"r": r, "n": notes, "w": rows, "a": armor, "p": p, "b": b}


def longest(rows):
    """The longest range among weapons rows that do harm and fire on their own (not only on order, like the
    Patriot's assist missile; not anywhere), 0 without one."""
    return max((r[2] for r in rows if r[1] and r[2] and r[2] > 0 and not r[8]), default=0)


MAP_WIDE = 2000       # a weapon range from here up is a map-wide one (Chaos's 9001 and 99999): no example of range


def examples(cards, n=3):
    """Ranges explained's real examples: {"range", "sight", "reveal": [[card index, value]]}, the n highest, one card
    per name (the same unit under several generals counts once), ties by name; map-wide weapons (MAP_WIDE) left
    out of "range"."""
    pick = {"range": lambda w: longest(w["w"]) if longest(w["w"]) < MAP_WIDE else 0, "sight": lambda w: w["r"].get("s", 0),
            "reveal": lambda w: w["r"].get("v", 0)}
    out = {}
    for key, value in pick.items():
        ranked = sorted(((value(c["wiki"]), c["name"], i) for i, c in enumerate(cards)), key=lambda x: (-x[0], x[1]))
        got, seen = [], set()
        for v, name, i in ranked:
            if v > 0 and name not in seen and len(got) < n:
                seen.add(name)
                got.append([i, v])
        out[key] = got
    return out


# ---------------------------------------------------------------- the Excel sheet

SHEET_SLOTS = ("Primary", "Secondary", "Tertiary")
SHEET_WEAPON = ("range", "min range", "damage", "per second", "type", "ground/air", "splash", "outer splash")


def _splash(r):
    """(splash radius or None, outer ring text "25: 50 dmg" or None) of a weapons row (_weapon_row's splash)."""
    s = r[7]
    if isinstance(s, list):
        return s[0] or None, f"{s[1]}: {s[2]} dmg"
    return s or None, None


def _number_or_text(text):
    """A page number text ("240", "5.5") as a number for sorting; "" or None as an empty cell."""
    if text in ("", None):
        return None
    try:
        x = float(text)
    except (TypeError, ValueError):
        return text
    return int(x) if x == int(x) else x


def _picked(r):
    """Whether a weapons row is one random pick's (weapons: an 11th item [pick, picks])."""
    return len(r) > 10


def _other_text(rows):
    """The "Other weapons" cell: the turret's and crew's rows and each random pick's as text, "Turret Primary: Air,
    range 370, damage 13, 75/s, Gattling; Random pick 1 of 3 Primary: ..."; None without any."""
    parts = []
    for r in rows:
        bits = [r[1]] if r[1] else []
        if r[2] is not None:
            bits.append("range " + ("anywhere" if r[2] == -1 else str(r[2])))
        if r[3]:
            bits.append(f"min range {r[3]}")
        if r[4]:
            bits.append(f"damage {r[4]}")
        if r[5]:
            bits.append(f"{r[5]}/s")
        bits.append(r[6])
        inner, outer = _splash(r)
        if inner:
            bits.append(f"splash {inner}")
        if outer:
            bits.append(f"outer splash {outer}")
        if r[8]:
            bits.append("on order only")
        who = f"Random pick {r[10][0]} of {r[10][1]}" if _picked(r) else r[9]
        parts.append(f"{who} {r[0]}: " + ", ".join(bits))
    return "; ".join(parts) or None


def sheet_rows(data):
    """(header, rows) of the Excel sheet: one row per card (see write_xlsx)."""
    words = list(dict.fromkeys(w for rows in data["armors"] for w, _pct in rows))
    order = {w: i for i, w in enumerate(ul.LABELS.values())}
    words.sort(key=lambda w: (order.get(w, len(order)), w))
    head = (["Name", "Build button", "Side", "Generals", "Kind", "Cost", "Build time (s)", "Power", "HP", "Speed",
             "Sight", "Reveals", "Detects stealth"]
            + [f"{slot} {k}" for slot in SHEET_SLOTS for k in SHEET_WEAPON] + ["Other weapons"]
            + [f"Armor {w} %" for w in words])
    out = []
    for c in data["cards"]:
        w, gens = c["wiki"], list(dict.fromkeys(g for g, _at in c["by"]))
        top = {("HP" if k == "HP each" else k): v for k, v in c["stats"]["top"]}
        row = [c["name"], c["alias"] or None,
               ", ".join(dict.fromkeys(data["generals"][g]["faction"] for g in gens)),
               ", ".join(data["generals"][g]["short"] for g in gens), c["kind"], c["cost"],
               _number_or_text(w["p"]["t"]), w["p"]["pw"], _number_or_text(top.get("HP")), w["b"].get("sp"),
               w["r"].get("s", None if w["r"].get("x") else 0), w["r"].get("v", None if w["r"].get("x") else 0),
               w["r"].get("d")]
        own = _own(w["w"])
        for slot in SHEET_SLOTS:               # a random rider's picks: only what they all share
            cells = [[r[2], r[3] or None, _number_or_text(r[4]), _number_or_text(r[5]), r[6], r[1] or None,
                      *_splash(r)] for r in own if r[0] == slot]
            row += [x if all(c[i] == x for c in cells) else None for i, x in enumerate(cells[0])] if cells \
                else [None] * len(SHEET_WEAPON)
        row.append(_other_text([r for r in w["w"] if r not in own or _picked(r)]))
        armor = dict(map(tuple, data["armors"][w["a"]]))
        row += [armor.get(x) for x in words]
        out.append(row)
    return head, out


def write_xlsx(data, path):
    """Write the Excel sheet of every card to path (openpyxl): a frozen header row and name column, filters on, one
    row per card: name, build button, side, generals, kind, cost, build time, power, HP, speed, sight, reveals,
    detects stealth (sight and reveals empty for a random build stub whose variations differ), then per weapon slot of
    its own its range / min range / damage / per second / type / ground-air / splash / outer splash ("25: 50 dmg",
    the SecondaryDamageRadius ring) (-1 range = anywhere; a random rider's
    picks: what they share), its turret's and crew's weapons and each random pick as text ("Other weapons"), then one column per damage type with the armor percent. Returns the
    number of card rows."""
    import openpyxl
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter
    head, rows = sheet_rows(data)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Units"
    ws.append(head)
    for row in rows:
        ws.append(row)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(head))}{len(rows) + 1}"
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["D"].width = 24
    wb.save(path)
    return len(rows)
