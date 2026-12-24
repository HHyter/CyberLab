$ErrorActionPreference = 'Stop'

$scriptsRoot = Split-Path -Parent $PSScriptRoot
$diagnosticPath = Join-Path $scriptsRoot 'diagnose-wazuh-windows-agent.ps1'
$source = [System.IO.File]::ReadAllText($diagnosticPath)
$tokens = $null
$parseErrors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseInput($source, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count -gt 0) {
    throw 'FAIL: the read-only diagnostic script does not parse.'
}

$commands = @($ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.CommandAst] }, $true) |
    ForEach-Object { $_.GetCommandName() } | Where-Object { $_ })
$mutatingCommands = @(
    'Add-Content', 'Copy-Item', 'Move-Item', 'New-Item', 'Out-File', 'Remove-Item',
    'Restart-Service', 'Set-Content', 'Set-Service', 'Start-Process', 'Start-Service',
    'Stop-Service', 'Invoke-RestMethod', 'Invoke-WebRequest', 'msiexec.exe'
)
$foundMutations = @($commands | Where-Object { $_ -in $mutatingCommands })
if ($foundMutations.Count -gt 0) {
    throw "FAIL: the diagnostic script contains a prohibited mutation command: $($foundMutations -join ', ')."
}
if ($source -notmatch 'Get-CyberLabWazuhAgentLogSummary' -or
    $source -notmatch 'ApprovedScopeMatch' -or
    $source -notmatch 'Administrator_required') {
    throw 'FAIL: the diagnostic script is missing safe log summarization, approved-scope validation, or its elevation guard.'
}
if ($source -notmatch 'AgentServiceStatus' -or
    $source -notmatch 'StateFilePresent' -or
    $source -notmatch 'AgentStateStatus' -or
    $source -notmatch 'ClientKeysLength' -or
    $source -notmatch 'AgentVersion') {
    throw 'FAIL: the diagnostic does not report the non-secret service/install metadata needed for recovery review.'
}
. (Join-Path $scriptsRoot 'wazuh-windows-agent-config.ps1')
$stateCases = @(
    @{ Name = 'connected'; Lines = @("status='connected'"); Expected = 'connected' },
    @{ Name = 'disconnected'; Lines = @("status='disconnected'"); Expected = 'disconnected' },
    @{ Name = 'pending'; Lines = @("status='pending'"); Expected = 'pending' },
    @{ Name = 'unknown-value'; Lines = @("status='starting'"); Expected = 'UNKNOWN' },
    @{ Name = 'duplicate-status'; Lines = @("status='connected'", "status='disconnected'"); Expected = 'UNKNOWN' },
    @{ Name = 'valid-plus-unsupported'; Lines = @("status='connected'", "status='starting'"); Expected = 'UNKNOWN' },
    @{ Name = 'unquoted-status'; Lines = @('status=connected'); Expected = 'UNKNOWN' },
    @{ Name = 'missing-status'; Lines = @('name=cyberlab-windows-host'); Expected = 'UNKNOWN' }
)
foreach ($case in $stateCases) {
    $actual = Get-CyberLabWazuhAgentStateStatus -Lines $case.Lines
    if ($actual -ne $case.Expected) {
        throw "FAIL: Wazuh state parser case '$($case.Name)' expected '$($case.Expected)' but got '$actual'."
    }
}
if ($source -match '\|\s*Format-List' -or
    $source -notmatch 'diagnosticSummary\.PSObject\.Properties') {
    throw 'FAIL: diagnostic output is not serialized as stable plain key/value lines.'
}

Write-Output 'PASS: Windows Agent diagnostic parses, reports allowlisted state status, serializes stable key/value metadata, summarizes logs, validates the approved config scope, requires Administrator, and contains no service/file/network mutation command.'
