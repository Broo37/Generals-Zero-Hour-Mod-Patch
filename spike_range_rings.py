"""SPIKE (throwaway test, 2026-11-25): Chaos Range Rings test add-on.

Draws a ring on the ground around every defense the player can build, at the edge of its reach. Only the owner (and
allies) see it. Uses the engine's GLA fake-building marking: an object with KindOf FS_FAKE shows its ShadowTexture
as a ground decal of ShadowSizeX x ShadowSizeY to its owner (Drawable::friend_bindToObject). Buildings keep their
3D shadow (SHADOW_VOLUME ignores ShadowTexture). Solid ring = reach vs ground, dashed ring = reach vs air (when
different). Reach = weapon AttackRange + the building's bounding circle radius (range is measured edge to edge,
FROM_BOUNDINGSPHERE_2D in Weapon.cpp).

FS_FAKE also lets a GLA Saboteur destroy the building outright (SabotageFakeBuildingCrateCollide), so that behavior
is removed from every Saboteur.

No tests: this is a look-and-feel test. Output: dist\\!!ChaosRangeRingsTest.gib.
"""
import collections
import io
import math
import os
import re
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_cameo_names as b  # noqa: E402
from tools import bigfile
from tools.cameo_names import Chaos, _fields, _first, collect

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist", "!!ChaosRangeRingsTest.gib")
TEX = 512
EDGE = 250 / 256          # outer ring sits at this share of the half size (keeps it off the texture border)
MAX_RANGE = 2000          # superweapons have map-wide "ranges"; skip
MIN_RANGE = 20
GROUND = (110, 255, 110, 235)
AIR = (110, 200, 255, 235)
TOP = ("Object", "ObjectReskin", "ChildObject", "Weapon", "FXList", "ObjectCreationList", "ParticleSystem",
       "Locomotor", "Armor", "CommandSet", "CommandButton", "Upgrade", "SpecialPower", "Science", "DamageFX")
TOP_RE = re.compile(r"^(?:%s)\s+\S" % "|".join(TOP))


def num(x):
    m = re.match(r"-?\d+(?:\.\d+)?", x or "")
    return float(m.group()) if m else None


def weaponsets(c, obj, depth=0):
    OB = c.ini["Object"]
    o = OB.get(obj.lower())
    if not o:
        return []
    sets, cur = [], None
    for ln in o["lines"]:
        s = ln.strip()
        if re.match(r"^WeaponSet\b", s) and "=" not in s:
            cur = {"cond": "None", "w": {}}
            sets.append(cur)
            continue
        if cur is not None:
            if s.lower() == "end":
                cur = None
            elif "=" in s:
                k, v = [x.strip() for x in s.split("=", 1)]
                if k == "Conditions":
                    cur["cond"] = " ".join(v.split())
                elif k == "Weapon":
                    p = v.split()
                    if len(p) >= 2 and p[1].upper() != "NONE":
                        cur["w"][p[0].upper()] = p[1]
    if not sets and o["parent"] and depth < 5:
        return weaponsets(c, o["parent"], depth + 1)
    return sets


def reach(c, obj):
    """(ground range, air range) of the default WeaponSet, 0 where none."""
    W = c.ini["Weapon"]
    sets = weaponsets(c, obj)
    if not sets:
        return 0, 0
    default = next((s for s in sets if s["cond"].upper() == "NONE"), sets[0])
    ground = air = 0.0
    for w in default["w"].values():
        r = num(_first(W, w, "AttackRange")) or 0
        if r < MIN_RANGE or r > MAX_RANGE:
            continue
        if (_first(W, w, "AntiGround") or "Yes").lower().startswith("yes"):
            ground = max(ground, r)
        if any((_first(W, w, k) or "").lower().startswith("yes") for k in ("AntiAirborneVehicle", "AntiAirborneInfantry")):
            air = max(air, r)
    return ground, air


def bound_radius(c, obj):
    OB = c.ini["Object"]
    g = (_first(OB, obj, "Geometry") or "").upper()
    major = num(_first(OB, obj, "GeometryMajorRadius")) or 0
    minor = num(_first(OB, obj, "GeometryMinorRadius")) or 0
    return math.hypot(major, minor) if g == "BOX" else major


def ring_texture(ground_frac, air_frac):
    """RGBA ring picture: solid ring at ground_frac, dashed ring at air_frac (shares of the outer ring radius)."""
    ss = 4
    size = TEX * ss
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = size / 2
    width = 5 * ss

    def ring(frac, color, dashed):
        r = frac * EDGE * c
        box = (c - r, c - r, c + r, c + r)
        if not dashed:
            d.ellipse(box, outline=color, width=width)
            return
        for a in range(0, 360, 10):
            d.arc(box, a, a + 6, fill=color, width=width)

    if ground_frac:
        ring(ground_frac, GROUND, False)
    if air_frac:
        ring(air_frac, AIR, True)
    return img.resize((TEX, TEX), Image.LANCZOS)


def tga(img):
    buf = io.BytesIO()
    img.save(buf, format="TGA")
    return buf.getvalue()


def object_files(chaos_ini):
    """{object name lower: archive path} for every Object/ObjectReskin/ChildObject header in Chaos's INI archive."""
    out = {}
    for n, _o, _s in bigfile.read_entries(chaos_ini):
        if not n.lower().endswith(".ini"):
            continue
        t = bigfile.read_file(chaos_ini, n).decode("latin-1")
        for m in re.finditer(r"^(?:Object|ObjectReskin|ChildObject)\s+(\S+)", t, re.M):
            out.setdefault(m.group(1).lower(), n)
    return out


def code(line):
    return re.split(r";|//", line, maxsplit=1)[0].strip()


