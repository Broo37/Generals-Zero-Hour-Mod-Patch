"""The button menus of the picked mod for Field Desk's Keys page: which buttons a unit or building shows, and the letter
each one has. Read only: the mod's archives as Vanguard loads them over the game's own.

A menu shows 14 buttons (the bar's window has ButtonCommand01-14); places 15-18 of a CommandSet are never seen. The game
gives a letter to the first button that asks for it (HotKeyManager::addHotKey refuses the second), so two buttons of one
menu with the same letter are a clash: the later one has no key."""
import collections
import json
import os
import re

from tools import bigfile, vanguard_mod as vm

SHOWN = 14
CACHE_VERSION = 1
# The letters the game itself gives where the label has none, or another one (HotKey.cpp getCommandButtonHotKey).
SELL, LASER = "command_sell", "command_americamissiledefenderlaserguidedmissiles"
PATCH_ARCHIVE = "500_900_communitypatch_coreini.big"       # always mounted by Vanguard over the plain game
_LETTER = re.compile(r"&(.)")
_HEAD = re.compile(r"^\s*(\w+)\s+(\S+)(?:\s+(\S+))?\s*$")


def holders(mod_dir, game_dir=vm.GAME_DIR, patch_dir=None):
    """{lower-case file: (archive, name)} as the game reads them: the game's own files, the community patch, the mod."""
    out = {}
    if game_dir and os.path.isdir(game_dir):
        out.update(vm._first_holders(vm._base_archives(game_dir)))
    if patch_dir:
        path = os.path.join(patch_dir, PATCH_ARCHIVE)
        if os.path.isfile(path):
            out.update({n: (p, name) for n, (p, name, _s) in vm._winners([path]).items()})
    if mod_dir and os.path.isdir(mod_dir):
        out.update({n: (p, name) for n, (p, name, _s) in vm._winners(vm.mod_archives(mod_dir)).items()})
    return out


def read_csf(data):
    """{label in lower case: text} of a compiled string file; what cannot be read is left out."""
    import struct
    out, at = {}, 24
    if data[:4] != b" FSC":
        return out
    try:
        while at + 12 <= len(data):
            if data[at:at + 4] != b" LBL":
                at += 1
                continue
            count, size = struct.unpack_from("<II", data, at + 4)
            at += 12
            label = data[at:at + size].decode("latin-1").lower()
            at += size
            for i in range(count):
                kind = data[at:at + 4]
                if kind not in (b" RTS", b"WRTS"):
                    break
                length = struct.unpack_from("<I", data, at + 4)[0]
                at += 8
                text = bytes(b ^ 0xFF for b in data[at:at + 2 * length]).decode("utf-16-le", errors="replace")
                at += 2 * length
                if kind == b"WRTS":
                    at += 4 + struct.unpack_from("<I", data, at)[0]
                if i == 0:
                    out[label] = text
    except struct.error:
        pass
    return out


def read_str(text):
    return {m.group(1).lower(): m.group(2) for m in re.finditer(r'^\s*(\S+)\s*\r?\n\s*"([^"]*)"', text, re.M)}


def _lines(text):
    for line in text.splitlines():
        yield re.split(r";|//", line, maxsplit=1)[0].rstrip()


def _blocks(text, kind):
    """[(name, {field: value})] of one simple block kind; the block ends at its End."""
    out, now = [], None
    for line in _lines(text):
        if now is None:
            m = _HEAD.match(line)
            if m and "=" not in line and m.group(1).lower() == kind:
                now = (m.group(2), {})
        elif line.strip().lower() == "end":
            out.append(now)
            now = None
        elif "=" in line:
            k, v = line.split("=", 1)
            now[1][k.strip().lower()] = " ".join(v.split())
    return out


_OBJECT = re.compile(r"^(Object|ObjectReskin|ChildObject)\s+(\S+)(?:\s+(\S+))?\s*$", re.I)
_OBJECT_FIELDS = ("displayname", "side", "commandset", "kindof", "buildcost")


def _objects(text, out):
    """Every object's own fields that matter here, first one of each (deeper blocks do not use these names, except
    CommandSet lines of upgrades, which name one more menu of the same unit)."""
    now = None
    for line in _lines(text):
        if "=" not in line:
            m = _OBJECT.match(line)
            if m:
                now = {"name": m.group(2), "parent": (m.group(3) or "").lower(), "sets": []}
                out[m.group(2).lower()] = now
            continue
        if now is None:
            continue
        k, v = line.split("=", 1)
        k = k.strip().lower()
        if k in _OBJECT_FIELDS and v.split():
            now.setdefault(k, " ".join(v.split()))
            if k == "commandset" and v.split()[0].lower() not in now["sets"]:
                now["sets"].append(v.split()[0].lower())


def _own(objects, obj, field, depth=0):
    if field in obj:
        return obj[field]
    parent = objects.get(obj["parent"])
    return _own(objects, parent, field, depth + 1) if parent and depth < 5 else ""


