"""Build the Scout Reports: one Obsidian note and one picture per mission, showing the enemy base at the start (groups
numbered closest first, defenses and their reach, hidden traps), the reinforcements and routes the mission script
uses, and (for udr's China campaigns, played as the Tank General or the Artillery General) which of the player's units
shoot farther. The 9 Shockwave Chaos Generals Challenge maps get the same analysis with the answers once per playable
general, since the player can pick any general there. udr's China Chaos Artillery notes also get "Why It's Hard"
(what the map gives the enemy, what makes it build and strike) and, for missions with a second map, "Versions".
Every Artillery note and China10 Tank also get a hand-written "How to Beat It"; every Tank and Artillery note links
udr's ModDB page. udr's GLA Chaos Stealth campaign (GLA01..GLA12, played as the Stealth General; GLA01 as plain GLA)
gets all of it: Why It's Hard, How to Beat It and the ModDB link.

usage: python -I build_scout_report.py [--maps <Maps folder>] [--out <folder>] [--chaos <Chaos v49 folder>]
                                       [--game <ZH folder>] [--set tank|challenge|artillery|stealth ...]
                                       [mission ...]
Missions default to all four collections: China01..China12 Chaos Tank, every Generals Challenge map, China 01..12
Artillery and GLA01..12 Stealth; --set builds only the named collections; or name some missions ("China08 Chaos Tank",
"GC_ChemGeneral", "China 05 Artillery", "GLA06 Stealth"). Writes to dist\\scout (made from the maps and Chaos's names,
so never committed):
  China Chaos Tank\\<ChinaNN> - Scout Report.md and the index "China Chaos Tank - Scout Reports.md",
  Generals Challenge\\<GC Name> - Scout Report.md and the index "Generals Challenge - Scout Reports.md",
  China Chaos Artillery\\China NN Artillery - Scout Report.md and the index "China Chaos Artillery - Scout Reports.md",
  GLA Chaos Stealth\\GLANN Stealth - Scout Report.md and the index "GLA Chaos Stealth - Scout Reports.md",
  Scout Maps\\<title> scout map.png (every picture in one folder).
The maps and Chaos's archives are only read. See docs/scout-report.md.
"""
import argparse
import collections
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_cameo_names import CHAOS_DIR, GAME_DIR  # noqa: E402
from tools import bigfile  # noqa: E402
from tools import cameo_names as cn  # noqa: E402
from tools import mapcopy  # noqa: E402
from tools import scout_hard  # noqa: E402
from tools import scout_notes  # noqa: E402
from tools import scout_picture  # noqa: E402
from tools import scout_report as sr  # noqa: E402
from tools.scout_mission import Mission  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MAPS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Command and Conquer Generals Zero Hour Data", "Maps")
DEFAULT_OUT = os.path.join(HERE, "dist", "scout")
DEFAULT_MISSIONS = tuple(f"China{n:02d} Chaos Tank" for n in range(1, 13))
PICTURES = "Scout Maps"                     # every picture, both collections, in this one folder

CHINA = ("China Chaos Tank", "China Chaos Tank - Scout Reports", "udr's China Chaos Tank (Tank General)")
CHALLENGE_SET = ("Generals Challenge", "Generals Challenge - Scout Reports", "Shockwave Chaos v49 Generals Challenge")
CHINA_CAMPAIGN = "udr's China Chaos Tank campaign"
ARTILLERY_SET = ("China Chaos Artillery", "China Chaos Artillery - Scout Reports",
                 "udr's China Chaos Artillery (Artillery General; Chaos v49 calls it China Scumbag Artillery)")
