param(
    [Parameter(Mandatory = $true)][string]$Build,
    [string]$Build30 = "",
    [string]$Run = "C:\dev\GeneralsX-run",
    [string]$Base = "C:\dev\comrade-base",
    [string]$ShortcutName = "Comrade and Conquest",
    [switch]$NoShortcut
)
# Puts our own game, Comrade and Conquest (a modified Generals Vanguard), in its own folder, with everything it needs beside
# its exe (DXVK, the HD and community patch archives, cursors, fonts), and makes a desktop shortcut that starts it with
# Shockwave Chaos. Those files come from our own copy, -Base (made once from the installed Vanguard 0.9.96, plus the Rajdhani font); the
# installed Vanguard is not needed.
#   -Build  the downloaded GitHub artifact folder: generalszh.exe, zlib1.dll, OpenAL32.dll, BUILD.txt
#   powershell -File tools\vanguard_exe\stage.ps1 -Build C:\dev\gx-artifacts\<run id>\generalszh-win64
#   -Build30  optional: the same commit built with 30 simulation steps a second (workflow input steps=30). Both
#             exes are then kept in <Run>\steps\60 and \30 and Field Desk can switch between them; the 60 one is
#             the game after staging. Without it <Run>\steps is removed, so an older pair can never be picked.
$ErrorActionPreference = "Stop"
$zh  = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
$mod = "$env:USERPROFILE\Documents\GeneralsX\GeneralsZH\Mods\Shockwave Chaos"

# everything is checked before anything is copied
foreach ($f in "generalszh.exe", "zlib1.dll", "OpenAL32.dll", "BUILD.txt") {
    if (-not (Test-Path -LiteralPath "$Build\$f")) { throw "no $f in $Build - nothing staged" }
}
foreach ($f in "$Base\d3d8.dll", "$Base\d3d9.dll", "$Base\GeneralsXPatch", "$Base\fonts\Rajdhani-Bold.ttf", "$zh\Data", $mod) {
    if (-not (Test-Path -LiteralPath $f)) { throw "no $f - nothing staged" }
}
$said = (Select-String -LiteralPath "$Build\BUILD.txt" -Pattern '^sha256 : (\w{64})').Matches.Groups[1].Value
$is = (Get-FileHash -LiteralPath "$Build\generalszh.exe").Hash
if ($said -ne $is) { throw "generalszh.exe is $is, BUILD.txt says $said - nothing staged" }
if (Select-String -LiteralPath "$Build\BUILD.txt" -Pattern '^steps\s*:\s*30\s*$' -Quiet) {
    throw "-Build is a 30 steps build; give the 60 one as -Build and this one as -Build30 - nothing staged"
}
if ($Build30) {
    foreach ($f in "generalszh.exe", "BUILD.txt") {
        if (-not (Test-Path -LiteralPath "$Build30\$f")) { throw "no $f in $Build30 - nothing staged" }
    }
    $note30 = "$Build30\BUILD.txt"
    if (-not (Select-String -LiteralPath $note30 -Pattern '^steps\s*:\s*30\s*$' -Quiet)) { throw "$Build30 is not a 30 steps build - nothing staged" }
    $commit = (Select-String -LiteralPath "$Build\BUILD.txt" -Pattern '^commit : (\w+)').Matches.Groups[1].Value
    $commit30 = (Select-String -LiteralPath $note30 -Pattern '^commit : (\w+)').Matches.Groups[1].Value
    if (-not $commit -or $commit -ne $commit30) { throw "the 30 steps build is commit $commit30, the 60 one $commit - nothing staged" }
    $said30 = (Select-String -LiteralPath $note30 -Pattern '^sha256 : (\w{64})').Matches.Groups[1].Value
    $is30 = (Get-FileHash -LiteralPath "$Build30\generalszh.exe").Hash
    if ($said30 -ne $is30) { throw "the 30 steps generalszh.exe is $is30, its BUILD.txt says $said30 - nothing staged" }
}
if (Get-Process -Name generalszh -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$Run\*" }) {
    throw "our build is running - close it first; nothing staged"
}

