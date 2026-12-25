$ErrorActionPreference = 'Stop'
. (Join-Path (Split-Path -Parent $PSScriptRoot) 'wazuh-windows-agent-config.ps1')

$xml = @'
<ossec_config>
  <client>
    <server><address>0.0.0.0</address><port>1514</port><protocol>tcp</protocol></server>
    <enrollment><enabled>no</enabled><manager_address>0.0.0.0</manager_address><port>1515</port></enrollment>
  </client>
  <localfile><location>Application</location><log_format>eventchannel</log_format></localfile>
  <localfile><location>Security</location><log_format>eventchannel</log_format></localfile>
  <localfile><location>System</location><log_format>eventchannel</log_format></localfile>
  <rootcheck><disabled>no</disabled></rootcheck>
  <sca><enabled>yes</enabled><scan_on_start>yes</scan_on_start></sca>
  <wodle name="syscollector"><disabled>no</disabled><scan_on_start>yes</scan_on_start></wodle>
  <syscheck>
    <disabled>no</disabled>
    <directories>%WINDIR%\System32</directories>
    <directories realtime="yes">%PROGRAMDATA%\Startup</directories>
    <windows_registry>HKEY_LOCAL_MACHINE\Security</windows_registry>
    <registry_ignore>HKEY_LOCAL_MACHINE\Security\SAM</registry_ignore>
  </syscheck>
  <active-response><disabled>no</disabled></active-response>
</ossec_config>
'@

function Assert-Equal {
    param([string]$Expected, [string]$Actual, [string]$Name)
    if ($Expected -ne $Actual) { throw "FAIL $Name expected '$Expected' got '$Actual'." }
}

$document = New-Object System.Xml.XmlDocument
$document.PreserveWhitespace = $true
$document.LoadXml($xml)
$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$fim = Join-Path $repoRoot 'logs\wazuh-fim-test'
$manager = '192.0.2.10'
$agentName = 'cyberlab-windows-host'
$serverCaPath = Join-Path $env:ProgramData 'CyberLab\Wazuh\ManagerCA\sslmanager.cert'
ConvertTo-CyberLabWazuhAgentConfig -Document $document -ManagerAddress $manager -AgentName $agentName -FimPath $fim -ServerCaPath $serverCaPath
Test-CyberLabWazuhAgentConfig -Document $document -ManagerAddress $manager -AgentName $agentName -FimPath $fim -ServerCaPath $serverCaPath

$root = $document.DocumentElement
Assert-Equal '0' ([string]@($root.SelectNodes('./localfile')).Count) 'localfile count'
Assert-Equal 'yes' $root.SelectSingleNode('./rootcheck/disabled').InnerText 'rootcheck disabled'
Assert-Equal 'no' $root.SelectSingleNode('./sca/enabled').InnerText 'SCA disabled'
Assert-Equal 'yes' $root.SelectSingleNode("./wodle[@name='syscollector']/disabled").InnerText 'syscollector disabled'
Assert-Equal 'yes' $root.SelectSingleNode('./active-response/disabled').InnerText 'active response disabled'
Assert-Equal $fim $root.SelectSingleNode('./syscheck/directories').InnerText 'single FIM path'
Assert-Equal '1' ([string]@($root.SelectNodes('./syscheck/directories')).Count) 'FIM directory count'
Assert-Equal '0' ([string]@($root.SelectNodes('./syscheck/windows_registry')).Count) 'registry FIM count'
Assert-Equal $manager $root.SelectSingleNode('./client/server/address').InnerText 'manager endpoint'
Assert-Equal $agentName $root.SelectSingleNode('./client/enrollment/agent_name').InnerText 'agent name'
Assert-Equal $serverCaPath $root.SelectSingleNode('./client/enrollment/server_ca_path').InnerText 'Manager CA path'

$serialized = $document.OuterXml
$second = New-Object System.Xml.XmlDocument
$second.PreserveWhitespace = $true
$second.LoadXml($serialized)
ConvertTo-CyberLabWazuhAgentConfig -Document $second -ManagerAddress $manager -AgentName $agentName -FimPath $fim -ServerCaPath $serverCaPath
Test-CyberLabWazuhAgentConfig -Document $second -ManagerAddress $manager -AgentName $agentName -FimPath $fim -ServerCaPath $serverCaPath
Assert-Equal '1' ([string]@($second.SelectNodes('/ossec_config/syscheck/directories')).Count) 'idempotent FIM directory count'