ARTILLERY_CAMPAIGN = "udr's China Chaos Artillery campaign"
# mission number, main map folder (udr's spelling), its label, ((version label, version map folder), ...)
ARTILLERY = (
    (1, "China 01 Chaos Artility General - Fully Unlocked", "Fully Unlocked (udr's)",
     (("Soft (our copy)", "China 01 Chaos Artillery General - Soft"),)),
    (2, "China 02 Chaos Artillery General - Fully Unlocked HARD", "Fully Unlocked HARD",
     (("Fully Unlocked EASY", "China 02 Chaos Artillery General - Fully Unlocked EASY"),)),
    (3, "China 03 Chaos Artillery General - Fully Unlocked", "Fully Unlocked",
     (("Fully Unlocked - Easy", "China 03 Chaos Artillery General - Fully Unlocked - Easy"),)),
    (4, "China 04 Chaos Artillery General - Hard & Locked", "Hard & Locked",
     (("Easy & Unlocked", "China 04 Chaos Artillery General - Easy & Unlocked"),)),
    (5, "China 05 Chaos Artillery General", "the main map",
     (("Easy Mode", "China 05 Chaos Artillery General - Easy Mode"),)),
    (6, "China 06 Chaos Artillery General - Hard & Locked", "Hard & Locked",
     (("Easy & Unlocked", "China 06 Chaos Artillery General - Easy & Unlocked"),)),
    (7, "China 07 Chaos Artillery General", "the main map", (("Easy", "China 07 Chaos Artillery General - Easy"),)),
    (8, "China 08 Chaos Artillery General", "the main map", (("Easy", "China 08 Chaos Artillery General - Easy"),)),
    (9, "China 09 Chaos Artillery General", "the main map", (("Easy", "China 09 Chaos Artillery General - Easy"),)),
    (10, "China 10 Chaos Artillery General", "the main map", ()),
    (11, "China 11 Chaos Artillery General", "the main map", ()),
    (12, "China 12 Chaos Artillery General", "the main map", ()),
)
# udr's ModDB page of each Artillery mission (title, address), among the C&C: ShockWave mod's addons; one upload holds
# China 10, 11 and 12. Copied from the addons list 2026-12-06.
MODDB_ADDONS = "https://www.moddb.com/mods/cc-shockwave/addons/"
_MODDB_101112 = ("China 10+11+12 Chaos Artillery General", "china-101112-chaos-artillery-general")
ARTILLERY_PAGES = {
    1: ("China 01 Chaos Artility General - Fully Unlocked", "china-01-chaos-artility-general-fully-unlocked"),
    2: ("China 02 Chaos Artillery General Fully Unlocked", "china-02-chaos-artillery-general-fully-unlocked"),
    3: ("China 03 Chaos Artillery General Fully Unlocked", "china-03-chaos-artillery-general-fully-unlocked"),
    4: ("China 04 Chaos Artillery General", "china-04-chaos-artillery-general"),
    5: ("China 05 Chaos Artillery General Fully Unlocked", "china-05-chaos-artillery-general"),
    6: ("China 06 Chaos Artillery General", "china-06-chaos-artillery-general"),
    7: ("China 07 Chaos Artillery General Fully Unlocked", "china-07-chaos-artillery-general"),
    8: ("China 08 Chaos Artillery General - Fully Unlocked", "china-08-chaos-artillery-general"),
    9: ("China 09 Chaos Artillery General - Fully Unlocked", "china-09-chaos-artillery-general-fully-unlocked"),
    10: _MODDB_101112, 11: _MODDB_101112, 12: _MODDB_101112,
}
# udr's whole China Chaos Tank campaign is one ModDB addon (uploaded by Udr, added Mar 24th, 2024): (title, address)
TANK_PAGE = ("Shockwave Chaos Tank commander China Original+ZH campaigns Ver1",
             "shockwave-chaos-tank-commander-china-originalzh-campaigns-ver1")
STEALTH_SET = ("GLA Chaos Stealth", "GLA Chaos Stealth - Scout Reports",
               "udr's GLA Chaos Stealth (Stealth General; Chaos v49 calls it GLA Sneaki)")
STEALTH_CAMPAIGN = "udr's GLA Chaos Stealth campaign"
STEALTH = tuple(range(1, 13))
# udr's whole GLA Chaos Stealth campaign (Ver2, the user's maps) is one ModDB addon (uploaded by Udr, added May 9th,
# 2024; read 2026-12-08 in a browser): (title, address)
STEALTH_PAGE = ("Shockwave Chaos Stealth commander GLA Original+ZH campaigns Ver2 (harder)",
                "shockwave-chaos-stealth-commander-gla-originalzh-campaigns-ver2-harder-and-bet")
