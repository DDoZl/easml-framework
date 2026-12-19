# Empaqueta la GUI Tkinter local (reproducible). Canonico: release.yml en CI.
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

pip install pyinstaller
python scripts/build.py $args
