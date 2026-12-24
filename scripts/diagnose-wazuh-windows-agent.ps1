[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$ManagerAddress
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$parsedManagerAddress = $null
if (-not [System.Net.IPAddress]::TryParse($ManagerAddress, [ref]$parsedManagerAddress) -or
    $parsedManagerAddress.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
    throw 'ManagerAddress must be a valid IPv4 address supplied for this local deployment.'
}

$agentRoot = Join-Path ${env:ProgramFiles(x86)} 'ossec-agent'
$configPath = Join-Path $agentRoot 'ossec.conf'
$logPath = Join-Path $agentRoot 'ossec.log'
$statePath = Join-Path $agentRoot 'wazuh-agent.state'
$clientKeysPath = Join-Path $agentRoot 'client.keys'
$versionPath = Join-Path $agentRoot 'VERSION.json'

$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object System.Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Output 'DIAGNOSTIC=BLOCKED reason=Administrator_required'
    exit 2
}

. (Join-Path $PSScriptRoot 'wazuh-windows-agent-config.ps1')

try {
    $bytes = [System.IO.File]::ReadAllBytes($configPath)
    $currentConfigSha256 = (Get-FileHash -LiteralPath $configPath -Algorithm SHA256).Hash
    $bom = if ($bytes.Length -ge 3) { [BitConverter]::ToString($bytes[0..2]) } else { 'short' }
}
catch {
    Write-Output "CONFIG=READ_FAILED exception=$($_.Exception.GetType().Name)"
    exit 3
}

$xmlStatus = 'PASS'
$approvedScopeStatus = 'NOT_CHECKED'
$rootCount = 'unknown'
$sections = 'unknown'
try {
    $document = New-Object System.Xml.XmlDocument
    $document.PreserveWhitespace = $true
    $document.Load($configPath)
    $rootCount = @($document.SelectNodes('/ossec_config')).Count
    $sectionNames = @($document.DocumentElement.ChildNodes |
        Where-Object { $_.NodeType -eq [System.Xml.XmlNodeType]::Element } |
        ForEach-Object {
            if ($_.Name -eq 'wodle') { 'wodle:' + $_.GetAttribute('name') } else { $_.Name }
        })
    $sections = $sectionNames -join ','
}
catch {
    $xmlStatus = "FAIL_$($_.Exception.GetType().Name)"
}

if ($xmlStatus -eq 'PASS') {
    try {
        $projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
        $fimPath = Join-Path $projectRoot 'logs\wazuh-fim-test'
        $serverCaPath = Join-Path $env:ProgramData 'CyberLab\Wazuh\ManagerCA\sslmanager.cert'
        Test-CyberLabWazuhAgentConfig -Document $document -ManagerAddress $ManagerAddress `
            -AgentName 'cyberlab-windows-host' -FimPath $fimPath -ServerCaPath $serverCaPath
        $approvedScopeStatus = 'PASS'
    }
    catch {
        $approvedScopeStatus = 'FAIL'
    }
}

$agentServiceStatus = 'UNKNOWN'
try {
    $agentServiceStatus = [string](Get-Service -Name 'WazuhSvc' -ErrorAction Stop).Status
}
catch {
    $agentServiceStatus = if ($_.FullyQualifiedErrorId -match 'NoServiceFoundForGivenName') { 'ABSENT' } else { 'READ_FAILED' }
}

$stateFilePresent = Test-Path -LiteralPath $statePath -PathType Leaf
$agentStateStatus = 'NOT_PRESENT'
if ($stateFilePresent) {
    try {
        $stateLines = @(Get-Content -LiteralPath $statePath -TotalCount 64 -ErrorAction Stop)
        $agentStateStatus = Get-CyberLabWazuhAgentStateStatus -Lines $stateLines
    }
    catch {
        $agentStateStatus = 'READ_FAILED'
    }
}
$clientKeysLength = 'UNAVAILABLE'
try {
    if (Test-Path -LiteralPath $clientKeysPath -PathType Leaf) {
        $clientKeysLength = [string](Get-Item -LiteralPath $clientKeysPath -ErrorAction Stop).Length
    }
    else {
        $clientKeysLength = '0'
    }
}
catch {
    $clientKeysLength = 'READ_FAILED'
}

$agentVersion = 'UNKNOWN'
try {
    $versionDocument = Get-Content -LiteralPath $versionPath -Raw -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
    if ($versionDocument.version) { $agentVersion = [string]$versionDocument.version }
}
catch {
    $agentVersion = 'READ_FAILED'
}

$diagnosticSummary = [pscustomobject]@{
    AgentServiceStatus = $agentServiceStatus
    StateFilePresent = $stateFilePresent
    AgentStateStatus = $agentStateStatus
    ClientKeysLength = $clientKeysLength
    AgentVersion = $agentVersion
    ConfigRead = 'PASS'
    XmlParse = $xmlStatus
    Bytes = $bytes.Length
    FirstThreeBytes = $bom
    RootCount = $rootCount
    TopLevelSections = $sections
    ApprovedScopeMatch = $approvedScopeStatus
    CurrentConfigSha256 = $currentConfigSha256
}

# Format-List emits formatting records when this script is called from another
# PowerShell script and its output is redirected to a file. Serialize stable,
# non-secret fields as plain key/value lines instead.
$diagnosticSummary.PSObject.Properties | ForEach-Object {
    '{0}={1}' -f $_.Name, $_.Value
}

try {
    . (Join-Path $PSScriptRoot 'wazuh-windows-agent-config.ps1')
    $recentLines = @(Get-Content -LiteralPath $logPath -Tail 80 -ErrorAction Stop)
    Get-CyberLabWazuhAgentLogSummary -Lines $recentLines
}
catch {
    Write-Output "AGENT_LOG=READ_FAILED exception=$($_.Exception.GetType().Name)"
}