def add_lines(text, obj, lines):
    """Insert lines before the closing End of the object's block (the last End before the next top-level header)."""
    rows = text.splitlines(keepends=True)
    start = next(i for i, r in enumerate(rows)
                 if re.match(r"^(?:Object|ObjectReskin|ChildObject)\s+%s\s*(?:\S+\s*)?(?:[;/].*)?$" % re.escape(obj),
                             r.rstrip("\r\n"), re.I))
    stop = next((i for i in range(start + 1, len(rows)) if TOP_RE.match(rows[i])), len(rows))
    end = max(i for i in range(start + 1, stop) if code(rows[i]).lower() == "end")
    nl = "\r\n" if rows[start].endswith("\r\n") else "\n"
    rows[end:end] = [l + nl for l in lines]
    return "".join(rows)


def drop_sabotage_fake(text):
    """Remove every 'Behavior = SabotageFakeBuildingCrateCollide ...' block (to its End). Returns (text, count)."""
    rows = text.splitlines(keepends=True)
    out, i, n = [], 0, 0
    while i < len(rows):
        if re.match(r"^\s*Behavior\s*=\s*SabotageFakeBuildingCrateCollide\b", rows[i]):
            j = i + 1
            while code(rows[j]).lower() != "end":
                j += 1
            i, n = j + 1, n + 1
            continue
        out.append(rows[i])
        i += 1
    return "".join(out), n


def main():
    c = Chaos(b.CHAOS_DIR, b.GAME_DIR)
    entries, _ = collect(c)
    CB = c.ini["CommandButton"]
    targets = {}
    for e in entries:
        if e.kind != "Building":
            continue
        obj = dict(_fields(CB[e.button.lower()]["lines"])).get("Object")
        if not obj or obj.lower() in targets:
            continue
        g, a = reach(c, obj)
        if not g and not a:
            continue
        rb = bound_radius(c, obj)
        G = g + rb if g else 0
        A = a + rb if a else 0
        if A and abs(A - G) < 1:
            A = 0                      # same reach: the solid ring says it all
        outer = max(G, A)
        targets[obj.lower()] = dict(obj=obj, g=g, a=a, rb=rb, gf=round(G / outer, 2) if G else 0,
                                    af=round(A / outer, 2) if A else 0, size=round(2 * outer / EDGE, 1),
                                    name=c.strings.get((_first(c.ini["Object"], obj, "DisplayName") or "").lower(), ""))
    files = {}
    textures = {}
    for t in targets.values():
        key = (t["gf"], t["af"])
        if key not in textures:
            textures[key] = f"CRR_G{int(t['gf'] * 100):03d}_A{int(t['af'] * 100):03d}"
            files["Art\\Textures\\" + textures[key] + ".tga"] = tga(ring_texture(*key))
        t["tex"] = textures[key]

    where = object_files(c.chaos_ini)
    edited = {}
    missing = []
    for t in sorted(targets.values(), key=lambda x: x["obj"].lower()):
        path = where.get(t["obj"].lower())
        if not path:
            missing.append(t["obj"])
            continue
        text = edited.get(path) or bigfile.read_file(c.chaos_ini, path).decode("latin-1")
        edited[path] = add_lines(text, t["obj"], [
            "  ; Chaos Range Rings test: ground ring = reach (FS_FAKE shows ShadowTexture to the owner only)",
            "  KindOf = +FS_FAKE",
            f"  ShadowTexture = {t['tex']}",
            f"  ShadowSizeX = {t['size']}",
            f"  ShadowSizeY = {t['size']}",
            "  ShadowOffsetX = 0",
            "  ShadowOffsetY = 0",
        ])
    sab = 0
    for n, _o, _s in bigfile.read_entries(c.chaos_ini):
        if not n.lower().endswith(".ini"):
            continue
        text = edited.get(n) or bigfile.read_file(c.chaos_ini, n).decode("latin-1")
        if "SabotageFakeBuildingCrateCollide" in text:
            new, k = drop_sabotage_fake(text)
            if k:
                edited[n], sab = new, sab + k
    for path, text in edited.items():
        files[path] = text.encode("latin-1")

    # files another add-on also ships would fight over which copy loads
    addons = os.path.join(b.CHAOS_DIR, "..", "Addons")
    for root, _d, fs in os.walk(addons):
        for f in fs:
            if f.lower().endswith((".gib", ".big")) and "rangerings" not in f.lower():
                ents = {e[0].lower() for e in bigfile.read_entries(os.path.join(root, f))}
                clash = sorted(p for p in files if p.lower() in ents)
                if clash:
                    print("WARNING: also in", f, clash[:5])
    # challenge map.ini overrides that would reset KindOf on our targets
    chal = os.path.join(b.CHAOS_DIR, "!Shw_Challenge.gib")
    for n, _o, _s in bigfile.read_entries(chal):
        if n.lower().endswith("map.ini"):
            t = bigfile.read_file(chal, n).decode("latin-1")
            for m in re.finditer(r"^\s*Object\s+(\S+)", t, re.M):
                if m.group(1).lower() in targets:
                    print("NOTE: map.ini override of", m.group(1), "in", n)

    bigfile.write_big(OUT, files)
    print(f"{len(targets)} defenses, {len(textures)} ring pictures, {len(edited)} INI files, "
          f"{sab} Saboteur sabotage blocks removed, missing definitions: {missing}")
    for t in sorted(targets.values(), key=lambda x: (x["g"] or x["a"])):
        print(f"  {t['obj']:42} {t['name'][:24]:24} ground {t['g']:5.0f} air {t['a']:5.0f} +{t['rb']:4.0f}"
              f" -> {t['tex']} size {t['size']}")
    print("wrote", OUT, os.path.getsize(OUT))


if __name__ == "__main__":
    sys.exit(main())
