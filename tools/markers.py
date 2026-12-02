"""Marker object, ring picture, strike names and map strings for the strike warnings (2026-11-27).

The marker is a neutral object with KindOf FS_FAKE: the engine draws its ShadowTexture as a ground decal for players
allied or neutral to its team (Drawable::friend_bindToObject), the trick the Range Rings Test proved in game. The
decal needs a render object (W3DProjectedShadowManager::addDecal), so the marker carries the tiny flare model Chaos's
artillery signal flare uses, with its smoke, which everyone sees.
"""
import io
import math
import re

from PIL import Image, ImageDraw

RING_TEXTURE = "PRIV_StrikeRing"
RING_COLOR = (255, 40, 40, 235)
TEX = 512
EDGE = 250 / 256  # outer edge of the ring as a share of the half size (the spike's value)
RING_WIDTH = 9  # pixels at 512
GATE_TEXTURE = "PRIV_GateRing"  # the defense plan's ring: a gate with open tasks
GATE_COLOR = (70, 230, 110, 150)

STRIKE_NAMES = {
    # superweapons
    "SuperweaponScudStorm": "Scud Storm",
    "SuperweaponKarlGerat": "Karl Gerat cannon",
    "SuperweaponNeutronMissile": "nuclear missile",
    "SuperweaponLaserUplinkCannon": "laser cannon",
    "SuperweaponAdvParticleUplinkCannon": "particle cannon",
    "SuperweaponParticleUplinkCannon": "particle cannon",
    "SuperweaponEarthshaker": "Earthshaker",
    # general's powers
    "SuperweaponAnthraxBomb": "anthrax bomb",
    "SuperweaponPlagueFist": "nerve gas bomb",
    "Chem_SuperweaponRebelAmbush": "rebel ambush",
    "SuperweaponAnthraxOmegaBomb": "Anthrax Omega bomb",
    "Nuke_SuperweaponArtilleryBarrage": "artillery barrage",
    "Nuke_SuperweaponChinaCarpetBomb": "carpet bomb",
    "SuperweaponClusterMines": "cluster mines",
    "SuperweaponGLADemoParaBombing": "para bombs",
    "Demo_SuperweaponRebelAmbush": "demo trap ambush",
    "SuperweaponArtilleryBarrage": "artillery barrage",
    "Tank_SuperweaponTankParadrop": "tank paradrop",
    "SuperweaponEMPPulse": "EMP bomb",
    "SuperweaponSneakAttack": "tunnel sneak attack",
    "SuperweaponRebelAmbush": "rebel ambush",
    "SuperweaponUnderminer": "Underminer",
    "SuperweaponGLABarrelBombingRun": "barrel bombs",
    "SuperweaponSkydiverBomb": "skydivers",
    "Lazr_SuperweaponA10ThunderboltMissileStrike": "A-10 strike",
    "Lazr_SuperweaponParadropAmerica": "paradrop",
    "SuperweaponDaisyCutter": "fuel air bomb",
    "SuperweaponLeafletDrop": "leaflet drop",
    "SuperweaponSpectreGunship": "Spectre gunship",
    "SupW_SuperweaponA10ThunderboltMissileStrike": "A-10 strike",
    "SuperweaponHyperSonicCruiseMissile": "cruise missile",
    "SupW_CruiseMissile": "cruise missile",
    "AirF_SuperweaponA10ThunderboltMissileStrike": "A-10 strike",
    "AirF_SuperweaponSpectreGunship": "Spectre gunship",
    "SuperweaponHALOdrop": "HALO paradrop",
    "AirF_SuperweaponCarpetBomb": "carpet bomb",
    "AirF_SuperweaponDaisyCutter": "fuel air bomb",
    "SuperweaponMOAB": "MOAB",
    "SuperweaponChinaShockwaveBombs": "shockwave bombs",
    "Spec_SuperweaponNapalmStrike": "napalm strike",
    "SuperweaponGrinderMines": "grinder mines",
}


def _ring_tga(color):
    """A ring picture as a 512x512 RGBA TGA (drawn 4x larger and scaled down for smooth edges)."""
    ss = 4
    size = TEX * ss
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c, r = size / 2, size / 2 * EDGE
    ImageDraw.Draw(img).ellipse((c - r, c - r, c + r, c + r), outline=color, width=RING_WIDTH * ss)
    buf = io.BytesIO()
    img.resize((TEX, TEX), Image.LANCZOS).save(buf, format="TGA")
    return buf.getvalue()


def ring_tga():
    """The red strike ring picture."""
    return _ring_tga(RING_COLOR)


def gate_tga():
    """The green gate ring picture."""
    return _ring_tga(GATE_COLOR)


def marker_type(diameter):
    return f"PRIVStrikeMarker{diameter}"


def ring_diameter(radius):
    """Ring diameter for a blast radius: 2 x radius rounded up to a multiple of 25, at least 100."""
    return max(100, int(math.ceil(2 * radius / 25.0)) * 25)


