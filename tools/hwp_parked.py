"""Heavy Weapons Plant parked vehicles (2026-12-22, docs/superpowers/specs/2026-12-22-heavy-weapons-plant-parked-design.md):
the USA plants show Crazy Mod's Fan Truck, 1.4x, parked sideways on the War Factory's crane pad; the GLA plants show
the game's SCUD Launcher, real size, sideways under the Arms Dealer's open shed (the user's picks B and E on
previews/heavy-weapons-plant-usa-gla-final.png). Like the China plants' roof missile (tools/hwp_missile.py), each is a
copy of the vehicle's model made at build time and shown by one more Draw module on the plant: renamed (only the name
fields, the same length: the SCUD's texture is named after its model and keeps its name), its animation chunk left
out, scaled, turned about the up axis and moved onto its spot, with the turn and the move on the root's child pivots
(the engine ignores the root pivot's own transform)."""
import collections
import math
import re

import numpy as np

from tools import hwp_missile as hm
from tools import w3d_render as wr


class ParkedMismatch(ValueError):
    """A parked vehicle's source model, or a plant's factory, is not as this build expects: nothing is written."""


# side; source model, its size; its internal name and ours (the same length); our model's path; the name fields that
# hold the name, pivots, meshes, top-level animation chunks the source has; scale; turn about the up axis (degrees,
# + = +X toward +Y); where the vehicle's box centre goes on the factory's ground plan, and its bottom's height; the
# factory body both were measured on; the Draw module's show / hide lines (the vehicle's own default ones);
# whether the source is Crazy Mod's (else the game's); the factory's Draw module left out (named by its first Model),
# and (model prefix, sub-object): the body's states showing such a model hide that sub-object (final review,
# 2026-12-22: see drop_draw and hide_in_body)
Parked = collections.namedtuple("Parked", "side source source_size old_name model path name_count pivots meshes "
                                          "animations scale turn spot bottom body show_hide from_crazy drop_draw "
                                          "body_hide")
FAN = Parked(side="USA", source="Art\\W3D\\AVFanTruck.w3d", source_size=49937, old_name="AVFANTRUCK",
             model="PRIVHWFANT", path="Art\\W3D\\PRIVHWFANT.w3d", name_count=27, pivots=18, meshes=12, animations=1,
             scale=1.4, turn=-90.0, spot=(36.0, 24.2),
             bottom=0.8,                         # the crane pad's top (0.7; its markings 0.76)
             body="ABWarFact", show_hide=(), from_crazy=True,
             drop_draw="ABWarFact_A1",           # the crane: it stands on the crane's pad
             body_hide=None)
SCUD = Parked(side="GLA", source="Art\\W3D\\UVScudLchr.w3d", source_size=137220, old_name="UVSCUDLCHR",
              model="PRIVHWSCUD", path="Art\\W3D\\PRIVHWSCUD.w3d", name_count=55, pivots=49, meshes=26, animations=0,
              scale=1.0, turn=90.0, spot=(29.6, 27.2),
              bottom=0.65,                       # the Arms Dealer's floor under the shed (0.63)
              body="UBArmDeal", show_hide=("ShowSubObject = TURRET", "HideSubObject = TURRETUP01 TURRETUP02"),
              from_crazy=False, drop_draw=None,
              body_hide=("UBArmDlEG", "1BARICADEX01"))  # Fortified Structure's spike barricade across its tail
PARKED = {"USA": FAN, "GLA": SCUD}

HIER_HEADER, HLOD_HEADER, HLOD_SUB = 0x101, 0x701, 0x704
# (chunk, offset in its body, size) of each name field the rename touches: the hierarchy's name, each mesh's
# container name, the HLOD's name and its hierarchy's name, each HLOD sub-object's "CONTAINER.MESH"
NAME_FIELDS = ((HIER_HEADER, 4, 16), (hm.MESH_HEADER, 24, 16), (HLOD_HEADER, 8, 16), (HLOD_HEADER, 24, 16),
               (HLOD_SUB, 4, 32))
# a W3DModelDraw hides sub-objects named HEADLIGHT... except at NIGHT (EA W3DModelDraw::replaceModelConditionState /
# hideAllHeadlights): the beams stay out of the box the vehicle is placed by
LIGHTS = "HEADLIGHT"


def source(parked, chaos, crazy):
    """The vehicle's model as the game reads it: Crazy Mod's (the copy the plant ships for the unit) or the game's
    (Chaos's archives, then Zero Hour's)."""
    data = crazy.read(parked.source) if parked.from_crazy else wr.ArtFiles.for_chaos(chaos).read(parked.source)
    if data is None:
        raise ParkedMismatch(f"{parked.source} not found in Chaos or Zero Hour")
    return bytes(data)


def _fields(data):
    """(start, size) of every name field (NAME_FIELDS) in the model."""
    for cid, body, _size in hm._walk(data):
        for fid, off, n in NAME_FIELDS:
            if cid == fid:
                yield body + off, n


