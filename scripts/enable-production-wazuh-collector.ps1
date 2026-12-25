[CmdletBinding(SupportsShouldProcess = $true)]
param(
  [switch]$Enable,
  [switch]$Disable
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $ProjectRoot 'backend'
$Python = Join-Path $Backend '.venv\Scripts\python.exe'
$EnvFile = Join-Path $Backend '.env'
$PidFile = Join-Path $ProjectRoot 'logs\backend.pid'
$Port = 8000
$FlagName = 'CYBERLAB_SECURITY_COLLECTOR_ENABLED'

if ($Enable -and $Disable) { throw 'Choose only one of -Enable or -Disable.' }
if (-not $Enable -and -not $Disable) {
  Write-Output 'NO_CHANGE: pass -Enable or -Disable after reviewing the approved production scope.'
  exit 0
}
$DesiredEnabled = [bool]$Enable
$DesiredValue = ([string]$DesiredEnabled).ToLowerInvariant()
$ModeName = if ($DesiredEnabled) { 'enable' } else { 'disable' }

if (-not (Test-Path -LiteralPath $Python -PathType Leaf) -or -not (Test-Path -LiteralPath $EnvFile -PathType Leaf)) {
  throw 'Required CyberLab backend files are missing; no changes were made.'
}

$Python = (Resolve-Path -LiteralPath $Python).Path
$EnvLines = [string[]](Get-Content -LiteralPath $EnvFile -Encoding UTF8)
$FlagIndexes = @()
for ($Index = 0; $Index -lt $EnvLines.Length; $Index++) {
  if ($EnvLines[$Index] -match '^\s*CYBERLAB_SECURITY_COLLECTOR_ENABLED\s*=') { $FlagIndexes += $Index }
}
if ($FlagIndexes.Count -ne 1) { throw 'Expected exactly one Collector flag in backend/.env; no changes were made.' }
$FlagIndex = [int]$FlagIndexes[0]
$OldFlagValue = ([regex]::Replace($EnvLines[$FlagIndex], '^.*?=', '')).Trim().Trim('"').Trim("'").ToLowerInvariant()
if ($OldFlagValue -notin @('true', 'false')) { throw 'Collector flag is not a Boolean; no changes were made.' }
$OriginalEnvLines = [string[]]$EnvLines.Clone()

# Confirm the application database without printing or exposing its URL.
$DatabaseGuard = @'
import sys
from app.core.config import load_dotenv
from sqlalchemy import text
from app.database.engine import get_engine

load_dotenv()
engine = get_engine()
connection = engine.connect()
transaction = None
try:
    transaction = connection.begin()
    connection.exec_driver_sql("SET TRANSACTION READ ONLY")
    row = connection.execute(text("SELECT current_database(), current_schema(), current_user, role.rolsuper, inet_server_addr()::text FROM pg_roles AS role WHERE role.rolname = current_user")).one()
    server_ip = str(row[4]).split("/", 1)[0] if row[4] else ""
    if (row[0], row[1], row[2], bool(row[3]), server_ip) != ("cyberlab", "public", "cyberlab_app", False, "127.0.0.1"):
        print("DB_TARGET=REJECTED database=" + str(row[0]) + " schema=" + str(row[1]) + " role=" + str(row[2]) + " superuser=" + str(bool(row[3])).lower() + " server_ip=" + server_ip)
        sys.exit(23)
    print("DB_TARGET=cyberlab/public runtime=cyberlab_app superuser=0 loopback=1")
except Exception as exc:
    print("DB_TARGET=ERROR type=" + type(exc).__name__)
    sys.exit(1)
finally:
    if transaction is not None:
        transaction.rollback()
    connection.close()
    engine.dispose()
'@
$DatabaseGuardFile = Join-Path $Backend ('.wazuh-db-guard-' + [guid]::NewGuid().ToString('N') + '.py')
[System.IO.File]::WriteAllText($DatabaseGuardFile, $DatabaseGuard, (New-Object System.Text.UTF8Encoding($false)))
Push-Location -LiteralPath $Backend
try {
  $DatabaseGuardOutput = @(& $Python $DatabaseGuardFile 2>&1)
  $DatabaseGuardExit = $LASTEXITCODE
} finally {
  Pop-Location
  try { if ([System.IO.File]::Exists($DatabaseGuardFile)) { [System.IO.File]::Delete($DatabaseGuardFile) } } catch { }
}
if ($DatabaseGuardExit -ne 0 -or (($DatabaseGuardOutput -join "`n") -notmatch 'DB_TARGET=cyberlab/public runtime=cyberlab_app superuser=0 loopback=1')) {
  throw 'Read-only production database target guard failed; no process or configuration changed.'
}
Write-Output 'PREFLIGHT=PASS database=cyberlab schema=public runtime=cyberlab_app loopback=true'

$ExpectedCommand = '^"?' + [regex]::Escape($Python) + '"?\s+-m\s+app\.run(?:\s|$)'
function Test-ExpectedBackendProcess([int]$ProcessId) {
  $ProcessInfo = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
  if (-not $ProcessInfo) { return $false }
  return [string]$ProcessInfo.CommandLine -match $script:ExpectedCommand
}

$Listeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique)
if ($Listeners.Count -ne 1) { throw 'Expected one production backend listener on port 8000; no changes were made.' }
$ListenerId = [int]$Listeners[0]
if (-not (Test-ExpectedBackendProcess $ListenerId)) { throw 'Port 8000 is not owned by the expected CyberLab backend; no changes were made.' }
if (-not (Test-Path -LiteralPath $PidFile -PathType Leaf)) { throw 'The tracked backend PID file is missing; no changes were made.' }