$tempRoot = Join-Path $env:TEMP ('cyberlab-wazuh-config-test-' + [Guid]::NewGuid().ToString('N'))
$tempConfig = Join-Path $tempRoot 'ossec.conf'
$tempBackup = Join-Path $tempRoot 'ossec.conf.backup'
try {
    [void](New-Item -ItemType Directory -Path $tempRoot -Force)
    # Exercise recovery from the actual bad on-disk shape: XmlWriter previously
    # left an XML declaration in the config, which Wazuh's native reader rejects.
    [System.IO.File]::WriteAllText(
        $tempConfig,
        ('<?xml version="1.0" encoding="utf-8"?>' + $xml),
        (New-Object System.Text.UTF8Encoding($false))
    )
    $diskDocument = New-Object System.Xml.XmlDocument
    $diskDocument.PreserveWhitespace = $true
    $diskDocument.Load($tempConfig)
    ConvertTo-CyberLabWazuhAgentConfig -Document $diskDocument -ManagerAddress $manager -AgentName $agentName -FimPath $fim -ServerCaPath $serverCaPath
    Write-CyberLabWazuhAgentConfigAtomic -Document $diskDocument -ConfigPath $tempConfig -BackupPath $tempBackup
    if (-not (Test-Path -LiteralPath $tempBackup -PathType Leaf)) { throw 'FAIL atomic writer did not preserve its backup.' }
    $writtenText = [System.IO.File]::ReadAllText($tempConfig)
    if ($writtenText -match '^\s*<\?xml') { throw 'FAIL atomic writer emitted an XML declaration unsupported by the Wazuh native reader.' }
    $reloadedDocument = New-Object System.Xml.XmlDocument
    $reloadedDocument.PreserveWhitespace = $true
    $reloadedDocument.Load($tempConfig)
    Test-CyberLabWazuhAgentConfig -Document $reloadedDocument -ManagerAddress $manager -AgentName $agentName -FimPath $fim -ServerCaPath $serverCaPath
}
finally {
    Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
}

$bad = New-Object System.Xml.XmlDocument
$bad.LoadXml($xml.Replace('</ossec_config>', '<rootcheck><disabled>no</disabled></rootcheck></ossec_config>'))
$rejected = $false
try {
    ConvertTo-CyberLabWazuhAgentConfig -Document $bad -ManagerAddress $manager -AgentName $agentName -FimPath $fim -ServerCaPath $serverCaPath
}
catch {
    $rejected = $true
}
if (-not $rejected) { throw 'FAIL duplicate rootcheck was not rejected.' }

$routeAddresses = @(
    [pscustomobject]@{ InterfaceIndex = 17; IPAddress = '192.0.2.1'; AddressState = 'Preferred' },
    [pscustomobject]@{ InterfaceIndex = 15; IPAddress = '198.51.100.1'; AddressState = 'Preferred' }
)
$routeDiagnostic = [pscustomobject]@{
    OutgoingInterfaceIndex = 17
    OutgoingInterfaceAlias = 'VMware Network Adapter VMnet1'
    SelectedSourceAddress = [pscustomobject]@{ IPAddress = '192.0.2.1' }
}
$resolvedSource = Resolve-CyberLabWazuhRouteSource -RouteDiagnostic $routeDiagnostic -InterfaceAddresses $routeAddresses
Assert-Equal '192.0.2.1' $resolvedSource.IPAddress 'CIM route source address'
Assert-Equal '17' ([string]$resolvedSource.InterfaceIndex) 'route outgoing interface index'

$routeDiagnostic.SelectedSourceAddress = '198.51.100.1'
$routeRejected = $false
try {
    Resolve-CyberLabWazuhRouteSource -RouteDiagnostic $routeDiagnostic -InterfaceAddresses $routeAddresses | Out-Null
}
catch {
    $routeRejected = $true
}
if (-not $routeRejected) { throw 'FAIL route source on a different interface was accepted.' }
$routeDiagnostic.SelectedSourceAddress = [pscustomobject]@{ IPAddress = '192.0.2.1' }
$routeDiagnostic.OutgoingInterfaceAlias = 'Wi-Fi'
$routeRejected = $false
try {
    Resolve-CyberLabWazuhRouteSource -RouteDiagnostic $routeDiagnostic -InterfaceAddresses $routeAddresses | Out-Null
}
catch {
    $routeRejected = $true
}
if (-not $routeRejected) { throw 'FAIL non-VMnet1 route was accepted.' }