# how a note's Your Answers names the player's side, by the mission's player faction
GENERAL_NAMES = {"FactionChinaTankGeneral": "Tank General", "FactionChinaSpecialWeaponsGeneral": "Artillery General",
                 "FactionGLAStealthGeneral": "Stealth General", "FactionGLA": "plain GLA (no general)"}
SETS = ("tank", "challenge", "artillery", "stealth")
CHALLENGE_CAMPAIGN = "Shockwave Chaos v49 Generals Challenge"
CHALLENGE_ARCHIVE = "!Shw_Challenge.gib"
# map folder, short title, opponent; the boss last
CHALLENGE = (("GC_ChemGeneral", "GC Thrax", "Dr. Thrax (Toxin General)"),
             ("GC_NukeGeneral", "GC Tao", "General Tao (Nuke General)"),
             ("GC_DemolitionGeneral", "GC Juhziz", "Dr. Juhziz (Demolition General)"),
             ("GC_TankGeneral", "GC Kwai", "General Kwai (Tank General)"),
             ("GC_Stealth", "GC Kassad", "Prince Kassad (Stealth General)"),
             ("GC_LaserGeneral", "GC Townes", "General Townes (Laser General)"),
             ("GC_SuperWeaponsGeneral", "GC Alexander", "General Alexander (Superweapon General)"),
             ("GC_AirGeneral", "GC Granger", "General Granger (Air Force General)"),
             ("GC_ChinaBoss", "GC Leang", "General Leang (the final boss)"))

# title: note and picture name; notes_key: scout_notes key; answers: "own" (the mission's general, China) or "every"
# (each playable general in its own folded box, Generals Challenge); general: the "own" general's name in the note;
# hard: whether the note gets Why It's Hard; main_label and versions ([(label, Mission, map.ini text)]): the Versions
# part; download: the note's Download line (markdown), moddb: the address for the index's ModDB column
Job = collections.namedtuple("Job", "title mission ini preview notes_key campaign opponent answers general hard "
                                    "main_label versions download moddb",
                             defaults=("Tank General", False, "", (), "", ""))


def short(mission_name):
    """"China06" of "China06 Chaos Tank"."""
    return mission_name.split()[0]


def artillery_title(n):
    """"China 05 Artillery": the note, picture and notes key of Artillery mission n (apart from the Tank notes)."""
    return f"China {n:02d} Artillery"


def artillery_number(name):
    """The Artillery mission number of "China 05 Artillery", "China 05" + "Artillery" in a map folder name, or None."""
    m = re.match(r"(?i)^China (\d\d) (?:Artillery$|Chaos Arti)", name.strip())
    return int(m.group(1)) if m else None


def stealth_title(n):
    """"GLA06 Stealth": the note, picture and notes key of GLA Chaos Stealth mission n."""
    return f"GLA{n:02d} Stealth"


def stealth_folder(n):
    """The map folder of GLA Chaos Stealth mission n ("GLA06 Chaos Stealth Ver2")."""
    return f"GLA{n:02d} Chaos Stealth Ver2"


def stealth_number(name):
    """The GLA Chaos Stealth mission number of "GLA06 Stealth" or "GLA06 Chaos Stealth Ver2", or None."""
    m = re.match(r"(?i)^GLA(\d\d) (?:Stealth$|Chaos Stealth)", name.strip())
    return int(m.group(1)) if m else None


def general_name(faction):
    """How the note names the player's side in Your Answers ("Stealth General")."""
    return GENERAL_NAMES.get(faction, "Tank General")


def note_name(title):
    return f"{title} - Scout Report"


def picture_name(title):
    return f"{title} scout map.png"


