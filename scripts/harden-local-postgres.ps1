param(
  [ValidatePattern('^[A-Za-z][A-Za-z0-9_.-]{0,62}$')]
  [string]$AdminUser = 'postgres'
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $ProjectRoot 'backend'
$BackendEnv = Join-Path $Backend '.env'
$Python = Join-Path $Backend '.venv\Scripts\python.exe'
$Psql = 'C:\Program Files\PostgreSQL\18\bin\psql.exe'

if (-not (Test-Path -LiteralPath $BackendEnv -PathType Leaf)) {
  throw 'backend\.env is missing. Existing application connection settings were not changed.'
}
if (-not (Test-Path -LiteralPath $Python -PathType Leaf) -or -not (Test-Path -LiteralPath $Psql -PathType Leaf)) {
  throw 'The verified local Python environment or PostgreSQL 18 psql.exe is missing.'
}
$PostgresService = Get-Service -Name 'postgresql-x64-18' -ErrorAction Stop
if ($PostgresService.Status -ne 'Running') { throw 'PostgreSQL 18.7 Windows service is not running.' }

function ConvertFrom-SecureStringLocal([Security.SecureString]$Value) {
  $Pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
  try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Pointer) }
  finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Pointer) }
}

function Invoke-PostgresSql([string]$Database, [string]$Sql) {
  $Arguments = @(
    '-X', '-w', '-q', '-h', '127.0.0.1', '-p', '5432', '-U', $AdminUser,
    '-d', $Database, '-A', '-t', '-F', '|', '-v', 'ON_ERROR_STOP=1', '-f', '-'
  )
  $Result = @($Sql | & $Psql @Arguments 2>&1)
  if ($LASTEXITCODE -ne 0) {
    throw "PostgreSQL hardening failed while checking or updating '$Database'. No database was dropped or recreated."
  }
  return $Result
}