$msiArguments = @(New-CyberLabWazuhMsiInstallArgumentList -MsiPath 'C:\ProgramData\CyberLab\Wazuh\wazuh-agent.msi' -LogPath 'C:\ProgramData\CyberLab\Wazuh\install.log')
Assert-Equal '5' ([string]$msiArguments.Count) 'bare MSI argument count'
Assert-Equal '/i' $msiArguments[0] 'bare MSI install switch'
Assert-Equal '"C:\ProgramData\CyberLab\Wazuh\wazuh-agent.msi"' $msiArguments[1] 'bare MSI package path'
Assert-Equal '/qn' $msiArguments[2] 'bare MSI quiet switch'
Assert-Equal '/l*v' $msiArguments[3] 'bare MSI log switch'
Assert-Equal '"C:\ProgramData\CyberLab\Wazuh\install.log"' $msiArguments[4] 'bare MSI log path'
if (($msiArguments -join ' ') -match 'WAZUH_(MANAGER|REGISTRATION|AGENT_NAME)') {
    throw 'FAIL MSI invocation supplied deployment variables before the CA-pinned configuration was installed.'
}
$unsafeMsiPathRejected = $false
try {
    New-CyberLabWazuhMsiInstallArgumentList -MsiPath 'C:\temp\bad"name.msi' -LogPath 'C:\temp\install.log' | Out-Null
}
catch {
    $unsafeMsiPathRejected = $true
}
if (-not $unsafeMsiPathRejected) { throw 'FAIL an MSI path with embedded quotes was accepted.' }

$eligible = Test-CyberLabWazuhAgentRecoveryEligibility `
    -ServiceStatus 'Stopped' `
    -ServicePath '"C:\Program Files (x86)\ossec-agent\wazuh-agent.exe"' `
    -ExpectedServicePath 'C:\Program Files (x86)\ossec-agent\wazuh-agent.exe' `
    -AgentVersion '4.14.11' `
    -ClientKeysLength 0 `
    -CurrentConfigSha256 ('A' * 64) `
    -KnownBaselineConfigSha256 ('a' * 64)
Assert-Equal 'True' ([string]$eligible) 'verified partial install recovery eligibility'

$scopedRecovery = Test-CyberLabWazuhAgentRecoveryEligibility `
    -ServiceStatus 'Stopped' `
    -ServicePath '"C:\Program Files (x86)\ossec-agent\wazuh-agent.exe"' `
    -ExpectedServicePath 'C:\Program Files (x86)\ossec-agent\wazuh-agent.exe' `
    -AgentVersion '4.14.11' `
    -ClientKeysLength 0 `
    -CurrentConfigSha256 ('B' * 64) `
    -KnownBaselineConfigSha256 ('A' * 64) `
    -CurrentConfigMatchesApprovedScope $true
Assert-Equal 'True' ([string]$scopedRecovery) 'validated approved-scope recovery eligibility'

$runningRecovery = Test-CyberLabWazuhAgentRecoveryEligibility `
    -ServiceStatus 'Running' `
    -ServicePath '"C:\Program Files (x86)\ossec-agent\wazuh-agent.exe"' `
    -ExpectedServicePath 'C:\Program Files (x86)\ossec-agent\wazuh-agent.exe' `
    -AgentVersion '4.14.11' `
    -ClientKeysLength 0 `
    -CurrentConfigSha256 ('A' * 64) `
    -KnownBaselineConfigSha256 ('A' * 64)
Assert-Equal 'True' ([string]$runningRecovery) 'verified running but un-enrolled partial install recovery eligibility'

