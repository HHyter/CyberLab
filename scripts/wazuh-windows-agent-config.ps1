Set-StrictMode -Version Latest

function Resolve-CyberLabWazuhRouteSource {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][object]$RouteDiagnostic,
        [Parameter(Mandatory = $true)][object[]]$InterfaceAddresses
    )

    $interfaceIndex = 0
    if (-not [int]::TryParse([string]$RouteDiagnostic.OutgoingInterfaceIndex, [ref]$interfaceIndex) -or $interfaceIndex -le 0) {
        throw 'The manager route did not identify a valid outgoing interface index.'
    }
    $interfaceAlias = [string]$RouteDiagnostic.OutgoingInterfaceAlias
    if ($interfaceAlias -notmatch 'VMnet1') {
        throw 'The manager route is not using VMware VMnet1; refusing install on a different network.'
    }

    $selectedValue = $RouteDiagnostic.SelectedSourceAddress
    $selectedAddress = $null
    if ($selectedValue -is [Net.IPAddress]) {
        $selectedAddress = $selectedValue.ToString()
    }
    elseif ($null -ne $selectedValue) {
        $ipProperty = $selectedValue.PSObject.Properties['IPAddress']
        if ($null -ne $ipProperty -and $null -ne $ipProperty.Value) {
            $selectedAddress = [string]$ipProperty.Value
        }
        elseif ($selectedValue -is [string]) {
            $selectedAddress = $selectedValue
        }
    }
    if ([string]::IsNullOrWhiteSpace($selectedAddress)) {
        throw 'The manager route did not provide a readable selected IPv4 source address.'
    }

    $matches = @($InterfaceAddresses | Where-Object {
        [int]$_.InterfaceIndex -eq $interfaceIndex -and
        [string]$_.IPAddress -eq $selectedAddress -and
        [string]$_.AddressState -eq 'Preferred'
    })
    if ($matches.Count -ne 1) {
        throw 'The selected route source address does not uniquely match an assigned IPv4 address on the outgoing interface.'
    }
    return $matches[0]
}

function New-CyberLabWazuhMsiInstallArgumentList {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][string]$MsiPath,
        [Parameter(Mandatory = $true)][string]$LogPath
    )

    foreach ($path in @($MsiPath, $LogPath)) {
        if (-not [IO.Path]::IsPathRooted($path) -or $path.Contains('"')) {
            throw 'MSI and log paths must be absolute local paths without embedded quotes.'
        }
    }
    return @('/i', ('"' + $MsiPath + '"'), '/qn', '/l*v', ('"' + $LogPath + '"'))
}

function Test-CyberLabWazuhAgentRecoveryEligibility {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][string]$ServiceStatus,
        [Parameter(Mandatory = $true)][string]$ServicePath,
        [Parameter(Mandatory = $true)][string]$ExpectedServicePath,
        [Parameter(Mandatory = $true)][string]$AgentVersion,
        [Parameter(Mandatory = $true)][long]$ClientKeysLength,
        [Parameter(Mandatory = $true)][string]$CurrentConfigSha256,
        [Parameter(Mandatory = $true)][string]$KnownBaselineConfigSha256,
        [Parameter()][bool]$CurrentConfigMatchesApprovedScope = $false
    )

    $actualServicePath = $ServicePath.Trim().Trim('"')
    $expectedPath = $ExpectedServicePath.Trim().Trim('"')
    if ($ServiceStatus -notin @('Stopped', 'Running')) {
        throw 'A partial-install recovery is allowed only while WazuhSvc is fully stopped or running in the verified un-enrolled state.'
    }
    if (-not [string]::Equals($actualServicePath, $expectedPath, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'WazuhSvc is not bound to the expected CyberLab Agent executable path.'
    }
    if ($AgentVersion -ne '4.14.11') {
        throw 'The installed Wazuh Agent version is not the approved 4.14.11 package.'
    }
    if ($ClientKeysLength -ne 0) {
        throw 'A non-empty Agent client.keys file indicates prior enrollment; refusing partial-install recovery.'
    }
    if ($CurrentConfigSha256 -notmatch '^[A-Fa-f0-9]{64}$' -or
        $KnownBaselineConfigSha256 -notmatch '^[A-Fa-f0-9]{64}$') {
        throw 'The installed configuration hash state is invalid; refusing partial-install recovery.'
    }
    if (-not [string]::Equals($CurrentConfigSha256, $KnownBaselineConfigSha256, [StringComparison]::OrdinalIgnoreCase) -and
        -not $CurrentConfigMatchesApprovedScope) {
        throw 'The installed configuration differs from the installer-created baseline; refusing to overwrite it.'
    }
    return $true
}

