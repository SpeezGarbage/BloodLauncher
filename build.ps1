# Baut "Blood Launcher.exe". Voraussetzungen: Blood, LLVM und die C++-Werkzeuge von Visual Studio.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$blood = (Get-Command blood -ErrorAction SilentlyContinue).Source
if (-not $blood) { $blood = "$env:LOCALAPPDATA\Programs\Blood\bin\blood.exe" }

# Auf kleine .exe gebaut: nach Größe optimiert, mit Optimierung über alle Module hinweg.
& $blood build bloodlauncher.main --release --opt z --lto full -o 'Blood Launcher.exe'
if ($LASTEXITCODE -ne 0) { throw "Build fehlgeschlagen" }

# Blood erzeugt ein Konsolenprogramm. Ein Fensterprogramm braucht Subsystem 2 statt 3,
# sonst geht beim Doppelklick ein schwarzes Konsolenfenster mit auf.
$exe = Join-Path $PSScriptRoot 'Blood Launcher.exe'
$bytes = [IO.File]::ReadAllBytes($exe)
$offset = [BitConverter]::ToInt32($bytes, 0x3C) + 24 + 68
if ([BitConverter]::ToUInt16($bytes, $offset) -eq 3) {
    $bytes[$offset] = 2
    [IO.File]::WriteAllBytes($exe, $bytes)
}
"Fertig: $exe"