$diagnosticSummary = Get-CyberLabWazuhAgentLogSummary -Lines @(
    '2026/12/22 17:00:00 wazuh-agent: INFO: Starting agent.'
    '2026/12/22 17:00:01 wazuh-agent: ERROR: enrollment token=example-secret-value failed.'
    '2026/12/22 17:00:02 wazuh-agent: ERROR: client.keys contains sensitive material.'
)
if ($diagnosticSummary -notmatch 'enrollment' -or $diagnosticSummary -notmatch '\[REDACTED\]' -or
    $diagnosticSummary -match 'example-secret-value|sensitive material') {
    throw 'FAIL Agent diagnostic summary did not retain a useful error while redacting sensitive values.'
}

function Assert-RecoveryRejected {
    param([hashtable]$Overrides, [string]$CaseName)
    $arguments = @{
        ServiceStatus = 'Stopped'
        ServicePath = '"C:\Program Files (x86)\ossec-agent\wazuh-agent.exe"'
        ExpectedServicePath = 'C:\Program Files (x86)\ossec-agent\wazuh-agent.exe'
        AgentVersion = '4.14.11'
        ClientKeysLength = 0
        CurrentConfigSha256 = ('A' * 64)
        KnownBaselineConfigSha256 = ('A' * 64)
    }
    foreach ($key in $Overrides.Keys) { $arguments[$key] = $Overrides[$key] }
    $rejectedCase = $false
    try { Test-CyberLabWazuhAgentRecoveryEligibility @arguments | Out-Null }
    catch { $rejectedCase = $true }
    if (-not $rejectedCase) { throw "FAIL unsafe recovery state was accepted: $CaseName." }
}

Assert-RecoveryRejected @{ ServiceStatus = 'StartPending' } 'transient service state'
Assert-RecoveryRejected @{ ServiceStatus = 'Running'; ClientKeysLength = 32 } 'running already-enrolled service'
Assert-RecoveryRejected @{ ServiceStatus = 'Running'; CurrentConfigSha256 = ('B' * 64) } 'running service with configuration drift'
Assert-RecoveryRejected @{ ServicePath = '"C:\Other\wazuh-agent.exe"' } 'unexpected service image path'
Assert-RecoveryRejected @{ AgentVersion = '4.14.12' } 'different agent version'
Assert-RecoveryRejected @{ ClientKeysLength = 24 } 'previously enrolled agent'
Assert-RecoveryRejected @{ CurrentConfigSha256 = ('B' * 64) } 'configuration drift'

$scriptsRoot = Split-Path -Parent $PSScriptRoot
$installerSource = [IO.File]::ReadAllText((Join-Path $scriptsRoot 'install-wazuh-windows-agent.ps1'))
$wrapperSource = [IO.File]::ReadAllText((Join-Path $scriptsRoot 'stage-and-install-wazuh-windows-agent.ps1'))
$wrapperTokens = $null
$wrapperParseErrors = $null
$wrapperAst = [System.Management.Automation.Language.Parser]::ParseFile(
    (Join-Path $scriptsRoot 'stage-and-install-wazuh-windows-agent.ps1'),
    [ref]$wrapperTokens,
    [ref]$wrapperParseErrors
)
if ($wrapperParseErrors.Count -gt 0) { throw 'FAIL staging wrapper did not parse before certificate pin regression.' }
$pinFunctionAst = $wrapperAst.Find({
    param($node)
    $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and
        $node.Name -eq 'Get-CyberLabWazuhPinnedCertificate'
}, $true)
if ($null -eq $pinFunctionAst) { throw 'FAIL staging wrapper certificate pin helper was not found.' }
Invoke-Expression $pinFunctionAst.Extent.Text

function New-TestManagerCertificatePem {
    param([bool]$IsCertificateAuthority)
    $rsa = [Security.Cryptography.RSA]::Create(2048)
    try {
        $request = [Security.Cryptography.X509Certificates.CertificateRequest]::new(
            'CN=192.0.2.10',
            $rsa,
            [Security.Cryptography.HashAlgorithmName]::SHA256,
            [Security.Cryptography.RSASignaturePadding]::Pkcs1
        )
        $constraints = [Security.Cryptography.X509Certificates.X509BasicConstraintsExtension]::new(
            $IsCertificateAuthority,
            $false,
            0,
            $true
        )
        $request.CertificateExtensions.Add($constraints)
        $certificate = $request.CreateSelfSigned(
            [DateTimeOffset]::UtcNow.AddMinutes(-5),
            [DateTimeOffset]::UtcNow.AddDays(1)
        )
        try {
            $separator = [Environment]::NewLine
            return '-----BEGIN CERTIFICATE-----' + $separator +
                [Convert]::ToBase64String($certificate.RawData) + $separator +
                '-----END CERTIFICATE-----' + $separator
        }
        finally { $certificate.Dispose() }
    }
    finally { $rsa.Dispose() }
}