def _find(folder, *names):
    """The first file in folder whose name matches one of names, ignoring case, or None."""
    if not os.path.isdir(folder):
        return None
    files = {f.lower(): f for f in os.listdir(folder)}
    for n in names:
        if n.lower() in files:
            return os.path.join(folder, files[n.lower()])
    return None


def load_map(maps_dir, name):
    """(Mission, map.ini text or "", preview picture path or None) of the map folder name in the Maps folder; the map
    file is the one named after its folder (China 12's folder also holds a stray map of another pack). A map the
    user moved to a backup next to Maps is read there (mapcopy.source_folder)."""
    folder = mapcopy.source_folder(maps_dir, name)
    map_path = _find(folder, name + ".map")
    if not map_path:
        raise FileNotFoundError(f"{os.path.join(folder, name + '.map')} not found")
    with open(map_path, "rb") as f:
        mission = Mission(name, f.read())
    ini_path = _find(folder, "map.ini")
    ini = ""
    if ini_path:
        with open(ini_path, encoding="latin-1") as f:
            ini = f.read()
    return mission, ini, _find(folder, name + ".tga")


def artillery_page(n):
    """The address of udr's ModDB page of Artillery mission n."""
    return MODDB_ADDONS + ARTILLERY_PAGES[n][1]


def artillery_download(n):
    """The Download line of Artillery mission n's note: a link to udr's ModDB page."""
    return (f"[{ARTILLERY_PAGES[n][0]}]({artillery_page(n)}) on ModDB, udr's upload"
            + (" (one download for China 10, 11 and 12)" if ARTILLERY_PAGES[n] is _MODDB_101112 else ""))


def tank_page():
    """The address of udr's ModDB page of the China Chaos Tank campaign (all 12 missions)."""
    return MODDB_ADDONS + TANK_PAGE[1]


def tank_download():
    """The Download line of every China Chaos Tank note: a link to udr's one ModDB page for the whole campaign."""
    return (f"[{TANK_PAGE[0]}]({tank_page()}) on ModDB, udr's upload "
            "(one download for the whole China Chaos Tank campaign)")


def stealth_page():
    """The address of udr's ModDB page of the GLA Chaos Stealth campaign (all 12 missions, Ver2)."""
    return MODDB_ADDONS + STEALTH_PAGE[1]


def stealth_download():
    """The Download line of every GLA Chaos Stealth note: a link to udr's one ModDB page for the whole campaign."""
    return (f"[{STEALTH_PAGE[0]}]({stealth_page()}) on ModDB, udr's upload "
            "(one download for the whole GLA Chaos Stealth campaign)")


def artillery_maps(n):
    """The map folder names of Artillery mission n: its main map, then its version maps."""
    _n, main, _label, versions = next(a for a in ARTILLERY if a[0] == n)
    return [main] + [folder for _v, folder in versions]


def missing_maps(maps_dir, missions=(), artillery=(), stealth=()):
    """The map files (paths) of the named Tank missions, Artillery mission numbers (main and version maps) and GLA
    Chaos Stealth mission numbers that are neither in the Maps folder nor in a backup next to it."""
    names = list(missions) + [m for n in artillery for m in artillery_maps(n)] + [stealth_folder(n) for n in stealth]
    return [os.path.join(maps_dir, m, m + ".map") for m in names
            if not _find(mapcopy.source_folder(maps_dir, m), m + ".map")]


def challenge_path(folder):
    """The map's name inside the Generals Challenge archive."""
    return f"maps\\{folder}\\{folder}.map"


def missing_challenges(chaos_dir, challenges):
    """What is missing for the named Generals Challenge maps: the archive itself, each map not in its index, and
    names that are not Challenge maps at all."""
    if not challenges:
        return []
    archive = os.path.join(chaos_dir, CHALLENGE_ARCHIVE)
    known = {f.lower() for f, _t, _w in CHALLENGE}
    out = [f"{f}: not a Generals Challenge map" for f in challenges if f.lower() not in known]
    if not os.path.isfile(archive):
        return out + [archive]
    inside = {name.lower() for name, _o, _s in bigfile.read_entries(archive)}
    return out + [f"{archive}: {challenge_path(f)}" for f in challenges
                  if f.lower() in known and challenge_path(f).lower() not in inside]