def clean(raw):
    name = re.sub(r"\s*\\n\s*", " ", raw.replace("&", "")).rsplit("|", 1)[-1]
    return re.sub(r"\s+", " ", re.sub(r"\s+([:,.!?])", r"\1", name)).strip()


def normal_letter(button, raw):
    """The letter a button has when nobody changed it: the one after & in its label, or the game's own exception."""
    if button.lower() == LASER:
        return "r"
    m = _LETTER.search(raw)
    letter = m.group(1).lower() if m and not m.group(1).isspace() else ""
    return letter or ("z" if button.lower() == SELL else "")


def _ini_order(files, stem):
    """The files of one INI table in the order the game reads them: Default, the file itself, its folder."""
    first = ["data\\ini\\default\\" + stem + ".ini", "data\\ini\\" + stem + ".ini"]
    folder = "data\\ini\\" + stem + "\\"
    return [f for f in first if f in files] + sorted(f for f in files if f.startswith(folder) and f.endswith(".ini"))


def read_menus(files):
    """{"menus": [{"set", "name", "side", "building", "buttons": [button]}], "buttons": {button: {"name", "letter",
    "image"}}, "images": {image: [texture, left, top, right, bottom, width, height]}} from a holders() table."""
    def text(name):
        return bigfile.read_file(*files[name]).decode("latin-1")

    strings = {}
    if "data\\english\\generals.csf" in files:
        strings = read_csf(bigfile.read_file(*files["data\\english\\generals.csf"]))
    if "data\\generals.str" in files:                       # the game takes the .str when there is one
        strings = read_str(text("data\\generals.str"))

    buttons, sets = {}, {}
    for f in _ini_order(files, "commandbutton"):
        for name, fields in _blocks(text(f), "commandbutton"):
            old = buttons.setdefault(name.lower(), {"id": name})
            old.update(fields)
    for f in _ini_order(files, "commandset"):
        for name, fields in _blocks(text(f), "commandset"):
            sets.setdefault(name.lower(), {"id": name, "places": {}})["places"].update(
                {int(k): v.split()[0].lower() for k, v in fields.items() if k.isdigit() and v.split()})
    sides = {}
    for f in _ini_order(files, "playertemplate"):
        for name, fields in _blocks(text(f), "playertemplate"):
            label = clean(strings.get(fields.get("displayname", "").lower(), ""))
            if fields.get("side") and label:
                sides.setdefault(fields["side"].lower(), label)
    objects = {}
    for f in sorted(n for n in files if n.startswith("data\\ini\\object\\") and n.endswith(".ini")) \
            + sorted(n for n in files if n == "data\\ini\\default\\object.ini"):
        _objects(text(f), objects)

    out, seen, used = [], set(), {}
    built = {b["object"].split()[0].lower() for b in buttons.values() if b.get("object")}
    for low, obj in objects.items():
        side = sides.get(_own(objects, obj, "side").lower())
        if not side:
            continue
        name = clean(strings.get(_own(objects, obj, "displayname").lower(), ""))
        if not name:
            continue
        for at, s in enumerate(obj["sets"] or [x.split()[0].lower() for x in [_own(objects, obj, "commandset")] if x]):
            if s not in sets or (s, side) in seen:
                continue
            shown = [b for place, b in sorted(sets[s]["places"].items()) if place <= SHOWN and b in buttons]
            shown = list(dict.fromkeys(shown))
            if not shown:
                continue
            seen.add((s, side))
            kinds = _own(objects, obj, "kindof").upper().split()
            out.append({"set": sets[s]["id"], "name": name, "side": side, "building": "STRUCTURE" in kinds,
                        "built": low in built or "COMMANDCENTER" in kinds, "buttons": [buttons[b]["id"] for b in shown], "at": at})
            for b in shown:
                raw = strings.get(buttons[b].get("textlabel", "").lower(), "")
                used[buttons[b]["id"]] = {"name": clean(raw) or buttons[b]["id"], "letter": normal_letter(b, raw),
                                          "image": (buttons[b].get("buttonimage", "").split() or [""])[0]}
    # one set may belong to several units (a unit and its scripted twin): what a player can build comes first
    best = {}
    for m in sorted(out, key=lambda m: not m["built"]):
        best.setdefault((m["set"], m["side"]), m)
    out = sorted(best.values(), key=lambda m: (m["side"].lower(), not m["building"], m["name"].lower(), not m["built"], m["at"],
                                              m["set"].lower()))       # a unit's own menu before the ones it turns into
    twins = collections.Counter((m["side"], m["name"]) for m in out)
    count = collections.Counter()
    for m in out:
        key = (m["side"], m["name"])
        if twins[key] > 1:
            count[key] += 1
            m["name"] += f" ({count[key]})"
        del m["built"], m["at"]

    wanted, images = {b["image"].lower() for b in used.values() if b["image"]}, {}
    for f in sorted(n for n in files if n.startswith("data\\ini\\mappedimages\\") and n.endswith(".ini")):
        for name, fields in _blocks(text(f), "mappedimage"):
            if name.lower() not in wanted or not fields.get("texture"):
                continue
            c = {k.lower(): int(v) for k, v in re.findall(r"(\w+):\s*(-?\d+)", fields.get("coords", ""))}
            images[name.lower()] = [fields["texture"], c.get("left", 0), c.get("top", 0), c.get("right", 0),
                                    c.get("bottom", 0), int(fields.get("texturewidth", 0) or 0),
                                    int(fields.get("textureheight", 0) or 0)]
    return {"menus": out, "buttons": used, "images": images}


