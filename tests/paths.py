"""Shared paths for the tests."""
import os

GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_GIB = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49", "!Shw_Challenge.gib")
MAP_NAME = "maps\\GC_ChemGeneral\\GC_ChemGeneral.map"
INI_NAME = "maps\\GC_ChemGeneral\\map.ini"
HAVE_CHAOS = os.path.exists(CHAOS_GIB)
CHAOS_INI_GIB = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49", "!Shw_ini.gib")  # Weapon.ini, Object\*.ini
HAVE_CHAOS_INI = os.path.exists(CHAOS_INI_GIB)