New-Item -ItemType Directory -Force $Run | Out-Null
# the 60 / 30 steps pair of the build before this one goes first: if anything below fails, Field Desk must not
# offer an exe of another build
if (Test-Path -LiteralPath "$Run\steps") { Remove-Item -LiteralPath "$Run\steps" -Recurse -Force -Confirm:$false }
# Chaos Desk switches Vanguard's optional patch archives of THIS copy (name.big <-> name.big.off). The mirror below
# would put them back the way the base has them, so remember which were on and off here.
$patchDir = "$Run\GeneralsXPatch"
$wasOn = @{}
if (Test-Path -LiteralPath $patchDir) {
    Get-ChildItem -LiteralPath $patchDir -File | ForEach-Object {
        if ($_.Name -like "*.big") { $wasOn[$_.Name] = $true }
        elseif ($_.Name -like "*.big.off") { $wasOn[$_.Name.Substring(0, $_.Name.Length - 4)] = $false }
    }
}
foreach ($d in "Data", "fonts", "GeneralsXPatch") {
    # /MIR: a file dropped from the base must not stay behind here
    robocopy "$Base\$d" "$Run\$d" /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "copying $d failed (robocopy $LASTEXITCODE)" }
}
# only archives optional.txt names (file|label|default) are ever switched; required ones stay as they are in the base
if ($wasOn.Count -and (Test-Path -LiteralPath "$patchDir\optional.txt")) {
    foreach ($line in Get-Content -LiteralPath "$patchDir\optional.txt" -Encoding UTF8) {
        $name = ($line -split '\|')[0].Trim().TrimStart([char]0xFEFF)
        if (-not $name -or -not $wasOn.ContainsKey($name)) { continue }
        $isOn = Test-Path -LiteralPath "$patchDir\$name"
        if ($wasOn[$name] -and -not $isOn -and (Test-Path -LiteralPath "$patchDir\$name.off")) {
            Move-Item -LiteralPath "$patchDir\$name.off" "$patchDir\$name" -Force
        } elseif (-not $wasOn[$name] -and $isOn) {
            Move-Item -LiteralPath "$patchDir\$name" "$patchDir\$name.off" -Force
        }
    }
}
foreach ($f in "d3d8.dll", "d3d9.dll", "dxvk.conf", "alsoft.ini", "LICENSE.md", "THIRD_PARTY_NOTICES.txt") {
    Copy-Item -LiteralPath "$Base\$f" $Run -Force
}
foreach ($f in "generalszh.exe", "zlib1.dll", "OpenAL32.dll", "BUILD.txt") {
    Copy-Item -LiteralPath "$Build\$f" $Run -Force
}
if ((Get-FileHash -LiteralPath "$Run\generalszh.exe").Hash -ne $is) { throw "the staged exe differs from the build" }
# the 60 / 30 steps pair Field Desk switches between
if ($Build30) {
    foreach ($pair in @("60", $Build), @("30", $Build30)) {
        New-Item -ItemType Directory -Force "$Run\steps\$($pair[0])" | Out-Null
        foreach ($f in "generalszh.exe", "BUILD.txt") { Copy-Item -LiteralPath "$($pair[1])\$f" "$Run\steps\$($pair[0])" -Force }
    }
    if ((Get-FileHash -LiteralPath "$Run\steps\30\generalszh.exe").Hash -ne $is30) { throw "the kept 30 steps exe differs from its build" }
    if ((Get-FileHash -LiteralPath "$Run\steps\60\generalszh.exe").Hash -ne $is) { throw "the kept 60 steps exe differs from its build" }
}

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
  foreach ($s in @($ShortcutName, "play-chaos.cmd"), @("$ShortcutName (record hiccup)", "play-chaos-record.cmd")) {
    $lnk = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\$($s[0]).lnk")
    $lnk.TargetPath = "$Run\$($s[1])"
    $lnk.WorkingDirectory = $Run
    $lnk.IconLocation = "$Run\generalszh.exe,0"
    $lnk.WindowStyle = 7
    $lnk.Description = "Comrade and Conquest, our own build of Generals Vanguard, with Shockwave Chaos"
    $lnk.Save()
  }
}
Get-Content -LiteralPath "$Run\BUILD.txt"
"staged into $Run"
exit 0	# robocopy's own 1 (files copied) must not read as a failure