def china_job(maps_dir, name):
    """The Job of one of udr's missions in the user's Maps folder ("China06 Chaos Tank")."""
    mission, ini, preview = load_map(maps_dir, name)
    return Job(short(name), mission, ini, preview, short(name), CHINA_CAMPAIGN, "", "own",
               download=tank_download(), moddb=tank_page())


def artillery_job(maps_dir, n):
    """The Job of udr's China Chaos Artillery mission n (1-12): its main map, with its version maps for the Versions
    part."""
    _n, main, label, versions = next(a for a in ARTILLERY if a[0] == n)
    mission, ini, preview = load_map(maps_dir, main)
    loaded = []
    for vlabel, folder in versions:
        vm, vini, _p = load_map(maps_dir, folder)
        loaded.append((vlabel, vm, vini))
    title = artillery_title(n)
    return Job(title, mission, ini, preview, title, ARTILLERY_CAMPAIGN, "", "own", "Artillery General", True, label,
               tuple(loaded), artillery_download(n), artillery_page(n))


def stealth_job(maps_dir, n):
    """The Job of udr's GLA Chaos Stealth mission n (1-12): one map, no versions; Your Answers follow the map's player
    faction (GLA01: plain GLA, the others: the Stealth General)."""
    mission, ini, preview = load_map(maps_dir, stealth_folder(n))
    title = stealth_title(n)
    return Job(title, mission, ini, preview, title, STEALTH_CAMPAIGN, "", "own", general_name(mission.player.faction),
               True, "", (), stealth_download(), stealth_page())


def challenge_job(gib, folder):
    """The Job of one Generals Challenge map read out of Chaos's archive ("GC_ChemGeneral"); these maps have no
    preview picture, so the picture is drawn from the height map and the water."""
    title, who = next((t, w) for f, t, w in CHALLENGE if f.lower() == folder.lower())
    raw = bigfile.read_file(gib, challenge_path(folder))
    try:
        ini = bigfile.read_file(gib, f"maps\\{folder}\\map.ini").decode("latin-1")
    except KeyError:
        ini = ""
    return Job(title, Mission(folder, raw), ini, None, folder, CHALLENGE_CAMPAIGN, who, "every")


def made_date(today=None):
    d = today or datetime.date.today()
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def glance_rows(entries):
    """The At a Glance table (what wins each mission, what is worth knowing first) of the entries that have one."""
    rows = [e for e in entries if e.get("glance")]
    if not rows:
        return []
    lines = ["## 🎯 At a Glance", "",
             "What wins each mission and what is worth knowing first, shortened from each note's How This Mission "
             "Plays (read from the mission script, not checked in a real match yet).", "",
             "| Mission | To win | Worth knowing |", "|---|---|---|"]
    for e in rows:
        g = e["glance"]
        lines.append(f"| [[{e['note']}\\|{e.get('title', e['note'])}]] | {g.win} | "
                     + "<br>".join(f"• {t}" for t in g.tips) + " |")
    return lines + ["", "---", ""]


def index_markdown(index, about, entries, made):
    """The index note of one collection: the At a Glance table when the notes have one, then one row per note (its
    link, the opponent when known, enemy count, defenses, traps, superweapons)."""
    who = any(e.get("who") for e in entries)
    moddb = any(e.get("moddb") for e in entries)
    lines = [f"# 🔭 {index}", "", f"**Campaign:** {about}", f"**Last Updated:** {made}", "",
             "One scout report per mission: the enemy base at the start, its groups closest first, hidden traps, "
             "and what the mission script sends. Read from the map files, not checked in a real match yet. "
             f"The pictures are in the {PICTURES} folder.", "",
             "---", "", *glance_rows(entries), "## 🗺️ Missions", "",
             "| Mission | " + ("Opponent | " if who else "") + "Enemy objects | Defenses | Hidden traps | Superweapon |"
             + (" ModDB |" if moddb else ""),
             "|---|" + ("---|" if who else "") + "---|---|---|---|" + ("---|" if moddb else "")]
    for e in entries:
        lines.append(f"| [[{e['note']}]] | " + (f"{e.get('who', '')} | " if who else "")
                     + f"{e['enemy']} | {e['defenses']} | {e['traps']} | {e['supers'] or '—'} |"
                     + ((f" [page]({e['moddb']}) |" if e.get("moddb") else " — |") if moddb else ""))
    lines += ["", "---", "", "## 🔁 Rebuild", "",
              "From the project folder: `python -I build_scout_report.py`, then copy `dist\\scout` into "
              "`Game\\Generals`.", ""]
    return "\n".join(lines)