$certificateTestRoot = Join-Path $env:TEMP ('cyberlab-wazuh-pin-test-' + [Guid]::NewGuid().ToString('N'))
try {
    [void](New-Item -ItemType Directory -Path $certificateTestRoot -Force)
    $caPemPath = Join-Path $certificateTestRoot 'manager-ca.pem'
    [IO.File]::WriteAllText($caPemPath, (New-TestManagerCertificatePem -IsCertificateAuthority $true))
    $caCert = New-Object Security.Cryptography.X509Certificates.X509Certificate2 -ArgumentList (,$caPemPath)
    try {
        $pinHasher = [Security.Cryptography.SHA256]::Create()
        try { $expectedPin = ([BitConverter]::ToString($pinHasher.ComputeHash($caCert.RawData))).Replace('-', '') }
        finally { $pinHasher.Dispose() }
    }
    finally { $caCert.Dispose() }
    $acceptedPin = Get-CyberLabWazuhPinnedCertificate -Path $caPemPath -ExpectedSha256 $expectedPin
    Assert-Equal $expectedPin $acceptedPin 'public Manager certificate DER pin'
    $wrongPinRejected = $false
    try { Get-CyberLabWazuhPinnedCertificate -Path $caPemPath -ExpectedSha256 ('0' * 64) | Out-Null }
    catch { $wrongPinRejected = $true }
    if (-not $wrongPinRejected) { throw 'FAIL a mismatched public certificate pin was accepted.' }

    $nonCaPemPath = Join-Path $certificateTestRoot 'manager-non-ca.pem'
    [IO.File]::WriteAllText($nonCaPemPath, (New-TestManagerCertificatePem -IsCertificateAuthority $false))
    $nonCaCert = New-Object Security.Cryptography.X509Certificates.X509Certificate2 -ArgumentList (,$nonCaPemPath)
    try {
        $nonCaHasher = [Security.Cryptography.SHA256]::Create()
        try { $nonCaPin = ([BitConverter]::ToString($nonCaHasher.ComputeHash($nonCaCert.RawData))).Replace('-', '') }
        finally { $nonCaHasher.Dispose() }
    }
    finally { $nonCaCert.Dispose() }
    $nonCaRejected = $false
    try { Get-CyberLabWazuhPinnedCertificate -Path $nonCaPemPath -ExpectedSha256 $nonCaPin | Out-Null }
    catch { $nonCaRejected = $true }
    if (-not $nonCaRejected) { throw 'FAIL a non-CA Manager trust certificate was accepted.' }
}
finally {
    Remove-Item -LiteralPath $certificateTestRoot -Recurse -Force -ErrorAction SilentlyContinue
}
if ($installerSource -match 'wazuh-agentd\.exe|wazuh-modulesd\.exe|wazuh-syscheckd\.exe|wazuh-execd\.exe') {
    throw 'FAIL Windows installer still expects separate Linux per-daemon validator executables.'
}
if ($installerSource -notmatch 'if\s*\(-not\s+\$recoveryInstall\)') {
    throw 'FAIL Windows installer no longer guards MSI execution during partial-install recovery.'
}
if ($wrapperSource -notmatch 'Get-CyberLabWazuhPinnedCertificate' -or $wrapperSource -notmatch '\[IO\.File\]::Replace\(') {
    throw 'FAIL staging wrapper does not validate the fresh pinned certificate before atomic replacement.'
}
if ($wrapperSource -match 'if\s*\(-not\s*\(Test-Path -LiteralPath \$localCa') {
    throw 'FAIL staging wrapper may reuse a stale local Manager certificate instead of fetching the current one.'
}

Write-Output 'PASS: Wazuh Windows Agent config scope, XML-declaration-free atomic output, atomic backup, rerun, ambiguous-config rejection, VMnet1 route selection, no-deployment-variable MSI install, certificate DER pin/CA rejection, pinned certificate refresh, and guarded partial-install recovery safety.'