def mark(mod_dir, game_dir, patch_dir):
    rows = [CACHE_VERSION]
    for d in (mod_dir, game_dir, patch_dir):
        if d and os.path.isdir(d):
            for n in sorted(os.listdir(d), key=str.lower):
                if n.lower().endswith(".big"):
                    s = os.stat(os.path.join(d, n))
                    rows.append((os.path.normcase(os.path.join(d, n)), s.st_size, s.st_mtime_ns))
    import hashlib
    return hashlib.sha1(repr(rows).encode("utf-8")).hexdigest()[:20]


def menus(mod_dir, cache_dir, game_dir=vm.GAME_DIR, patch_dir=None):
    """read_menus of a mod, kept in `cache_dir` until one of the archives changes. {} when it cannot be read."""
    try:
        path = os.path.join(cache_dir, "menus-" + mark(mod_dir, game_dir, patch_dir) + ".json")
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
        data = read_menus(holders(mod_dir, game_dir, patch_dir))
        os.makedirs(cache_dir, exist_ok=True)
        with open(path + ".new", "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(path + ".new", path)
        old = sorted((os.path.join(cache_dir, n) for n in os.listdir(cache_dir) if n.startswith("menus-")),
                     key=os.path.getmtime)
        for n in old[:-4]:                                   # one for each build of the mod: the newest are enough
            os.remove(n)
        return data
    except Exception:                                        # noqa: BLE001 - a menu we cannot read must not stop the page
        return {}


def button_picture(image, data, files):
    """PNG bytes of one button's picture, cut from its sheet, or b""."""
    import io
    from PIL import Image
    spot = (data.get("images") or {}).get((image or "").lower())
    if not spot:
        return b""
    stem = os.path.splitext(spot[0].lower())[0]
    for name in [d + stem + e for d in ("art\\textures\\", "data\\english\\art\\textures\\") for e in (".tga", ".dds")]:
        if name not in files:
            continue
        sheet = Image.open(io.BytesIO(bigfile.read_file(*files[name]))).convert("RGBA")
        if spot[3] > spot[1] and spot[4] > spot[2] and spot[5] and spot[6]:
            sx, sy = sheet.width / spot[5], sheet.height / spot[6]
            sheet = sheet.crop((round(spot[1] * sx), round(spot[2] * sy), round(spot[3] * sx), round(spot[4] * sy)))
        out = io.BytesIO()
        sheet.thumbnail((180, 180))
        sheet.convert("RGB").save(out, format="PNG")
        return out.getvalue()
    return b""


# ---------------------------------------------------------------- clashes

def clashes(menu, letter):
    """{letter: [button, button ...]} of the letters two or more buttons of one menu ask for, in the menu's order.
    `letter`: button -> its letter now."""
    by = {}
    for b in menu["buttons"]:
        if letter(b):
            by.setdefault(letter(b), []).append(b)
    return {k: v for k, v in by.items() if len(v) > 1}


def fix(data, letters, taken=(), only=None):
    """{button: new letter} that gives every button without its key a free one, in the menu `only` or in all. `letters`:
    what the user has now ({button: letter}). A free letter is used by no button in any menu the button is in; the
    letters of the button's own name come first; `taken` (keys the game itself uses alone) are left for last."""
    info, now, changed = data["buttons"], dict(letters), {}

    def letter(b):
        return now.get(b, info[b]["letter"])

    homes = {}
    for m in data["menus"]:
        for b in m["buttons"]:
            homes.setdefault(b, []).append(m)
    for m in data["menus"]:
        if only is not None and m["set"] != only:
            continue
        for later in clashes(m, letter).values():
            for b in later[1:]:
                used = {letter(o) for h in homes[b] for o in h["buttons"] if o != b}
                own = [c for c in info[b]["name"].lower() if "a" <= c <= "z"]
                order = own + [c for c in "abcdefghijklmnopqrstuvwxyz" if c not in own]
                free = [c for c in order if c not in used]
                pick = next((c for c in free if c not in taken), free[0] if free else None)
                if pick:
                    now[b] = changed[b] = pick
    return changed
