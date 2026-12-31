param(
    [Parameter(Mandatory = $true)][string]$OutDir,
    [string]$Tag = "run",
    [int]$MaxSeconds = 150,
    [string]$Marker = "Shell::doPush() completed",
    [string]$Exe = "C:\dev\GeneralsX-run\generalszh.exe",
    [string]$Save = "",
    [string[]]$Extra = @()
)
# Load check for Chaos for Vanguard: starts Vanguard's game with no window (-headless, a release-build switch) and
# the Chaos mod, the way the launcher does, and waits for the main menu, a crash or the process end. It then stops
# it and keeps a copy of its log (and the crash report) in a new folder under -OutDir. The player's own logs are
# copied there first, because the game rotates them. No network game is started.
#   powershell -File tools\vanguard_load_check.ps1 -OutDir <scratch folder>
#   -Exe   another build of the game (without it: the installed one, C:\dev\GeneralsX-run\generalszh.exe)
#   -Save  a file name from the Save folder: load it too, saying yes to "made by another build", and wait for that
$ErrorActionPreference = "Stop"
$zh   = "C:\Program Files\EA Games\Command and Conquer Generals Zero Hour\Command and Conquer Generals Zero Hour"
$mod  = "$env:USERPROFILE\Documents\GeneralsX\GeneralsZH\Mods\Shockwave Chaos"
$docs = "$env:USERPROFILE\Documents\GeneralsX\GeneralsZH"
$out  = Join-Path $OutDir ("headless_" + (Get-Date -Format "HHmmss") + "_" + $Tag)
New-Item -ItemType Directory -Force $out | Out-Null

if (Get-Process -Name generalszh -ErrorAction SilentlyContinue) { Write-Output "GAME IS RUNNING - not starting"; exit 2 }

# keep the player's logs before the game rotates them
$keep = Join-Path $out "before"
New-Item -ItemType Directory -Force $keep | Out-Null
foreach ($f in "generals-stderr.log", "generals-stderr-prev.log", "ReleaseCrashInfo.txt") {
    $p = Join-Path $docs $f
    if (Test-Path $p) { Copy-Item $p $keep }
}
$crashBefore = if (Test-Path "$docs\ReleaseCrashInfo.txt") { (Get-Item "$docs\ReleaseCrashInfo.txt").LastWriteTime } else { [datetime]::MinValue }

$env:CNC_GENERALS_ZH_PATH = "$zh\"
$argList = @("-mod", "`"$mod`"", "-useCwd", "-headless") + $Extra
if ($Save) {
    $argList += @("-loadsave", $Save)
    $env:GX_TEST_SAVE_WARNING_ANSWER = "yes"
    $Marker = "[SAVELOAD] loaded '$Save'"
}
$t0 = Get-Date
$p = Start-Process -FilePath $Exe -ArgumentList $argList -WorkingDirectory $zh -PassThru -WindowStyle Hidden
$why = "timeout"
while (((Get-Date) - $t0).TotalSeconds -lt $MaxSeconds) {
    Start-Sleep -Milliseconds 1000
    if ($p.HasExited) { $why = "exited code $($p.ExitCode)"; break }
    $log = "$docs\generals-stderr.log"
    if ((Test-Path $log) -and (Get-Item $log).LastWriteTime -gt $t0) {
        if (Select-String -Path $log -SimpleMatch $Marker -Quiet) { $why = "marker"; Start-Sleep 2; break }
    }
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force; Start-Sleep 1 }
$secs = [int]((Get-Date) - $t0).TotalSeconds
Copy-Item "$docs\generals-stderr.log" $out -ErrorAction SilentlyContinue
$crashed = (Test-Path "$docs\ReleaseCrashInfo.txt") -and (Get-Item "$docs\ReleaseCrashInfo.txt").LastWriteTime -gt $crashBefore
if ($crashed) { Copy-Item "$docs\ReleaseCrashInfo.txt" $out }
Write-Output "result: $why after $secs s; crash report: $crashed; logs in $out"
if ($crashed) { Get-Content "$docs\ReleaseCrashInfo.txt" | Select-Object -First 3 }
