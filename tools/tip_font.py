"""Cameo Names Tactical's tooltip fonts (docs/superpowers/specs/2026-12-03-tactical-tip-font-design.md; Contra's:
docs/superpowers/specs/2026-12-04-contra-tip-font-design.md).

Generals.str is read one byte per character (GameText.cpp translateCopy), so a tooltip can only name the 256 Latin-1
characters. Each font is a cut-down, renamed copy of a Nerd Font in which 15 Latin-1 characters the mod's text never
uses draw icons: the Tactical look writes them before our own words (iconize, mark_icons) and names the font in its
copy of the tooltip box (popup_wnd). Chaos's is "CCN Tip Mono", from Comic Shanns Mono Nerd Font Propo (MIT, fonts/);
Contra's is "CCN Tip Code", from Google Sans Code Nerd Font Propo (SIL OFL, fonts/), the same icons on the same
characters. The engine asks Windows for the font by name and draws one character at a time (render2dsentence.cpp), so
the font is installed for the user. fontTools is imported only where a font is built, so the Modern and Classic looks
and the Unit Lookup page (which import tools.cameo_names) build without it.
"""
import io
import os
import re

from tools import tooltip_marks

FAMILY = "CCN Tip Mono"
POSTSCRIPT = "CCNTipMono-Regular"
SIZE = 7          # the user's pick (2026-12-03), re-confirmed against today's Comic Sans MS 8: 23 px lines vs 29
SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "ComicShannsMonoNerdFontPropo-Regular.otf")
ARCHIVE = "!!!!!!ChaosTipFont.gib"   # six "!" sort before Ctrl Bar Pro's "!!!!!ControlBarPro SHW": its copy loses
FONT_FILE = "CCNTipMono.otf"
# Contra's Tactical look (2026-12-04): the user's "google sans nerd font"; TrueType, has every Latin-1 character
CODE_FAMILY = "CCN Tip Code"
CODE_POSTSCRIPT = "CCNTipCode-Regular"
CODE_SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts",
                           "GoogleSansCodeNerdFontPropo-Regular.ttf")
CODE_FILE = "CCNTipCode.ttf"
WND_NAME = "Window\\ControlBarPopupDescription.wnd"
SCREEN_W = 2560              # the user's screen (Options.ini Resolution = 2560 1600)
BOX_PX = 512 * SCREEN_W // 1920      # Ctrl Bar Pro's tooltip box, 512 wide at 1920x1080: 682 px
_ADJUST = min(2.0, 1 + (SCREEN_W / 800 - 1) * 0.7)    # GlobalLanguage::adjustFontSize, ResolutionFontAdjustment 0.7
# Only header templates scale their size with the screen (HeaderTemplate.cpp populateGameFonts); a .wnd FONT line is
# used as written (parseFont -> FontLibrary::getFont). The boxes drop their template, so FONT carries SIZE already
# scaled for the user's screen: 14, the same at every width from 2229 px up (the 2x cap), larger below that.
POINT = int(SIZE * _ADJUST)
EM_PX = round(POINT * 96 / 72)                        # FontCharsClass: -MulDiv(points, 96, 72): 19 px

# key: (Latin-1 character the text holds, the source font's code point whose glyph it draws); spec table
ICONS = {
    "arrow": ("\xa4", 0x2192),      # upgrade arrow, was " \xbb "
    "strong": ("\xa6", 0xF0D8),     # fa-caret_up, Tooltip Marks' "+ STRONG vs."
    "weak": ("\xa8", 0xF0D7),       # fa-caret_down, "- WEAK vs."
    "HP": ("\xac", 0xF004),         # fa-heart
    "Speed": ("\xaf", 0xF0E4),      # fa-tachometer
    "Build": ("\xb4", 0xF017),      # fa-clock
    "Range": ("\xb6", 0xF05B),      # fa-crosshairs
    "Dmg": ("\xb8", 0xF1E2),        # fa-bomb
    "Research": ("\xde", 0xF0C3),   # fa-flask
    "Cooldown": ("\xfe", 0xF254),   # fa-hourglass
    "Power": ("\xd0", 0xF0E7),      # fa-bolt
    "Seats": ("\xa2", 0xF0C0),      # fa-users (2026-12-06 seats design)
    "Garrison": ("\xa5", 0xF286),   # fa-fort-awesome
    "Max": ("\xa7", 0xF023),        # fa-lock
    "Affects": ("\xaa", 0xF140),    # fa-bullseye (2026-12-17 affects line design)
}
# characters Tactical's text uses that Comic Shanns lacks, drawn with another of its glyphs (else they draw nothing)
EXTRA = {"\xb7": 0x2022,            # the middle dot between fields: bullet
         "\xa9": 0xF1F9}            # Chaos's one copyright sign: fa-copyright

