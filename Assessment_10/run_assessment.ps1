param([string]$PythonExecutable = 'python', [int]$Repetitions = 7, [string]$OutputDirectory = '')
$ErrorActionPreference = 'Stop'
$bundleEntry = Join-Path (Split-Path -Parent $PSScriptRoot) 'reproduce.py'
$bundleArguments = @($bundleEntry, 'run', '10', '--repetitions', $Repetitions)
if ($OutputDirectory) { $bundleArguments += @('--out', $OutputDirectory) }
& $PythonExecutable @bundleArguments
if ($LASTEXITCODE -ne 0) { throw 'Reproduction failed; inspect the output log.' }