function Get-CyberLabWazuhAgentLogSummary {
    [CmdletBinding()]
    param([Parameter(Mandatory = $true)][string[]]$Lines)

    $selected = @($Lines | Where-Object { $_ -match '(?i)\b(ERROR|WARN(?:ING)?|CRITICAL|FATAL)\b' } | Select-Object -Last 12)
    if ($selected.Count -eq 0) {
        return 'No warning or error entries were found in the most recent 80 agent log lines.'
    }

    $safeLines = foreach ($line in $selected) {
        if ($line -match '(?i)private key|client\.keys|authorization_pass_path|-----BEGIN') {
            '[REDACTED sensitive Wazuh agent log line]'
            continue
        }
        $safe = [string]$line
        $safe = $safe -replace '(?i)\b(password|token|secret|authorization)\b(\s*[:=]\s*)[^\s,;]+', '$1$2[REDACTED]'
        $safe = $safe -replace '(?i)(Authorization:\s*Bearer\s+)[^\s,;]+', '$1[REDACTED]'
        $safe = $safe -replace '(?i)([A-Za-z]:\\Users\\)[^\\\s]+', '$1[REDACTED]'
        $safe = $safe -replace '[A-Za-z0-9+/=_-]{80,}', '[LONG_VALUE_REDACTED]'
        if ($safe.Length -gt 500) { $safe = $safe.Substring(0, 500) }
        $safe
    }
    return ($safeLines -join [Environment]::NewLine)
}

function Get-CyberLabWazuhAgentStateStatus {
    [CmdletBinding()]
    param([AllowNull()][AllowEmptyCollection()][string[]]$Lines)

    if ($null -eq $Lines) { return 'UNKNOWN' }
    $statusLines = @($Lines | Where-Object { [regex]::IsMatch([string]$_, '^\s*status\s*=') })
    if ($statusLines.Count -ne 1) { return 'UNKNOWN' }
    $match = [regex]::Match([string]$statusLines[0], "^\s*status\s*=\s*'(?<status>connected|disconnected|pending)'\s*$", [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    if (-not $match.Success) { return 'UNKNOWN' }
    return $match.Groups['status'].Value.ToLowerInvariant()
}

function Get-WazuhSingleChild {
    param(
        [Parameter(Mandatory = $true)][System.Xml.XmlNode]$Parent,
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string]$Context
    )

    $matches = @($Parent.SelectNodes("./$Name"))
    if ($matches.Count -ne 1) {
        throw "Expected exactly one '$Name' element under $Context; found $($matches.Count)."
    }
    return $matches[0]
}

function Set-WazuhChildText {
    param(
        [Parameter(Mandatory = $true)][System.Xml.XmlDocument]$Document,
        [Parameter(Mandatory = $true)][System.Xml.XmlNode]$Parent,
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string]$Value
    )

    $matches = @($Parent.SelectNodes("./$Name"))
    if ($matches.Count -gt 1) {
        throw "Duplicate '$Name' elements are not safe to rewrite."
    }
    if ($matches.Count -eq 0) {
        $node = $Document.CreateElement($Name)
        [void]$Parent.AppendChild($node)
    }
    else {
        $node = $matches[0]
    }
    $node.InnerText = $Value
}

function Remove-WazuhChildren {
    param(
        [Parameter(Mandatory = $true)][System.Xml.XmlNode]$Parent,
        [Parameter(Mandatory = $true)][string]$Name
    )

    foreach ($node in @($Parent.SelectNodes("./$Name"))) {
        [void]$Parent.RemoveChild($node)
    }
}

