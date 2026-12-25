[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ManagerAddress,
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Za-z_][A-Za-z0-9_.-]{0,31}$')][string]$ManagerSshUser,
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedCurrentCertificateSha256
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$parsedAddress = [Net.IPAddress]::Parse($ManagerAddress)
if ($parsedAddress.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork) {
    throw 'ManagerAddress must be an IPv4 address on the independently verified host-only network.'
}

$sshPath = (Get-Command ssh.exe -ErrorAction Stop).Source
$scpPath = (Get-Command scp.exe -ErrorAction Stop).Source
$sshKey = Join-Path $env:USERPROFILE '.ssh\cyberlab-wazuh-admin-ed25519'
$knownHosts = Join-Path $env:USERPROFILE '.ssh\known_hosts.cyberlab-wazuh'
$sourceScript = Join-Path $PSScriptRoot 'wazuh-manager-rotate-agent-identity.sh'
if (-not (Test-Path -LiteralPath $sshKey -PathType Leaf) -or -not (Test-Path -LiteralPath $knownHosts -PathType Leaf)) {
    throw 'The dedicated SSH identity or pinned known_hosts file is missing.'
}
if (-not (Test-Path -LiteralPath $sourceScript -PathType Leaf)) {
    throw 'The reviewed Manager certificate rotation script is missing.'
}

$remoteLeaf = 'cyberlab-wazuh-manager-cert-' + [Guid]::NewGuid().ToString('N') + '.sh'
$remotePath = '/home/' + $ManagerSshUser + '/' + $remoteLeaf
$target = $ManagerSshUser + '@' + $ManagerAddress
$sourceHash = (Get-FileHash -LiteralPath $sourceScript -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
$sshCommon = @(
    '-i', $sshKey,
    '-o', 'IdentitiesOnly=yes',
    '-o', ('UserKnownHostsFile=' + $knownHosts),
    '-o', 'HostKeyAlias=cyberlab-wazuh',
    '-o', 'StrictHostKeyChecking=yes',
    '-o', 'BatchMode=yes'
)
$remoteQuoting = "'" + $remotePath + "'"

try {
    $scpArgs = @(
        '-i', $sshKey,
        '-o', 'IdentitiesOnly=yes',
        '-o', 'BatchMode=yes',
        '-o', ('UserKnownHostsFile=' + $knownHosts),
        '-o', 'HostKeyAlias=cyberlab-wazuh',
        '-o', 'StrictHostKeyChecking=yes',
        $sourceScript,
        ($target + ':' + $remotePath)
    )
    & $scpPath @scpArgs
    if ($LASTEXITCODE -ne 0) { throw "Pinned SCP of the reviewed rotation script failed with exit code $LASTEXITCODE." }

    $verifyCommand = "printf '%s  %s\n' '$sourceHash' $remoteQuoting | /usr/bin/sha256sum -c -"
    & $sshPath @sshCommon $target $verifyCommand
    if ($LASTEXITCODE -ne 0) { throw 'The guest copy does not match the locally reviewed rotation script.' }

    Write-Host 'The next prompt is Ubuntu sudo authentication. This rotates only the Wazuh Manager identity certificate/key, validates the host-only listener, and keeps a root-only rollback backup.'
    & $sshPath @sshCommon -tt $target ('sudo /bin/bash ' + $remotePath + ' --apply ' + $ManagerAddress + ' ' + $ExpectedCurrentCertificateSha256.ToUpperInvariant())
    if ($LASTEXITCODE -ne 0) { throw "Approved Manager certificate operation returned exit code $LASTEXITCODE." }
}
finally {
    & $sshPath @sshCommon $target ('/bin/rm -f -- ' + $remotePath) 2>$null | Out-Null
}
