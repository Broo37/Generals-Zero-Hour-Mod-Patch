"""Draw Chaos units or buildings from their real models (tools/w3d_render.py), 600 x 480 PNG each, as the shape
reference for new button art (2026-12-21 Cameo Names real-model art). Reads the installed mod; writes only --out.

  python -I render_unit.py ChinaTankCommandTank AmericaAirControl --out <folder>   -> <Object>.png
  python -I render_unit.py --own-art --out <folder>                                  -> <slug>.png, the 17 own-art units
  add --views                                    -> also <name>_views.png: 6 labelled views (back, far side, top...)
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools import cameo_names as cn  # noqa: E402
from tools import w3d_render as wr  # noqa: E402

GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_DIR = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49")


def own_art_objects(chaos):
    """{own picture (OWN_ART name): the Object of its first OWN_BUTTON_PICTURES button that builds one}; pictures
    whose buttons are all powers (Fire Drill, the Underminer attack) have no Object and are left out."""
    out = {}
    for button, (_shared, new) in cn.OWN_BUTTON_PICTURES.items():
        if new in cn.OWN_ART and new not in out:
            obj = cn._first(chaos.ini["CommandButton"], button, "Object")
            if obj:
                out[new] = obj
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("objects", nargs="*", help="Object names from Chaos's INI")
    ap.add_argument("--own-art", action="store_true", help="the own-art units (cameo_names.OWN_ART), named by slug")
    ap.add_argument("--views", action="store_true", help="also <name>_views.png: the unit from 6 labelled angles")
    ap.add_argument("--out", required=True)
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    args = ap.parse_args(argv)
    if not args.objects and not args.own_art:
        ap.error("name at least one Object, or --own-art")
    chaos = cn.Chaos(args.chaos, args.game)
    files = wr.ArtFiles.for_chaos(chaos)
    jobs = [(obj, obj) for obj in args.objects]
    if args.own_art:
        jobs += [(cn.OWN_ART[new][len("ccn_"):-len(".png")], obj) for new, obj in own_art_objects(chaos).items()]
    os.makedirs(args.out, exist_ok=True)
    for name, obj in jobs:
        path = os.path.join(args.out, name + ".png")
        draws = wr.object_draws(chaos, obj)
        parts, team = wr.object_parts(chaos, obj, files, draws), wr.team_colour(chaos, obj)
        wr.render(parts, team, files).save(path)
        print(f"{name:24} {obj:40} {' + '.join(model for model, _hs in draws)} -> {path}")
        if args.views:
            views = os.path.join(args.out, name + "_views.png")
            wr.views_sheet(parts, team, files).save(views)
            print(f"{name:24} views -> {views}")
        spawned = wr.spawn_templates(chaos, obj)
        if spawned:
            print(f"{'':24} note: in game it also spawns {', '.join(spawned)} (not drawn here)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
