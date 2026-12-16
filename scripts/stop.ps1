$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $ProjectRoot 'logs'

foreach ($Name in @('backend', 'frontend')) {
  $PidFile = Join-Path $LogDir "$Name.pid"
  if (-not (Test-Path $PidFile)) { continue }
  foreach ($Record in (Get-Content -LiteralPath $PidFile)) {
    $Parts = $Record.Trim().Split('|')
    if ($Parts.Count -ne 2) { continue }
    $ProcessId = 0
    $StartTicks = [long]0
    if (-not [int]::TryParse($Parts[0], [ref]$ProcessId)) { continue }
    if (-not [long]::TryParse($Parts[1], [ref]$StartTicks)) { continue }
    $Process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if ($Process -and $Process.StartTime.ToUniversalTime().Ticks -eq $StartTicks) {
      Stop-Process -Id $ProcessId -ErrorAction SilentlyContinue
      Write-Host "Stopped $Name process $ProcessId."
    }
  }
  Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}
