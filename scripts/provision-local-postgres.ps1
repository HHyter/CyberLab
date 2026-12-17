param(
  [ValidatePattern('^[A-Za-z][A-Za-z0-9_.-]{0,62}$')]
  [string]$AdminUser = 'postgres'
)

$ErrorActionPreference = 'Stop'

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendEnv = Join-Path $ProjectRoot 'backend\.env'
$Psql = 'C:\Program Files\PostgreSQL\18\bin\psql.exe'

if (-not (Test-Path -LiteralPath $Psql -PathType Leaf)) {
  throw 'PostgreSQL 18 psql.exe was not found at its verified installation path.'
}
if (Test-Path -LiteralPath $BackendEnv) {
  throw 'backend\.env already exists. It was left unchanged; inspect it locally before provisioning.'
}

function ConvertFrom-SecureStringLocal([Security.SecureString]$Value) {
  $Pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
  try {
    return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Pointer)
  } finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Pointer)
  }
}

function Invoke-PostgresSql([string]$Sql) {
  $Arguments = @(
    '-X', '-w', '-h', '127.0.0.1', '-p', '5432', '-U', $AdminUser,
    '-d', 'postgres', '-A', '-t', '-F', '|', '-v', 'ON_ERROR_STOP=1', '-f', '-'
  )
  $Result = @($Sql | & $Psql @Arguments 2>&1)
  if ($LASTEXITCODE -ne 0) {
    throw 'PostgreSQL provisioning failed. No database was dropped or overwritten. Review the local psql error output and retry.'
  }
  return $Result
}