def _name_count(data, name):
    return sum(1 for at, n in _fields(data) if re.search(b"(?i)" + name.encode(), data[at:at + n]))


def _check(parked, data):
    if len(data) != parked.source_size:
        raise ParkedMismatch(f"{parked.source}: {len(data)} bytes, expected {parked.source_size}")
    top = [cid for cid, _b, _s, _h in wr.chunks(data)]
    pivots = sum(size // hm.PIVOT_SIZE for cid, _b, size in hm._walk(data) if cid == hm.PIVOTS)
    got = (top.count(hm.HIERARCHY), top.count(hm.MESH), top.count(hm.ANIMATION), pivots)
    if got != (1, parked.meshes, parked.animations, parked.pivots):
        raise ParkedMismatch(f"{parked.source}: hierarchies, meshes, animations, pivots {got}, expected "
                             f"{(1, parked.meshes, parked.animations, parked.pivots)}")
    names = _name_count(data, parked.old_name)
    if names != parked.name_count:
        raise ParkedMismatch(f"{parked.source}: {names} name fields hold {parked.old_name}, expected "
                             f"{parked.name_count}")


def _renamed(parked, data):
    """The name fields' old name -> ours (case-blind; the same length, so each field keeps its size)."""
    out, old, new = bytearray(data), parked.old_name.encode(), parked.model.encode()
    for at, n in list(_fields(out)):
        out[at:at + n] = re.sub(b"(?i)" + old, new, bytes(out[at:at + n]))
    return bytes(out)


def _z_turn(deg):
    """The quaternion (x, y, z, w) of a turn by `deg` degrees about the up axis."""
    a = math.radians(deg) / 2
    return (0.0, 0.0, math.sin(a), math.cos(a))


def shown_parts(parked, data):
    """The parts of our model `data` the plant shows by day: the Draw module's show / hide lines applied, the HEADLIGHT
    beams left out."""
    hide_show = wr.hide_show_entries(parked.show_hide)
    return [p for p in wr.load_model(hm._One(data, parked.path), parked.model, hide_show) if LIGHTS not in p.mesh.key]


MODULE_TAG = "ModuleTag_PRIVHWPParked"


def draw_lines(parked):
    """The vehicle's Draw module on the plant: its model by default (with its own show / hide lines), nothing in the
    missile's NONE states (build-up, sold, rubble, post-collapse: tools/hwp_missile.py says why each); the team
    stripes follow the owner, as on the missile."""
    return (f"  Draw = W3DModelDraw {MODULE_TAG}",
            "    OkToChangeModelColor = Yes",
            "    DefaultConditionState",
            f"      Model = {parked.model}",
            *(f"      {line}" for line in parked.show_hide),
            "    End",
            *hm.NONE_STATES,
            "  End")


def draw_block(parked, eol):
    """The vehicle's Draw module, each line ending in `eol`."""
    return "".join(line + eol for line in draw_lines(parked))


def add_draw(parked, text):
    """An Object file's text with the vehicle's Draw module before its final End (hwp_missile.insert_module).
    ParkedMismatch when that line is not End or the text already has the module."""
    return hm.insert_module(text, MODULE_TAG, lambda eol: draw_block(parked, eol), ParkedMismatch)


def _code(line):
    return re.split(r";|//", line, maxsplit=1)[0].strip()


def check_body(parked, text):
    """None when the Object's first W3DModelDraw shows `parked.body` in its first state, that state being
    DefaultConditionState (the War Factories) or ConditionState = NONE (the Arms Dealers); ParkedMismatch otherwise
    (another body would float or bury the vehicle: its spot and bottom were measured on that body)."""
    lines = [_code(line) for line in text.splitlines()]
    start = next((i for i, s in enumerate(lines) if re.match(r"(?i)Draw\s*=\s*W3DModelDraw\b", s)), None)
    state = model = None
    for s in lines[start + 1:] if start is not None else ():
        if state is None:
            if re.fullmatch(r"(?i)DefaultConditionState", s):
                state = "DEFAULT"
            elif re.match(r"(?i)ConditionState\s*=", s):
                state = " ".join(s.split("=", 1)[1].split()).upper()
            elif s.lower() == "end" or re.match(r"(?i)(Draw|Behavior|Body|ClientUpdate)\s*=", s):
                break
        elif re.match(r"(?i)Model\s*=", s):
            model = (s.split("=", 1)[1].split() or [None])[0]
            break
        elif s.lower() == "end":
            break
    if state not in ("DEFAULT", "NONE") or not model or model.lower() != parked.body.lower():
        raise ParkedMismatch(f"the factory's first Draw shows {model or 'no model'} in {state or 'no state'}, not "
                             f"{parked.body} by default: the {parked.side} vehicle's spot and bottom were measured on "
                             f"{parked.body}")


_OPENS = re.compile(r"(?i)(DefaultConditionState|ConditionState\s*=|TransitionState\s*=)")
_MODULE = re.compile(r"(?i)(Draw|Behavior|Body|ClientUpdate)\s*=")


def _draws(lines):
    """[(first, last, first Model)] of each Draw = W3DModelDraw module in the lines: the Draw line, its closing End
    (counting the state blocks inside), the first Model line's value. ParkedMismatch when one doesn't close before the
    next module or the end."""
    out, i = [], 0
    while i < len(lines):
        if not re.match(r"(?i)Draw\s*=\s*W3DModelDraw\b", _code(lines[i])):
            i += 1
            continue
        depth, model, j = 1, None, i + 1
        while j < len(lines):
            s = _code(lines[j])
            if _OPENS.match(s):
                depth += 1
            elif s.lower() == "end":
                depth -= 1
                if depth == 0:
                    break
            elif model is None and re.match(r"(?i)Model\s*=", s):
                model = (s.split("=", 1)[1].split() or [None])[0]
            elif _MODULE.match(s):
                j = len(lines)
            j += 1
        if j >= len(lines):
            raise ParkedMismatch(f"the W3DModelDraw on line {i + 1} has no End of its own")
        out.append((i, j, model))
        i = j + 1
    return out


def drop_draw(parked, text):
    """The Object's text without the factory's Draw module whose first Model is `parked.drop_draw` (the War Factory's
    crane: it stands on the crane's pad, where the Fan Truck parks, and swings out through the truck while a unit is
    built). The text as it is when the side drops none; ParkedMismatch unless exactly one such module is there."""
    if not parked.drop_draw:
        return text
    lines = text.splitlines(keepends=True)
    hits = [(a, b) for a, b, model in _draws(lines) if (model or "").lower() == parked.drop_draw.lower()]
    if len(hits) != 1:
        raise ParkedMismatch(f"{len(hits)} W3DModelDraw modules start with Model = {parked.drop_draw}, expected 1 (the "
                             f"crane the {parked.side} vehicle stands in)")
    a, b = hits[0]
    return "".join(lines[:a] + lines[b + 1:])


def hide_in_body(parked, text):
    """The Object's text with `HideSubObject = <sub-object>` after the Model line of each state of the body's (first)
    W3DModelDraw whose model starts with the prefix (`parked.body_hide`: Fortified Structure's spike barricade, which
    runs through the parked SCUD's tail). The text as it is when the side hides nothing; ParkedMismatch when no state
    shows such a model, or one of them already has show / hide lines."""
    if not parked.body_hide:
        return text
    prefix, sub = parked.body_hide
    lines = text.splitlines(keepends=True)
    draws = _draws(lines)
    if not draws:
        raise ParkedMismatch("the factory has no W3DModelDraw")
    first, last, _model = draws[0]
    out, hits, state, ours, others = [], 0, None, False, False
    for i, line in enumerate(lines):
        out.append(line)
        if not first < i < last:
            continue
        s = _code(line)
        if _OPENS.match(s):
            state, ours, others = s, False, False
        elif s.lower() == "end":
            state = None
        elif state and re.match(r"(?i)(Hide|Show)SubObject\s*=", s):
            if ours:
                raise ParkedMismatch(f"the state {state!r} already shows or hides sub-objects")
            others = True
        elif state and re.match(r"(?i)Model\s*=", s):
            model = (s.split("=", 1)[1].split() or [""])[0]
            if model.lower().startswith(prefix.lower()):
                if others:
                    raise ParkedMismatch(f"the state {state!r} already shows or hides sub-objects")
                indent = line[:len(line) - len(line.lstrip())]
                eol = line[len(line.rstrip("\r\n")):] or "\r\n"
                out.append(f"{indent}HideSubObject = {sub}{eol}")
                hits, ours = hits + 1, True
    if not hits:
        raise ParkedMismatch(f"no state of the factory's body shows a {prefix} model (the {sub} to hide)")
    return "".join(out)


def on_plant(parked, text):
    """A plant Object's text with its parked vehicle: the body check (check_body), the factory's Draw module the
    vehicle stands in left out (drop_draw), the body's parts across it hidden (hide_in_body), the vehicle's Draw
    module added (add_draw)."""
    check_body(parked, text)
    return add_draw(parked, hide_in_body(parked, drop_draw(parked, text)))


def parked_model(parked, data):
    """Our model from the vehicle's source model bytes `data` (see the module text). ParkedMismatch when `data` is not
    the model this build expects."""
    data = bytes(data)
    _check(parked, data)
    kept = b"".join(data[body - 8:body + size] for cid, body, size, _h in wr.chunks(data) if cid != hm.ANIMATION)
    scaled = hm._scaled(_renamed(parked, kept), parked.scale)
    turn = _z_turn(parked.turn)
    v = np.vstack([p.verts for p in shown_parts(parked, hm._turned(scaled, np.zeros(3), turn))])
    lo, hi = v.min(0), v.max(0)
    move = np.array([parked.spot[0] - (lo[0] + hi[0]) / 2, parked.spot[1] - (lo[1] + hi[1]) / 2,
                     parked.bottom - lo[2]])
    return bytes(hm._turned(scaled, move, turn))
