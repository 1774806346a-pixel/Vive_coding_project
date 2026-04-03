param(
    [switch]$NoInstall,
    [switch]$ForceBackendInstall,
    [switch]$ForceFrontendInstall
)

$ErrorActionPreference = "Stop"

$root = $PSScriptRoot
$frontendDir = Join-Path $root "apps\web"
$backendDir = Join-Path $root "apps\api"
$logsDir = Join-Path $root "logs"
$runDir = Join-Path $root ".run"

$backendPidFile = Join-Path $runDir "backend.pid"
$frontendPidFile = Join-Path $runDir "frontend.pid"
$backendLog = Join-Path $logsDir "backend.log"
$backendErrLog = Join-Path $logsDir "backend.err.log"
$frontendLog = Join-Path $logsDir "frontend.log"
$frontendErrLog = Join-Path $logsDir "frontend.err.log"
$backendMarker = Join-Path $runDir "backend.install.marker"
$frontendMarker = Join-Path $runDir "frontend.install.marker"
$envFile = Join-Path $root ".env"

New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
New-Item -ItemType Directory -Force -Path $runDir | Out-Null

function Assert-CommandExists {
    param([string]$CommandName)
    if (-not (Get-Command $CommandName -ErrorAction SilentlyContinue)) {
        throw "Required command not found: $CommandName"
    }
}

function Import-DotEnvFile {
    param([string]$Path)

    if (-not (Test-Path $Path)) {
        return
    }

    Get-Content -LiteralPath $Path | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith("#")) {
            return
        }
        $parts = $line -split "=", 2
        if ($parts.Count -ne 2) {
            return
        }
        $name = $parts[0].Trim()
        $value = $parts[1].Trim()
        [Environment]::SetEnvironmentVariable($name, $value, "Process")
    }
}

function Test-ProcessAlive {
    param([int]$ProcessId)
    try {
        Get-Process -Id $ProcessId -ErrorAction Stop | Out-Null
        return $true
    } catch {
        return $false
    }
}

function Get-PortProcessInfo {
    param([int]$Port)
    try {
        $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
        if (-not $conn) { return $null }
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$($conn.OwningProcess)" -ErrorAction SilentlyContinue
        return [pscustomobject]@{
            Port = $Port
            Pid = $conn.OwningProcess
            CommandLine = $proc.CommandLine
            Name = $proc.Name
        }
    } catch {
        return $null
    }
}

function Assert-PortAvailable {
    param(
        [int]$Port,
        [string]$ExpectedPidFile
    )

    $info = Get-PortProcessInfo -Port $Port
    if ($info) {
        Start-Sleep -Seconds 2
        $info = Get-PortProcessInfo -Port $Port
    }
    if (-not $info) { return }

    if (Test-Path $ExpectedPidFile) {
        $expectedPid = [int](Get-Content -LiteralPath $ExpectedPidFile | Select-Object -First 1)
        if ($info.Pid -eq $expectedPid) {
            Write-Host "Port $Port is already in use by this project's existing dev process (PID $expectedPid)." -ForegroundColor Yellow
            return
        }
    }

    if ($info.CommandLine -and $info.CommandLine -like "*$root*") {
        Write-Host "Port $Port is already in use by an existing process from this project (PID $($info.Pid))." -ForegroundColor Yellow
        Set-Content -LiteralPath $ExpectedPidFile -Value $info.Pid -Encoding ASCII
        return
    }

    throw "Port $Port is already in use by PID $($info.Pid) [$($info.Name)]. Stop that process before starting."
}

function Should-Reinstall {
    param(
        [string]$MarkerPath,
        [string]$ReferencePath,
        [switch]$Force
    )

    if ($Force) { return $true }
    if (-not (Test-Path $MarkerPath)) { return $true }
    if ((Get-Item $ReferencePath).LastWriteTimeUtc -gt (Get-Item $MarkerPath).LastWriteTimeUtc) { return $true }
    return $false
}

function Wait-ForHttp {
    param(
        [string]$Url,
        [int]$TimeoutSeconds = 60
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 3
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return $true
            }
        } catch {
        }
        Start-Sleep -Milliseconds 800
    } while ((Get-Date) -lt $deadline)

    return $false
}

