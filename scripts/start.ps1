$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $ProjectRoot 'backend'
$Frontend = Join-Path $ProjectRoot 'frontend'
$Python = Join-Path $Backend '.venv\Scripts\python.exe'
$Node = (Get-Command node.exe -ErrorAction Stop).Source
$Vite = Join-Path $Frontend 'node_modules\vite\bin\vite.js'
$LogDir = Join-Path $ProjectRoot 'logs'

if (-not (Test-Path $Python) -or -not (Test-Path $Vite)) {
  throw 'Dependencies are missing. Run .\scripts\setup.ps1 first.'
}
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$BackendOut = Join-Path $LogDir 'backend.log'
$BackendErr = Join-Path $LogDir 'backend-error.log'
$FrontendOut = Join-Path $LogDir 'frontend.log'
$FrontendErr = Join-Path $LogDir 'frontend-error.log'

$EnvPath = Join-Path $ProjectRoot '.env'
if (Test-Path $EnvPath) {
  foreach ($Line in Get-Content -LiteralPath $EnvPath -Encoding utf8) {
    if ($Line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$') {
      $Key = $Matches[1]
      $Value = $Matches[2].Trim().Trim('"').Trim("'")
      if (-not (Test-Path "Env:$Key")) { Set-Item -Path "Env:$Key" -Value $Value }
    }
  }
}

$BindHost = if ($env:CYBERLAB_HOST) { $env:CYBERLAB_HOST } else { '127.0.0.1' }
$BindPort = if ($env:CYBERLAB_PORT) { $env:CYBERLAB_PORT } else { '8000' }
$ApiArgs = @('-m','uvicorn','main:app','--host',$BindHost,'--port',$BindPort)
$BackendProcess = Start-Process -FilePath $Python -ArgumentList $ApiArgs -WorkingDirectory $Backend -WindowStyle Hidden -PassThru -RedirectStandardOutput $BackendOut -RedirectStandardError $BackendErr
$FrontendProcess = Start-Process -FilePath $Node -ArgumentList @($Vite,'--host','127.0.0.1','--port','5173') -WorkingDirectory $Frontend -WindowStyle Hidden -PassThru -RedirectStandardOutput $FrontendOut -RedirectStandardError $FrontendErr

function Get-ProcessRecord([int]$ProcessId) {
  $Process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
  if ($Process) { return "$($Process.Id)|$($Process.StartTime.ToUniversalTime().Ticks)" }
}
function Get-ListenerId([int]$Port) {
  $Pattern = '^\s*TCP\s+\S+:' + [regex]::Escape([string]$Port) + '\s+\S+\s+LISTENING\s+(\d+)\s*$'
  for ($Attempt = 0; $Attempt -lt 20; $Attempt++) {
    foreach ($Line in (netstat.exe -ano -p tcp | Select-String -Pattern $Pattern)) {
      $Match = [regex]::Match([string]$Line, 'LISTENING\s+(\d+)\s*$')
      if ($Match.Success) { return [int]$Match.Groups[1].Value }
    }
    Start-Sleep -Milliseconds 250
  }
}

$BackendRecords = @((Get-ProcessRecord $BackendProcess.Id))
$BackendListenerId = Get-ListenerId ([int]$BindPort)
if ($BackendListenerId -and $BackendListenerId -ne $BackendProcess.Id) { $BackendRecords += Get-ProcessRecord $BackendListenerId }
$FrontendRecords = @((Get-ProcessRecord $FrontendProcess.Id))
$FrontendListenerId = Get-ListenerId 5173
if ($FrontendListenerId -and $FrontendListenerId -ne $FrontendProcess.Id) { $FrontendRecords += Get-ProcessRecord $FrontendListenerId }
Set-Content -Path (Join-Path $LogDir 'backend.pid') -Value $BackendRecords -Encoding ascii
Set-Content -Path (Join-Path $LogDir 'frontend.pid') -Value $FrontendRecords -Encoding ascii
Write-Host "CyberLab Manager is starting. UI: http://127.0.0.1:5173  API: http://127.0.0.1:$BindPort/docs"
Write-Host "Process IDs: backend $($BackendRecords -join ', '), frontend $($FrontendRecords -join ', '). Logs: $LogDir"
