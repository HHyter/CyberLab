[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ManagerAddress,
    [Parameter(Mandatory = $true)][string]$ManagerCertificateSha256,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z_][A-Za-z0-9_.-]{0,31}$')]
    [string]$ManagerSshUser
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Invoke-PinnedManagerSsh {
    param(
        [Parameter(Mandatory = $true)][string]$Command,
        [switch]$Interactive
    )

    $sshArgs = @(
        '-i', $script:sshKey,
        '-o', 'IdentitiesOnly=yes',
        '-o', ('UserKnownHostsFile=' + $script:knownHosts),
        '-o', 'HostKeyAlias=cyberlab-wazuh',
        '-o', 'StrictHostKeyChecking=yes'
    )
    if ($Interactive) {
        $sshArgs += @('-o', 'BatchMode=yes', '-tt')
    }
    else {
        $sshArgs += @('-o', 'BatchMode=yes')
    }
    $sshArgs += @(($script:sshUser + '@' + $script:managerAddress), $Command)
    & $script:sshPath @sshArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Pinned SSH command failed with exit code $LASTEXITCODE."
    }
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Run this script from an elevated Administrator PowerShell. It will not self-elevate.'
}

$parsedAddress = [Net.IPAddress]::Parse($ManagerAddress)
if ($parsedAddress.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork) {
    throw 'The approved host-only Manager endpoint must be an IPv4 address.'
}
if ($ManagerCertificateSha256 -notmatch '^[A-Fa-f0-9]{64}$') {
    throw 'Manager certificate SHA-256 pin must contain exactly 64 hexadecimal characters.'
}
if ($ManagerSshUser -notmatch '^[A-Za-z_][A-Za-z0-9_.-]{0,31}$') {
    throw 'Manager SSH username contains unsupported characters.'
}
$script:sshUser = $ManagerSshUser
$script:managerAddress = $ManagerAddress
$script:sshPath = (Get-Command ssh.exe -ErrorAction Stop).Source
$scpPath = (Get-Command scp.exe -ErrorAction Stop).Source
$script:sshKey = Join-Path $env:USERPROFILE '.ssh\cyberlab-wazuh-admin-ed25519'
$script:knownHosts = Join-Path $env:USERPROFILE '.ssh\known_hosts.cyberlab-wazuh'
if (-not (Test-Path -LiteralPath $script:sshKey -PathType Leaf) -or
    -not (Test-Path -LiteralPath $script:knownHosts -PathType Leaf)) {
    throw 'The dedicated SSH identity or pinned known_hosts file is missing.'
}

$remoteLeaf = 'cyberlab-wazuh-manager-ca-' + [Guid]::NewGuid().ToString('N') + '.pem'
$remoteCa = '/home/' + $ManagerSshUser + '/' + $remoteLeaf
$localStage = Join-Path $env:TEMP $remoteLeaf
$localCaDirectory = Join-Path $env:ProgramData 'CyberLab\Wazuh\ManagerCA'
$localCa = Join-Path $localCaDirectory 'sslmanager.cert'
$remoteStaged = $false