function Start-ManagedProcess {
    param(
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory,
        [string]$StdOut,
        [string]$StdErr,
        [string]$PidFile
    )

    $proc = Start-Process `
        -FilePath $FilePath `
        -ArgumentList $ArgumentList `
        -WorkingDirectory $WorkingDirectory `
        -RedirectStandardOutput $StdOut `
        -RedirectStandardError $StdErr `
        -PassThru `
        -WindowStyle Hidden

    Set-Content -LiteralPath $PidFile -Value $proc.Id -Encoding ASCII
    return $proc
}

function Update-PidFileFromPort {
    param(
        [int]$Port,
        [string]$PidFile
    )

    $info = Get-PortProcessInfo -Port $Port
    if ($info) {
        Set-Content -LiteralPath $PidFile -Value $info.Pid -Encoding ASCII
    }
}

Assert-CommandExists python
Assert-CommandExists npm.cmd

Import-DotEnvFile -Path $envFile

if (-not (Test-Path $frontendDir)) { throw "Frontend directory not found: $frontendDir" }
if (-not (Test-Path $backendDir)) { throw "Backend directory not found: $backendDir" }

Assert-PortAvailable -Port 8000 -ExpectedPidFile $backendPidFile
Assert-PortAvailable -Port 5173 -ExpectedPidFile $frontendPidFile

if (-not $NoInstall) {
    if ($ForceFrontendInstall -or -not (Test-Path (Join-Path $frontendDir "node_modules")) -or (Should-Reinstall -MarkerPath $frontendMarker -ReferencePath (Join-Path $frontendDir "package.json"))) {
        Write-Host "Installing frontend dependencies..." -ForegroundColor Cyan
        Push-Location $frontendDir
        try {
            & npm.cmd install
        } finally {
            Pop-Location
        }
        Set-Content -LiteralPath $frontendMarker -Value (Get-Date).ToString("o") -Encoding ASCII
    }

    if ($ForceBackendInstall -or (Should-Reinstall -MarkerPath $backendMarker -ReferencePath (Join-Path $backendDir "pyproject.toml"))) {
        Write-Host "Installing backend dependencies..." -ForegroundColor Cyan
        Push-Location $backendDir
        try {
            & python -m pip install -e .
        } finally {
            Pop-Location
        }
        Set-Content -LiteralPath $backendMarker -Value (Get-Date).ToString("o") -Encoding ASCII
    }
}

if (-not (Test-Path $backendPidFile) -or -not (Test-ProcessAlive -ProcessId ([int](Get-Content $backendPidFile)))) {
    Write-Host "Starting backend..." -ForegroundColor Cyan
    Start-ManagedProcess `
        -FilePath "python" `
        -ArgumentList @("-m", "uvicorn", "src.main:app", "--host", "127.0.0.1", "--port", "8000") `
        -WorkingDirectory $backendDir `
        -StdOut $backendLog `
        -StdErr $backendErrLog `
        -PidFile $backendPidFile | Out-Null
}

if (-not (Test-Path $frontendPidFile) -or -not (Test-ProcessAlive -ProcessId ([int](Get-Content $frontendPidFile)))) {
    Write-Host "Starting frontend..." -ForegroundColor Cyan
    Start-ManagedProcess `
        -FilePath "npm.cmd" `
        -ArgumentList @("run", "dev", "--", "--host", "127.0.0.1", "--port", "5173") `
        -WorkingDirectory $frontendDir `
        -StdOut $frontendLog `
        -StdErr $frontendErrLog `
        -PidFile $frontendPidFile | Out-Null
}

$backendOk = Wait-ForHttp -Url "http://127.0.0.1:8000/healthz" -TimeoutSeconds 60
$frontendOk = Wait-ForHttp -Url "http://127.0.0.1:5173" -TimeoutSeconds 60

if (-not $backendOk) {
    throw "Backend did not become ready in time. See $backendErrLog"
}

if (-not $frontendOk) {
    throw "Frontend did not become ready in time. See $frontendErrLog"
}

Update-PidFileFromPort -Port 8000 -PidFile $backendPidFile
Update-PidFileFromPort -Port 5173 -PidFile $frontendPidFile

Write-Host ""
Write-Host "CET46 dev environment is ready." -ForegroundColor Green
Write-Host "Frontend: http://127.0.0.1:5173"
Write-Host "Backend:  http://127.0.0.1:8000"
Write-Host "Docs:     http://127.0.0.1:8000/docs"
Write-Host ""
Write-Host "Logs:"
Write-Host "  $frontendLog"
Write-Host "  $frontendErrLog"
Write-Host "  $backendLog"
Write-Host "  $backendErrLog"
