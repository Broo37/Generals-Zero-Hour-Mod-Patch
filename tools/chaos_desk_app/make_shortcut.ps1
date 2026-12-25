Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
# Puts a "Field Desk" shortcut on the desktop (the launcher was first called Chaos Desk; that shortcut is replaced). pythonw: no console window behind the launcher.
$app = Join-Path $PSScriptRoot "app.py"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$pythonw = Join-Path (Split-Path (Get-Command python).Source) "pythonw.exe"
if (-not (Test-Path -LiteralPath $pythonw)) { throw "pythonw.exe is not next to python.exe" }
$desktop = [Environment]::GetFolderPath("Desktop")
$link = Join-Path $desktop "Field Desk.lnk"
$old = Join-Path $desktop "Chaos Desk.lnk"
if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old }     # our own earlier shortcut, same launcher
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
$s.TargetPath = $pythonw
$s.Arguments = "-I `"$app`""
$s.WorkingDirectory = $repo
$s.IconLocation = (Join-Path $PSScriptRoot "field-desk.ico") + ",0"
$s.Description = "Pick the mod and its add-ons, then play our own Vanguard build"
$s.Save()
"shortcut: $link -> $pythonw -I $app"
if ($repo -like '*\.claude\worktrees\*') {
    Write-Warning "This shortcut points into a worktree. Run this script again from the main checkout before that worktree is removed, or the shortcut will do nothing."
}
