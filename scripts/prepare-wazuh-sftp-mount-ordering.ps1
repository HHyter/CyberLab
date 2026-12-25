[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$ManagerAddress,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z_][A-Za-z0-9_.-]{0,31}$')]
    [string]$GuestUser
)

$ErrorActionPreference = 'Stop'

$parsedAddress = $null
if (-not [System.Net.IPAddress]::TryParse($ManagerAddress, [ref]$parsedAddress) -or
    $parsedAddress.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
    throw 'ManagerAddress must be the verified IPv4 host-only guest address.'
}

$scriptsDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$repairScript = Join-Path $scriptsDirectory 'repair-wazuh-sftp-mount-ordering.sh'
$sshDirectory = Join-Path $env:USERPROFILE '.ssh'
$privateKey = Join-Path $sshDirectory 'cyberlab-wazuh-admin-ed25519'
$knownHosts = Join-Path $sshDirectory 'known_hosts.cyberlab-wazuh'
$scp = Get-Command 'scp.exe' -ErrorAction Stop | Select-Object -ExpandProperty Source
$ssh = Get-Command 'ssh.exe' -ErrorAction Stop | Select-Object -ExpandProperty Source

foreach ($path in @($repairScript, $privateKey, $knownHosts)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Required local file is unavailable: $path"
    }
}

$remoteToken = [guid]::NewGuid().ToString('N')
$remoteScript = "/tmp/cyberlab-wazuh-mount-ordering-$remoteToken.sh"
$target = "$GuestUser@$ManagerAddress"
$sshOptions = @(
    '-i', $privateKey,
    '-o', 'IdentitiesOnly=yes',
    '-o', 'BatchMode=yes',
    '-o', "UserKnownHostsFile=$knownHosts",
    '-o', 'HostKeyAlias=cyberlab-wazuh',
    '-o', 'StrictHostKeyChecking=yes'
)

& $scp @sshOptions -- $repairScript "${target}:$remoteScript"
if ($LASTEXITCODE -ne 0) {
    throw 'Could not stage the reviewed mount-ordering helper over strict pinned SSH.'
}

$remoteCommand = "sudo /bin/bash -- '$remoteScript'; result=`$?; rm -f -- '$remoteScript'; exit `$result"
Write-Host 'The next prompt is Ubuntu sudo authentication. The helper backs up and fixes only the inactive SFTP mount unit, disables automatic activation, reloads systemd, and does not start the mount.'
& $ssh -tt @sshOptions $target $remoteCommand
if ($LASTEXITCODE -ne 0) {
    throw "Wazuh SFTP mount-ordering preparation returned exit code $LASTEXITCODE. No mount start is requested by this helper."
}
