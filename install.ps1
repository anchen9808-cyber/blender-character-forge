# Run from the source archive. Use --plan first, or --upgrade for a reversible update.
$ErrorActionPreference = 'Stop'
$Launcher = Join-Path $PSScriptRoot 'blender-character-forge\scripts\run.ps1'
& $Launcher install @args
