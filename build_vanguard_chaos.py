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


def warn(mod_dir, archives, loose=()):
    """What would still stop the launcher: loose files in the mod folder, or game-folder files covering ours."""
    bad = 0
    strays = vm.stray_files(mod_dir) if os.path.isdir(mod_dir) else []
    if strays:
        bad = 1
        print(f"WARNING: the launcher lists the mod as 'cannot start' while these lie loose in {mod_dir}:")
        for rel in strays:
            print(f"  {rel}")
    clashes = vm.game_folder_clashes(vm.GAME_DIR, archives, loose)
    if clashes:
        bad = 1
        print(f"WARNING: PLAY refuses the mod until these are moved out of {vm.GAME_DIR}:")
        for rel in clashes:
            print(f"  {rel}")
    return bad


def main(argv):
    with open(vm.YAML, encoding="utf-8") as f:
        addons = vm.selected_addons(f.read())
    paths = vm.chaos_archives(vm.GAME_DIR, addons)
    loose = vm.chaos_loose_files(vm.GAME_DIR)
    mod_dir = os.path.join(vm.vanguard_mods_dir(), vm.MOD_NAME)
    print(f"add-ons on in GenLauncher: {', '.join(addons) or '(none)'}")
    print(f"mod folder: {mod_dir}")
    names = vm.target_names(paths)
    if "--dry-run" in argv:
        for src, name in sorted(names.items(), key=lambda kv: kv[1]):
            print(f"  {name}  <- {os.path.relpath(src, vm.GAME_DIR)}")
        packed = f"V{len(names) + 1:03d}_{vm.LOOSE_ARCHIVE}.big"
        for rel in sorted(loose):
            print(f"  {packed}  <- {rel}")
        return warn(mod_dir, paths, loose)
    vm.build(mod_dir, paths, loose)
    print(f"done: {len(names)} archives + {len(loose)} loose files packed in one more")
    return warn(mod_dir, vm.mod_archives(mod_dir))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