def beat_label(job):
    """How the How to Beat It part names the main map: its label ("Hard & Locked"; a bracketed tail becomes a comma
    part, "Fully Unlocked, udr's", so the brackets do not nest), or its map name when the label is just "the main
    map"."""
    if job.main_label in ("", "the main map"):
        return job.mission.name
    return re.sub(r" \((.*)\)$", r", \1", job.main_label)


def beat_map(job):
    """Which map the How to Beat It part is for: "the main map" of a mission with version maps (it has a main
    label), "this map" of a mission with one map (a Tank mission)."""
    return "the main map" if job.main_label else "this map"


def build_job(catalog, job, out_dir, folder, made):
    """Write one job's note into out_dir/folder and its picture into out_dir/PICTURES; returns its index entry."""
    mission = job.mission
    notes = scout_notes.for_mission(job.notes_key)
    scout = sr.build_scout(catalog, mission, job.ini, notes, answers=job.answers)
    scout["general"] = job.general
    if job.hard:
        scout["hard"] = scout_hard.why_hard(mission, job.ini, catalog)
    scout["beat"] = notes["beat"]
    scout["beat_label"] = beat_label(job)
    scout["beat_map"] = beat_map(job)
    scout["versions"] = [(label, vm.name, notes["versions"].get(label, []),
                          scout_hard.version_diff(mission, job.ini, vm, vini, catalog, job.main_label or "the main map",
                                                  "this version"))
                         for label, vm, vini in job.versions]
    scout_picture.draw(mission, scout, os.path.join(out_dir, PICTURES, picture_name(job.title)),
                       preview=job.preview, title=f"{job.title} — the enemy at the start (north up, like the minimap)")
    with open(os.path.join(out_dir, folder, note_name(job.title) + ".md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(sr.note_markdown(job.title, mission, scout, picture_name(job.title), made, campaign=job.campaign,
                                 opponent=job.opponent, download=job.download))
    enemy = mission.enemy_things()
    cats = [catalog.get(t.template).category for t in enemy]
    supers = sorted({catalog.get(t.template).name for t in enemy
                     if catalog.get(t.template).category == "superweapon"})
    return {"note": note_name(job.title), "title": job.title, "who": job.opponent, "enemy": len(enemy),
            "defenses": cats.count("defense"), "traps": cats.count("trap"), "supers": ", ".join(supers),
            "groups": len(scout["groups"]), "glance": notes["glance"], "moddb": job.moddb}


