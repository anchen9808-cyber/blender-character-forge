# Run from the skill root with & .\scripts\run.ps1 doctor
# Set BLENDER_BIN to an executable or directory to pin a specific installation.
$ErrorActionPreference = 'Stop'
$CommandLine = @($args)
$Choice = $env:BLENDER_BIN
$Forward = @()
for ($i = 0; $i -lt $CommandLine.Count; $i++) {
    if ($CommandLine[$i] -eq '--blender' -and ($i + 1) -lt $CommandLine.Count) {
        $Choice = $CommandLine[$i + 1]
        $i++
    } elseif ($CommandLine[$i] -in @('--views','--areas','--with') -and ($i + 1) -lt $CommandLine.Count) {
        # PowerShell turns an unquoted comma list into a nested argument array.
        $Forward += $CommandLine[$i]
        $Forward += ($CommandLine[$i + 1] -join ',')
        $i++
    } else {
        $Forward += $CommandLine[$i]
    }
}
$CommandLine = $Forward
if (!$Choice) {
    $Found = Get-Command -Name blender -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($Found) { $Choice = $Found.Source }
}
if (!$Choice) {
    $Locations = @($env:ProgramW6432, $env:ProgramFiles, [Environment]::GetEnvironmentVariable('ProgramFiles(x86)'))
    if ($env:LOCALAPPDATA) { $Locations += Join-Path $env:LOCALAPPDATA 'Programs' }
    $MatchesFound = foreach ($Location in ($Locations | Where-Object { $_ } | Select-Object -Unique)) {
        foreach ($Folder in @((Join-Path $Location 'Blender Foundation'), $Location)) {
            if (Test-Path -LiteralPath $Folder -PathType Container) {
                foreach ($Dir in (Get-ChildItem -LiteralPath $Folder -Directory -Filter 'Blender*')) {
                    $File = Join-Path $Dir.FullName 'blender.exe'
                    if (Test-Path -LiteralPath $File -PathType Leaf) { $File }
                }
            }
        }
    }
    $Choice = $MatchesFound | Sort-Object -Descending | Select-Object -First 1
}
if (!$Choice -and $env:ProgramFiles) {
    # A relocated vendor distribution can live on a secondary fixed disk.
    # Only inspect the regular install location. Require Blender's startup scripts.
    $Names = @($env:ProgramW6432, $env:ProgramFiles) | Where-Object { $_ } |
        ForEach-Object { [IO.Path]::GetFileName($_) } | Select-Object -Unique
    $MatchesFound = foreach ($Disk in [IO.DriveInfo]::GetDrives()) {
        if ($Disk.DriveType -ne [IO.DriveType]::Fixed -or !$Disk.IsReady) { continue }
        foreach ($Name in $Names) {
            $Vendor = Join-Path (Join-Path $Disk.RootDirectory.FullName $Name) 'Blender Foundation'
            foreach ($Dir in (Get-ChildItem -LiteralPath $Vendor -Directory -Filter 'Blender*' -ErrorAction SilentlyContinue)) {
                $File = Join-Path $Dir.FullName 'blender.exe'
                if (!(Test-Path -LiteralPath $File -PathType Leaf -ErrorAction SilentlyContinue)) { continue }
                $Versions = Get-ChildItem -LiteralPath $Dir.FullName -Directory -ErrorAction SilentlyContinue |
                    Where-Object { $_.Name -match '^[45]\.[0-9]+$' }
                foreach ($VersionDir in $Versions) {
                    $Startup = Join-Path $VersionDir.FullName 'scripts\startup'
                    if (Test-Path -LiteralPath $Startup -PathType Container -ErrorAction SilentlyContinue) { $File; break }
                }
            }
        }
    }
    $Choice = $MatchesFound | Sort-Object -Descending | Select-Object -First 1
}
if (!$Choice) { throw 'Choose an installed Blender 4.x or 5.x executable with BLENDER_BIN.' }
if (Test-Path -LiteralPath $Choice -PathType Container) { $Choice = Join-Path $Choice 'blender.exe' }
if (!(Test-Path -LiteralPath $Choice -PathType Leaf)) {
    $Choice = (Get-Command -Name $Choice -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
}
$Executable = (Resolve-Path -LiteralPath $Choice).Path
$WorkScript = Join-Path $PSScriptRoot 'workflow.py'
if ($CommandLine.Count -gt 0 -and $CommandLine[0] -eq 'check') {
    $WorkScript = Join-Path $PSScriptRoot 'portable_check.py'
    $CommandLine = @()
}
if ($CommandLine.Count -gt 0 -and $CommandLine[0] -eq 'visibility') {
    $WorkScript = Join-Path $PSScriptRoot 'compare_visibility.py'
    $CommandLine = @($CommandLine | Select-Object -Skip 1)
}
$Engines = Get-ChildItem -LiteralPath (Split-Path -Parent $Executable) -Directory |
    Where-Object { $_.Name -match '^[0-9]+\.[0-9]+$' } | Sort-Object -Property Name -Descending
$Interpreter = foreach ($Dir in $Engines) {
    $PathToPython = Join-Path $Dir.FullName 'python\bin\python.exe'
    if (Test-Path -LiteralPath $PathToPython -PathType Leaf) { $PathToPython }
}
$Interpreter = $Interpreter | Select-Object -First 1
$OldChoice = $env:BLENDER_BIN
try {
    $env:BLENDER_BIN = $Executable
    if ($Interpreter) {
        & $Interpreter -I -X utf8 -B $WorkScript @CommandLine
    } elseif ($WorkScript.EndsWith('compare_visibility.py')) {
        throw 'Use Python 3.10+ for the visibility report on this custom Blender installation.'
    } else {
        & $Executable -b --factory-startup --disable-autoexec --python-exit-code 1 -P $WorkScript -- @CommandLine
    }
    $ExitStatus = $LASTEXITCODE
} finally {
    $env:BLENDER_BIN = $OldChoice
}
if ($ExitStatus -ne 0) { throw "Character tool failed with exit code $ExitStatus" }
