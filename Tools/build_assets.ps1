<#
.SYNOPSIS
  One-command art pipeline: Blender -> compressed GLB -> Godot import -> automated check.

.DESCRIPTION
  1. Blender 5.2 LTS (headless) exports Art/Blender/myanmar_schoolyard_world.blend
     to Art/Exports/*.glb|*.fbx using Art/Scripts/export_for_unity.py.
  2. glTF-Transform shrinks them for phones (WebP textures, max 1024 px) into Game/assets/art/.
     Instancing, mesh merging and flattening stay OFF: Godot can't draw
     EXT_mesh_gpu_instancing, and gameplay code finds objects by their Blender names.
  3. Godot 4.7 re-imports the project and runs scenes/main.tscn with --verify.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File Tools\build_assets.ps1
  powershell -ExecutionPolicy Bypass -File Tools\build_assets.ps1 -SkipBlender
#>
param(
    [switch]$SkipBlender,   # reuse the GLBs already in Art/Exports
    [switch]$SkipVerify
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot

$Blender = if ($env:NGE_BLENDER) { $env:NGE_BLENDER } else { 'C:\Tools\blender-5.2.5-windows-x64\blender.exe' }
$Godot = if ($env:NGE_GODOT) { $env:NGE_GODOT } else {
    Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\Godot_v4.7.2-stable_win64_console.exe'
}

function Invoke-Step([string]$Name, [scriptblock]$Body) {
    Write-Host "`n=== $Name ===" -ForegroundColor Cyan
    & $Body
    if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { throw "$Name failed (exit $LASTEXITCODE)" }
}

foreach ($p in @($Godot) + $(if (-not $SkipBlender) { @($Blender) } else { @() })) {
    if (-not (Test-Path $p)) { throw "Missing tool: $p (set NGE_BLENDER / NGE_GODOT to override)" }
}
if (-not (Get-Command gltf-transform -ErrorAction SilentlyContinue)) {
    throw 'gltf-transform not found. Install with: npm install -g @gltf-transform/cli'
}

if (-not $SkipBlender) {
    Invoke-Step 'Blender export' {
        & $Blender --background (Join-Path $Root 'Art\Blender\myanmar_schoolyard_world.blend') `
            --python (Join-Path $Root 'Art\Scripts\export_for_unity.py') 2>&1 |
            Select-String -Pattern 'Exported|Error|Traceback' | ForEach-Object { $_.Line }
    }
}

$artOut = Join-Path $Root 'Game\assets\art'
New-Item -ItemType Directory -Force $artOut | Out-Null
$pairs = @(
    @('Art\Exports\myanmar_schoolyard_env.glb', 'schoolyard_env.glb'),
    @('Art\Exports\myanmar_student_walk.glb', 'student.glb')
)
foreach ($pair in $pairs) {
    Invoke-Step "Compress $($pair[1])" {
        gltf-transform optimize (Join-Path $Root $pair[0]) (Join-Path $artOut $pair[1]) `
            --compress false --simplify false --instance false --join false --flatten false `
            --texture-compress webp --texture-size 1024 2>&1 |
            Select-String -Pattern 'info:|error' | ForEach-Object { $_.Line }
    }
}

Invoke-Step 'Godot import' {
    & $Godot --headless --path (Join-Path $Root 'Game') --import 2>&1 |
        Select-String -Pattern 'ERROR' | ForEach-Object { $_.Line }
}

if (-not $SkipVerify) {
    Invoke-Step 'Godot unit tests' {
        $out = & $Godot --headless --path (Join-Path $Root 'Game') -s res://tests/test_runner.gd 2>&1
        $code = $LASTEXITCODE
        $out | Select-String -Pattern 'TESTS|FAIL|SCRIPT ERROR' | ForEach-Object { Write-Host $_.Line }
        if ($code -ne 0) { throw "Unit tests failed (exit $code) - see FAIL lines above" }
    }
    Invoke-Step 'Godot verification' {
        $report = & $Godot --headless --path (Join-Path $Root 'Game') -- --verify 2>&1 |
            Select-String -Pattern 'VERIFY|SCRIPT ERROR' | ForEach-Object { $_.Line }
        $code = $LASTEXITCODE
        $report | ForEach-Object { Write-Host $_ }
        if ($code -ne 0 -or -not ($report -match 'result=PASS') -or -not ($report -match 'landed_on_floor=true') -or -not ($report -match 'Student_WalkCycle') -or
            -not ($report -match 'burmese_font_has_glyphs=true') -or ($report -match 'SCRIPT ERROR')) {
            throw 'Verification failed - see VERIFY lines above'
        }
    }
}
Write-Host "`nAll steps passed." -ForegroundColor Green
