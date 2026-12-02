<#
.SYNOPSIS
    Builds and tests the C/C++ package on Windows, from any PowerShell window.

.DESCRIPTION
    If cmake is not on the PATH, the script finds Visual Studio (2019 or newer,
    with the "Desktop development with C++" workload) and loads its developer
    environment first. Then it configures packages/c into build/c, builds the
    library, the tests and the playground, and runs the tests.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\build-c.ps1
    .\build\c\cnp_playground.exe
#>
[CmdletBinding()]
param(
    [ValidateSet('Release', 'Debug')]
    [string] $Configuration = 'Release',
    [switch] $SkipTests
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$buildDir = Join-Path $root 'build\c'

function Enter-VisualStudioShell {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
    if (-not (Test-Path $vswhere)) {
        throw 'cmake is not on the PATH and Visual Studio was not found. Install CMake and a C/C++ compiler, or Visual Studio with "Desktop development with C++".'
    }
    $vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
    if (-not $vs) {
        throw 'Visual Studio was found, but without the C++ tools. Add the "Desktop development with C++" workload in the Visual Studio Installer.'
    }
    Write-Host "Loading the Visual Studio developer environment from $vs"
    $env:PATH = "$(Split-Path $vswhere);$env:PATH" # the environment scripts call vswhere themselves
    Import-Module (Join-Path $vs 'Common7\Tools\Microsoft.VisualStudio.DevShell.dll')
    Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64' | Out-Null
}

if (-not (Get-Command cmake -ErrorAction SilentlyContinue)) {
    Enter-VisualStudioShell
}

# Ninja puts the programs directly in build\c (not build\c\Release). It ships with Visual Studio.
$generator = @()
if (Get-Command ninja -ErrorAction SilentlyContinue) {
    $generator = @('-G', 'Ninja')
}

# A build folder made earlier with another generator cannot be reused.
$cache = Join-Path $buildDir 'CMakeCache.txt'
if ((Test-Path $cache) -and $generator.Count -gt 0 -and -not (Select-String -Path $cache -Pattern '^CMAKE_GENERATOR:INTERNAL=Ninja$' -Quiet)) {
    Write-Host 'Removing build\c (it was configured with a different generator).'
    Remove-Item -Recurse -Force $buildDir
}

Push-Location $root
try {
    cmake -S packages/c -B build/c @generator "-DCMAKE_BUILD_TYPE=$Configuration"
    if ($LASTEXITCODE -ne 0) { throw 'CMake configure failed.' }
    cmake --build build/c --config $Configuration
    if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
    if (-not $SkipTests) {
        ctest --test-dir build/c --build-config $Configuration --output-on-failure
        if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }
    }
}
finally {
    Pop-Location
}

$exe = Get-ChildItem -Path $buildDir -Filter 'cnp_playground.exe' -Recurse | Select-Object -First 1
Write-Host ''
Write-Host 'Done. Start the playground with:'
Write-Host "  $(Resolve-Path -Relative $exe.FullName)"
