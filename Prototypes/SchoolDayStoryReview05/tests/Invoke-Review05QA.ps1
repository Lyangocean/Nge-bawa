[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('Render', 'Regression')]
    [string] $Mode,

    [string] $BaselineScript,
    [string] $BaselinePassLine,
    [string[]] $BaselineUserArgs,

    [ValidateRange(30, 1800)]
    [int] $TimeoutSeconds = 180
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
if (-not (Test-Path -LiteralPath (Join-Path $project 'project.godot') -PathType Leaf)) {
    throw "Unexpected project directory: $project"
}

if ($Mode -eq 'Regression') {
    if ($BaselineScript -cnotmatch '^res://tests/(?:[\w-]+/)*[\w.-]+\.gd$' -or
        [string]::IsNullOrWhiteSpace($BaselinePassLine) -or
        $BaselinePassLine -match '[\r\n]' -or
        -not $PSBoundParameters.ContainsKey('BaselineUserArgs')) {
        throw 'Specify the original baseline script, exact PASS line, and explicit user args.'
    }
    if (-not (Test-Path -LiteralPath (Join-Path $project $BaselineScript.Substring(6)) -PathType Leaf)) {
        throw "Baseline script is missing: $BaselineScript"
    }
}

$godot = (Get-Command godot_console.exe -CommandType Application |
    Select-Object -First 1).Source
$storyArgs = @('--school-blockout', '--daily-sandbox', '--compact-walking-hud', '--school-day-story')
$launcher = Get-Content -Raw -LiteralPath (Join-Path $project 'Play Nge Bawa - Story Review.cmd')
$launchLine = 'godot_console.exe --path "%~dp0." -- ' + ($storyArgs -join ' ')
foreach ($line in @('cd /d "%~dp0"', 'set "APPDATA=%~dp0StoryReviewSave"', $launchLine)) {
    if (($launcher -split '\r?\n') -cnotcontains $line) {
        throw "Launcher contract changed: $line"
    }
}
Write-Host "Launcher resolves godot_console.exe to $godot"

function Assert-GodotIdle {
    $running = @(Get-Process | Where-Object {
        $_.ProcessName -like 'godot*' -or $_.ProcessName -ieq [IO.Path]::GetFileNameWithoutExtension($godot)
    })
    if ($running.Count) {
        throw "Godot already running. The queue stopped: $($running.Id -join ', ')"
    }
}

# Windows command-line quoting for Start-Process's joined ArgumentList.
function Quote-WindowsArgument([string] $Value) {
    return '"' + (($Value -replace '(\\*)"', '$1$1\"') -replace '(\\+)$', '$1$1') + '"'
}