function ConvertTo-CyberLabWazuhAgentConfig {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][System.Xml.XmlDocument]$Document,
        [Parameter(Mandatory = $true)][string]$ManagerAddress,
        [Parameter(Mandatory = $true)][string]$AgentName,
        [Parameter(Mandatory = $true)][string]$FimPath,
        [Parameter(Mandatory = $true)][string]$ServerCaPath
    )

    $root = $Document.DocumentElement
    if ($null -eq $root -or $root.Name -ne 'ossec_config' -or $root.NamespaceURI) {
        throw 'The agent configuration must have one un-namespaced <ossec_config> document root.'
    }

    $client = Get-WazuhSingleChild -Parent $root -Name 'client' -Context 'ossec_config'
    $server = Get-WazuhSingleChild -Parent $client -Name 'server' -Context 'client'
    Set-WazuhChildText -Document $Document -Parent $server -Name 'address' -Value $ManagerAddress
    Set-WazuhChildText -Document $Document -Parent $server -Name 'port' -Value '1514'
    Set-WazuhChildText -Document $Document -Parent $server -Name 'protocol' -Value 'tcp'

    $enrollmentMatches = @($client.SelectNodes('./enrollment'))
    if ($enrollmentMatches.Count -gt 1) {
        throw 'Duplicate enrollment sections are not safe to rewrite.'
    }
    if ($enrollmentMatches.Count -eq 0) {
        $enrollment = $Document.CreateElement('enrollment')
        [void]$client.AppendChild($enrollment)
    }
    else {
        $enrollment = $enrollmentMatches[0]
    }
    Set-WazuhChildText -Document $Document -Parent $enrollment -Name 'enabled' -Value 'yes'
    Set-WazuhChildText -Document $Document -Parent $enrollment -Name 'manager_address' -Value $ManagerAddress
    Set-WazuhChildText -Document $Document -Parent $enrollment -Name 'port' -Value '1515'
    Set-WazuhChildText -Document $Document -Parent $enrollment -Name 'agent_name' -Value $AgentName
    Set-WazuhChildText -Document $Document -Parent $enrollment -Name 'server_ca_path' -Value $ServerCaPath
    if (@($enrollment.SelectNodes('./authorization_pass_path')).Count -gt 0 -or
        @($enrollment.SelectNodes('./password')).Count -gt 0) {
        throw 'Unexpected enrollment password configuration was found; refusing to enable it.'
    }

    foreach ($node in @($root.SelectNodes('./localfile'))) {
        [void]$root.RemoveChild($node)
    }

    $rootcheck = Get-WazuhSingleChild -Parent $root -Name 'rootcheck' -Context 'ossec_config'
    Set-WazuhChildText -Document $Document -Parent $rootcheck -Name 'disabled' -Value 'yes'

    $sca = Get-WazuhSingleChild -Parent $root -Name 'sca' -Context 'ossec_config'
    Set-WazuhChildText -Document $Document -Parent $sca -Name 'enabled' -Value 'no'

    $syscollectorNodes = @($root.SelectNodes("./wodle[@name='syscollector']"))
    if ($syscollectorNodes.Count -ne 1) {
        throw "Expected exactly one syscollector module; found $($syscollectorNodes.Count)."
    }
    Set-WazuhChildText -Document $Document -Parent $syscollectorNodes[0] -Name 'disabled' -Value 'yes'

    $activeResponses = @($root.SelectNodes('./active-response'))
    if ($activeResponses.Count -ne 1) {
        throw "Expected exactly one active-response section; found $($activeResponses.Count)."
    }
    Set-WazuhChildText -Document $Document -Parent $activeResponses[0] -Name 'disabled' -Value 'yes'

    $syscheck = Get-WazuhSingleChild -Parent $root -Name 'syscheck' -Context 'ossec_config'
    Set-WazuhChildText -Document $Document -Parent $syscheck -Name 'disabled' -Value 'no'
    Remove-WazuhChildren -Parent $syscheck -Name 'directories'
    Remove-WazuhChildren -Parent $syscheck -Name 'windows_registry'
    Remove-WazuhChildren -Parent $syscheck -Name 'registry_ignore'

    $directory = $Document.CreateElement('directories')
    $directory.SetAttribute('check_all', 'yes')
    $directory.SetAttribute('realtime', 'yes')
    $directory.InnerText = $FimPath
    $firstIgnore = $syscheck.SelectSingleNode('./ignore')
    if ($null -eq $firstIgnore) {
        [void]$syscheck.AppendChild($directory)
    }
    else {
        [void]$syscheck.InsertBefore($directory, $firstIgnore)
    }

    Test-CyberLabWazuhAgentConfig -Document $Document -ManagerAddress $ManagerAddress -AgentName $AgentName -FimPath $FimPath -ServerCaPath $ServerCaPath
}

