[CmdletBinding()]
param(
    [string]$GuestUser,
    [string]$GuestAddress,
    [string]$HostOnlyInterface,
    [string]$HostOnlyHostAddress,
    [string]$ExpectedSshHostFingerprint,
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
$setupScript = Join-Path $PSScriptRoot 'wazuh-manager-first-boot.sh'
$configureScript = Join-Path $PSScriptRoot 'wazuh-manager-configure.py'
$gatewayScript = Join-Path $PSScriptRoot 'wazuh-api-readonly-gateway.py'
$managerPackage = Join-Path $env:TEMP 'cyberlab-wazuh-manager-4.14.11-1_amd64.deb'
$expectedPackageHash = '73608547EB1B7D5C5C0BF9EFFB014B5757FBFEFDEA60554F3000D6A5E7BFB167'
$sshDirectory = Join-Path $env:USERPROFILE '.ssh'
$adminKey = Join-Path $sshDirectory 'cyberlab-wazuh-admin-ed25519'
$knownHosts = Join-Path $sshDirectory 'known_hosts.cyberlab-wazuh'
$collectorKey = Join-Path $sshDirectory 'cyberlab-wazuh-alert-reader-ed25519'
$collectorKnownHosts = Join-Path $sshDirectory 'known_hosts.cyberlab-wazuh-alert-reader'
$knownFingerprint = $ExpectedSshHostFingerprint

function Assert-IPv4([string]$Value, [string]$Name) {
    $parsed = $null
    if (-not [System.Net.IPAddress]::TryParse($Value, [ref]$parsed) -or
        $parsed.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
        throw "$Name must be an IPv4 address."
    }
}

function Protect-PrivateKeyAcl([string]$Path) {
    $icacls = (Get-Command icacls.exe -ErrorAction Stop).Source
    $currentName = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    & $icacls $Path '/inheritance:r' '/grant:r' "$($currentName):(F)" 'NT AUTHORITY\SYSTEM:(F)' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Could not restrict inheritance and grant the CyberLab private key to its owner and SYSTEM.' }

    $allowed = @($currentName, 'NT AUTHORITY\SYSTEM')
    $unexpectedAllow = @(Get-Acl -LiteralPath $Path | Select-Object -ExpandProperty Access |
        Where-Object { $_.AccessControlType -eq [System.Security.AccessControl.AccessControlType]::Allow -and $_.IdentityReference.Value -notin $allowed })
    foreach ($identity in @($unexpectedAllow | ForEach-Object { $_.IdentityReference.Value } | Select-Object -Unique)) {
        if ($identity -match '^S-1-') { $identity = "*$identity" }
        & $icacls $Path '/remove:g' $identity | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Could not remove an unexpected private-key access rule.' }
    }

    $verifiedAcl = Get-Acl -LiteralPath $Path
    $remainingAllow = @($verifiedAcl.Access | Where-Object {
        $_.AccessControlType -eq [System.Security.AccessControl.AccessControlType]::Allow -and $_.IdentityReference.Value -notin $allowed
    })
    if (-not $verifiedAcl.AreAccessRulesProtected -or $remainingAllow.Count) {
        throw 'The private key still has inherited or unexpected allow permissions.'
    }
}

function Invoke-SshKeygen([string]$Executable, [string]$Arguments) {
    # Windows PowerShell 5.1 can drop empty native arguments. Start the process
    # with an explicit Windows command line so empty passphrases stay explicit.
    $startInfo = New-Object System.Diagnostics.ProcessStartInfo
    $startInfo.FileName = $Executable
    $startInfo.Arguments = $Arguments
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardInput = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $startInfo
    try {
        if (-not $process.Start()) { throw 'Could not start the local SSH key verifier.' }
        $process.StandardInput.Close()
        if (-not $process.WaitForExit(10000)) {
            $process.Kill()
            $process.WaitForExit()
            throw 'The local SSH key verifier timed out.'
        }

        $output = $process.StandardOutput.ReadToEnd().Trim()
        return [pscustomobject]@{ ExitCode = $process.ExitCode; Output = $output }
    } finally {
        $process.Dispose()
    }
}

function Get-DerivedPublicKey([string]$Executable, [string]$Path) {
    $result = Invoke-SshKeygen $Executable ('-y -f "' + $Path + '"')
    if ($result.ExitCode -ne 0 -or -not $result.Output) {
        throw 'The local SSH private key is invalid or passphrase-protected.'
    }
    return $result.Output
}

if (-not $GuestUser -or -not $GuestAddress -or -not $HostOnlyInterface -or -not $HostOnlyHostAddress -or -not $ExpectedSshHostFingerprint) {
    throw 'Pass the guest identity, host-only addresses/interface, and independently verified SSH host-key fingerprint from the local guest inventory.'
}

Assert-IPv4 $GuestAddress 'GuestAddress'
Assert-IPv4 $HostOnlyHostAddress 'HostOnlyHostAddress'
if ($GuestUser -notmatch '^[A-Za-z_][A-Za-z0-9_.-]{0,31}$') { throw 'GuestUser is invalid.' }
if ($HostOnlyInterface -notmatch '^[A-Za-z0-9_.-]{1,15}$') { throw 'HostOnlyInterface is invalid.' }
if ($ExpectedSshHostFingerprint -notmatch '^SHA256:[A-Za-z0-9+/]{43}$') { throw 'ExpectedSshHostFingerprint is not in OpenSSH SHA-256 fingerprint format.' }

if (-not (Test-Path -LiteralPath $setupScript -PathType Leaf)) { throw 'The reviewed guest setup script is missing.' }
if (-not (Test-Path -LiteralPath $configureScript -PathType Leaf)) { throw 'The reviewed Wazuh configuration helper is missing.' }
if (-not (Test-Path -LiteralPath $gatewayScript -PathType Leaf)) { throw 'The read-only API gateway is missing.' }
if (-not (Test-Path -LiteralPath $managerPackage -PathType Leaf)) { throw 'The verified Wazuh Manager package is missing from the local temporary directory.' }
if (-not (Test-Path -LiteralPath $adminKey -PathType Leaf) -or -not (Test-Path -LiteralPath "$adminKey.pub" -PathType Leaf)) {
    throw 'The local management SSH key pair is incomplete.'
}
if (-not (Test-Path -LiteralPath $knownHosts -PathType Leaf)) { throw 'The pinned guest host-key file is missing.' }

$ssh = (Get-Command ssh.exe -ErrorAction Stop).Source
$scp = (Get-Command scp.exe -ErrorAction Stop).Source
$sshKeygen = (Get-Command ssh-keygen.exe -ErrorAction Stop).Source
$sftp = (Get-Command sftp.exe -ErrorAction Stop).Source
$curl = (Get-Command curl.exe -ErrorAction Stop).Source
$hostPin = (& $sshKeygen -lf $knownHosts 2>$null | Out-String)
if ($LASTEXITCODE -ne 0 -or $hostPin -notmatch [regex]::Escape($knownFingerprint)) {
    throw 'The saved SSH host-key pin does not match the previously verified guest fingerprint.'
}
$derivedAdminPublicKey = Get-DerivedPublicKey $sshKeygen $adminKey
$storedAdminPublicKey = (Get-Content -Raw -LiteralPath "$adminKey.pub").Trim()
if ($derivedAdminPublicKey -ne $storedAdminPublicKey) {
    throw 'The local management SSH public/private key pair does not match or the private key requires an interactive passphrase.'
}

$actualPackageHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $managerPackage).Hash
if ($actualPackageHash -ne $expectedPackageHash) { throw 'The local Manager package hash does not match the verified Wazuh artifact.' }