function Invoke-Case {
    param(
        [string] $Name,
        [string] $Script,
        [string[]] $UserArgs,
        [string[]] $PassLines,
        [string[]] $CaptureIds = @(),
        [switch] $Rendered
    )

    Assert-GodotIdle
    $caseDir = Join-Path $runDir $Name
    $roaming = Join-Path $caseDir 'Roaming'
    $local = Join-Path $caseDir 'Local'
    $captures = Join-Path $caseDir 'captures'
    New-Item -ItemType Directory -Path $caseDir, $roaming, $local, $captures | Out-Null

    $out = Join-Path $caseDir 'stdout.log'
    $err = Join-Path $caseDir 'stderr.log'
    $engineArgs = @('--headless')
    if ($Rendered) {
        $engineArgs = @('--resolution', '640x360')
    }
    $engineArgs += @('--path', $project, '--script', $Script, '--') + $UserArgs

    $values = @{
        APPDATA = $roaming
        LOCALAPPDATA = $local
        NB_QA_EXPECTED_APPDATA = $roaming
        NB_QA_SCENARIO = $Name
        NB_QA_CAPTURE_DIR = $null
    }
    if ($Rendered) {
        $values.NB_QA_CAPTURE_DIR = $captures
    }

    @{
        executable = $godot
        arguments = $engineArgs
        environment = $values
        expectedPassLines = $PassLines
        expectedCaptures = $CaptureIds
    } | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $caseDir 'invocation.json')

    $previous = @{}
    try {
        foreach ($key in $values.Keys) {
            $previous[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
            [Environment]::SetEnvironmentVariable($key, $values[$key], 'Process')
        }
        $argumentLine = ($engineArgs | ForEach-Object { Quote-WindowsArgument $_ }) -join ' '
        $process = Start-Process -FilePath $godot -ArgumentList $argumentLine `
            -WorkingDirectory $project -RedirectStandardOutput $out `
            -RedirectStandardError $err -WindowStyle Hidden -PassThru
    } finally {
        foreach ($key in $previous.Keys) {
            [Environment]::SetEnvironmentVariable($key, $previous[$key], 'Process')
        }
    }

    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
        throw "$Name timed out. Godot PID $($process.Id) was left running. Evidence: $caseDir"
    }

    $stdout = @(Get-Content -LiteralPath $out)
    $stderr = @(Get-Content -LiteralPath $err)
    if ($process.ExitCode -ne 0 -or
        (($stdout + $stderr) -match '^\s*(?:SCRIPT ERROR|ERROR|FATAL):|^REVIEW05_.+=FAIL')) {
        throw "$Name failed with exit code $($process.ExitCode). Evidence: $caseDir"
    }
    foreach ($marker in $PassLines) {
        if (@($stdout | Where-Object { $_ -ceq $marker }).Count -ne 1) {
            throw "$Name requires exactly one line '$marker'. Evidence: $caseDir"
        }
    }

    $pngs = @(Get-ChildItem -LiteralPath $captures -File -Filter '*.png')
    if ($pngs.Count -ne $CaptureIds.Count) {
        throw "$Name has an unexpected PNG count. Evidence: $caseDir"
    }
    foreach ($id in $CaptureIds) {
        $path = Join-Path $captures "$id.png"
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            throw "Missing PNG: $path"
        }
        $bytes = [IO.File]::ReadAllBytes($path)
        if ($bytes.Length -lt 33 -or
            [BitConverter]::ToString($bytes, 0, 8) -ne '89-50-4E-47-0D-0A-1A-0A' -or
            [Text.Encoding]::ASCII.GetString($bytes, 12, 4) -cne 'IHDR' -or
            [BitConverter]::ToString($bytes, 16, 8) -ne '00-00-02-80-00-00-01-68') {
            throw "Invalid 640x360 PNG header: $path"
        }
    }
    Write-Host "$Name PASS"
}

$mutex = [Threading.Mutex]::new($false, 'Local\NgeBawaReview05P01E')
$locked = $false
try {
    try {
        $locked = $mutex.WaitOne(0)
    } catch [Threading.AbandonedMutexException] {
        $locked = $true
    }
    if (-not $locked) { throw 'A Review05 QA queue already owns the runner lock.' }

    Assert-GodotIdle
    $runId = 'P01-E-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '-' + [Guid]::NewGuid().ToString('N')
    $evidence = Join-Path $project 'qa_evidence'
    New-Item -ItemType Directory -Path $evidence -Force | Out-Null
    $runDir = Join-Path $evidence $runId
    New-Item -ItemType Directory -Path $runDir | Out-Null
    Write-Host "Evidence: $runDir"

    $story = if ($Mode -eq 'Render') { 'res://tests/review05_render_capture.gd' } else { 'res://tests/review05_story.gd' }
    if ($Mode -eq 'Regression') {
        Invoke-Case -Name baseline -Script $BaselineScript `
            -UserArgs $BaselineUserArgs -PassLines @($BaselinePassLine)
        $scenarios = @('old-save', 'fresh-choice-1', 'fresh-choice-2')
    } else {
        $scenarios = @('fresh-choice-1', 'fresh-choice-2')
    }

    foreach ($scenario in $scenarios) {
        $passLines = @("REVIEW05_STORY $scenario=PASS")
        $ids = @()
        if ($Mode -eq 'Render') {
            $branch = if ($scenario -eq 'fresh-choice-2') { 'story_recess' } else { 'story_pencil' }
            $ids = @(foreach ($panel in @('morning', 'evening')) {
                foreach ($locale in @('en', 'my')) {
                    foreach ($state in @('normal', 'settings')) {
                        "${panel}_${locale}_${state}"
                    }
                }
            })
            $passLines += @($ids | ForEach-Object { "REVIEW05_CAPTURE $_.png" })
        }
        Invoke-Case -Name $scenario -Script $story -UserArgs $storyArgs `
            -PassLines $passLines -CaptureIds $ids -Rendered:($Mode -eq 'Render')
    }
    Write-Host "REVIEW05_QA $Mode=PASS"
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