_WORDS = ("HP", "Speed", "Power", "Build", "Range", "Dmg", "Research", "Cooldown", "Seats", "Garrison", "Max")
_FIELD = re.compile(r"(^ *|: |\xb7 )(" + "|".join(_WORDS) + r")(?= [-+]?\d)")
_AFFECTS = re.compile(r"^( *)(?=Affects: )")      # the Affects line names units, so no number need follow
_ARIAL = 'FONT = NAME: "Arial", SIZE: 8, BOLD: 0;'
_LABEL = 'HEADERTEMPLATE = "LabelSmall";'
_BOX = re.compile(re.escape(_ARIAL) + r"(\s*)" + re.escape(_LABEL))


def iconize(line):
    """One of our tooltip lines with its icons: a field word that starts the line, follows ": " or the middle dot and
    is followed by a number gets its icon in front ("\xac HP 500"); the upgrade arrow " \xbb " becomes " \xa4 ".
    Words without a number after them ("Power Required: 1") stay as they are, but for a line that starts with
    "Affects: " (names or counts), which gets the bullseye."""
    line = _FIELD.sub(lambda m: m.group(1) + ICONS[m.group(2)][0] + " " + m.group(2), line)
    line = _AFFECTS.sub(lambda m: m.group(1) + ICONS["Affects"][0] + " ", line, count=1)
    return line.replace(" \xbb ", " " + ICONS["arrow"][0] + " ")


def mark_icons(text):
    """Tooltip Marks' "+ STRONG vs." / "- WEAK vs." with the caret icons instead of + and -."""
    return (text.replace(tooltip_marks.STRONG, ICONS["strong"][0] + tooltip_marks.STRONG[1:])
            .replace(tooltip_marks.WEAK, ICONS["weak"][0] + tooltip_marks.WEAK[1:]))


def check_unused(text):
    """ValueError when the text (Chaos's, before our icons) already holds an icon character: in the Tactical
    tooltip font it would draw an icon in Chaos's words."""
    found = [ch for ch, _cp in ICONS.values() if ch in text]
    if found:
        raise ValueError("icon characters already in Chaos's text: " + " ".join(found))


def popup_wnd(text, family=FAMILY):
    """The tooltip box (ControlBarPopupDescription.wnd text) with its three text boxes (name, cost, description)
    drawing our font `family`: each names Arial 8 and the LabelSmall header template, and at END the engine takes the
    template's font over FONT (GameWindowManagerScript.cpp; Chaos's LabelSmall is Comic Sans MS 8, Contra's
    GenArial 8), so each box gets FONT = our font at POINT and HEADERTEMPLATE = "[NONE]". Every other byte unchanged.
    ValueError unless exactly three boxes have that pair and no other line names Arial 8 or LabelSmall."""
    counts = (len(_BOX.findall(text)), text.count(_ARIAL), text.count(_LABEL))
    if counts != (3, 3, 3):
        raise ValueError("expected 3 text boxes with Arial 8 + LabelSmall in the tooltip box, found "
                         "%d (Arial 8 lines %d, LabelSmall lines %d)" % counts)
    ours = f'FONT = NAME: "{family}", SIZE: {POINT}, BOLD: 0;'
    return _BOX.sub(lambda m: ours + m.group(1) + 'HEADERTEMPLATE = "[NONE]";', text)


CAPTION_EXTRA = {"\xa0": 0x20, "\xb7": 0x2022}   # the source lacks them: no-break space, middle dot