$hostAddress = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop |
    Where-Object { $_.IPAddress -eq $HostOnlyHostAddress -and $_.InterfaceAlias -eq 'VMware Network Adapter VMnet1' } |
    Select-Object -First 1
if (-not $hostAddress) { throw 'The expected VMware VMnet1 host address is not present; no guest action was started.' }

if (-not $Apply) {
    [pscustomobject]@{
        Result = 'LOCAL_PREFLIGHT_PASS'
        Guest = "$GuestUser@$GuestAddress"
        HostOnlyInterface = $HostOnlyInterface
        Package = 'wazuh-manager 4.14.11-1 amd64'
        PackageSha256 = $actualPackageHash
        HostKeyFingerprint = $knownFingerprint
        NextStep = 'Run this script with -Apply to bootstrap the pinned management key and configure the dedicated guest.'
    } | Format-List
    exit 0
}

$adminPublicKey = (Get-Content -Raw -LiteralPath "$adminKey.pub").Trim()
if ($adminPublicKey -notmatch '^ssh-ed25519 [A-Za-z0-9+/]+={0,2} CyberLab guest administration$') {
    throw 'The management SSH public key has an unexpected format.'
}
Protect-PrivateKeyAcl $adminKey

$collectorPublicKeyPath = "$collectorKey.pub"
if ((Test-Path -LiteralPath $collectorKey) -xor (Test-Path -LiteralPath $collectorPublicKeyPath)) {
    throw 'Only one Collector SSH key file exists; refusing to replace or repair an incomplete key pair automatically.'
}
if (-not (Test-Path -LiteralPath $collectorKey)) {
    $keyGeneration = Invoke-SshKeygen $sshKeygen ('-q -t ed25519 -N "" -C "CyberLab Wazuh alerts reader" -f "' + $collectorKey + '"')
    if ($keyGeneration.ExitCode -ne 0) { throw 'Could not create the dedicated local SFTP reader key.' }
}
$collectorPublicKey = (Get-Content -Raw -LiteralPath $collectorPublicKeyPath).Trim()
if ($collectorPublicKey -notmatch '^ssh-ed25519 [A-Za-z0-9+/]+={0,2} CyberLab Wazuh alerts reader$') {
    throw 'The dedicated SFTP public key has an unexpected format.'
}
$derivedCollectorPublicKey = Get-DerivedPublicKey $sshKeygen $collectorKey
if ($derivedCollectorPublicKey -ne $collectorPublicKey) {
    throw 'The dedicated SFTP public key does not match its private key or the key is passphrase-protected.'
}