def build(maps_dir, missions, out_dir, chaos_dir, game_dir, today=None, challenges=None, artillery=(), stealth=()):
    """Write the notes, pictures and indexes of the named China Chaos Tank missions, Generals Challenge maps
    (challenges: map folder names; None = all 9), China Chaos Artillery missions (artillery: mission numbers;
    None = all 12) and GLA Chaos Stealth missions (stealth: mission numbers; None = all 12) to out_dir; returns the
    index entries."""
    challenges = [f for f, _t, _w in CHALLENGE] if challenges is None else list(challenges)
    artillery = [a[0] for a in ARTILLERY] if artillery is None else list(artillery)
    stealth = list(STEALTH) if stealth is None else list(stealth)
    missing = missing_maps(maps_dir, missions, artillery, stealth)
    missing += missing_challenges(chaos_dir, challenges)
    if missing:          # checked before anything is written
        raise FileNotFoundError(f"{len(missing)} file(s) not found, nothing written: " + "; ".join(missing[:3])
                                + ("; ..." if len(missing) > 3 else ""))
    catalog = sr.Catalog(cn.Chaos(chaos_dir, game_dir))
    made = made_date(today)
    os.makedirs(os.path.join(out_dir, PICTURES), exist_ok=True)
    entries = []
    for (folder, index, about), jobs in ((CHINA, [lambda n=n: china_job(maps_dir, n) for n in missions]),
                                         (CHALLENGE_SET, [lambda f=f: challenge_job(
                                             os.path.join(chaos_dir, CHALLENGE_ARCHIVE), f) for f in challenges]),
                                         (ARTILLERY_SET, [lambda n=n: artillery_job(maps_dir, n) for n in artillery]),
                                         (STEALTH_SET, [lambda n=n: stealth_job(maps_dir, n) for n in stealth])):
        if not jobs:
            continue
        os.makedirs(os.path.join(out_dir, folder), exist_ok=True)
        done = [build_job(catalog, make(), out_dir, folder, made) for make in jobs]
        with open(os.path.join(out_dir, folder, index + ".md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(index_markdown(index, about, done, made))
        entries += done
    return entries


def pick(missions, sets=None):
    """(Tank mission names, Challenge folders or None for all, Artillery numbers or None for all, GLA Chaos Stealth
    numbers or None for all) to build from the command line's mission names and --set choices: named missions go to
    their collection; with no names, every mission of the chosen collections (all four when none is chosen)."""
    if missions:
        art = [artillery_number(m) for m in missions if artillery_number(m)]
        slth = [stealth_number(m) for m in missions if stealth_number(m)]
        gc = [m for m in missions if m.upper().startswith("GC_")]
        china = [m for m in missions if not m.upper().startswith("GC_") and not artillery_number(m)
                 and not stealth_number(m)]
        return china, gc, art, slth
    sets = set(sets or SETS)
    return (list(DEFAULT_MISSIONS) if "tank" in sets else [], None if "challenge" in sets else [],
            None if "artillery" in sets else [], None if "stealth" in sets else [])


def plan(maps_dir, missions, sets):
    """pick(), and a note: with no names and no --set, a Maps folder without the whole Artillery pack or the whole
    GLA Chaos Stealth pack skips that collection (the note says so) instead of failing; asked for by name or --set,
    it is built or fails."""
    china, gc, art, slth = pick(missions, sets)
    notes = []
    if not missions and not sets:
        missing = missing_maps(maps_dir, artillery=[a[0] for a in ARTILLERY])
        if art is None and missing:
            art = []
            notes.append(f"China Chaos Artillery skipped: {len(missing)} of its maps are not in {maps_dir} "
                         f"(first: {missing[0]}). Use --set artillery to build it on its own.")
        missing = missing_maps(maps_dir, stealth=STEALTH)
        if slth is None and missing:
            slth = []
            notes.append(f"GLA Chaos Stealth skipped: {len(missing)} of its maps are not in {maps_dir} "
                         f"(first: {missing[0]}). Use --set stealth to build it on its own.")
    return china, gc, art, slth, "\n".join(notes)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("missions", nargs="*")
    ap.add_argument("--maps", default=MAPS_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    ap.add_argument("--set", action="append", choices=SETS, dest="sets",
                    help="build only this collection (can be given more than once)")
    args = ap.parse_args()
    china, gc, art, slth, note = plan(args.maps, args.missions, args.sets)
    if note:
        print(note)
    try:
        entries = build(args.maps, china, args.out, args.chaos, args.game, challenges=gc, artillery=art,
                        stealth=slth)
    except FileNotFoundError as e:
        sys.exit(str(e))
    for e in entries:
        print(f"{e['note']}: {e['enemy']} enemy objects, {e['defenses']} defenses, {e['traps']} traps, "
              f"{e['groups']} groups" + (f", superweapon: {e['supers']}" if e["supers"] else ""))
    print(f"-> {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
