$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $ProjectRoot 'backend'
$Frontend = Join-Path $ProjectRoot 'frontend'
$Python = (Get-Command python -ErrorAction Stop).Source
$Npm = (Get-Command npm.cmd -ErrorAction Stop).Source

Write-Host '[1/2] Creating the project Python environment...'
if (-not (Test-Path (Join-Path $Backend '.venv\Scripts\python.exe'))) {
  & $Python -m venv (Join-Path $Backend '.venv')
  if ($LASTEXITCODE -ne 0) { throw 'Python virtual environment creation failed.' }
}
$VenvPython = Join-Path $Backend '.venv\Scripts\python.exe'
& $VenvPython -m pip install --cache-dir (Join-Path $ProjectRoot '.cache\pip') -r (Join-Path $Backend 'requirements-dev.txt')
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }

Write-Host '[2/2] Installing frontend packages into the project...'
& $Npm --cache (Join-Path $ProjectRoot '.cache\npm') install --prefix $Frontend --no-audit --no-fund
if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }

Write-Host 'Dependencies are installed locally in backend\.venv and frontend\node_modules.'
