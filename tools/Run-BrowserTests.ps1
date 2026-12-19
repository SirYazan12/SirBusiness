param([switch]$Hybrid, [switch]$Portfolio)
$ErrorActionPreference = 'Stop'
$env:SIRBUSINESS_CLOUD_DISABLED='1'
Set-Location (Split-Path $PSScriptRoot)
$env:SIRBUSINESS_PORT = '18765'
$env:SIR_URL = 'http://127.0.0.1:18765'
$env:SIRBUSINESS_DEMO_DB = "data/ui-$([guid]::NewGuid()).sqlite3"
if (-not $env:NODE_PATH) {
    $nodeRoot = Split-Path (Split-Path (Get-Command node).Source)
    $env:NODE_PATH = Join-Path $nodeRoot node_modules
}
$server = Start-Process -FilePath '.\.venv\Scripts\python.exe' -ArgumentList 'run.py','serve' -PassThru -WindowStyle Hidden
try {
    Start-Sleep -Seconds 2
    if ($server.HasExited) { throw 'Test server could not start.' }
    if ($Portfolio) { node tools/v14.cjs } elseif ($Hybrid) { node tools/hybrid.cjs } else { node tools/browser.cjs }
    if ($LASTEXITCODE -ne 0) { throw 'Browser test failed.' }
} finally {
    if (-not $server.HasExited) { .\.venv\Scripts\python.exe run.py stop }
}
