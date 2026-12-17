$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $ProjectRoot 'backend'
$Frontend = Join-Path $ProjectRoot 'frontend'
$BackendEnv = Join-Path $Backend '.env'
$Python = Join-Path $Backend '.venv\Scripts\python.exe'
$Node = (Get-Command node.exe -ErrorAction Stop).Source
$Vite = Join-Path $Frontend 'node_modules\vite\bin\vite.js'
$LogDir = Join-Path $ProjectRoot 'logs'
$BackendPidFile = Join-Path $LogDir 'backend.pid'
$FrontendPidFile = Join-Path $LogDir 'frontend.pid'

if (-not (Test-Path -LiteralPath $BackendEnv)) { throw 'backend\.env is missing. Run scripts\provision-local-postgres.ps1 first.' }
if (-not (Test-Path -LiteralPath $Python) -or -not (Test-Path -LiteralPath $Vite)) {
  throw 'Dependencies are missing. Use the approved local setup instructions first.'
}
function Test-TrackedProcessRunning([string]$PidPath) {
  if (-not (Test-Path -LiteralPath $PidPath)) { return $false }
  foreach ($Record in (Get-Content -LiteralPath $PidPath)) {
    $Parts = $Record.Trim().Split('|')
    if ($Parts.Count -ne 2) { continue }
    $TrackedId = 0
    $TrackedTicks = [long]0
    if (-not [int]::TryParse($Parts[0], [ref]$TrackedId)) { continue }
    if (-not [long]::TryParse($Parts[1], [ref]$TrackedTicks)) { continue }
    $TrackedProcess = Get-Process -Id $TrackedId -ErrorAction SilentlyContinue
    if ($TrackedProcess) {
      try {
        if ($TrackedProcess.StartTime.ToUniversalTime().Ticks -eq $TrackedTicks) { return $true }
      } catch { return $true }
    }
  }
  return $false
}
if ((Test-TrackedProcessRunning $BackendPidFile) -or (Test-TrackedProcessRunning $FrontendPidFile)) {
  throw 'A CyberLab server process is already running. Stop it with scripts\stop.ps1 before starting again.'
}

$BindHost = '127.0.0.1'
Push-Location $Backend
try {
  $BindPort = [int](& $Python -c "from app.core.config import load_dotenv; from app.core.settings import get_settings; load_dotenv(); print(get_settings().port)")
  if ($LASTEXITCODE -ne 0 -or $BindPort -lt 1 -or $BindPort -gt 65535) { throw 'Backend settings validation failed.' }
  $DbCheck = @'
from app.core.config import load_dotenv
load_dotenv()
from sqlalchemy import text
from app.database.engine import get_engine
engine = get_engine()
try:
    with engine.connect() as connection:
        database, is_superuser = connection.execute(text("SELECT current_database(), rolsuper FROM pg_roles WHERE rolname = current_user")).one()
    if database != "cyberlab" or is_superuser:
        raise RuntimeError
except Exception:
    raise SystemExit("Application database check failed; details suppressed.")
finally:
    engine.dispose()
'@
  $null = & $Python -c $DbCheck 2>$null
  if ($LASTEXITCODE -ne 0) { throw 'The local cyberlab database is unavailable or the app role is not least-privilege.' }
} finally {
  Pop-Location
}

foreach ($Port in @($BindPort, 5173)) {
  $Listener = Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($Listener) { throw "Local port $Port is already in use; no server was started or stopped." }
}

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$BackendOut = Join-Path $LogDir 'backend.log'
$BackendErr = Join-Path $LogDir 'backend-error.log'
$FrontendOut = Join-Path $LogDir 'frontend.log'
$FrontendErr = Join-Path $LogDir 'frontend-error.log'
$BackendProcess = $null
$FrontendProcess = $null

function Get-ProcessRecord([int]$ProcessId) {
  $Process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
  if ($Process) { return "$($Process.Id)|$($Process.StartTime.ToUniversalTime().Ticks)" }
}
function Get-ListenerId([int]$Port) {
  $Pattern = '^\s*TCP\s+\S+:' + [regex]::Escape([string]$Port) + '\s+\S+\s+LISTENING\s+(\d+)\s*$'
  for ($Attempt = 0; $Attempt -lt 40; $Attempt++) {
    foreach ($Line in (netstat.exe -ano -p tcp | Select-String -Pattern $Pattern)) {
      $Match = [regex]::Match([string]$Line, 'LISTENING\s+(\d+)\s*$')
      if ($Match.Success) { return [int]$Match.Groups[1].Value }
    }
    Start-Sleep -Milliseconds 250
  }
}

try {
  $BackendProcess = Start-Process -FilePath $Python -ArgumentList @('-m','app.run') -WorkingDirectory $Backend -WindowStyle Hidden -PassThru -RedirectStandardOutput $BackendOut -RedirectStandardError $BackendErr
  $FrontendProcess = Start-Process -FilePath $Node -ArgumentList @($Vite,'--host',$BindHost,'--port','5173') -WorkingDirectory $Frontend -WindowStyle Hidden -PassThru -RedirectStandardOutput $FrontendOut -RedirectStandardError $FrontendErr
  $Ready = $false
  for ($Attempt = 0; $Attempt -lt 40; $Attempt++) {
    if ($BackendProcess.HasExited -or $FrontendProcess.HasExited) { throw 'A server process exited during startup.' }
    try {
      $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$BindPort/api/v1/health" -TimeoutSec 2
      $Ui = Invoke-WebRequest -Uri 'http://127.0.0.1:5173/' -TimeoutSec 2 -UseBasicParsing
      if ($Health.status -eq 'ok' -and $Ui.StatusCode -eq 200) { $Ready = $true; break }
    } catch { }
    Start-Sleep -Milliseconds 500
  }
  if (-not $Ready) { throw 'Backend health and frontend readiness checks did not both pass.' }

  $BackendRecords = @((Get-ProcessRecord $BackendProcess.Id))
  $BackendListenerId = Get-ListenerId $BindPort
  if ($BackendListenerId -and $BackendListenerId -ne $BackendProcess.Id) { $BackendRecords += Get-ProcessRecord $BackendListenerId }
  $FrontendRecords = @((Get-ProcessRecord $FrontendProcess.Id))
  $FrontendListenerId = Get-ListenerId 5173
  if ($FrontendListenerId -and $FrontendListenerId -ne $FrontendProcess.Id) { $FrontendRecords += Get-ProcessRecord $FrontendListenerId }
  Set-Content -Path $BackendPidFile -Value $BackendRecords -Encoding ascii
  Set-Content -Path $FrontendPidFile -Value $FrontendRecords -Encoding ascii
  Write-Host 'CyberLab Manager is running on loopback.'
  Write-Host 'UI:     http://127.0.0.1:5173'
  Write-Host "Swagger: http://127.0.0.1:$BindPort/docs"
  Write-Host "Health:  http://127.0.0.1:$BindPort/api/v1/health"
  Write-Host "Logs: $LogDir"
} catch {
  foreach ($Process in @($BackendProcess, $FrontendProcess)) {
    if ($Process -and -not $Process.HasExited) { Stop-Process -Id $Process.Id -ErrorAction SilentlyContinue }
  }
  Remove-Item -LiteralPath $BackendPidFile,$FrontendPidFile -Force -ErrorAction SilentlyContinue
  throw "Startup failed. Review local logs in '$LogDir'; no unrelated process was stopped."
}
