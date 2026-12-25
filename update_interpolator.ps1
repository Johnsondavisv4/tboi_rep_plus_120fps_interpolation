[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
$arguments = @('-B', (Join-Path $PSScriptRoot 'tools\update_interpolator.py'))

$installManagers = @(
    (Join-Path $env:LOCALAPPDATA 'Python\bin\python.exe')
    (Join-Path ([Environment]::GetFolderPath('UserProfile')) 'AppData\Local\Python\bin\python.exe')
)
foreach ($installManager in $installManagers) {
    if (Test-Path -LiteralPath $installManager -PathType Leaf) {
        & $installManager @arguments
        exit $LASTEXITCODE
    }
}

$programsPython = Join-Path $env:LOCALAPPDATA 'Programs\Python'
if (Test-Path -LiteralPath $programsPython -PathType Container) {
    $installed = Get-ChildItem -LiteralPath $programsPython -Directory -Filter 'Python*' -ErrorAction SilentlyContinue |
        Sort-Object Name -Descending |
        ForEach-Object { Join-Path $_.FullName 'python.exe' } |
        Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
        Select-Object -First 1
    if ($installed) {
        & $installed @arguments
        exit $LASTEXITCODE
    }
}

$python = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
if ($python) {
    & $python.Source -3 @arguments
    exit $LASTEXITCODE
}

$python = Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue
if ($python) {
    & $python.Source @arguments
    exit $LASTEXITCODE
}

throw 'Se necesita Python 3.9 o posterior para ejecutar el compilador.'
