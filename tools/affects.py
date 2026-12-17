"""Cameo Names: the "Affects:" line on upgrade tooltips (docs/superpowers/specs/2026-12-17-cameo-names-affects-line-design.md).

An upgrade bought once for the whole side (button PLAYER_UPGRADE, Upgrade Type PLAYER) names the units it changes:
their names A to Z when the whole line fits one tooltip line (cn.TIP_LINE_MAX), else counts by kind (the user's
pick B, 2026-12-17): "Affects: 6 vehicles, 1 aircraft, 1 soldier, 3 buildings".
"""
import collections

from tools import cameo_names as cn

PREFIX = "Affects: "
# the order of the counts, and each kind word's plural ("aircraft" never takes an s)
KIND_ORDER = (("vehicle", "vehicles"), ("aircraft", "aircraft"), ("soldier", "soldiers"), ("building", "buildings"),
              ("other", "others"))


def affects_line(names):
    """The line for {shown name: kind word} ("vehicle", "aircraft", "soldier", "building", "other"), or "" for none:
    every name A to Z when the line is at most cn.TIP_LINE_MAX characters, else the count of each kind in
    KIND_ORDER, singular for 1."""
    if not names:
        return ""
    line = PREFIX + ", ".join(sorted(names))
    if len(line) <= cn.TIP_LINE_MAX:
        return line
    count = collections.Counter(names.values())
    return PREFIX + ", ".join(f"{count[one]} {one if count[one] == 1 else many}"
                              for one, many in KIND_ORDER if count[one])