$VerifiedBackendIds = @()
foreach ($Record in Get-Content -LiteralPath $PidFile) {
  $Parts = $Record.Trim().Split('|')
  if ($Parts.Count -ne 2) { continue }
  $RecordedId = 0
  $RecordedTicks = [long]0
  if (-not [int]::TryParse($Parts[0], [ref]$RecordedId) -or -not [long]::TryParse($Parts[1], [ref]$RecordedTicks)) { continue }
  $TrackedProcess = Get-Process -Id $RecordedId -ErrorAction SilentlyContinue
  if (-not $TrackedProcess -or -not (Test-ExpectedBackendProcess $RecordedId)) { continue }
  if ($TrackedProcess.StartTime.ToUniversalTime().Ticks -eq $RecordedTicks) { $VerifiedBackendIds += $RecordedId }
}
if ($ListenerId -notin $VerifiedBackendIds) { throw 'The port owner is not a current tracked backend process; no changes were made.' }
$VerifiedBackendIds = @($VerifiedBackendIds | Sort-Object -Unique)

if (-not $PSCmdlet.ShouldProcess('CyberLab backend on loopback port 8000', "$ModeName the Wazuh Collector and restart only the tracked backend")) {
  Write-Output 'NO_CHANGE=WhatIf_or_declined'
  exit 0
}

function Set-CollectorFlag([string[]]$Lines, [string]$Value) {
  $UpdatedLines = [string[]]$Lines.Clone()
  $UpdatedLines[$script:FlagIndex] = "$script:FlagName=$Value"
  [System.IO.File]::WriteAllText($script:EnvFile, ($UpdatedLines -join [Environment]::NewLine) + [Environment]::NewLine, (New-Object System.Text.UTF8Encoding($false)))
}

function Start-ProjectBackend([bool]$CollectorEnabled, [string]$LogSuffix) {
  $Logs = Join-Path $script:ProjectRoot 'logs'
  if (-not (Test-Path -LiteralPath $Logs -PathType Container)) { New-Item -ItemType Directory -Path $Logs | Out-Null }
  $Stdout = Join-Path $Logs "backend-wazuh-$LogSuffix.log"
  $Stderr = Join-Path $Logs "backend-wazuh-$LogSuffix-error.log"
  $PreviousFlag = [Environment]::GetEnvironmentVariable($script:FlagName, 'Process')
  $Started = $null
  try {
    [Environment]::SetEnvironmentVariable($script:FlagName, ([string]$CollectorEnabled).ToLowerInvariant(), 'Process')
    $Started = Start-Process -FilePath $script:Python -ArgumentList @('-m', 'app.run') -WorkingDirectory $script:Backend -WindowStyle Hidden -PassThru -RedirectStandardOutput $Stdout -RedirectStandardError $Stderr
    $script:LastStartedBackendId = $Started.Id
  } finally {
    [Environment]::SetEnvironmentVariable($script:FlagName, $PreviousFlag, 'Process')
  }

  $ReadyListener = 0
  for ($Attempt = 0; $Attempt -lt 80; $Attempt++) {
    $CurrentListeners = @(Get-NetTCPConnection -State Listen -LocalPort $script:Port -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique)
    if ($CurrentListeners.Count -eq 1) {
      $CandidateId = [int]$CurrentListeners[0]
      if (Test-ExpectedBackendProcess $CandidateId) {
        try {
          $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$($script:Port)/api/v1/health" -TimeoutSec 2
          if ($Health.status -eq 'ok') { $ReadyListener = $CandidateId; break }
        } catch { }
      }
    }
    Start-Sleep -Milliseconds 500
  }
  if ($ReadyListener -eq 0) { throw 'Backend readiness check failed; inspect the private local log files.' }
  return [pscustomobject]@{ StartedId = $Started.Id; ListenerId = $ReadyListener }
}