Write-Host "Enter the local PostgreSQL administrator password for role '$AdminUser'. It will not be displayed or stored in the project."
$AdminSecure = Read-Host "PostgreSQL $AdminUser password" -AsSecureString
if ($AdminSecure.Length -eq 0) { throw 'A PostgreSQL administrator password is required.' }
$AdminPassword = ConvertFrom-SecureStringLocal $AdminSecure
$PreviousPgPassword = $env:PGPASSWORD
try {
  $env:PGPASSWORD = $AdminPassword
  $ServerSettings = (Invoke-PostgresSql "SELECT current_setting('server_version'), current_setting('listen_addresses'), current_setting('port');" | Select-Object -Last 1).Trim().Split('|')
  if ($ServerSettings.Count -ne 3 -or $ServerSettings[0] -ne '18.7' -or $ServerSettings[2] -ne '5432') {
    throw 'The authenticated PostgreSQL server must be version 18.7 on port 5432.'
  }
  $ListenAddresses = @($ServerSettings[1].Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
  if (@($ListenAddresses | Where-Object { $_ -notin @('127.0.0.1', '::1', 'localhost') }).Count -gt 0) {
    throw 'PostgreSQL is not restricted to loopback. Database provisioning stopped.'
  }
  if (@($ListenAddresses | Where-Object { $_ -in @('127.0.0.1', '::1') }).Count -eq 0) {
    throw 'PostgreSQL has no explicit loopback listener. Database provisioning stopped.'
  }

  $PreflightSql = @'
SELECT
  EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyberlab'),
  COALESCE((SELECT pg_get_userbyid(datdba) = 'cyberlab_migrator' FROM pg_database WHERE datname = 'cyberlab'), false),
  EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyberlab_test'),
  COALESCE((SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = 'cyberlab_test'), '');
'@
  $Preflight = (Invoke-PostgresSql $PreflightSql | Select-Object -Last 1).Trim().Split('|')
  if ($Preflight.Count -ne 4) { throw 'Could not safely inspect existing database ownership. No changes were made.' }
  $AppExists = $Preflight[0] -eq 't'
  $AppOwned = $Preflight[1] -eq 't'
  $TestExists = $Preflight[2] -eq 't'
  $TestOwner = $Preflight[3]
  Write-Host "Pre-existing database status: cyberlab=$AppExists; cyberlab_test=$TestExists. Existing database contents will be preserved."
  if (($AppExists -and -not $AppOwned) -or ($TestExists -and $TestOwner -notin @('cyberlab_app', 'cyberlab_migrator'))) {
    throw 'An existing CyberLab database has an unexpected owner. No role or database changes were made; review the local owner before proceeding.'
  }

  function New-LocalPassword {
    $Alphabet = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-'
    $RandomBytes = New-Object byte[] 48
    $RandomChars = New-Object char[] 48
    $Rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
      $Rng.GetBytes($RandomBytes)
      for ($Index = 0; $Index -lt $RandomBytes.Length; $Index++) {
        $RandomChars[$Index] = $Alphabet[[int]($RandomBytes[$Index] -band 63)]
      }
    } finally {
      $Rng.Dispose()
      [Array]::Clear($RandomBytes, 0, $RandomBytes.Length)
    }
    $Generated = -join $RandomChars
    [Array]::Clear($RandomChars, 0, $RandomChars.Length)
    return $Generated
  }
  $AppPassword = New-LocalPassword
  $MigratorPassword = New-LocalPassword

  $ProvisionSql = @"
SELECT 'CREATE ROLE cyberlab_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cyberlab_app') \gexec
ALTER ROLE cyberlab_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD '$AppPassword';
SELECT 'CREATE ROLE cyberlab_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cyberlab_migrator') \gexec
ALTER ROLE cyberlab_migrator WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD '$MigratorPassword';
SELECT 'CREATE DATABASE cyberlab OWNER cyberlab_migrator' WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyberlab') \gexec
SELECT 'CREATE DATABASE cyberlab_test OWNER cyberlab_app' WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyberlab_test') \gexec
REVOKE ALL PRIVILEGES ON DATABASE cyberlab FROM PUBLIC, cyberlab_app;
GRANT CONNECT ON DATABASE cyberlab TO cyberlab_app;
GRANT CONNECT, TEMPORARY ON DATABASE cyberlab_test TO cyberlab_app;
GRANT CONNECT, CREATE ON DATABASE cyberlab_test TO cyberlab_migrator;
SELECT datname, pg_get_userbyid(datdba) FROM pg_database WHERE datname IN ('cyberlab', 'cyberlab_test') ORDER BY datname;
SELECT rolname, rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname = 'cyberlab_app';
SELECT rolname, rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname = 'cyberlab_migrator';
"@
  $null = Invoke-PostgresSql $ProvisionSql

  $EncodedPassword = [Uri]::EscapeDataString($AppPassword)
  $DatabaseUrl = 'postgresql+psycopg://cyberlab_app:' + $EncodedPassword + '@127.0.0.1:5432/cyberlab'
  $TestDatabaseUrl = 'postgresql+psycopg://cyberlab_app:' + $EncodedPassword + '@127.0.0.1:5432/cyberlab_test'
  $EncodedMigratorPassword = [Uri]::EscapeDataString($MigratorPassword)
  $MigrationDatabaseUrl = 'postgresql+psycopg://cyberlab_migrator:' + $EncodedMigratorPassword + '@127.0.0.1:5432/cyberlab'
  $TestMigrationDatabaseUrl = 'postgresql+psycopg://cyberlab_migrator:' + $EncodedMigratorPassword + '@127.0.0.1:5432/cyberlab_test'
  $EnvContent = @"
# Local-only CyberLab Manager settings. This file is ignored by Git.
CYBERLAB_HOST=127.0.0.1
CYBERLAB_PORT=8000
DATABASE_URL=$DatabaseUrl
TEST_DATABASE_URL=$TestDatabaseUrl
MIGRATION_DATABASE_URL=$MigrationDatabaseUrl
TEST_MIGRATION_DATABASE_URL=$TestMigrationDatabaseUrl
CYBERLAB_MODE=demo
CYBERLAB_ALLOWED_ORIGINS=http://127.0.0.1:5173
"@
  [IO.File]::WriteAllText($BackendEnv, $EnvContent, [Text.UTF8Encoding]::new($false))
} finally {
  if ($null -eq $PreviousPgPassword) { Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue }
  else { $env:PGPASSWORD = $PreviousPgPassword }
  $AdminPassword = $null
  $AppPassword = $null
  $MigratorPassword = $null
  $EncodedPassword = $null
  $EncodedMigratorPassword = $null
  $DatabaseUrl = $null
  $TestDatabaseUrl = $null
  $MigrationDatabaseUrl = $null
  $TestMigrationDatabaseUrl = $null
  $EnvContent = $null
  if ($null -ne $AdminSecure) { $AdminSecure.Dispose() }
}

Write-Host 'Provisioning complete. Created missing databases only; existing database contents were preserved.'
Write-Host 'The application role is a non-superuser. Local URLs were saved to ignored backend\.env; no credential was printed.'
