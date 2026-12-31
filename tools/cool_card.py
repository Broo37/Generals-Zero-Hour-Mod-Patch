"""Cool card: hold the NVIDIA card at a lower clock while the game runs (Field Desk, Settings, Graphics).

Measured on the user's laptop on 2026-12-29 (a frozen USA12 battle, 165 FPS cap, almost 5 minutes): 70 C instead of 87 C and
42 W instead of 70 W, at the same 165 FPS. Free, the card runs at 1900 MHz even when it is half idle.

nvidia-smi needs admin rights to set the clock. So the user gives permission once, for one scheduled task that runs as the
system. The task holds the limit, waits until the game is over and takes the limit away again: nothing stays behind when
Field Desk is closed or crashes, and a restart of the PC clears it too. The user's account may start the task, not change it,
and its command is fixed.
"""
import base64
import ctypes
import os
import re
import subprocess
from ctypes import wintypes

from tools import chaos_desk as cd

SYSTEM32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
SMI = os.path.join(SYSTEM32, "nvidia-smi.exe")
SCHTASKS = os.path.join(SYSTEM32, "schtasks.exe")
POWERSHELL = os.path.join(SYSTEM32, "WindowsPowerShell", "v1.0", "powershell.exe")
TASK = "Field Desk cool card"
CLOCKS = "210,1300"             # MHz, lowest and highest
GAME = os.path.splitext(cd.EXE)[0]
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CANCELLED = 1223                # ERROR_CANCELLED: No in the permission window, or it timed out


def found():
    return os.path.isfile(SMI)


def _run(args, run):
    try:
        return run(args, capture_output=True, text=True, creationflags=NO_WINDOW)
    except OSError:
        return None


def ready(run=subprocess.run):
    """Was the permission given: is the task there?"""
    done = _run([SCHTASKS, "/query", "/tn", TASK], run)
    return done is not None and done.returncode == 0


def start(run=subprocess.run):
    """Limit the card until the game is over. Called right after the game was started."""
    done = _run([SCHTASKS, "/run", "/tn", TASK], run)
    if done is None or done.returncode != 0:
        raise cd.DeskError("The card limit did not start. Switch Cool card off and on again.")


def user_sid(run=subprocess.run):
    done = _run([os.path.join(SYSTEM32, "whoami.exe"), "/user", "/fo", "csv", "/nh"], run)
    sid = re.search(r'"(S-1-[\d-]+)"\s*$', done.stdout or "") if done is not None and done.returncode == 0 else None
    if not sid:
        raise cd.DeskError("Cool card could not be set up: Windows did not say who you are.")
    return sid.group(1)


def watch_script(smi=SMI, game=GAME, wait=60):
    """What the task does. No quotes in it: it stands inside both kinds in setup_script."""
    return (f"& {smi} -lgc {CLOCKS} | Out-Null; "
            f"try {{ $n = 0; while (-not (Get-Process -Name {game} -ErrorAction SilentlyContinue) -and $n -lt {wait}) "
            f"{{ Start-Sleep 1; $n++ }}; "
            f"while (Get-Process -Name {game} -ErrorAction SilentlyContinue) {{ Start-Sleep 3 }} }} "
            f"finally {{ & {smi} -rgc | Out-Null }}; exit 0")


def setup_script(sid):
    """Run once with admin rights: makes the task, and lets this user start it."""
    if not isinstance(sid, str) or not re.fullmatch(r"S-1-[\d-]+", sid):
        raise cd.DeskError("Cool card could not be set up: Windows did not say who you are.")
    return f"""$ErrorActionPreference = 'Stop'
try {{
$a = New-ScheduledTaskAction -Execute '{POWERSHELL}' -Argument '-NoProfile -NonInteractive -Command "{watch_script()}"'
$p = New-ScheduledTaskPrincipal -UserId 'S-1-5-18' -LogonType ServiceAccount -RunLevel Highest
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances Queue
Register-ScheduledTask -TaskName '{TASK}' -Action $a -Principal $p -Settings $s -Description 'Holds the graphics card at a lower clock while Generals runs. Made by Field Desk.' -Force | Out-Null
$t = New-Object -ComObject Schedule.Service
$t.Connect()
$t.GetFolder('\\').GetTask('{TASK}').SetSecurityDescriptor('D:P(A;;FA;;;SY)(A;;FA;;;BA)(A;;FRFX;;;{sid})', 0)
exit 0
}} catch {{ exit 1 }}
"""


def encoded(script):
    return base64.b64encode(script.encode("utf-16-le")).decode("ascii")


class _Execute(ctypes.Structure):       # SHELLEXECUTEINFOW
    _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND), ("lpVerb", wintypes.LPCWSTR),
                ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
                ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
                ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
                ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]


def _elevated(script, seconds=60):
    """Run a script with admin rights; Windows asks the user. Its exit code, or None when the user said No."""
    shell, kernel = ctypes.WinDLL("shell32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    info = _Execute(cbSize=ctypes.sizeof(_Execute), fMask=0x40, lpVerb="runas", lpFile=POWERSHELL, nShow=0,  # 0x40: keep hProcess
                    lpParameters="-NoProfile -NonInteractive -EncodedCommand " + encoded(script), lpDirectory=SYSTEM32)
    if not shell.ShellExecuteExW(ctypes.byref(info)):
        return None if ctypes.get_last_error() == CANCELLED else 1
    try:
        code = wintypes.DWORD(1)
        if kernel.WaitForSingleObject(info.hProcess, seconds * 1000) != 0:
            return 1
        kernel.GetExitCodeProcess(info.hProcess, ctypes.byref(code))
        return code.value
    finally:
        kernel.CloseHandle(info.hProcess)


def setup(elevated=_elevated, sid=user_sid, there=ready):
    code = elevated(setup_script(sid()))
    if code is None:
        raise cd.DeskError("Cool card stays off: Windows was not given permission.")
    if code != 0 or not there():
        raise cd.DeskError("Cool card could not be set up. Nothing was changed on the card.")