function Test-CyberLabWazuhAgentConfig {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][System.Xml.XmlDocument]$Document,
        [Parameter(Mandatory = $true)][string]$ManagerAddress,
        [Parameter(Mandatory = $true)][string]$AgentName,
        [Parameter(Mandatory = $true)][string]$FimPath,
        [Parameter(Mandatory = $true)][string]$ServerCaPath
    )

    $root = $Document.DocumentElement
    if ($null -eq $root -or $root.Name -ne 'ossec_config' -or $root.NamespaceURI) {
        throw 'Agent configuration XML root is invalid.'
    }
    $client = Get-WazuhSingleChild -Parent $root -Name 'client' -Context 'ossec_config'
    $server = Get-WazuhSingleChild -Parent $client -Name 'server' -Context 'client'
    $enrollment = Get-WazuhSingleChild -Parent $client -Name 'enrollment' -Context 'client'
    $syscheck = Get-WazuhSingleChild -Parent $root -Name 'syscheck' -Context 'ossec_config'
    $rootcheck = Get-WazuhSingleChild -Parent $root -Name 'rootcheck' -Context 'ossec_config'
    $sca = Get-WazuhSingleChild -Parent $root -Name 'sca' -Context 'ossec_config'
    $activeResponse = Get-WazuhSingleChild -Parent $root -Name 'active-response' -Context 'ossec_config'
    $syscollector = Get-WazuhSingleChild -Parent $root -Name 'wodle[@name="syscollector"]' -Context 'ossec_config'

    $expected = @(
        [pscustomobject]@{ Value = $server.SelectSingleNode('./address').InnerText; Expected = $ManagerAddress; Name = 'manager address' },
        [pscustomobject]@{ Value = $server.SelectSingleNode('./port').InnerText; Expected = '1514'; Name = 'manager port' },
        [pscustomobject]@{ Value = $server.SelectSingleNode('./protocol').InnerText.ToLowerInvariant(); Expected = 'tcp'; Name = 'manager protocol' },
        [pscustomobject]@{ Value = $enrollment.SelectSingleNode('./enabled').InnerText; Expected = 'yes'; Name = 'enrollment enabled' },
        [pscustomobject]@{ Value = $enrollment.SelectSingleNode('./manager_address').InnerText; Expected = $ManagerAddress; Name = 'enrollment address' },
        [pscustomobject]@{ Value = $enrollment.SelectSingleNode('./port').InnerText; Expected = '1515'; Name = 'enrollment port' },
        [pscustomobject]@{ Value = $enrollment.SelectSingleNode('./agent_name').InnerText; Expected = $AgentName; Name = 'agent name' },
        [pscustomobject]@{ Value = $enrollment.SelectSingleNode('./server_ca_path').InnerText; Expected = $ServerCaPath; Name = 'Manager CA pin' },
        [pscustomobject]@{ Value = $rootcheck.SelectSingleNode('./disabled').InnerText; Expected = 'yes'; Name = 'rootcheck disabled' },
        [pscustomobject]@{ Value = $sca.SelectSingleNode('./enabled').InnerText; Expected = 'no'; Name = 'SCA disabled' },
        [pscustomobject]@{ Value = $syscollector.SelectSingleNode('./disabled').InnerText; Expected = 'yes'; Name = 'syscollector disabled' },
        [pscustomobject]@{ Value = $activeResponse.SelectSingleNode('./disabled').InnerText; Expected = 'yes'; Name = 'active response disabled' },
        [pscustomobject]@{ Value = $syscheck.SelectSingleNode('./disabled').InnerText; Expected = 'no'; Name = 'FIM enabled' }
    )
    foreach ($entry in $expected) {
        if ($null -eq $entry.Value -or $entry.Value.Trim() -ne $entry.Expected) {
            throw "Wazuh setting did not validate: $($entry.Name)."
        }
    }
    if (@($root.SelectNodes('./localfile')).Count -ne 0) {
        throw 'Log collection remains configured; expected no localfile sections.'
    }
    if (@($syscheck.SelectNodes('./directories')).Count -ne 1 -or
        $syscheck.SelectSingleNode('./directories').InnerText -ne $FimPath -or
        @($syscheck.SelectNodes('./windows_registry')).Count -ne 0) {
        throw 'FIM scope differs from the single approved directory.'
    }
    if (@($enrollment.SelectNodes('./authorization_pass_path')).Count -ne 0 -or
        @($enrollment.SelectNodes('./password')).Count -ne 0) {
        throw 'Unexpected enrollment password configuration remains.'
    }
    if (-not [IO.Path]::IsPathRooted($ServerCaPath)) {
        throw 'Manager CA path must be an absolute local path.'
    }
}

function Write-CyberLabWazuhAgentConfigAtomic {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true)][System.Xml.XmlDocument]$Document,
        [Parameter(Mandatory = $true)][string]$ConfigPath,
        [Parameter(Mandatory = $true)][string]$BackupPath
    )

    $directory = Split-Path -Parent $ConfigPath
    $temporaryPath = Join-Path $directory ('.' + [IO.Path]::GetFileName($ConfigPath) + '.' + [Guid]::NewGuid().ToString('N') + '.tmp')
    Copy-Item -LiteralPath $ConfigPath -Destination $BackupPath -ErrorAction Stop
    $settings = New-Object System.Xml.XmlWriterSettings
    $settings.Encoding = New-Object System.Text.UTF8Encoding($false)
    # Wazuh 4.x uses its own XML reader, which does not accept an XML
    # processing instruction. XmlDocument.Save otherwise inserts <?xml ...?>
    # even when the package's default ossec.conf has no declaration.
    $settings.OmitXmlDeclaration = $true
    $settings.Indent = $false
    $settings.NewLineHandling = [System.Xml.NewLineHandling]::None
    $writer = [System.Xml.XmlWriter]::Create($temporaryPath, $settings)
    try {
        $Document.Save($writer)
    }
    finally {
        $writer.Dispose()
    }
    [System.IO.File]::Replace($temporaryPath, $ConfigPath, $BackupPath + '.replace-backup')
    Remove-Item -LiteralPath ($BackupPath + '.replace-backup') -Force -ErrorAction SilentlyContinue
}
