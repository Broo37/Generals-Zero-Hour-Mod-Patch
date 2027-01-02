"""The user's own keys for Field Desk's Keys page (docs/chaos-desk.md, "Change keys"): what may be changed, what clashes,
and how it reaches the game. The game reads two files of its user folder at every start:

- GXUserKeys.ini, CommandMap blocks: a block merges into the action's own record, the last block of an action wins.
  A block with an action name the game does not know stops the game from starting, so a name is written only when the
  staged exe holds it.
- CommandButtonHotKeys.ini, "key = value" lines, the last one wins: the letter of a build button by its CommandButton
  name ("none" takes it away) and Vanguard's added keys ("GXGuardCloseKey = CTRL+KEY_G").

Our lines stand in a marked section at the end of each file, so they win and can be taken out again; every other line
(Vanguard's launcher writes both files too) stays as it is. The choice itself is kept in our settings:

    {"on": True, "keys": {id: {"key", "mods", "was_key", "was_mods", "name", "source"}}, "buttons": {button: letter}}

`id` is the action's name in the game's own list; a hold (BEGIN_X with END_X) goes by BEGIN_X. "was" is the key without
our change: the list the game writes shows the changed one after the next start."""
import os
import re

from tools import chaos_desk as cd

BEGIN = "; ---- Field Desk: your own keys. Change them on Field Desk's Keys page ----"
END = "; ---- Field Desk: end of your own keys ----"