function Get-CyberLabWazuhPinnedCertificate {
    param([Parameter(Mandatory = $true)][string]$Path, [Parameter(Mandatory = $true)][string]$ExpectedSha256)

    if ($ExpectedSha256 -notmatch '^[A-Fa-f0-9]{64}$') {
        throw 'Manager certificate SHA-256 pin must contain exactly 64 hexadecimal characters.'
    }
    $pem = [IO.File]::ReadAllText($Path)
    $match = [regex]::Match($pem, '\A\s*-----BEGIN CERTIFICATE-----\s*([A-Za-z0-9+/=\r\n]+?)\s*-----END CERTIFICATE-----\s*\z')
    if (-not $match.Success) { throw 'The transferred Manager certificate is not exactly one PEM certificate.' }
    try {
        $der = [Convert]::FromBase64String([regex]::Replace($match.Groups[1].Value, '\s', ''))
        $certificate = New-Object Security.Cryptography.X509Certificates.X509Certificate2 -ArgumentList (,$der)
    }
    catch { throw 'The transferred Manager certificate could not be parsed as X.509.' }
    try {
        if ($certificate.Subject -ne $certificate.Issuer) { throw 'The transferred Manager trust certificate is not self-issued.' }
        $now = [DateTime]::UtcNow
        if ($now -lt $certificate.NotBefore.ToUniversalTime() -or $now -gt $certificate.NotAfter.ToUniversalTime()) {
            throw 'The transferred Manager certificate is outside its validity period.'
        }
        $constraints = @($certificate.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.19' })
        if ($constraints.Count -ne 1) { throw 'The transferred Manager certificate must contain one Basic Constraints extension.' }
        $basicConstraints = New-Object Security.Cryptography.X509Certificates.X509BasicConstraintsExtension -ArgumentList @($constraints[0], $false)
        if (-not $basicConstraints.CertificateAuthority) { throw 'The transferred Manager certificate is not a CA trust anchor.' }
        $sha256 = [Security.Cryptography.SHA256]::Create()
        try { $actual = ([BitConverter]::ToString($sha256.ComputeHash($certificate.RawData))).Replace('-', '') }
        finally { $sha256.Dispose() }
        if ($actual -ine $ExpectedSha256) { throw 'Transferred Manager certificate SHA-256 does not match the independently reviewed pin.' }
        return $actual.ToUpperInvariant()
    }
    finally { $certificate.Dispose() }
}

try {
    Write-Host 'The next prompt is Ubuntu sudo authentication. Only the public Manager certificate is copied to a temporary owner-readable guest path.'
    $stageCommand = 'sudo /usr/bin/install -o ' + $ManagerSshUser + ' -g ' + $ManagerSshUser + ' -m 0644 /var/ossec/etc/sslmanager.cert ' + $remoteCa
    Invoke-PinnedManagerSsh -Command $stageCommand -Interactive
    $remoteStaged = $true

    $scpArgs = @(
        '-i', $script:sshKey,
        '-o', 'IdentitiesOnly=yes',
        '-o', 'BatchMode=yes',
        '-o', ('UserKnownHostsFile=' + $script:knownHosts),
        '-o', 'HostKeyAlias=cyberlab-wazuh',
        '-o', 'StrictHostKeyChecking=yes',
        ($ManagerSshUser + '@' + $ManagerAddress + ':' + $remoteCa),
        $localStage
    )
    & $scpPath @scpArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Pinned SCP of the public Manager certificate failed with exit code $LASTEXITCODE."
    }
    if (-not (Test-Path -LiteralPath $localStage -PathType Leaf) -or (Get-Item -LiteralPath $localStage).Length -le 0) {
        throw 'The public Manager certificate transfer produced no file.'
    }
    $actualCertificatePin = Get-CyberLabWazuhPinnedCertificate -Path $localStage -ExpectedSha256 $ManagerCertificateSha256

    [void][IO.Directory]::CreateDirectory($localCaDirectory)
    $localWriteTemp = Join-Path $localCaDirectory ('.sslmanager.cert.' + [Guid]::NewGuid().ToString('N') + '.tmp')
    $localBackup = Join-Path $localCaDirectory ('sslmanager.cert-before-rotation-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ') + '.pem')
    Copy-Item -LiteralPath $localStage -Destination $localWriteTemp -ErrorAction Stop
    try {
        if (Test-Path -LiteralPath $localCa -PathType Leaf) {
            [IO.File]::Replace($localWriteTemp, $localCa, $localBackup, $true)
        }
        else {
            [IO.File]::Move($localWriteTemp, $localCa)
        }
    }
    finally { Remove-Item -LiteralPath $localWriteTemp -Force -ErrorAction SilentlyContinue }

    $installerPath = Join-Path $PSScriptRoot 'install-wazuh-windows-agent.ps1'
    if (-not (Test-Path -LiteralPath $installerPath -PathType Leaf)) {
        throw 'The reviewed Windows Agent installer script is missing.'
    }

    $installerArguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $installerPath +
        '" -ManagerAddress ' + $ManagerAddress + ' -ServerCaPath "' + $localCa +
        '" -ServerCaSha256 ' + $ManagerCertificateSha256
    $child = Start-Process -FilePath (Get-Command powershell.exe -ErrorAction Stop).Source `
        -ArgumentList $installerArguments -Wait -PassThru -NoNewWindow
    if ($child.ExitCode -ne 0) {
        throw "Windows Agent installer returned exit code $($child.ExitCode). Review its non-secret diagnostic output before retrying."
    }
    Write-Host "Verified Manager certificate SHA-256: $actualCertificatePin"
}
finally {
    Remove-Item -LiteralPath $localStage -Force -ErrorAction SilentlyContinue
    if ($remoteStaged) {
        try {
            Invoke-PinnedManagerSsh -Command ('/bin/rm -f -- ' + $remoteCa)
        }
        catch {
            Write-Warning 'The public temporary certificate copy could not be removed from the guest home directory.'
        }
    }
}
