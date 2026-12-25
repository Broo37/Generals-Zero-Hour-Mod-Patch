"""Copy Shockwave Chaos v49 + the Chaos add-ons switched on in GenLauncher into Generals Vanguard's Mods folder.

    python -I build_vanguard_chaos.py            # mirror GenLauncher's add-on switches
    python -I build_vanguard_chaos.py --names      # only gxmodlist.txt (names for our own build's MODS list)
    python -I build_vanguard_chaos.py --dry-run  # only show what it would do

Needs no admin: it reads the game folder and writes Documents\\GeneralsX\\GeneralsZH\\Mods\\Shockwave Chaos.
It also copies GenLauncher's maps that Vanguard lacks or holds different (our changed mission copies) into
Vanguard's Maps folder; a map it replaces goes to Maps_backup_<date time> first, and nothing is deleted.
Re-run after a Chaos update, after rebuilding an add-on or a mission copy, or after switching add-ons in GenLauncher.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools import vanguard_mod as vm  # noqa: E402


def warn(mod_dir, archives, loose=(), emptied=()):
    """What would still stop the launcher or the game: loose files in the mod folder, game-folder files covering
    ours, or a unit file that makes Vanguard skip Chaos's unit subfolders."""
    bad = 0
    gone = {n.lower() for n in emptied}
    triggers = [n for n in vm.top_level_only_triggers(archives, vm.OVERLAY_DIR) if n.lower() not in gone]
    if triggers:
        bad = 1
        print("WARNING: Vanguard would load only the top level of Data\\INI\\Object (Chaos's units missing), because of:")
        for rel in triggers:
            print(f"  {rel}")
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


def maps(dry_run):
    """Copy GenLauncher's maps that Vanguard lacks or holds different; print what (would have) happened."""
    dst = vm.vanguard_maps_dir()
    backup = os.path.join(os.path.dirname(dst), "Maps_backup_" + time.strftime("%Y-%m-%d_%H%M%S"))
    done = vm.sync_maps(vm.GENLAUNCHER_MAPS, dst, backup, dry_run=dry_run)
    verb = "would copy" if dry_run else "copied"
    print(f"maps: {verb} {len(done['added'])} new and {len(done['replaced'])} changed files into {dst}")
    for top, n in sorted(vm.map_folders(done["added"]).items(), key=lambda kv: kv[0].lower()):
        print(f"  add     {top} ({n} files)")
    for top, n in sorted(vm.map_folders(done["replaced"]).items(), key=lambda kv: kv[0].lower()):
        print(f"  update  {top} ({n} files)")
    if done["replaced"] and not dry_run:
        print(f"  the replaced files are in {backup}")


def main(argv):
    with open(vm.YAML, encoding="utf-8") as f:
        addons = vm.selected_addons(f.read())
    paths = vm.chaos_archives(vm.GAME_DIR, addons)
    loose = vm.chaos_loose_files(vm.GAME_DIR)
    fixes = vm.vanguard_fixes(vm.GAME_DIR, vm.OVERLAY_DIR, paths)
    emoji = vm.emoji_files()     # tooltip pictures for our own Vanguard build; other exes never ask for them
    mod_dir = os.path.join(vm.vanguard_mods_dir(), vm.MOD_NAME)
    print(f"add-ons on in GenLauncher: {', '.join(addons) or '(none)'}")
    print(f"mod folder: {mod_dir}")
    names = vm.target_names(paths)
    if "--dry-run" in argv:
        for src, name in sorted(names.items(), key=lambda kv: kv[1]):
            print(f"  {name}  <- {os.path.relpath(src, vm.GAME_DIR)}")
        extra = vm.extra_names(paths, loose, fixes, emoji)
        print(f"  {extra['emoji']}  <- {len(vm.EMOJI_NAMES)} tooltip pictures")
        for rel in sorted(loose):
            print(f"  {extra['loose']}  <- {rel}")
        if fixes:
            kinds = vm.describe_fixes(fixes, paths)
            print(f"  {extra['fixes']}  <- {len(kinds['emptied'])} files emptied, {len(kinds['restored'])} restored "
                  f"from the base game, {len(kinds['moved'])} moved: "
                  f"{', '.join(os.path.basename(n) for n in kinds['moved'])}")
            for n in kinds["edited"]:
                print(f"  {extra['fixes']}  <- edited {n}")
            flat = vm.flat_bullets_in(fixes)
            print(f"  {extra['fixes']}  <- flat bullets ({len(flat)}): {', '.join(flat)}")
            if vm.GAMEDATA_FIX in fixes:
                print(f"  {extra['fixes']}  <- {vm.GAMEDATA_FIX}:")
                for line in fixes[vm.GAMEDATA_FIX].decode("latin-1").splitlines():
                    if not line.startswith(";"):
                        print(f"      {line}")
        maps(dry_run=True)
        return warn(mod_dir, paths, loose, [n for n, v in fixes.items() if not v])
    if "--names" in argv:  # only the names file of the MODS list; no archive, font or map is touched
        vm.write_mod_list(mod_dir, paths, loose, fixes, emoji=emoji)
        return warn(mod_dir, vm.mod_archives(mod_dir))
    if b"LocalFontFile" in fixes.get(vm.LANGUAGE_INI, b""):
        vm.write_caption_font()      # first: the Language.ini in the fixes archive names this file
    vm.build(mod_dir, paths, loose, fixes, emoji=emoji)
    print(f"done: {len(names)} archives + {len(loose)} loose files packed in one more + {len(fixes)} Vanguard fixes "
          f"({len(vm.flat_bullets_in(fixes))} flat bullets)")
    maps(dry_run=False)
    return warn(mod_dir, vm.mod_archives(mod_dir))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
