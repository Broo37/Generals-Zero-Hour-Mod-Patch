Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
# Closes the Field Desk that is open and opens it again: the same as its Restart button. Does nothing while the game runs.
$app = Join-Path $PSScriptRoot "app.py"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$pythonw = Join-Path (Split-Path (Get-Command python).Source) "pythonw.exe"
if (-not (Test-Path -LiteralPath $pythonw)) { throw "pythonw.exe is not next to python.exe" }
if (Get-Process generalszh -ErrorAction SilentlyContinue) { "The game is running: Field Desk is left as it is."; exit 1 }
Start-Process -FilePath $pythonw -ArgumentList "-I", "`"$app`"", "--restart" -WorkingDirectory $repo
"Field Desk restarts"