Protect-PrivateKeyAcl $collectorKey

$pinnedLine = Get-Content -LiteralPath $knownHosts | Where-Object {
    $_ -notmatch '^\s*#' -and $_ -match '^cyberlab-wazuh\s+ssh-ed25519\s+'
}
if (@($pinnedLine).Count -ne 1) { throw 'The existing guest pin cannot be safely mapped to the SFTP IP identity.' }
$pinnedParts = $pinnedLine -split '\s+'
$sftpPinLine = "$GuestAddress $($pinnedParts[1]) $($pinnedParts[2])"
if (Test-Path -LiteralPath $collectorKnownHosts) {
    $existingSftpPins = @(Get-Content -LiteralPath $collectorKnownHosts | Where-Object { $_ -notmatch '^\s*#' })
    if ($existingSftpPins.Count -ne 1 -or $existingSftpPins[0] -ne $sftpPinLine) {
        throw 'The existing SFTP known-hosts file differs from the already verified guest key; refusing to replace it.'
    }
    $sftpPin = (& $sshKeygen -lf $collectorKnownHosts 2>$null | Out-String)
    $addressEntry = (& $sshKeygen -F $GuestAddress -f $collectorKnownHosts 2>$null | Out-String)
    if ($LASTEXITCODE -ne 0 -or $sftpPin -notmatch [regex]::Escape($knownFingerprint) -or -not $addressEntry) {
        throw 'The existing SFTP known-hosts entry does not match the pinned guest identity; refusing to replace it.'
    }
} else {
    Set-Content -LiteralPath $collectorKnownHosts -Value $sftpPinLine -Encoding Ascii
    $sftpPin = (& $sshKeygen -lf $collectorKnownHosts 2>$null | Out-String)
    $addressEntry = (& $sshKeygen -F $GuestAddress -f $collectorKnownHosts 2>$null | Out-String)
    if ($LASTEXITCODE -ne 0 -or $sftpPin -notmatch [regex]::Escape($knownFingerprint) -or -not $addressEntry) {
        Remove-Item -LiteralPath $collectorKnownHosts -Force
        throw 'The generated SFTP host-key mapping did not match the pre-verified fingerprint.'
    }
}

