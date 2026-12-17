$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$RuntimeDir = Join-Path $ProjectRoot ".runtime"
$PidFile = Join-Path $RuntimeDir "services.json"

function Stop-ProcessTree {
    param(
        [int]$ProcessId,
        [string]$ServiceName
    )

    if (-not (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)) {
        Write-Host "$ServiceName is not running (PID $ProcessId)."
        return
    }

    & taskkill.exe /PID $ProcessId /T /F 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to stop $ServiceName process tree (PID $ProcessId)."
    }
    Write-Host "$ServiceName stopped." -ForegroundColor Green
}

if (-not (Test-Path $PidFile)) {
    Write-Host "No service PID file found. Nothing to stop."
    exit 0
}

$SavedProcesses = Get-Content $PidFile -Raw | ConvertFrom-Json
$HasManagedFlags = (
    $SavedProcesses.PSObject.Properties.Name -contains "backend_managed"
)
$BackendManaged = if ($HasManagedFlags) {
    [bool]$SavedProcesses.backend_managed
} else {
    $true
}
$FrontendManaged = if ($HasManagedFlags) {
    [bool]$SavedProcesses.frontend_managed
} else {
    $true
}

# Stop the frontend first, then the backend and its crawler children.
if ($FrontendManaged) {
    Stop-ProcessTree `
        -ProcessId ([int]$SavedProcesses.frontend_pid) `
        -ServiceName "Frontend"
} else {
    Write-Host "Frontend was already running and was not started by this script; leaving it running."
}
if ($BackendManaged) {
    Stop-ProcessTree `
        -ProcessId ([int]$SavedProcesses.backend_pid) `
        -ServiceName "Backend"
} else {
    Write-Host "Backend was already running and was not started by this script; leaving it running."
}

Remove-Item $PidFile -Force
Write-Host "All project services stopped." -ForegroundColor Green
