$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$RuntimeDir = Join-Path $ProjectRoot ".runtime"
$PidFile = Join-Path $RuntimeDir "services.json"
$BackendPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$FrontendDir = Join-Path $ProjectRoot "crawler-frontend"
$ViteEntry = Join-Path $FrontendDir "node_modules\vite\bin\vite.js"

function Test-ListeningPort {
    param([int]$Port)
    return [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

function Stop-ProcessTree {
    param([int]$ProcessId)
    if (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue) {
        & taskkill.exe /PID $ProcessId /T /F 2>&1 | Out-Null
    }
}

if (-not (Test-Path $BackendPython)) {
    throw "Backend Python not found: $BackendPython"
}
if (-not (Test-Path (Join-Path $FrontendDir "package.json"))) {
    throw "Frontend package.json not found: $FrontendDir"
}
if (-not (Test-Path $ViteEntry)) {
    throw "Vite was not found. Run npm install in the frontend directory."
}
$NodeCommand = Get-Command "node.exe" -ErrorAction SilentlyContinue
if (-not $NodeCommand) {
    throw "node.exe was not found. Install Node.js and add it to PATH."
}

$ExistingBackendPid = 0
$ExistingFrontendPid = 0
$ExistingBackendManaged = $false
$ExistingFrontendManaged = $false

if (Test-Path $PidFile) {
    $SavedProcesses = Get-Content $PidFile -Raw | ConvertFrom-Json
    if (
        [int]$SavedProcesses.backend_pid -gt 0 -and
        (Get-Process -Id $SavedProcesses.backend_pid -ErrorAction SilentlyContinue)
    ) {
        $ExistingBackendPid = [int]$SavedProcesses.backend_pid
        $ExistingBackendManaged = [bool]$SavedProcesses.backend_managed
    }
    if (
        [int]$SavedProcesses.frontend_pid -gt 0 -and
        (Get-Process -Id $SavedProcesses.frontend_pid -ErrorAction SilentlyContinue)
    ) {
        $ExistingFrontendPid = [int]$SavedProcesses.frontend_pid
        $ExistingFrontendManaged = [bool]$SavedProcesses.frontend_managed
    }
}

$BackendAlreadyRunning = Test-ListeningPort 9000
$FrontendAlreadyRunning = Test-ListeningPort 5173

if (-not $BackendAlreadyRunning -and $ExistingBackendManaged) {
    Stop-ProcessTree $ExistingBackendPid
    $ExistingBackendPid = 0
    $ExistingBackendManaged = $false
}
if (-not $FrontendAlreadyRunning -and $ExistingFrontendManaged) {
    Stop-ProcessTree $ExistingFrontendPid
    $ExistingFrontendPid = 0
    $ExistingFrontendManaged = $false
}

New-Item -ItemType Directory -Path $RuntimeDir -Force | Out-Null

$BackendOut = Join-Path $RuntimeDir "backend.out.log"
$BackendErr = Join-Path $RuntimeDir "backend.err.log"
$FrontendOut = Join-Path $RuntimeDir "frontend.out.log"
$FrontendErr = Join-Path $RuntimeDir "frontend.err.log"

$BackendProcess = $null
$FrontendProcess = $null

try {
    if (-not $BackendAlreadyRunning) {
        $BackendProcess = Start-Process `
            -FilePath $BackendPython `
            -ArgumentList "-m", "app.web.main" `
            -WorkingDirectory $ProjectRoot `
            -RedirectStandardOutput $BackendOut `
            -RedirectStandardError $BackendErr `
            -WindowStyle Hidden `
            -PassThru
    } else {
        Write-Host "Backend is already listening on port 9000; reusing it." -ForegroundColor Yellow
    }

    if (-not $FrontendAlreadyRunning) {
        $FrontendProcess = Start-Process `
            -FilePath $NodeCommand.Source `
            -ArgumentList $ViteEntry, "--host", "0.0.0.0" `
            -WorkingDirectory $FrontendDir `
            -RedirectStandardOutput $FrontendOut `
            -RedirectStandardError $FrontendErr `
            -WindowStyle Hidden `
            -PassThru
    } else {
        Write-Host "Frontend is already listening on port 5173; reusing it." -ForegroundColor Yellow
    }

    [PSCustomObject]@{
        backend_pid = if ($BackendProcess) {
            $BackendProcess.Id
        } else {
            $ExistingBackendPid
        }
        frontend_pid = if ($FrontendProcess) {
            $FrontendProcess.Id
        } else {
            $ExistingFrontendPid
        }
        backend_managed = [bool](
            $BackendProcess -or $ExistingBackendManaged
        )
        frontend_managed = [bool](
            $FrontendProcess -or $ExistingFrontendManaged
        )
        started_at = (Get-Date).ToString("o")
    } | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8

    $BackendReady = $false
    $FrontendReady = $false
    for ($Attempt = 0; $Attempt -lt 30; $Attempt++) {
        if (-not $BackendReady) {
            try {
                $Response = Invoke-WebRequest `
                    -Uri "http://127.0.0.1:9000/api/health" `
                    -UseBasicParsing `
                    -TimeoutSec 1
                $BackendReady = $Response.StatusCode -eq 200
            } catch {}
        }
        if (-not $FrontendReady) {
            try {
                $Response = Invoke-WebRequest `
                    -Uri "http://127.0.0.1:5173" `
                    -UseBasicParsing `
                    -TimeoutSec 1
                $FrontendReady = $Response.StatusCode -eq 200
            } catch {}
        }
        if ($BackendReady -and $FrontendReady) {
            break
        }
        Start-Sleep -Seconds 1
    }

    if (-not $BackendReady -or -not $FrontendReady) {
        throw "Service startup timed out. Check logs in $RuntimeDir"
    }

    Write-Host "Backend: http://127.0.0.1:9000" -ForegroundColor Green
    Write-Host "Frontend: http://127.0.0.1:5173" -ForegroundColor Green
    Write-Host "Logs: $RuntimeDir"
} catch {
    if ($FrontendProcess) {
        Stop-ProcessTree $FrontendProcess.Id
    }
    if ($BackendProcess) {
        Stop-ProcessTree $BackendProcess.Id
    }
    if (Test-Path $PidFile) {
        Remove-Item $PidFile -Force
    }
    throw
}
