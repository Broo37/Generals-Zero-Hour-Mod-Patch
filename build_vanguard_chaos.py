"""Copy Shockwave Chaos v49 + the Chaos add-ons switched on in GenLauncher into Generals Vanguard's Mods folder.

    python -I build_vanguard_chaos.py            # mirror GenLauncher's add-on switches
    python -I build_vanguard_chaos.py --dry-run  # only show what it would do

Needs no admin: it reads the game folder and writes Documents\\GeneralsX\\GeneralsZH\\Mods\\Shockwave Chaos.
Re-run after a Chaos update, after rebuilding an add-on, or after switching add-ons in GenLauncher.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import vanguard_mod as vm  # noqa: E402


def main(argv):
    with open(vm.YAML, encoding="utf-8") as f:
        addons = vm.selected_addons(f.read())
    paths = vm.chaos_archives(vm.GAME_DIR, addons)
    loose = vm.loose_files(vm.GAME_DIR, paths)
    mod_dir = os.path.join(vm.vanguard_mods_dir(), vm.MOD_NAME)
    print(f"add-ons on in GenLauncher: {', '.join(addons) or '(none)'}")
    print(f"mod folder: {mod_dir}")
    names = vm.target_names(paths)
    if "--dry-run" in argv:
        for src, name in sorted(names.items(), key=lambda kv: kv[1]):
            print(f"  {name}  <- {os.path.relpath(src, vm.GAME_DIR)}")
        for rel, src in sorted(loose.items()):
            how = f"from {os.path.basename(src[0])}" if isinstance(src, tuple) else "loose copy"
            print(f"  {rel}  ({how})")
        return 0
    vm.build(mod_dir, paths, loose)
    print(f"done: {len(names)} archives, {len(loose)} loose files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