$AdminSecure = $null
$AdminPassword = $null
$MigratorPassword = $null
$EncodedPassword = $null
$PreviousPgPassword = $env:PGPASSWORD
$OriginalEnv = [IO.File]::ReadAllText($BackendEnv)
$EnvWritten = $false
try {
  Write-Host "Enter the local PostgreSQL administrator password for role '$AdminUser'. It will not be displayed or stored in the project."
  $AdminSecure = Read-Host "PostgreSQL $AdminUser password" -AsSecureString
  if ($AdminSecure.Length -eq 0) { throw 'A PostgreSQL administrator password is required.' }
  $AdminPassword = ConvertFrom-SecureStringLocal $AdminSecure
  $env:PGPASSWORD = $AdminPassword

  $preflight = (Invoke-PostgresSql 'postgres' @'
SELECT current_setting('server_version'), current_setting('listen_addresses'), current_setting('port'),
       EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyberlab'),
       EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyberlab_test'),
       (SELECT count(*) FROM pg_hba_file_rules WHERE error IS NULL AND auth_method = 'trust'),
       (SELECT count(*) FROM pg_hba_file_rules WHERE error IS NULL AND type LIKE 'host%' AND address IS NOT NULL
          AND address NOT IN ('127.0.0.1', '127.0.0.1/32', '::1', '::1/128')),
       (SELECT count(*) FROM pg_hba_file_rules WHERE error IS NOT NULL);
'@ | Select-Object -Last 1).Trim().Split('|')
  if ($preflight.Count -ne 8 -or $preflight[0] -ne '18.7' -or $preflight[2] -ne '5432') {
    throw 'The authenticated server is not the expected PostgreSQL 18.7 instance on port 5432.'
  }
  $addresses = @($preflight[1].Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
  if (@($addresses | Where-Object { $_ -notin @('127.0.0.1', '::1', 'localhost') }).Count -gt 0 -or
      @($addresses | Where-Object { $_ -in @('127.0.0.1', '::1') }).Count -eq 0) {
    throw 'PostgreSQL is not restricted to explicit loopback addresses; no role or ownership changes were made.'
  }
  if ($preflight[5] -ne '0' -or $preflight[6] -ne '0' -or $preflight[7] -ne '0') {
    throw 'pg_hba.conf has a trust rule, a non-loopback host rule, or a parse error; no ownership changes were made.'
  }
  if ($preflight[3] -ne 't' -or $preflight[4] -ne 't') {
    throw 'Both existing cyberlab databases must be present. This script never creates or recreates them.'
  }

  $revision = (Invoke-PostgresSql 'cyberlab' "SELECT version_num FROM alembic_version;" | Select-Object -Last 1).Trim()
  Push-Location $Backend
  try {
    $graphResult = @(& $Python -B -m app.tools.db_migrate --check-revision $revision 2>&1)
    if ($LASTEXITCODE -ne 0) {
      throw 'The existing Alembic revision has no supported path to the repository head; ownership was not changed.'
    }
    $graphText = $graphResult -join ' '
    $headMatch = [regex]::Match($graphText, 'Alembic head ([A-Za-z0-9_.-]+)\.')
    if (-not $headMatch.Success) { throw 'The repository Alembic head could not be verified; ownership was not changed.' }
    $expectedHead = $headMatch.Groups[1].Value
  } finally {
    Pop-Location
  }
  $beforeCounts = (Invoke-PostgresSql 'cyberlab' @'
SELECT (SELECT count(*) FROM users), (SELECT count(*) FROM audit_logs),
       (SELECT count(*) FROM legacy_vms), (SELECT count(*) FROM legacy_alerts),
       (SELECT count(*) FROM legacy_audit_logs);
'@ | Select-Object -Last 1).Trim()

  $alphabet = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-'
  $randomBytes = New-Object byte[] 48
  $randomChars = New-Object char[] 48
  $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
  try {
    $rng.GetBytes($randomBytes)
    for ($index = 0; $index -lt $randomBytes.Length; $index++) {
      $randomChars[$index] = $alphabet[[int]($randomBytes[$index] -band 63)]
    }
  } finally {
    $rng.Dispose()
    [Array]::Clear($randomBytes, 0, $randomBytes.Length)
  }
  $MigratorPassword = -join $randomChars
  [Array]::Clear($randomChars, 0, $randomChars.Length)

  $roleSql = @"
SELECT 'CREATE ROLE cyberlab_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cyberlab_migrator') \gexec
ALTER ROLE cyberlab_migrator WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD '$MigratorPassword';
ALTER DATABASE cyberlab OWNER TO cyberlab_migrator;
REVOKE ALL PRIVILEGES ON DATABASE cyberlab FROM PUBLIC, cyberlab_app;
GRANT CONNECT ON DATABASE cyberlab TO cyberlab_app;
GRANT CONNECT, CREATE ON DATABASE cyberlab_test TO cyberlab_migrator;
"@
  $null = Invoke-PostgresSql 'postgres' $roleSql

  $ownershipSql = @'
BEGIN;
REASSIGN OWNED BY cyberlab_app TO cyberlab_migrator;
ALTER SCHEMA public OWNER TO cyberlab_migrator;
REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM PUBLIC, cyberlab_app;
REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC, cyberlab_app;
REVOKE CREATE ON SCHEMA public FROM PUBLIC, cyberlab_app;
GRANT USAGE ON SCHEMA public TO cyberlab_app;
GRANT SELECT ON TABLE roles, permissions TO cyberlab_app;
GRANT SELECT, INSERT, DELETE ON TABLE role_permissions TO cyberlab_app;
GRANT SELECT, INSERT, UPDATE ON TABLE users TO cyberlab_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE sessions TO cyberlab_app;
GRANT SELECT, INSERT ON TABLE audit_logs TO cyberlab_app;
GRANT SELECT, UPDATE ON TABLE legacy_vms TO cyberlab_app;
GRANT SELECT, INSERT, UPDATE ON TABLE legacy_alerts TO cyberlab_app;
GRANT SELECT, INSERT ON TABLE legacy_audit_logs, legacy_import_batches TO cyberlab_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO cyberlab_app;
COMMIT;
'@
  $null = Invoke-PostgresSql 'cyberlab' $ownershipSql

  $EncodedPassword = [Uri]::EscapeDataString($MigratorPassword)
  $migrationUrl = 'postgresql+psycopg://cyberlab_migrator:' + $EncodedPassword + '@127.0.0.1:5432/cyberlab'
  $testMigrationUrl = 'postgresql+psycopg://cyberlab_migrator:' + $EncodedPassword + '@127.0.0.1:5432/cyberlab_test'
  $existingLines = @($OriginalEnv -split "`r?`n" | Where-Object { $_ -notmatch '^(MIGRATION_DATABASE_URL|TEST_MIGRATION_DATABASE_URL)=' })
  $updatedEnv = ($existingLines + "MIGRATION_DATABASE_URL=$migrationUrl" + "TEST_MIGRATION_DATABASE_URL=$testMigrationUrl") -join [Environment]::NewLine
  [IO.File]::WriteAllText($BackendEnv, $updatedEnv + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
  $EnvWritten = $true

  Push-Location $Backend
  try {
    & $Python -B -m app.tools.db_migrate --target app
    if ($LASTEXITCODE -ne 0) { throw 'The new runtime privilege migration did not complete. The existing data remains in place; rerun this script after reviewing the migration issue.' }
  } finally {
    Pop-Location
  }

  $verification = (Invoke-PostgresSql 'cyberlab' @'
SELECT pg_get_userbyid(d.datdba), app.rolsuper, app.rolcreatedb, app.rolcreaterole,
       app.rolreplication, app.rolbypassrls,
       (SELECT count(*) FROM pg_auth_members WHERE member = 'cyberlab_app'::regrole),
       (SELECT count(*) FROM pg_auth_members WHERE member = 'cyberlab_migrator'::regrole),
       (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
          WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'S', 'v', 'm', 'f')
            AND c.relowner = 'cyberlab_app'::regrole),
       has_database_privilege('cyberlab_app', 'cyberlab', 'CREATE'),
       has_database_privilege('cyberlab_app', 'cyberlab', 'TEMP'),
       has_schema_privilege('cyberlab_app', 'public', 'CREATE'),
       has_table_privilege('cyberlab_app', 'audit_logs', 'SELECT'),
       has_table_privilege('cyberlab_app', 'audit_logs', 'INSERT'),
       has_table_privilege('cyberlab_app', 'audit_logs', 'UPDATE'),
       has_table_privilege('cyberlab_app', 'audit_logs', 'DELETE'),
       has_table_privilege('cyberlab_app', 'legacy_audit_logs', 'UPDATE'),
       has_table_privilege('cyberlab_app', 'legacy_audit_logs', 'DELETE'),
       (SELECT version_num FROM alembic_version)
FROM pg_database d CROSS JOIN pg_roles app CROSS JOIN pg_roles migrator
WHERE d.datname = 'cyberlab' AND app.rolname = 'cyberlab_app' AND migrator.rolname = 'cyberlab_migrator'
  AND migrator.rolsuper = false AND migrator.rolcreatedb = false AND migrator.rolcreaterole = false
  AND migrator.rolreplication = false AND migrator.rolbypassrls = false;
'@ | Select-Object -Last 1).Trim().Split('|')
  if ($verification.Count -ne 19 -or $verification[0] -ne 'cyberlab_migrator' -or
      $verification[1] -ne 'f' -or $verification[2] -ne 'f' -or $verification[3] -ne 'f' -or
      $verification[4] -ne 'f' -or $verification[5] -ne 'f' -or
      $verification[6] -ne '0' -or $verification[7] -ne '0' -or
      $verification[8] -ne '0' -or $verification[9] -ne 'f' -or
      $verification[10] -ne 'f' -or $verification[11] -ne 'f' -or
      $verification[12] -ne 't' -or $verification[13] -ne 't' -or
      $verification[14] -ne 'f' -or $verification[15] -ne 'f' -or
      $verification[16] -ne 'f' -or $verification[17] -ne 'f' -or
      $verification[18] -ne $expectedHead) {
    throw 'PostgreSQL privilege verification failed. No database was dropped or recreated; inspect role grants locally.'
  }
  $afterCounts = (Invoke-PostgresSql 'cyberlab' @'
SELECT (SELECT count(*) FROM users), (SELECT count(*) FROM audit_logs),
       (SELECT count(*) FROM legacy_vms), (SELECT count(*) FROM legacy_alerts),
       (SELECT count(*) FROM legacy_audit_logs);
'@ | Select-Object -Last 1).Trim()
  if ($beforeCounts -ne $afterCounts) { throw 'Row counts changed during privilege hardening; inspect the database before proceeding.' }

  Write-Host "Least-privilege PostgreSQL setup and Alembic head $expectedHead verified."
  Write-Host 'Database owner: cyberlab_migrator; runtime role: cyberlab_app (non-superuser, no DDL, append-only audit grants).'
  Write-Host 'Row counts for users, audit logs, and legacy tables were preserved.'
  Write-Host 'Migration credentials were saved only to ignored backend\.env; no credential was printed.'
} catch {
  if (-not $EnvWritten -and $null -ne $MigratorPassword) {
    $MigratorPassword = $null
  }
  throw
} finally {
  if ($null -eq $PreviousPgPassword) { Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue }
  else { $env:PGPASSWORD = $PreviousPgPassword }
  $AdminPassword = $null
  $MigratorPassword = $null
  $EncodedPassword = $null
  $migrationUrl = $null
  $roleSql = $null
  $ownershipSql = $null
  $OriginalEnv = $null
  $updatedEnv = $null
  if ($null -ne $AdminSecure) { $AdminSecure.Dispose() }
}
