"""Shared paths for the tests."""
import os

GAME_DIR = r"C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
CHAOS_GIB = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49", "!Shw_Challenge.gib")
MAP_NAME = "maps\\GC_ChemGeneral\\GC_ChemGeneral.map"
INI_NAME = "maps\\GC_ChemGeneral\\map.ini"
HAVE_CHAOS = os.path.exists(CHAOS_GIB)
CHAOS_INI_GIB = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "49", "!Shw_ini.gib")  # Weapon.ini, Object\*.ini
HAVE_CHAOS_INI = os.path.exists(CHAOS_INI_GIB)
# Chaos's Ctrl Bar Pro add-on: its tooltip box is the one the Tactical tooltip font copies (2026-12-03)
CTRL_BAR_PRO_GIB = os.path.join(GAME_DIR, "GLM", "Shockwave Chaos Mod", "Addons", "Ctrl Bar Pro", "1",
                                "!!!!!ControlBarPro SHW.gib")
HAVE_CTRL_BAR_PRO = os.path.exists(CTRL_BAR_PRO_GIB)
CONTRA_DIR = os.path.join(GAME_DIR, "GLM", "Contra", "10.0.2 Beta 2 Patch 1")
HD_CAMEOS_GIB = os.path.join(GAME_DIR, "GLM", "Contra", "Addons", "HD Cameos", "10.0.2 Beta 2 Patch 1",
                             "!!ContraXBeta2_CameosHD.gib")
HAVE_CONTRA = os.path.exists(os.path.join(CONTRA_DIR, "!ContraXBeta2_INI.gib")) and os.path.exists(HD_CAMEOS_GIB)
# Crazy Mod 0.5 + 0.55 patch archives (private build source, git-ignored; 2026-12-18 Crazy super tanks)
CRAZY_DIR = r"D:\PROJECTFILE\Project_AI\cnc-generals\sources\crazy-mod"
HAVE_CRAZY = os.path.exists(os.path.join(CRAZY_DIR, "00CrazyMod55.big")) and os.path.exists(
    os.path.join(CRAZY_DIR, "CrazyMod.big"))
# Vanguard's HD button pictures in our own Vanguard build's game folder (Cameo Names Live, 2026-12-24)
VANGUARD_HD_GIB = r"C:\dev\GeneralsX-run\GeneralsXPatch\!!GXCameoHD.big"
HAVE_VANGUARD_HD = os.path.exists(VANGUARD_HD_GIB)