$target = "$GuestUser@$GuestAddress"
$bootstrapOptions = @(
    '-T', '-i', $adminKey, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=no', '-o', 'ConnectTimeout=5', '-o', 'ConnectionAttempts=1',
    '-o', ('UserKnownHostsFile=' + $knownHosts), '-o', 'HostKeyAlias=cyberlab-wazuh',
    '-o', 'StrictHostKeyChecking=yes', '-o', 'PreferredAuthentications=publickey,password',
    '-o', 'NumberOfPasswordPrompts=1'
)
$quotedKey = "'$adminPublicKey'"
$bootstrapCommand = "umask 077; mkdir -p `"`$HOME/.ssh`"; touch `"`$HOME/.ssh/authorized_keys`"; chmod 700 `"`$HOME/.ssh`"; chmod 600 `"`$HOME/.ssh/authorized_keys`"; grep -qxF -- $quotedKey `"`$HOME/.ssh/authorized_keys`" || printf '%s\n' $quotedKey >> `"`$HOME/.ssh/authorized_keys`""
Write-Host 'The next SSH prompt is for the Ubuntu guest account. The password is read by OpenSSH and is not passed as a command argument.'
& $ssh @bootstrapOptions $target $bootstrapCommand
if ($LASTEXITCODE -ne 0) { throw 'SSH key bootstrap did not complete; no package was copied.' }

$keyOptions = @(
    '-i', $adminKey, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=5',
    '-o', ('UserKnownHostsFile=' + $knownHosts), '-o', 'HostKeyAlias=cyberlab-wazuh', '-o', 'StrictHostKeyChecking=yes'
)
& $ssh @keyOptions $target 'printf "PINNED_SSH_KEY_READY\n"'
if ($LASTEXITCODE -ne 0) { throw 'Pinned SSH key verification failed; no package was copied.' }

$transferId = [guid]::NewGuid().ToString('N')
$remoteDirectory = "/tmp/cyberlab-wazuh-manager-$transferId"
& $ssh @keyOptions $target "umask 077 && mkdir -m 0700 '$remoteDirectory'"
if ($LASTEXITCODE -ne 0) { throw 'Could not create a private temporary guest staging directory.' }

$remotePackage = "$remoteDirectory/wazuh-manager-4.14.11-1_amd64.deb"
$remoteScript = "$remoteDirectory/wazuh-manager-first-boot.sh"
$remoteHelper = "$remoteDirectory/wazuh-manager-configure.py"
$remoteGateway = "$remoteDirectory/wazuh-api-readonly-gateway.py"
$remoteCollectorPublicKey = "$remoteDirectory/cyberlab-wazuh-alert-reader.pub"
& $scp -i $adminKey -o 'IdentitiesOnly=yes' -o 'BatchMode=yes' -o ('UserKnownHostsFile=' + $knownHosts) -o 'HostKeyAlias=cyberlab-wazuh' -o 'StrictHostKeyChecking=yes' -- $managerPackage "${target}:$remotePackage"
if ($LASTEXITCODE -ne 0) { throw 'Manager package transfer failed; the guest service was not started.' }
& $scp -i $adminKey -o 'IdentitiesOnly=yes' -o 'BatchMode=yes' -o ('UserKnownHostsFile=' + $knownHosts) -o 'HostKeyAlias=cyberlab-wazuh' -o 'StrictHostKeyChecking=yes' -- $setupScript "${target}:$remoteScript"
if ($LASTEXITCODE -ne 0) { throw 'Guest setup script transfer failed; the guest service was not started.' }
& $scp -i $adminKey -o 'IdentitiesOnly=yes' -o 'BatchMode=yes' -o ('UserKnownHostsFile=' + $knownHosts) -o 'HostKeyAlias=cyberlab-wazuh' -o 'StrictHostKeyChecking=yes' -- $configureScript "${target}:$remoteHelper"
if ($LASTEXITCODE -ne 0) { throw 'Wazuh configuration helper transfer failed; the guest service was not started.' }
& $scp -i $adminKey -o 'IdentitiesOnly=yes' -o 'BatchMode=yes' -o ('UserKnownHostsFile=' + $knownHosts) -o 'HostKeyAlias=cyberlab-wazuh' -o 'StrictHostKeyChecking=yes' -- $gatewayScript "${target}:$remoteGateway"
if ($LASTEXITCODE -ne 0) { throw 'Read-only API gateway transfer failed; the guest service was not started.' }
& $scp -i $adminKey -o 'IdentitiesOnly=yes' -o 'BatchMode=yes' -o ('UserKnownHostsFile=' + $knownHosts) -o 'HostKeyAlias=cyberlab-wazuh' -o 'StrictHostKeyChecking=yes' -- $collectorPublicKeyPath "${target}:$remoteCollectorPublicKey"
if ($LASTEXITCODE -ne 0) { throw 'SFTP reader public-key transfer failed; the guest service was not started.' }

