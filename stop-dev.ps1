$ErrorActionPreference = "SilentlyContinue"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$runDir = Join-Path $root ".run"
$pidFiles = @(
    (Join-Path $runDir "api.pid"),
    (Join-Path $runDir "web.pid")
)

foreach ($pidFile in $pidFiles) {
    if (Test-Path $pidFile) {
        $processId = Get-Content $pidFile
        if ($processId) {
            Stop-Process -Id $processId -Force
            Write-Host "已停止 PID=$processId"
        }
        Remove-Item $pidFile -Force
    }
}
