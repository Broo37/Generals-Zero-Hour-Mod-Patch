"""Chaos Zoom Out: the camera may rise to 450 above the ground instead of Chaos's 390, about 1.3x the ground on
screen. The game starts every match at the highest camera (W3DView::setZoomToDefault, "default zoom has to be max"),
so this is also the view each match opens with.

The engine reads Data\\INI\\GameData.ini as one whole file (GameEngine init loads Data\\INI\\Default\\GameData.ini,
then Data\\INI\\GameData.ini), so the add-on carries a full copy of Chaos's Data\\INI\\GameData.ini with only the
MaxCameraHeight number changed.

450 is the ceiling. The engine draws the ground as a fixed 129 x 129 tile patch (WorldHeightMap NORMAL_DRAW_WIDTH)
around what the camera sees. At 2560x1600 (50 degree view, pitch 37.5) the far edge of the screen spans about 2.47 x
the height: 96 tiles at 390, 111 at 450, 124 at 500, so above 450 hilly maps could show blank far corners.
"""
import re

GAMEDATA_INI = "Data\\INI\\GameData.ini"
FIELD = "MaxCameraHeight"
CHAOS_HEIGHT = 390.0
HEIGHT = 450.0
CEILING = 450.0

_LINE = re.compile(r"^(\s*" + FIELD + r"\s*=\s*)(\S+)", re.I)


def _code(line):
    """The line without its comment (';' or '//') and line end."""
    return re.split(r";|//", line.rstrip("\r\n"), maxsplit=1)[0]


def _number(text):
    try:
        return float(text)
    except ValueError:
        return None


def set_max_height(text, new, old=CHAOS_HEIGHT):
    """The text with the value of its one MaxCameraHeight line changed from `old` to `new` (written like "450.0").
    Only the value is replaced: spacing, comment and line end stay. Raises ValueError when `new` is not above `old`
    and at most CEILING, when the line is not there exactly once (commented-out lines do not count), or when its value
    is not `old`."""
    if not old < new <= CEILING:
        raise ValueError(f"height {new:g} must be above {old:g} and at most {CEILING:g}")
    lines = text.splitlines(keepends=True)
    hits = [(i, m) for i, line in enumerate(lines) if (m := _LINE.match(_code(line)))]
    if len(hits) != 1:
        raise ValueError(f"{FIELD} line found {len(hits)} times, expected once")
    i, m = hits[0]
    if _number(m.group(2)) != old:
        raise ValueError(f"{FIELD} is {m.group(2)}, expected {old:g} (has Chaos changed it?)")
    lines[i] = lines[i][:m.start(2)] + f"{new:.1f}" + lines[i][m.end(2):]
    return "".join(lines)


def patch(raw, height=HEIGHT):
    """Chaos's GameData.ini bytes -> the same file with MaxCameraHeight set to `height` (latin-1)."""
    return set_max_height(raw.decode("latin-1"), height).encode("latin-1")
