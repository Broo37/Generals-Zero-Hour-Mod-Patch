"""Build the Unit Lookup page: one offline HTML file of every Chaos v49 unit and building, for the phone. Type a
name, see its numbers (the Cameo Names tooltip lines), who builds it, its armor, Chaos's own Strong/Weak lines and
which of your general's units beat it.

usage: python -I build_unit_lookup.py [--out <file>] [--xlsx <file>] [--chaos <Chaos v49 folder>] [--game <ZH folder>]
Writes dist\\unit-lookup.html and dist\\unit-wiki.xlsx, the Excel sheet of every unit (Unit Wiki, 2026-12-09); both
are full of Chaos's names and numbers, so never committed. Copy the page to the phone
and open it in Chrome; see docs/unit-lookup.md. Chaos's and the game's archives are only read. Rebuild after a Chaos update.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_cameo_names import CHAOS_DIR, GAME_DIR  # noqa: E402
from tools.cameo_names import Chaos  # noqa: E402
from tools.unit_lookup import build_data, page_html  # noqa: E402
from tools.unit_wiki import write_xlsx  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(HERE, "dist", "unit-lookup.html")
DEFAULT_XLSX = os.path.join(HERE, "dist", "unit-wiki.xlsx")


def build(chaos_dir, game_dir, out_path, xlsx_path=DEFAULT_XLSX):
    """Write the page to out_path and the Excel sheet to xlsx_path; returns the counts (generals, cards, hidden
    buttons), the page's size in bytes and the sheet's card rows."""
    data = build_data(Chaos(chaos_dir, game_dir))
    html = page_html(data).encode("utf-8")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(html)
    os.makedirs(os.path.dirname(os.path.abspath(xlsx_path)), exist_ok=True)
    rows = write_xlsx(data, xlsx_path)
    return dict(data["counts"], bytes=len(html), rows=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--xlsx", default=DEFAULT_XLSX)
    ap.add_argument("--chaos", default=CHAOS_DIR)
    ap.add_argument("--game", default=GAME_DIR)
    args = ap.parse_args()
    counts = build(args.chaos, args.game, args.out, args.xlsx)
    print(f"{counts['generals']} generals, {counts['cards']} cards ({counts['hidden']} hidden build buttons skipped)")
    print(f"{counts['bytes']:,} bytes -> {os.path.abspath(args.out)}")
    print(f"{counts['rows']} rows -> {os.path.abspath(args.xlsx)}")


if __name__ == "__main__":
    main()