$arguments = @($remoteScript, $remotePackage, $remoteHelper, $remoteGateway, $GuestAddress, $HostOnlyInterface, $HostOnlyHostAddress, $expectedPackageHash, $GuestUser, $remoteCollectorPublicKey) |
    ForEach-Object { "'$_'" }
$remoteInstallCommand = 'sudo -- /usr/bin/env bash ' + ($arguments -join ' ')
Write-Host 'The next prompt is sudo authentication in the Ubuntu terminal. The setup validates firewall, interface, storage, package identity, and Manager-only configuration before starting the service.'
& $ssh -tt @keyOptions $target $remoteInstallCommand
if ($LASTEXITCODE -ne 0) { throw "Guest setup returned $LASTEXITCODE. The script deliberately leaves any installed package in place for diagnosis and does not remove guest data." }

$caDirectory = Join-Path $repoRoot 'logs\wazuh'
New-Item -ItemType Directory -Force -Path $caDirectory | Out-Null
$localCa = Join-Path $caDirectory 'manager-api-ca.crt'
$remoteCa = "/home/$GuestUser/cyberlab-wazuh-manager-api-ca.crt"
& $scp -i $adminKey -o 'IdentitiesOnly=yes' -o 'BatchMode=yes' -o ('UserKnownHostsFile=' + $knownHosts) -o 'HostKeyAlias=cyberlab-wazuh' -o 'StrictHostKeyChecking=yes' "${target}:$remoteCa" $localCa
if ($LASTEXITCODE -ne 0) { throw 'Manager is configured, but the public API CA certificate could not be copied into the ignored local logs directory.' }

$apiUrl = "https://${GuestAddress}:55000/manager/info"
$apiStatus = (& $curl --silent --show-error --connect-timeout 3 --max-time 8 --cacert $localCa --output NUL --write-out '%{http_code}' $apiUrl 2>$null | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $apiStatus -ne '401') { throw 'The TLS-verified host-only Wazuh gateway probe did not return the expected unauthenticated HTTP status.' }

$sftpBatch = Join-Path $env:TEMP ("cyberlab-wazuh-sftp-check-{0}.txt" -f [guid]::NewGuid().ToString('N'))
try {
    Set-Content -LiteralPath $sftpBatch -Value 'ls -la /var/ossec/logs/alerts' -Encoding Ascii
    $sftpOutput = (& $sftp -b $sftpBatch -i $collectorKey -o 'IdentitiesOnly=yes' -o 'BatchMode=yes' -o ('UserKnownHostsFile=' + $collectorKnownHosts) -o 'StrictHostKeyChecking=yes' "cyberlab-wazuh-sftp@$GuestAddress" 2>&1 | Out-String)
    if ($LASTEXITCODE -ne 0 -or $sftpOutput -match 'Permission denied|Host key verification failed|No such file|Connection closed') {
        throw 'The read-only, host-key-pinned SFTP directory listing did not pass.'
    }
} finally {
    if (Test-Path -LiteralPath $sftpBatch -PathType Leaf) { Remove-Item -LiteralPath $sftpBatch -Force }
}

Write-Host 'Wazuh Manager, host-only API gateway, and restricted read-only SFTP bootstrap completed. The API CA and SFTP private key remain outside the repository. No credentials were printed.'
