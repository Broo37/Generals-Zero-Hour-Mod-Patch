Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
# Closes the Field Desk that is open and opens it again: the same as its Restart button. Does nothing while the game runs.
$app = Join-Path $PSScriptRoot "app.py"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$pythonw = Join-Path (Split-Path (Get-Command python).Source) "pythonw.exe"
if (-not (Test-Path -LiteralPath $pythonw)) { throw "pythonw.exe is not next to python.exe" }
if (Get-Process generalszh -ErrorAction SilentlyContinue) { "The game is running: Field Desk is left as it is."; exit 1 }
$new = Start-Process -FilePath $pythonw -ArgumentList "-I", "`"$app`"", "--restart" -WorkingDirectory $repo -PassThru
# The new one ends by itself when the open one does not close (it waits 10 s for that): say so.
foreach ($i in 1..100) {
    Start-Sleep -Milliseconds 250
    $new.Refresh()
    if ($new.HasExited) { "Field Desk did NOT restart: the open one did not close."; exit 1 }
    if ($new.MainWindowHandle -ne 0) { "Field Desk restarted"; exit 0 }
}
"Field Desk was started, but its window is not there after 25 s."; exit 1
