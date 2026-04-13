$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$apiDir = Join-Path $root "apps\api"
$webDir = Join-Path $root "apps\web"
$runDir = Join-Path $root ".run"
$logDir = Join-Path $runDir "logs"

New-Item -ItemType Directory -Force $logDir | Out-Null

$apiLog = Join-Path $logDir "api.log"
$webLog = Join-Path $logDir "web.log"
$apiPidPath = Join-Path $runDir "api.pid"
$webPidPath = Join-Path $runDir "web.pid"

function Start-ServiceProcess {
    param(
        [string]$Name,
        [string]$WorkingDirectory,
        [string]$Command,
        [string]$PidPath
    )

    if (Test-Path $PidPath) {
        $existingPid = Get-Content $PidPath -ErrorAction SilentlyContinue
        if ($existingPid) {
            $existing = Get-Process -Id $existingPid -ErrorAction SilentlyContinue
            if ($existing) {
                Write-Host "$Name 已在运行，PID=$existingPid"
                return $existing
            }
        }
    }

    $process = Start-Process cmd.exe -ArgumentList @(
        "/c",
        "cd /d `"$WorkingDirectory`" && $Command"
    ) -WorkingDirectory $WorkingDirectory -PassThru

    Set-Content -Path $PidPath -Value $process.Id
    Write-Host "$Name 已启动，PID=$($process.Id)"
    return $process
}

Start-ServiceProcess -Name "API" -WorkingDirectory $apiDir -Command "python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 > `"$apiLog`" 2>&1" -PidPath $apiPidPath | Out-Null
Start-ServiceProcess -Name "WEB" -WorkingDirectory $webDir -Command ".\\node_modules\\.bin\\next.cmd dev --hostname 127.0.0.1 --port 3000 > `"$webLog`" 2>&1" -PidPath $webPidPath | Out-Null

Write-Host ""
Write-Host "前端地址: http://127.0.0.1:3000"
Write-Host "后端地址: http://127.0.0.1:8000"
Write-Host "健康检查: http://127.0.0.1:8000/api/health"
Write-Host "日志目录: $logDir"