$FlagChanged = $false
$OldBackendStopped = $false
$NewBackend = $null
$LastStartedBackendId = 0
try {
  Set-CollectorFlag -Lines $OriginalEnvLines -Value $DesiredValue
  $FlagChanged = $true
  $OldBackendStopped = $true
  foreach ($ProcessId in $VerifiedBackendIds) { Stop-Process -Id $ProcessId -ErrorAction Stop }

  $Released = $false
  for ($Attempt = 0; $Attempt -lt 40; $Attempt++) {
    if (@(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue).Count -eq 0) { $Released = $true; break }
    Start-Sleep -Milliseconds 250
  }
  if (-not $Released) { throw 'The tracked backend did not release port 8000.' }

  $Stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ')
  $NewBackend = Start-ProjectBackend -CollectorEnabled $DesiredEnabled -LogSuffix "$ModeName-$Stamp"
  $NewIds = @($NewBackend.StartedId, $NewBackend.ListenerId) | Sort-Object -Unique
  $NewRecords = @()
  foreach ($ProcessId in $NewIds) {
    $Process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if ($Process -and (Test-ExpectedBackendProcess $ProcessId)) { $NewRecords += "$($Process.Id)|$($Process.StartTime.ToUniversalTime().Ticks)" }
  }
  if ($NewRecords.Count -eq 0) { throw 'The restarted backend could not be tracked safely.' }
  Set-Content -LiteralPath $PidFile -Value $NewRecords -Encoding ascii
  Write-Output 'RESULT=PASS'
  Write-Output 'DATABASE_TARGET=cyberlab/public runtime=cyberlab_app loopback=true'
  Write-Output "COLLECTOR_FLAG=$DesiredValue"
  Write-Output 'BACKEND_HEALTH=ok'
  Write-Output 'FRONTEND_RESTARTED=false'
  Write-Output 'SECRETS_PRINTED=false'
} catch {
  if ($FlagChanged) {
    [System.IO.File]::WriteAllText($EnvFile, ($OriginalEnvLines -join [Environment]::NewLine) + [Environment]::NewLine, (New-Object System.Text.UTF8Encoding($false)))
  }
  $RollbackResult = 'NOT_NEEDED'
  if ($OldBackendStopped) {
    $RollbackResult = 'FAIL'
    try {
      $StopCandidates = @($VerifiedBackendIds)
      if ($LastStartedBackendId -gt 0) { $StopCandidates += $LastStartedBackendId }
      if ($NewBackend) { $StopCandidates += @($NewBackend.StartedId, $NewBackend.ListenerId) }
      $CurrentListeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique)
      $StopCandidates += $CurrentListeners
      foreach ($ProcessId in @($StopCandidates | Sort-Object -Unique)) {
        if (Test-ExpectedBackendProcess ([int]$ProcessId)) { Stop-Process -Id ([int]$ProcessId) -ErrorAction SilentlyContinue }
      }
      $PortReleased = $false
      for ($Attempt = 0; $Attempt -lt 40; $Attempt++) {
        if (@(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue).Count -eq 0) { $PortReleased = $true; break }
        Start-Sleep -Milliseconds 250
      }
      if ($PortReleased) {
        $RollbackStamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ')
        $RestoredBackend = Start-ProjectBackend -CollectorEnabled ($OldFlagValue -eq 'true') -LogSuffix "rollback-$RollbackStamp"
        $RestoredIds = @($RestoredBackend.StartedId, $RestoredBackend.ListenerId) | Sort-Object -Unique
        $RestoredRecords = @()
        foreach ($ProcessId in $RestoredIds) {
          $Process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
          if ($Process -and (Test-ExpectedBackendProcess $ProcessId)) { $RestoredRecords += "$($Process.Id)|$($Process.StartTime.ToUniversalTime().Ticks)" }
        }
        if ($RestoredRecords.Count -gt 0) { Set-Content -LiteralPath $PidFile -Value $RestoredRecords -Encoding ascii }
        $RollbackResult = 'PASS'
      }
    } catch { $RollbackResult = 'FAIL' }
  }
  Write-Output 'RESULT=FAIL'
  Write-Output "ERROR_TYPE=$($_.Exception.GetType().Name)"
  Write-Output "ROLLBACK=$RollbackResult"
  Write-Output 'DETAILS=See the timestamped local log file; do not paste it publicly.'
  exit 1
}
