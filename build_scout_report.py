"""Build the Scout Reports: one Obsidian note and one picture per mission, showing the enemy base at the start (groups
numbered closest first, defenses and their reach, hidden traps), the reinforcements and routes the mission script
uses, and (for udr's China Chaos Tank campaign, played as the Tank General) which of the player's units shoot farther.
The 9 Shockwave Chaos Generals Challenge maps get the same analysis with the answers once per playable general, since
the player can pick any general there.

usage: python -I build_scout_report.py [--maps <Maps folder>] [--out <folder>] [--chaos <Chaos v49 folder>]
                                       [--game <ZH folder>] [mission ...]
Missions default to China01..China12 Chaos Tank plus every Generals Challenge map; or name some ("China08 Chaos Tank",
"GC_ChemGeneral"). Writes to dist\\scout (made from the maps and Chaos's names, so never committed):
  China Chaos Tank\\<ChinaNN> - Scout Report.md and the index "China Chaos Tank - Scout Reports.md",
  Generals Challenge\\<GC Name> - Scout Report.md and the index "Generals Challenge - Scout Reports.md",
  Scout Maps\\<title> scout map.png (every picture in one folder).
The maps and Chaos's archives are only read. See docs/scout-report.md.
"""
import argparse
import collections
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_cameo_names import CHAOS_DIR, GAME_DIR  # noqa: E402
from tools import bigfile  # noqa: E402
from tools import cameo_names as cn  # noqa: E402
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
# (each playable general in its own folded box, Generals Challenge)
Job = collections.namedtuple("Job", "title mission ini preview notes_key campaign opponent answers")


def short(mission_name):
    """"China06" of "China06 Chaos Tank"."""
    return mission_name.split()[0]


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


def china_job(maps_dir, name):
    """The Job of one of udr's missions in the user's Maps folder ("China06 Chaos Tank")."""
    folder = os.path.join(maps_dir, name)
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
    return Job(short(name), mission, ini, _find(folder, name + ".tga"), short(name), CHINA_CAMPAIGN, "", "own")


def challenge_job(gib, folder):
    """The Job of one Generals Challenge map read out of Chaos's archive ("GC_ChemGeneral"); these maps have no
    preview picture, so the picture is drawn from the height map and the water."""
    title, who = next((t, w) for f, t, w in CHALLENGE if f.lower() == folder.lower())
    raw = bigfile.read_file(gib, f"maps\\{folder}\\{folder}.map")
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
    lines = [f"# 🔭 {index}", "", f"**Campaign:** {about}", f"**Last Updated:** {made}", "",
             "One scout report per mission: the enemy base at the start, its groups closest first, hidden traps, "
             "and what the mission script sends. Read from the map files, not checked in a real match yet. "
             f"The pictures are in the {PICTURES} folder.", "",
             "---", "", *glance_rows(entries), "## 🗺️ Missions", "",
             "| Mission | " + ("Opponent | " if who else "") + "Enemy objects | Defenses | Hidden traps | Superweapon |",
             "|---|" + ("---|" if who else "") + "---|---|---|---|"]
    for e in entries:
        lines.append(f"| [[{e['note']}]] | " + (f"{e.get('who', '')} | " if who else "")
                     + f"{e['enemy']} | {e['defenses']} | {e['traps']} | {e['supers'] or '—'} |")
    lines += ["", "---", "", "## 🔁 Rebuild", "",
              "From the project folder: `python -I build_scout_report.py`, then copy `dist\\scout` into "
              "`Game\\Generals`.", ""]
    return "\n".join(lines)


def build_job(catalog, job, out_dir, folder, made):
    """Write one job's note into out_dir/folder and its picture into out_dir/PICTURES; returns its index entry."""
    mission = job.mission
    notes = scout_notes.for_mission(job.notes_key)
    scout = sr.build_scout(catalog, mission, job.ini, notes, answers=job.answers)
    scout_picture.draw(mission, scout, os.path.join(out_dir, PICTURES, picture_name(job.title)),
                       preview=job.preview, title=f"{job.title} — the enemy at the start (north up, like the minimap)")
    with open(os.path.join(out_dir, folder, note_name(job.title) + ".md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(sr.note_markdown(job.title, mission, scout, picture_name(job.title), made, campaign=job.campaign,
                                 opponent=job.opponent))
    enemy = mission.enemy_things()
    cats = [catalog.get(t.template).category for t in enemy]
    supers = sorted({catalog.get(t.template).name for t in enemy
                     if catalog.get(t.template).category == "superweapon"})
    return {"note": note_name(job.title), "title": job.title, "who": job.opponent, "enemy": len(enemy),
            "defenses": cats.count("defense"), "traps": cats.count("trap"), "supers": ", ".join(supers),
            "groups": len(scout["groups"]), "glance": notes["glance"]}


def build(maps_dir, missions, out_dir, chaos_dir, game_dir, today=None, challenges=None):
    """Write the notes, pictures and indexes of the named China missions and Generals Challenge maps (challenges:
    map folder names; None = all 9) to out_dir; returns the index entries."""
    catalog = sr.Catalog(cn.Chaos(chaos_dir, game_dir))
    made = made_date(today)
    challenges = [f for f, _t, _w in CHALLENGE] if challenges is None else list(challenges)
    os.makedirs(os.path.join(out_dir, PICTURES), exist_ok=True)
    entries = []
    for (folder, index, about), jobs in ((CHINA, [lambda n=n: china_job(maps_dir, n) for n in missions]),
                                         (CHALLENGE_SET, [lambda f=f: challenge_job(
                                             os.path.join(chaos_dir, CHALLENGE_ARCHIVE), f) for f in challenges])):
        if not jobs:
            continue
        os.makedirs(os.path.join(out_dir, folder), exist_ok=True)
        done = [build_job(catalog, make(), out_dir, folder, made) for make in jobs]
        with open(os.path.join(out_dir, folder, index + ".md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(index_markdown(index, about, done, made))
        entries += done
    return entries


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("missions", nargs="*")
    ap.add_argument("--maps", default=MAPS_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    args = ap.parse_args()
    china = [m for m in args.missions if not m.upper().startswith("GC_")]
    gc = [m for m in args.missions if m.upper().startswith("GC_")]
    if not args.missions:
        china, gc = list(DEFAULT_MISSIONS), None
    for e in build(args.maps, china, args.out, args.chaos, args.game, challenges=gc):
        print(f"{e['note']}: {e['enemy']} enemy objects, {e['defenses']} defenses, {e['traps']} traps, "
              f"{e['groups']} groups" + (f", superweapon: {e['supers']}" if e["supers"] else ""))
    print(f"-> {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
