param(
    [Parameter(Mandatory = $true)][string]$Build,
    [string]$Run = "C:\dev\GeneralsX-run",
    [string]$ShortcutName = "Vanguard (side-bar fix)",
    [switch]$NoShortcut
)
# Puts our own build of Generals Vanguard in its own folder, with everything the installed Vanguard keeps beside its exe
# (DXVK, the HD and community patch archives, cursors, fonts), and makes a desktop shortcut that starts it with
# Shockwave Chaos the way Vanguard's launcher does. The installed Vanguard is only read, never changed.
#   -Build  the downloaded GitHub artifact folder: generalszh.exe, zlib1.dll, OpenAL32.dll, BUILD.txt
#   powershell -File tools\vanguard_exe\stage.ps1 -Build C:\dev\gx-artifacts\<run id>\generalszh-win64
$ErrorActionPreference = "Stop"
$installed = "$env:LOCALAPPDATA\Programs\GeneralsVanguard"
$zh  = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
$mod = "$env:USERPROFILE\Documents\GeneralsX\GeneralsZH\Mods\Shockwave Chaos"

# everything is checked before anything is copied
foreach ($f in "generalszh.exe", "zlib1.dll", "OpenAL32.dll", "BUILD.txt") {
    if (-not (Test-Path -LiteralPath "$Build\$f")) { throw "no $f in $Build - nothing staged" }
}
foreach ($f in "$installed\d3d8.dll", "$installed\d3d9.dll", "$installed\GeneralsXPatch", "$zh\Data", $mod) {
    if (-not (Test-Path -LiteralPath $f)) { throw "no $f - nothing staged" }
}
$said = (Select-String -LiteralPath "$Build\BUILD.txt" -Pattern '^sha256 : (\w{64})').Matches.Groups[1].Value
$is = (Get-FileHash -LiteralPath "$Build\generalszh.exe").Hash
if ($said -ne $is) { throw "generalszh.exe is $is, BUILD.txt says $said - nothing staged" }
if (Get-Process -Name generalszh -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$Run\*" }) {
    throw "our build is running - close it first; nothing staged"
}

New-Item -ItemType Directory -Force $Run | Out-Null
foreach ($d in "Data", "fonts", "GeneralsXPatch") {
    # /MIR: a file Vanguard dropped in an update must not stay behind here
    robocopy "$installed\$d" "$Run\$d" /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "copying $d failed (robocopy $LASTEXITCODE)" }
}
foreach ($f in "d3d8.dll", "d3d9.dll", "dxvk.conf", "alsoft.ini", "LICENSE.md", "THIRD_PARTY_NOTICES.txt") {
    Copy-Item -LiteralPath "$installed\$f" $Run -Force
}
foreach ($f in "generalszh.exe", "zlib1.dll", "OpenAL32.dll", "BUILD.txt") {
    Copy-Item -LiteralPath "$Build\$f" $Run -Force
}
if ((Get-FileHash -LiteralPath "$Run\generalszh.exe").Hash -ne $is) { throw "the staged exe differs from the build" }

# what the launcher does: the game folder as the working directory, the mod by its full path
@"
@echo off
set "CNC_GENERALS_ZH_PATH=$zh\"
cd /d "$zh"
start "" "$Run\generalszh.exe" -mod "$mod" -useCwd %*
"@ | Set-Content -LiteralPath "$Run\play-chaos.cmd" -Encoding ASCII

# the same game with Vanguard's own timing lines on, for finding a frame hiccup: every simulation tick ([GXTICK]) and,
# once a second, the average and worst frame ([GXPACE], [GXGFX]). They go to generals-stderr.log beside the saves.
@"
@echo off
set GX_TICKMS=1
set GX_PACE=1
set GX_GFX=1
call "$Run\play-chaos.cmd" %*
"@ | Set-Content -LiteralPath "$Run\play-chaos-record.cmd" -Encoding ASCII

if (-not $NoShortcut) {
  foreach ($s in @($ShortcutName, "play-chaos.cmd"), @("Vanguard (record hiccup)", "play-chaos-record.cmd")) {
    $lnk = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\$($s[0]).lnk")
    $lnk.TargetPath = "$Run\$($s[1])"
    $lnk.WorkingDirectory = $Run
    $lnk.IconLocation = "$Run\generalszh.exe,0"
    $lnk.WindowStyle = 7
    $lnk.Description = "Generals Vanguard, our own offline build, with Shockwave Chaos"
    $lnk.Save()
  }
}
Get-Content -LiteralPath "$Run\BUILD.txt"
"staged into $Run"
exit 0	# robocopy's own 1 (files copied) must not read as a failure
