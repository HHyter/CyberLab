[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ManagerAddress,
    [Parameter(Mandatory = $true)][string]$ServerCaPath,
    [Parameter(Mandatory = $true)][string]$ServerCaSha256
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'wazuh-windows-agent-config.ps1')

$expectedAgentName = 'cyberlab-windows-host'
$expectedHash = 'EF7416EFC09B01267A9FBCCB40B64512C57743AA1F7D41800148F61778B2C2757B44FBCC6EE8FE4AB1A4CB32A8FD31712F825F08B62D61CA56E490542072609E'
$managerPort = 1514
$enrollmentPort = 1515
$projectRoot = Split-Path -Parent $PSScriptRoot
$fimPath = Join-Path $projectRoot 'logs\wazuh-fim-test'
$msiPath = Join-Path $env:TEMP 'CyberLab-Wazuh\wazuh-agent-4.14.11-1.msi'
$programRoot = Join-Path ${env:ProgramFiles(x86)} 'ossec-agent'
$configPath = Join-Path $programRoot 'ossec.conf'
$stateRoot = Join-Path $env:ProgramData 'CyberLab\Wazuh\WindowsAgent'
$runId = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
$msiLog = Join-Path $stateRoot "msi-install-$runId.log"
$configBackup = Join-Path $stateRoot "ossec.conf-before-scope-$runId.xml"
$configurationApplied = $false
$serviceStarted = $false
$rebootRequired = $false
$recoveryInstall = $false

function Read-WazuhPinnedServerCa {
    param([Parameter(Mandatory = $true)][string]$Path, [Parameter(Mandatory = $true)][string]$ExpectedSha256)

    if ($ExpectedSha256 -notmatch '^[A-Fa-f0-9]{64}$') {
        throw 'Manager certificate SHA-256 pin must contain exactly 64 hexadecimal characters.'
    }
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw 'Pinned Wazuh Manager certificate file is missing.'
    }
    $pem = [IO.File]::ReadAllText($Path)
    $match = [regex]::Match($pem, '\A\s*-----BEGIN CERTIFICATE-----\s*([A-Za-z0-9+/=\r\n]+?)\s*-----END CERTIFICATE-----\s*\z')
    if (-not $match.Success) {
        throw 'Pinned Wazuh Manager certificate is not exactly one PEM certificate.'
    }
    $encoded = [regex]::Replace($match.Groups[1].Value, '\s', '')
    try {
        $der = [Convert]::FromBase64String($encoded)
        $certificate = New-Object Security.Cryptography.X509Certificates.X509Certificate2 -ArgumentList (,$der)
    }
    catch {
        throw 'Pinned Wazuh Manager certificate could not be parsed as X.509.'
    }
    try {
        if ($certificate.Subject -ne $certificate.Issuer) {
            throw 'Pinned Wazuh Manager certificate is not self-issued; a verified CA certificate is required.'
        }
        $now = [DateTime]::UtcNow
        if ($now -lt $certificate.NotBefore.ToUniversalTime() -or $now -gt $certificate.NotAfter.ToUniversalTime()) {
            throw 'Pinned Wazuh Manager certificate is outside its validity period.'
        }
        $sha256 = [Security.Cryptography.SHA256]::Create()
        try {
            $actual = ([BitConverter]::ToString($sha256.ComputeHash($certificate.RawData))).Replace('-', '')
        }
        finally {
            $sha256.Dispose()
        }
        if ($actual -ine $ExpectedSha256) {
            throw 'Pinned Wazuh Manager certificate fingerprint does not match the independently reviewed value.'
        }
        $constraints = @($certificate.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.19' })
        if ($constraints.Count -ne 1) {
            throw 'Pinned Wazuh Manager certificate must contain exactly one Basic Constraints extension.'
        }
        $basicConstraints = [Security.Cryptography.X509Certificates.X509BasicConstraintsExtension]::new($constraints[0], $false)
        if (-not $basicConstraints.CertificateAuthority) {
            throw 'Pinned Wazuh Manager certificate is not marked as a certificate authority.'
        }
        return $certificate
    }
    catch {
        $certificate.Dispose()
        throw
    }
}

