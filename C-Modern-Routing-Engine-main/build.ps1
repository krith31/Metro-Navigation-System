param([switch]$SkipTests)

$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $compiler = Get-Command g++ -ErrorAction SilentlyContinue
    if (-not $compiler) {
        throw 'g++ was not found. Install a C++17 compiler or use the CMake build in README.md.'
    }
    New-Item -ItemType Directory -Path 'build' -Force | Out-Null
    $flags = @('-std=c++17', '-Wall', '-Wextra', '-Wpedantic', '-O2', '-static', '-I', 'include')
    $coreSources = @('src/Station.cpp', 'src/Graph.cpp', 'src/RoutePlanner.cpp', 'src/MetroData.cpp')
    $targets = @(
        @{ Name = 'metro_app'; Sources = @('src/main.cpp', 'src/MetroSystem.cpp') },
        @{ Name = 'test_metro'; Sources = @('tests/test_routes.cpp') },
        @{ Name = 'test_regressions'; Sources = @('tests/test_regressions.cpp') }
    )
    foreach ($target in $targets) {
        Write-Host "Building $($target.Name)..."
        $targetPath = Join-Path 'build' ($target.Name + '.exe')
        & $compiler.Source @flags @coreSources @($target.Sources) -o $targetPath
        if ($LASTEXITCODE -ne 0) { throw "Build failed: $($target.Name)" }
    }
    if (-not $SkipTests) {
        & '.\build\test_metro.exe'
        if ($LASTEXITCODE -ne 0) { throw 'Original tests failed.' }
        & '.\build\test_regressions.exe'
        if ($LASTEXITCODE -ne 0) { throw 'Regression tests failed.' }
        $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
        if ($pythonCommand) {
            & $pythonCommand.Source 'tests/test_cli.py' 'build/metro_app.exe'
            if ($LASTEXITCODE -ne 0) { throw 'Command-line tests failed.' }
        } else {
            Write-Host 'Python was not found; optional command-line tests were skipped.'
        }
    }
    # Publish rebuilt binaries only after compilation and requested tests succeed.
    foreach ($target in $targets) {
        Copy-Item -LiteralPath (Join-Path 'build' ($target.Name + '.exe')) -Destination '.' -Force
    }
    Write-Host 'Build complete. Run .\metro_app.exe to start.'
} finally {
    Pop-Location
}