MODS = ("NONE", "CTRL", "ALT", "SHIFT", "CTRL_ALT", "SHIFT_CTRL", "SHIFT_ALT", "SHIFT_ALT_CTRL")     # ModifierNames
KEYS = frozenset("KEY_" + k for k in (
    [f"KP{n}" for n in range(10)] + ["KPDEL", "KPSTAR", "KPMINUS", "KPPLUS", "KPENTER", "KPSLASH", "BACKSPACE",
     "ENTER", "SPACE", "TAB", "MINUS", "EQUAL", "LBRACKET", "RBRACKET", "SEMICOLON", "APOSTROPHE", "TICK", "BACKSLASH",
     "COMMA", "PERIOD", "SLASH", "UP", "DOWN", "LEFT", "RIGHT", "HOME", "END", "PGUP", "PGDN", "INS", "DEL"]
    + [f"F{n}" for n in range(1, 13)] + list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")))
NONE = ("KEY_NONE", "NONE")

# The game fills these in again when they have no key (MetaMap::generateMetaMap), so they cannot be left without one.
ENGINE_DEFAULTS = frozenset((
    "INCREASE_MAX_RENDER_FPS", "DECREASE_MAX_RENDER_FPS", "INCREASE_LOGIC_TIME_SCALE", "DECREASE_LOGIC_TIME_SCALE",
    "TOGGLE_PLAYER_OBSERVER", "TOGGLE_FAST_FORWARD_REPLAY", "TOGGLE_PAUSE", "TOGGLE_PAUSE_ALT", "STEP_FRAME",
    "STEP_FRAME_ALT", "SELECT_NEXT_IDLE_WORKER", "ALT_CAMERA_ROTATE_LEFT", "ALT_CAMERA_ROTATE_RIGHT", "TAKE_SCREENSHOT",
    "TAKE_SCREENSHOT_PNG"))
IDLE = "SELECT_NEXT_IDLE_WORKER"                    # written as GXIdleWorkerKey: that line beats every CommandMap block
# Vanguard's added keys want Ctrl, Alt or Shift; these two take one of BARE alone as well (gxLoadGeneralKeys).
GENERAL_KEYS = frozenset(("GXSelectInfantryKey", "GXSelectAllKey", "GXCameraResetKey", "GXGuardCloseKey", "GXLoadUpKey",
                          "GXPhotoModeKey", "GXIdleAircraftKey", "GXUnitEyesKey", "GXStrikePlanKey", "GXRebuildKey",
                          "GXQuickSaveKey", "GXQuickLoadKey", "GXFriendsKey"))
BARE_OK = frozenset(("GXCameraResetKey", "GXStrikePlanKey"))
BARE = frozenset("KEY_" + k for k in ("HOME", "END", "PGUP", "PGDN", "INS", "DEL"))
FRIENDS = "GXFriendsKey"                            # one key alone, never with Ctrl, Alt or Shift
_NO_NAME = "The game does not let this one be moved."      # the engine has it, but its name table does not
FIXED_ACTIONS = {"OPTIONS": "Esc always opens the menu.",
                 "ALT_CAMERA_ROTATE_LEFT": _NO_NAME, "ALT_CAMERA_ROTATE_RIGHT": _NO_NAME}
RUN = re.compile(r"(SAVE_VIEW|VIEW_VIEW|CREATE_TEAM|SELECT_TEAM|ADD_TEAM|VIEW_TEAM)\d+$")
# Keys the game or Windows uses without saying so in the list.
RESERVED = {("KEY_UP", "NONE"): "the map scrolls with it", ("KEY_DOWN", "NONE"): "the map scrolls with it",
            ("KEY_LEFT", "NONE"): "the map scrolls with it", ("KEY_RIGHT", "NONE"): "the map scrolls with it",
            ("KEY_F4", "ALT"): "Windows closes the game with it", ("KEY_TAB", "ALT"): "Windows switches programs with it",
            ("KEY_TAB", "SHIFT"): "it opens the Diplomacy screen"}
PLAYER_KEYS = (("gxplaybarkey", "ALT+KEY_P", "it shows the player bar"),              # GXSpectatorHud.inl; not in the list
               ("gxplayobjectiveskey", "ALT+KEY_O", "it opens the objective list"),
               ("gxplayboardkey", "KEY_TAB", "it opens the player board"))


# ---------------------------------------------------------------- the store

def clean_store(data):
    """The user's choice as our settings file holds it; whatever is not right in it is left out."""
    out = {"on": True, "keys": {}, "buttons": {}}
    if not isinstance(data, dict):
        return out
    if isinstance(data.get("on"), bool):
        out["on"] = data["on"]
    for i, e in (data.get("keys") if isinstance(data.get("keys"), dict) else {}).items():
        if isinstance(e, dict) and re.fullmatch(r"\w+", str(i)) and _chord_ok(e.get("key"), e.get("mods")) \
                and _chord_ok(e.get("was_key"), e.get("was_mods")) and e.get("source") in ("map", "general"):
            out["keys"][i] = {k: str(e.get(k) or "") for k in ("key", "mods", "was_key", "was_mods", "name", "source")}
    for b, letter in (data.get("buttons") if isinstance(data.get("buttons"), dict) else {}).items():
        if re.fullmatch(r"\w+", str(b)) and _letter_ok(letter):
            out["buttons"][b] = letter
    return out


def _chord_ok(key, mods):
    return (key, mods) == NONE or (key in KEYS and mods in MODS) or (key == "KEY_CAPSLOCK" and mods in MODS)


def _letter_ok(letter):
    return letter == "none" or (isinstance(letter, str) and re.fullmatch(r"[a-z]", letter) is not None)


def changed(store):
    """The keys the user really moved: [(id, entry)]. An entry back on its old key is only kept until the game has
    written its list again."""
    return [(i, e) for i, e in store["keys"].items() if (e["key"], e["mods"]) != (e["was_key"], e["was_mods"])]


def count(store):
    return len(changed(store)) + len(store["buttons"])


# ---------------------------------------------------------------- what there is

def entries(got, store):
    """{id: entry} of every key the game listed, with the user's choice on top: {"id", "name", "source", "key", "mods"
    (now), "was" (without our change), "usable", "fixed" (why it cannot be changed, or ""), "hold", "clear" (it may go
    without a key), "rows"}. `got`: cd.read_key_list."""
    rows = {r["action"].upper() if r["source"] == "map" else r["action"]: r for r in got["rows"]
            if not r["action"].upper().startswith(cd.KEY_HIDDEN)}
    out = {}
    for name, r in rows.items():
        hold = name.startswith("BEGIN_") and "END_" + name[6:] in rows
        if name.startswith("END_") and "BEGIN_" + name[4:] in rows:
            continue
        chord = (r["key"].upper() or "KEY_NONE", r["mods"].upper() or "NONE")
        plain = name[6:] if name.startswith("BEGIN_") else name
        fixed = ""
        if r["source"] == "ours" or (r["source"] == "general" and name not in GENERAL_KEYS):
            fixed = "This key is built into the game."
        elif chord[0] == "KEY_NONE" and chord[1] != "NONE":
            fixed = "Ctrl, Alt and Shift alone cannot be moved."
        elif RUN.match(name):
            fixed = "The number row and F1-F8 stay together."
        elif name in FIXED_ACTIONS:
            fixed = FIXED_ACTIONS[name]
        out[name] = {"id": name, "name": cd._key_name(r, plain), "source": r["source"], "key": chord[0], "mods": chord[1],
                     "was": chord, "usable": set(r["usable"].upper().split()) or {"GAME"}, "fixed": fixed, "hold": hold,
                     "clear": r["source"] == "map" and name not in ENGINE_DEFAULTS and not fixed, "row": r}
    for i, e in store["keys"].items():
        if i not in out:
            if e["source"] != "general":
                continue                            # an action this game or mod does not have
            # its key was taken, so the game left it out of the list
            row = dict.fromkeys(cd.KEY_FIELDS, "")
            row.update(source="general", action=i, key=e["was_key"], mods=e["was_mods"], name=e["name"], usable="GAME")
            out[i] = {"id": i, "name": e["name"] or i, "source": "general", "usable": {"GAME"}, "fixed": "",
                      "hold": False, "clear": False, "row": row}
        out[i]["was"] = (e["was_key"], e["was_mods"])
        out[i]["key"], out[i]["mods"] = (e["key"], e["mods"]) if store["on"] else out[i]["was"]
    return out


def with_edits(ents, edits):
    """The same entries with the page's unsaved changes: {id: {"key", "mods"} or None for its normal key}."""
    out = {i: dict(e) for i, e in ents.items()}
    for i, chord in (edits or {}).items():
        if i not in out:
            raise cd.DeskError("The game does not know that action.")
        if chord is None:
            out[i]["key"], out[i]["mods"] = out[i]["was"]
        elif isinstance(chord, dict):
            out[i]["key"], out[i]["mods"] = str(chord.get("key")), str(chord.get("mods"))
        else:
            raise cd.DeskError("That is not a key.")
    return out


def caps(key, mods):
    return cd._mod_caps(mods) + ([cd._key_word(key)[0]] if key != "KEY_NONE" else [])


def words(key, mods):
    return "+".join(caps(key, mods)) or "no key"


# ---------------------------------------------------------------- what may be

def problem(entry, key, mods, lines=None):
    """Why this action cannot have this key, in one sentence; "" when it can. `lines`: CommandButtonHotKeys.ini."""
    if entry["fixed"]:
        return entry["fixed"]
    if (key, mods) == entry["was"]:
        return ""                                   # its own key is always right (the bare K of the strike plan too)
    if (key, mods) == NONE:
        return "" if entry["clear"] else f"{entry['name']} always needs a key."
    if key not in KEYS or mods not in MODS:
        return "The game cannot use that key."
    why = RESERVED.get((key, mods))
    for line, usual, reason in PLAYER_KEYS:
        text = (lines or {}).get(line, usual).upper()
        held, _, name = text.rpartition("+")
        if (name, held or "NONE") == (key, mods) and (key, mods) != ("KEY_TAB", "NONE"):
            why = reason
    if why:
        return f"{words(key, mods)} is not free: {why}."
    if entry["hold"] and mods != "NONE":
        return "This one is held down, so it takes one key without Ctrl, Alt or Shift."
    if entry["id"] == FRIENDS:
        return "" if mods == "NONE" else "The friends list takes one key without Ctrl, Alt or Shift."
    if (entry["source"] == "general" or entry["id"] == IDLE) and mods == "NONE":
        if entry["id"] in BARE_OK:
            return "" if key in BARE else "Add Ctrl, Alt or Shift, or use Home, End, Page Up, Page Down, Insert or Delete."
        return "Add Ctrl, Alt or Shift to this one: the game does not take it alone."
    return ""


def holders(ents, entry, key, mods):
    """The other actions on this key that are used at the same moment."""
    if key == "KEY_NONE":
        return []
    return [o for o in ents.values() if o["id"] != entry["id"] and (o["key"], o["mods"]) == (key, mods)
            and o["usable"] & entry["usable"]]


def check(ents, i, key, mods, lines=None):
    """What the page says about one key the user pressed: {"error"} (cannot be), {"clash": {"id", "name", "swap",
    "clear", "why"}} (another action has it), or {} (free). `ents` holds the unsaved changes already."""
    entry = ents.get(i)
    if entry is None:
        raise cd.DeskError("The game does not know that action.")
    why = problem(entry, key, mods, lines)
    if why:
        return {"error": why}
    others = holders(ents, entry, key, mods)
    if not others:
        return {}
    o, mine = others[0], (entry["key"], entry["mods"])
    out = {"id": o["id"], "name": o["name"], "swap": False, "clear": len(others) == 1 and o["clear"], "why": ""}
    if len(others) == 1:
        why = problem(o, *mine, lines) if mine != NONE else "There is no key to give back."
        out["why"] = why
        out["swap"] = not why and not [x for x in holders(ents, o, *mine) if x["id"] != i]
    return {"clash": out}


# ---------------------------------------------------------------- the game's names

_exe = {}


def known_actions(names, run_dir=cd.RUN_DIR):
    """The names of `names` that the staged game knows as an action. One read of the exe answers them all."""
    path = os.path.join(run_dir, cd.EXE)
    try:
        s = os.stat(path)
        mark = (path, s.st_mtime_ns, s.st_size)
        if _exe.get("mark") != mark:
            _exe.clear()
            _exe.update(mark=mark, seen={})
        ask = [n for n in names if n not in _exe["seen"]]
        if ask:
            with open(path, "rb") as f:
                data = f.read()
            for n in ask:
                _exe["seen"][n] = b"\0" + n.encode("ascii", "replace") + b"\0" in data
        return {n for n in names if _exe["seen"][n]}
    except OSError:
        return set()


# ---------------------------------------------------------------- the two files

def _cut(text):
    """`text` without our section. A section whose end is gone reaches to the end of the file."""
    out, inside = [], False
    for line in text.splitlines():
        if line.strip() == BEGIN:
            inside = True
        elif line.strip() == END and inside:
            inside = False
        elif not inside:
            out.append(line)
    return out


def _read(user_dir, file):
    try:
        with open(os.path.join(user_dir, file), encoding="latin-1", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return ""
    except OSError as e:
        raise cd.DeskError(f"Could not read {file}: {e}") from e


def _merged(text, lines):
    """The file's text with our section holding `lines` at its end, or without one when there are none."""
    eol = "\r\n" if "\r\n" in text or not text else "\n"
    kept = _cut(text)
    if lines:
        kept += [BEGIN] + lines + [END]
    return eol.join(kept) + eol if kept else ""


def _put(user_dir, file, lines):
    text = _read(user_dir, file)
    new = _merged(text, lines)
    if new == text or (not lines and BEGIN not in text):
        return False
    path = os.path.join(user_dir, file)
    try:
        with open(path + ".new", "w", encoding="latin-1", newline="") as f:
            f.write(new)
        os.replace(path + ".new", path)             # whole or not at all: half a block would stop the game's start
    except OSError as e:
        raise cd.DeskError(f"Could not write {file}: {e}") from e
    return True


def user_key_lines(store, run_dir=cd.RUN_DIR):
    """Our CommandMap blocks. Only the key changes: when and where an action works stays as the mod has it."""
    out, moved = [], [(i, e) for i, e in changed(store) if e["source"] == "map" and i != IDLE]
    names = {n for i, _ in moved for n in ([i, "END_" + i[6:]] if i.startswith("BEGIN_") else [i])}
    known = known_actions(names, run_dir)
    for i, e in moved:
        both = [i, "END_" + i[6:]] if i.startswith("BEGIN_") else [i]
        if not known.issuperset(both):
            continue
        for name in both:
            out += [f"CommandMap {name}", f"  Key = {e['key']}", f"  Modifiers = {e['mods']}", "End"]
    return out


def hotkey_lines(store):
    out = []
    for i, e in changed(store):
        if e["source"] == "general" or i == IDLE:
            chord = e["key"] if e["mods"] == "NONE" else e["mods"] + "+" + e["key"]
            out.append(f"{'GXIdleWorkerKey' if i == IDLE else i} = {chord}")
    return out + [f"{b} = {letter}" for b, letter in store["buttons"].items()]


def write(user_dir, store, run_dir=cd.RUN_DIR):
    """Bring both files in line with the choice. True when one of them changed."""
    on = store["on"]
    with cd._WRITING:
        first = _put(user_dir, cd.USER_KEYS, user_key_lines(store, run_dir) if on else [])
        return _put(user_dir, cd.KEYS_FILE, hotkey_lines(store) if on else []) or first


def ensure(user_dir, store, run_dir=cd.RUN_DIR):
    """Before Play: put our lines back when another program rewrote a file. Never stops the game from starting."""
    if not user_dir or not os.path.isdir(user_dir):
        return False
    try:
        return write(user_dir, store, run_dir)
    except cd.DeskError:
        return False


# ---------------------------------------------------------------- build buttons

def own_letters(user_dir):
    """{button in lower case: letter or "none"} set in the game's file by someone else (Vanguard's launcher)."""
    out = {}
    for line in _cut(_read(user_dir, cd.KEYS_FILE)) if user_dir else []:
        name, sep, value = line.partition("=")
        name, value = name.strip().lower(), value.strip().lower()
        if sep and name and not name.startswith((";", "gx", "showhotkey")) and _letter_ok(value):
            out[name] = value
    return out


def button_letters(data, user_dir, store):
    """{button: (letter now, letter without our change)} for every button of the menus, "" for none."""
    file, out = own_letters(user_dir), {}
    for b, info in data.get("buttons", {}).items():
        was = file.get(b.lower(), info["letter"])
        now = store["buttons"].get(b, was) if store["on"] else was
        out[b] = tuple("" if x == "none" else x for x in (now, was))
    return out


# ---------------------------------------------------------------- what the page does

def page(user_dir, picked_mod, store, run_dir=cd.RUN_DIR):
    """cd.keys_page with the user's choice in it. A row that stands for one action has its "id"; "fixed" says why a row
    cannot be changed; "was" is the normal key of a moved one."""
    got = cd.read_key_list(user_dir)
    ents = entries(got, store)
    rows = []
    for r in got["rows"]:
        name = r["action"].upper() if r["source"] == "map" else r["action"]
        e = ents.get("BEGIN_" + name[4:] if name.startswith("END_") else name) or ents.get(name)
        rows.append(dict(r, key=e["key"], mods=e["mods"]) if e else r)
    listed = {r["action"] for r in rows}
    rows += [dict(e["row"], key=e["key"], mods=e["mods"]) for e in ents.values()
             if e["source"] == "general" and e["row"]["action"] not in listed]
    moved = {i for i, e in ents.items() if (e["key"], e["mods"]) != e["was"]}
    out = cd.keys_page(user_dir, picked_mod, run_dir, got=dict(got, rows=rows), yours=moved | (
        cd.user_key_actions(user_dir) - {i for i in store["keys"]} - {"END_" + i[6:] for i in store["keys"]}))
    for s in out["sections"]:
        for row in s["rows"]:
            ids = row.pop("ids")
            e = ents.get(ids[0]) if len(ids) == 1 else None
            row["id"] = ids[0] if e and not e["fixed"] else ""
            row["fixed"] = e["fixed"] if e else "The number row and F1-F8 stay together."
            row["was"] = caps(*e["was"]) if e and ids[0] in moved else None
            row["chord"], row["wasChord"] = ([e["key"], e["mods"]], list(e["was"])) if e else (None, None)
            row["clear"] = bool(e and e["clear"])
    out["free"] = [{"id": e["id"], "name": e["name"], "was": caps(*e["was"]) if e["id"] in moved else None,
                    "keys": [], "chord": list(NONE), "wasChord": list(e["was"]), "clear": False, "hold": e["hold"],
                    "description": e["row"]["description"], "fixed": "", "yours": e["id"] in moved}
                   for e in ents.values() if (e["key"], e["mods"]) == NONE and not e["fixed"]]
    out["on"], out["changes"], out["letters"] = store["on"], count(store), store["buttons"]
    # the game reads its keys at its start: until then the list on disk still shows the old ones
    out["waiting"] = any((e["key"], e["mods"]) != (e["row"]["key"].upper() or "KEY_NONE", e["row"]["mods"].upper() or "NONE")
                         for e in ents.values() if e["id"] in store["keys"])
    return out


def try_key(user_dir, store, edits, i, key, mods):
    """check() for the page: `edits` are its unsaved changes, as save() takes them."""
    ents = with_edits(entries(cd.read_key_list(user_dir), store), edits.get("keys") if isinstance(edits, dict) else None)
    out = check(ents, i, key, mods, cd._hud_lines(user_dir, cd.KEYS_FILE))
    return dict(out, caps=caps(key, mods) if key in KEYS or key == "KEY_NONE" else [])


def bare_letters(user_dir, store):
    """The letters that do something alone in a match (S stops): poor letters for a build button, both would happen."""
    return {e["key"][4:].lower() for e in entries(cd.read_key_list(user_dir), store).values()
            if e["mods"] == "NONE" and "GAME" in e["usable"] and re.fullmatch("KEY_[A-Z]", e["key"])}


def save(user_dir, store, edits, run_dir=cd.RUN_DIR, running=None, known=None):
    """Take the page's changes over: {"keys": {id: {"key", "mods"} or None}, "buttons": {button: letter, "none" or
    None}}. Everything is checked first; then both files are written. Returns the new store. `known`: the buttons
    there are, in the right writing; None takes any."""
    if not isinstance(edits, dict):
        raise cd.DeskError("There is nothing to save.")
    cd._hud_gate(user_dir, running)
    keys = edits.get("keys") or {}
    before = entries(cd.read_key_list(user_dir), store)
    ents = with_edits(before, keys)
    lines = cd._hud_lines(user_dir, cd.KEYS_FILE)
    # with the switch off the page shows the normal keys; saving a change switches it on, so all of them count
    if not store["on"]:
        for i, e in store["keys"].items():
            if i in ents and i not in keys:
                ents[i]["key"], ents[i]["mods"] = e["key"], e["mods"]
    moved = set(keys) | ({i for i in store["keys"] if i in ents} if not store["on"] else set())
    for i in moved:
        e = ents[i]
        why = problem(e, e["key"], e["mods"], lines)
        if why:
            raise cd.DeskError(f"{e['name']}: {why}")
        for o in holders(ents, e, e["key"], e["mods"]):
            if (e["key"], e["mods"]) != e["was"] or (o["key"], o["mods"]) != o["was"]:       # the mod's own pairs stay
                raise cd.DeskError(f"{e['name']} and {o['name']} are both on {words(e['key'], e['mods'])}.")
    ask = {n for i in keys if ents[i]["source"] == "map" and (ents[i]["key"], ents[i]["mods"]) != ents[i]["was"]
           for n in ([i, "END_" + i[6:]] if ents[i]["hold"] else [i])}
    missing = ask - known_actions(ask, run_dir)
    if missing:
        raise cd.DeskError(f"This game build cannot change the key of {ents[sorted(missing)[0]]['name']}."
                           if sorted(missing)[0] in ents else "This game build cannot change that key.")

    new = {"on": True, "keys": {i: dict(e) for i, e in store["keys"].items()}, "buttons": dict(store["buttons"])}
    for i in keys:
        e, listed = ents[i], (ents[i]["row"]["key"].upper() or "KEY_NONE", ents[i]["row"]["mods"].upper() or "NONE")
        if (e["key"], e["mods"]) == e["was"] and listed == e["was"]:
            new["keys"].pop(i, None)
        else:
            new["keys"][i] = {"key": e["key"], "mods": e["mods"], "was_key": e["was"][0], "was_mods": e["was"][1],
                              "name": e["name"], "source": e["source"]}
    for b, letter in (edits.get("buttons") or {}).items():
        if not re.fullmatch(r"\w+", str(b)) or (known is not None and b not in known):
            raise cd.DeskError("The game does not know that button.")
        if letter is None:
            new["buttons"].pop(b, None)
        elif _letter_ok(letter):
            new["buttons"][b] = letter
        else:
            raise cd.DeskError("A button takes one letter, A to Z.")
    write(user_dir, new, run_dir)
    return new


def switch(user_dir, store, on, run_dir=cd.RUN_DIR, running=None):
    """The "Use my keys" switch: off takes our lines out of both files and keeps the choice for later."""
    cd._hud_gate(user_dir, running)
    new = dict(store, on=bool(on))
    write(user_dir, new, run_dir)
    return new