_MARKER = """Object {name}
  ; Chaos Private Tweaks strike warning: red ring of {diameter} around the spot a warned strike will hit
  Draw = W3DModelDraw ModuleTag_01
    OkToChangeModelColor = Yes
    ConditionState = NONE
      Model = NVMBuggy_m
      ParticleSysBone = NONE FlareGrenadeSmoke
    End
  End
  EditorSorting = SYSTEM
  VisionRange = 0.0
  ShroudClearingRange = 0.0
  KindOf = FS_FAKE IMMOBILE STICK_TO_TERRAIN_SLOPE INERT NO_COLLIDE UNATTACKABLE
  ShadowTexture = {texture}
  ShadowSizeX = {diameter}
  ShadowSizeY = {diameter}
  ShadowOffsetX = 0
  ShadowOffsetY = 0
  Body = ImmortalBody ModuleTag_02
    MaxHealth = 1.0
    InitialHealth = 1.0
  End
End
"""


def marker_ini(diameters):
    """The INI text defining one marker object per ring diameter."""
    return "\n".join(_MARKER.format(name=marker_type(d), diameter=d, texture=RING_TEXTURE)
                     for d in sorted(set(diameters)))


# the amber bullseye that marks every strike spot all game (addendum 2026-11-27): no smoke, INERT so the player can
# build right on a spot (BuildAssistant skips inert objects)
SPOT_TYPE = "PRIVStrikeSpot"
SPOT_TEXTURE = "PRIV_StrikeSpot"
SPOT_DIAMETER = 150
SPOT_COLOR = (255, 190, 40, 220)

# a marker without smoke: the strike spot and the gate rings
_SPOT = """Object {name}
  ; Chaos Private Tweaks {note}
  Draw = W3DModelDraw ModuleTag_01
    OkToChangeModelColor = Yes
    ConditionState = NONE
      Model = NVMBuggy_m
    End
  End
  EditorSorting = SYSTEM
  VisionRange = 0.0
  ShroudClearingRange = 0.0
  KindOf = FS_FAKE IMMOBILE STICK_TO_TERRAIN_SLOPE INERT NO_COLLIDE UNATTACKABLE
  ShadowTexture = {texture}
  ShadowSizeX = {diameter}
  ShadowSizeY = {diameter}
  ShadowOffsetX = 0
  ShadowOffsetY = 0
  Body = ImmortalBody ModuleTag_02
    MaxHealth = 1.0
    InitialHealth = 1.0
  End
End
"""


def spot_ini():
    return _SPOT.format(name=SPOT_TYPE, note="strike warning: amber mark on a spot where warned strikes land",
                        diameter=SPOT_DIAMETER, texture=SPOT_TEXTURE)


def spot_tga():
    """The amber bullseye: a dashed ring at the edge and a dot in the middle, 512x512 RGBA TGA."""
    ss = 4
    size = TEX * ss
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, r = size / 2, size / 2 * EDGE
    for a in range(0, 360, 20):
        d.arc((c - r, c - r, c + r, c + r), a, a + 12, fill=SPOT_COLOR, width=14 * ss)
    dot = size * 0.06
    d.ellipse((c - dot, c - dot, c + dot, c + dot), fill=SPOT_COLOR)
    buf = io.BytesIO()
    img.resize((TEX, TEX), Image.LANCZOS).save(buf, format="TGA")
    return buf.getvalue()


def gate_type(diameter):
    return f"PRIVGateRing{diameter}"


def gate_ini(diameters):
    """The INI text defining one green gate ring object per diameter."""
    return "\n".join(_SPOT.format(name=gate_type(d), note=f"defense plan: green ring of {d} at a gate with open tasks",
                                  diameter=d, texture=GATE_TEXTURE)
                     for d in sorted(set(diameters)))


def _slug(key):
    return re.sub(r"[^A-Za-z0-9]", "", key)


def caption_label(key, kind):
    return f"PRIV:{_slug(key)}{kind.capitalize()}"


def clock_label(key):
    return f"PRIV:{_slug(key)}Clock"


def long_clock_label(key):
    return f"PRIV:{_slug(key)}Long"


def caption_text(power, kind):
    name = STRIKE_NAMES[power].upper()
    if kind == "far":
        return f"ENEMY {name} INCOMING - LANDS AWAY FROM YOUR BASE"
    return f"ENEMY {name} INCOMING - GET OUT OF THE RED RING"


def _cap(name):
    return name[0].upper() + name[1:]


def clock_text(power):
    return f"{_cap(STRIKE_NAMES[power])} launch: "


def long_clock_text(power):
    return f"{_cap(STRIKE_NAMES[power])}: "


def map_str(entries):
    """A Generals string file holding {label: text}."""
    return "".join(f'{label}\n"{text}"\nEND\n\n' for label, text in entries.items())
