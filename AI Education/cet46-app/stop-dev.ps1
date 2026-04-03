$ErrorActionPreference = "Stop"

$root = $PSScriptRoot
$runDir = Join-Path $root ".run"

$pidFiles = @(
    (Join-Path $runDir "frontend.pid"),
    (Join-Path $runDir "backend.pid")
)

function Stop-ManagedProcess {
    param([string]$PidFile)

    if (-not (Test-Path $PidFile)) {
        return
    }

    $targetPid = [int](Get-Content -LiteralPath $PidFile | Select-Object -First 1)
    try {
        $process = Get-Process -Id $targetPid -ErrorAction Stop
        Stop-Process -Id $targetPid -Force
        Write-Host "Stopped PID $targetPid ($($process.ProcessName))."
    } catch {
        Write-Host "PID file existed but process $targetPid was not running."
    }

    Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

function Stop-PortOwnerIfProjectProcess {
    param(
        [int]$Port
    )

    try {
        $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
        if (-not $conn) { return }
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$($conn.OwningProcess)" -ErrorAction SilentlyContinue
        if ($proc -and $proc.CommandLine -and $proc.CommandLine -like "*$root*") {
            Stop-Process -Id $conn.OwningProcess -Force
            Write-Host "Stopped port owner PID $($conn.OwningProcess) on port $Port."
        }
    } catch {
    }
}

function Wait-PortReleased {
    param(
        [int]$Port,
        [int]$TimeoutSeconds = 20
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        try {
            $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
            if (-not $conn) {
                return
            }
        } catch {
            return
        }
        Start-Sleep -Milliseconds 500
    } while ((Get-Date) -lt $deadline)
}

foreach ($pidFile in $pidFiles) {
    Stop-ManagedProcess -PidFile $pidFile
}

Stop-PortOwnerIfProjectProcess -Port 5173
Stop-PortOwnerIfProjectProcess -Port 8000
Wait-PortReleased -Port 5173
Wait-PortReleased -Port 8000

Write-Host "CET46 dev processes stopped."