def build_font(src=SOURCE, family=FAMILY, postscript=POSTSCRIPT, extra=EXTRA,
               origin="Comic Shanns Mono Nerd Font Propo", icons=ICONS, keep=None):
    """The font file bytes of `family` (default CCN Tip Mono, .otf; Contra's CCN Tip Code from CODE_SOURCE, .ttf):
    src cut down to ASCII, its Latin-1 and the glyphs ICONS and `extra` ({Latin-1 character: code point} for
    characters the source lacks) draw (`icons` in place of ICONS, `keep` in place of ASCII + Latin-1), each of those characters mapped to its glyph, every family / full / unique /
    PostScript / typographic family name renamed (`origin` named in the unique name; the copyright and license records
    kept)."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    font = TTFont(src)
    best = font.getBestCmap()
    drawn = {ord(ch): cp for ch, cp in list(icons.values()) + list(extra.items())}
    missing = [hex(cp) for cp in drawn.values() if cp not in best]
    if missing:
        raise ValueError(f"source font lacks {missing}")
    if keep is None:
        keep = list(range(0x20, 0x7F)) + [c for c in range(0xA0, 0x100) if c in best and c not in drawn]
    opts = subset.Options()
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.name_legacy = True
    opts.layout_features = []
    opts.notdef_outline = True
    # PfEd: FontForge's notes; BASE: Google Sans Code NF's is cut short (fontTools cannot read it) and GDI never
    # reads baselines from it (Comic Shanns has none)
    opts.drop_tables = list(opts.drop_tables) + ["PfEd", "BASE"]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=keep + sorted(set(drawn.values())))
    sub.subset(font)
    glyph = font.getBestCmap()
    for table in font["cmap"].tables:
        if table.isUnicode():
            for c, cp in drawn.items():
                table.cmap[c] = glyph[cp]
    names = {1: family, 3: f"{family}: Cameo Names tooltips, from {origin}", 4: family, 6: postscript, 16: family}
    for rec in font["name"].names:
        if rec.nameID in names:
            rec.string = names[rec.nameID]
    if "CFF " in font:        # PostScript outlines (Comic Shanns) carry their names again; TrueType has none
        cff = font["CFF "].cff
        cff.fontNames = [postscript]
        top = cff.topDictIndex[0]
        top.FullName = top.FamilyName = family
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


CAPTION_FAMILY = "Arial Unicode MS"      # the name Vanguard hardcodes for "Building: 65%" (vanguard_mod.py)
CAPTION_FILE = "CCNCaption.otf"
CAPTION_DONOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "ComicRelief-Regular.ttf")  # SIL OFL


def build_caption_font():
    """The same letters as CCN Tip Mono, named CAPTION_FAMILY so Vanguard's object captions draw them. No icons: every
    character keeps its own glyph, and the characters above Latin-1 the source has stay in, because Vanguard also
    tries this name first for those (W3DGameFont.cpp LoadUnicodeFallbackFont)."""
    from fontTools.ttLib import TTFont
    keep = [c for c in TTFont(SOURCE).getBestCmap() if 0x20 <= c < 0xE000]
    font = TTFont(io.BytesIO(build_font(family=CAPTION_FAMILY, postscript="CCNCaption-Regular", extra=CAPTION_EXTRA,
                                        icons={}, keep=keep)))
    _borrow(font, TTFont(CAPTION_DONOR))
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


def _borrow(font, donor):
    """Add to `font` (PostScript outlines) the Latin-1 and higher letters only `donor` has (Russian, Greek...), scaled
    to its size: Windows draws a box for them in this font, where Arial had them."""
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    from fontTools.pens.transformPen import TransformPen
    have, theirs, glyphs = font.getBestCmap(), donor.getBestCmap(), donor.getGlyphSet()
    scale = font["head"].unitsPerEm / donor["head"].unitsPerEm
    top = font["CFF "].cff.topDictIndex[0]
    strings, private = top.CharStrings, top.Private
    order, added = list(font.getGlyphOrder()), {}
    for c, name in sorted(theirs.items()):
        if not 0xA0 <= c < 0xE000 or c in have:
            continue
        new, width = f"uni{c:04X}", round(donor["hmtx"][name][0] * scale)
        pen = T2CharStringPen(width - private.nominalWidthX, glyphs)
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, scale, 0, 0)))
        strings.charStringsIndex.append(pen.getCharString(private=private, globalSubrs=top.GlobalSubrs))
        strings.charStrings[new] = len(strings.charStringsIndex) - 1
        font["hmtx"][new] = (width, round(donor["hmtx"][name][1] * scale))
        order.append(new)
        added[c] = new
    top.charset = order
    font.setGlyphOrder(order)
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap.update(added)


def text_px(font, text):
    """Width in pixels of text in the font at SIZE on the user's screen, from the font's own advance widths (the
    engine draws one character at a time, each as wide as GDI's advance)."""
    cmap, hmtx, upm = font.getBestCmap(), font["hmtx"], font["head"].unitsPerEm
    return sum(round(hmtx[cmap[ord(c)]][0] * EM_PX / upm) for c in text)


def same_font(a, b):
    """True when two font files are the same font: every table equal, apart from the time stamp each build writes
    (head.modified) and the checksum that follows from it. False for anything that is not a font."""
    import io
    from fontTools.ttLib import TTFont

    def tables(data):
        font = TTFont(io.BytesIO(data), lazy=True)
        out = {}
        for tag in font.reader.keys():
            raw = font.reader[tag]
            if tag == "head" and len(raw) >= 36:
                raw = raw[:8] + bytes(4) + raw[12:28] + bytes(8) + raw[36:]   # checkSumAdjustment, modified
            out[tag] = raw
        return out

    if a == b:
        return True
    try:
        return tables(a) == tables(b)
    except Exception:
        return False