try {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Run this script from an elevated Administrator PowerShell. It will not self-elevate.'
    }

    $null = [Net.IPAddress]::Parse($ManagerAddress)
    $service = Get-Service -Name 'WazuhSvc' -ErrorAction SilentlyContinue
    if ($null -ne $service) {
        $agentBinary = Join-Path $programRoot 'wazuh-agent.exe'
        $versionPath = Join-Path $programRoot 'VERSION.json'
        $clientKeysPath = Join-Path $programRoot 'client.keys'
        $serviceDetails = Get-CimInstance -ClassName Win32_Service -Filter "Name='WazuhSvc'" -ErrorAction Stop
        if ($null -eq $serviceDetails -or -not (Test-Path -LiteralPath $agentBinary -PathType Leaf) -or
            -not (Test-Path -LiteralPath $versionPath -PathType Leaf) -or
            -not (Test-Path -LiteralPath $clientKeysPath -PathType Leaf) -or
            -not (Test-Path -LiteralPath $configPath -PathType Leaf)) {
            throw 'WazuhSvc exists but the expected partial Wazuh 4.14.11 installation is incomplete; no files were changed.'
        }
        $version = Get-Content -LiteralPath $versionPath -Raw -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
        $baselineBackups = @(Get-ChildItem -LiteralPath $stateRoot -Filter 'ossec.conf-before-scope-*.xml' -File -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTimeUtc -Descending)
        if ($baselineBackups.Count -eq 0) {
            throw 'No installer-created configuration baseline exists; refusing to overwrite an existing Agent configuration.'
        }
        $currentConfigHash = (Get-FileHash -LiteralPath $configPath -Algorithm SHA256 -ErrorAction Stop).Hash
        $baselineConfigHash = (Get-FileHash -LiteralPath $baselineBackups[0].FullName -Algorithm SHA256 -ErrorAction Stop).Hash
        $clientKeysLength = (Get-Item -LiteralPath $clientKeysPath -ErrorAction Stop).Length
        $currentConfigMatchesApprovedScope = $false
        try {
            $existingDocument = New-Object System.Xml.XmlDocument
            $existingDocument.PreserveWhitespace = $true
            $existingDocument.Load($configPath)
            Test-CyberLabWazuhAgentConfig -Document $existingDocument -ManagerAddress $ManagerAddress `
                -AgentName $expectedAgentName -FimPath $fimPath -ServerCaPath $ServerCaPath
            $currentConfigMatchesApprovedScope = $true
        }
        catch {
            # A changed file remains eligible only when its complete contents still
            # match the installer's original baseline hash, checked below.
            $currentConfigMatchesApprovedScope = $false
        }
        Test-CyberLabWazuhAgentRecoveryEligibility `
            -ServiceStatus ([string]$service.Status) `
            -ServicePath ([string]$serviceDetails.PathName) `
            -ExpectedServicePath $agentBinary `
            -AgentVersion ([string]$version.version) `
            -ClientKeysLength $clientKeysLength `
            -CurrentConfigSha256 $currentConfigHash `
            -KnownBaselineConfigSha256 $baselineConfigHash `
            -CurrentConfigMatchesApprovedScope $currentConfigMatchesApprovedScope | Out-Null
        $recoveryInstall = $true
    }
    elseif (Test-Path -LiteralPath $programRoot) {
        throw 'A Wazuh agent directory exists without WazuhSvc. Inspect it manually; this procedure will not overwrite it.'
    }
    if (-not (Test-Path -LiteralPath $msiPath -PathType Leaf)) {
        throw 'The approved MSI is missing from the verified temporary staging path.'
    }
    if (-not [IO.Path]::IsPathRooted($ServerCaPath)) {
        throw 'Manager CA path must be an absolute local path.'
    }
    $serverCertificate = Read-WazuhPinnedServerCa -Path $ServerCaPath -ExpectedSha256 $ServerCaSha256
    $serverCertificate.Dispose()

    $signature = Get-AuthenticodeSignature -LiteralPath $msiPath
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'CN="?Wazuh, Inc"?') {
        throw 'MSI Authenticode signature or signer does not match the reviewed Wazuh publisher.'
    }
    $actualHash = (Get-FileHash -LiteralPath $msiPath -Algorithm SHA512).Hash.ToUpperInvariant()
    if ($actualHash -ne $expectedHash) {
        throw 'MSI SHA-512 does not match the reviewed 4.14.11-1 package.'
    }

    $routeProbe = Test-NetConnection -ComputerName $ManagerAddress -DiagnoseRouting -InformationLevel Detailed -WarningAction SilentlyContinue
    $interfaceAddresses = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop)
    $sourceInfo = Resolve-CyberLabWazuhRouteSource -RouteDiagnostic $routeProbe -InterfaceAddresses $interfaceAddresses
    $adapter = Get-NetAdapter -InterfaceIndex $sourceInfo.InterfaceIndex -ErrorAction Stop
    if ($adapter.Name -notmatch 'VMnet1') {
        throw 'The manager route is not using VMware VMnet1; refusing install on a different network.'
    }
    if (-not (Test-NetConnection -ComputerName $ManagerAddress -Port $managerPort -InformationLevel Quiet -WarningAction SilentlyContinue)) {
        throw 'The approved manager TCP/1514 host-only path is unavailable.'
    }
    if (-not (Test-NetConnection -ComputerName $ManagerAddress -Port $enrollmentPort -InformationLevel Quiet -WarningAction SilentlyContinue)) {
        throw 'The approved manager TCP/1515 host-only enrollment path is unavailable.'
    }

    if (Test-Path -LiteralPath $fimPath) {
        $existingItems = @(Get-ChildItem -LiteralPath $fimPath -Force -ErrorAction Stop)
        if ($existingItems.Count -ne 0) {
            throw 'The approved FIM directory already contains files; it must be empty before the Agent is started.'
        }
    }
    else {
        [void](New-Item -ItemType Directory -Path $fimPath -Force)
    }
    [void](New-Item -ItemType Directory -Path $stateRoot -Force)

    # Install the package without deployment variables. Wazuh 4.14 documents
    # starting WazuhSvc as a separate step. A narrowly verified stopped install
    # from a prior failed configuration attempt is repaired in place, never reinstalled.
    if (-not $recoveryInstall) {
        $msiArguments = (New-CyberLabWazuhMsiInstallArgumentList -MsiPath $msiPath -LogPath $msiLog) -join ' '
        $installer = Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\msiexec.exe') -ArgumentList $msiArguments -Wait -PassThru -WindowStyle Hidden
        if ($installer.ExitCode -notin @(0, 3010)) {
            throw "Wazuh MSI installation failed with exit code $($installer.ExitCode). Diagnostic log: $msiLog"
        }
        $rebootRequired = ($installer.ExitCode -eq 3010)
    }

    $service = Get-Service -Name 'WazuhSvc' -ErrorAction Stop
    if ($service.Status -eq 'Running' -or $service.Status -eq 'StartPending') {
        Stop-Service -Name 'WazuhSvc' -Force -ErrorAction Stop
        $service.WaitForStatus([System.ServiceProcess.ServiceControllerStatus]::Stopped, [TimeSpan]::FromSeconds(30))
    }
    $service.Refresh()
    if ($service.Status -ne 'Stopped') {
        throw 'WazuhSvc is in a transient state after MSI installation; refusing configuration/start.'
    }
    if (-not (Test-Path -LiteralPath $configPath -PathType Leaf)) {
        throw 'The Wazuh MSI did not create the expected ossec.conf; Agent remains stopped.'
    }

    $config = New-Object System.Xml.XmlDocument
    $config.PreserveWhitespace = $true
    $config.Load($configPath)
    ConvertTo-CyberLabWazuhAgentConfig -Document $config -ManagerAddress $ManagerAddress -AgentName $expectedAgentName -FimPath $fimPath -ServerCaPath $ServerCaPath
    Write-CyberLabWazuhAgentConfigAtomic -Document $config -ConfigPath $configPath -BackupPath $configBackup
    $configurationApplied = $true

    $config = New-Object System.Xml.XmlDocument
    $config.PreserveWhitespace = $true
    $config.Load($configPath)
    Test-CyberLabWazuhAgentConfig -Document $config -ManagerAddress $ManagerAddress -AgentName $expectedAgentName -FimPath $fimPath -ServerCaPath $ServerCaPath

    if (-not (Test-Path -LiteralPath (Join-Path $programRoot 'wazuh-agent.exe') -PathType Leaf)) {
        throw 'The installed Wazuh Windows service executable is missing; Agent remains stopped.'
    }

    if ($rebootRequired) {
        [pscustomobject]@{
            Result = 'CONFIGURED_REBOOT_REQUIRED'
            Agent = $expectedAgentName
            Version = '4.14.11-1'
            Service = 'Stopped'
            Connection = 'Not started; reboot required by MSI'
            FimScope = $fimPath
            InstallerLog = $msiLog
            ConfigBackup = $configBackup
            FimTestEventCreated = $false
        } | Format-List
        exit 0
    }

    $serviceStarted = $true
    try {
        Start-Service -Name 'WazuhSvc' -ErrorAction Stop
    }
    catch {
        $diagnosticSummary = 'Agent log is not available to this process.'
        try {
            $agentLogPath = Join-Path $programRoot 'ossec.log'
            if (Test-Path -LiteralPath $agentLogPath -PathType Leaf) {
                $diagnosticSummary = Get-CyberLabWazuhAgentLogSummary -Lines @(Get-Content -LiteralPath $agentLogPath -Tail 80 -ErrorAction Stop)
            }
        }
        catch {
            $diagnosticSummary = 'Agent log exists but could not be read.'
        }
        throw "WazuhSvc start failed. Review the redacted Agent log summary:`n$diagnosticSummary"
    }
    $service = Get-Service -Name 'WazuhSvc' -ErrorAction Stop
    $deadline = [DateTime]::UtcNow.AddSeconds(90)
    $statePath = Join-Path $programRoot 'wazuh-agent.state'
    $connected = $false
    while ([DateTime]::UtcNow -lt $deadline) {
        $service.Refresh()
        if ($service.Status -eq 'Stopped') {
            break
        }
        if ($service.Status -ne 'Running') {
            Start-Sleep -Seconds 2
            $service = Get-Service -Name 'WazuhSvc' -ErrorAction Stop
            continue
        }
        if (Test-Path -LiteralPath $statePath) {
            $stateText = Get-Content -LiteralPath $statePath -Raw -ErrorAction SilentlyContinue
            if ($stateText -match "status\s*=\s*'connected'") {
                $connected = $true
                break
            }
        }
        Start-Sleep -Seconds 3
    }

    if (-not $connected) {
        $service = Get-Service -Name 'WazuhSvc' -ErrorAction SilentlyContinue
        $status = if ($service) { $service.Status } else { 'Absent' }
        $diagnosticSummary = 'Agent log is not available to this process.'
        try {
            $agentLogPath = Join-Path $programRoot 'ossec.log'
            if (Test-Path -LiteralPath $agentLogPath -PathType Leaf) {
                $diagnosticSummary = Get-CyberLabWazuhAgentLogSummary -Lines @(Get-Content -LiteralPath $agentLogPath -Tail 80 -ErrorAction Stop)
            }
        }
        catch {
            $diagnosticSummary = 'Agent log exists but could not be read.'
        }
        throw "Agent installed/configured but no connected state appeared within 90 seconds. Service=$status; state file present=$(Test-Path -LiteralPath $statePath). Recent redacted Wazuh agent diagnostics:`n$diagnosticSummary. No test FIM event was created."
    }

    [pscustomobject]@{
        Result = 'PASS'
        Agent = $expectedAgentName
        Version = '4.14.11-1'
        MsiAction = if ($recoveryInstall) { 'Reused verified partial install; MSI not rerun' } else { 'Installed' }
        Service = 'Running'
        Connection = 'connected'
        ManagerPort = $managerPort
        EnrollmentPort = $enrollmentPort
        FimScope = $fimPath
        WindowsEventLogs = 'Disabled'
        Syscollector = 'Disabled'
        SCA = 'Disabled'
        Rootcheck = 'Disabled'
        ActiveResponse = 'Disabled'
        ConfigBackup = $configBackup
        InstallerLog = $msiLog
        FimTestEventCreated = $false
    } | Format-List
}
catch {
    if ($configurationApplied -and -not $serviceStarted -and (Test-Path -LiteralPath $configBackup) -and (Test-Path -LiteralPath $configPath)) {
        Copy-Item -LiteralPath $configBackup -Destination $configPath -Force -ErrorAction SilentlyContinue
    }
    Write-Error $_
    exit 1
}
