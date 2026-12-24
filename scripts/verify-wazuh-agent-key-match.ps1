[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ManagerAddress,
    [Parameter(Mandatory = $true)][string]$ManagerSshUser,
    [Parameter(Mandatory = $true)][ValidatePattern('^\d{3}$')][string]$ManagerAgentId,
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$')][string]$AgentName
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$managerIp = $null
if (-not [System.Net.IPAddress]::TryParse($ManagerAddress, [ref]$managerIp) -or
    $managerIp.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
    Write-Output 'KEY_MATCH=BLOCKED reason=invalid_manager_address'
    exit 2
}
if ($ManagerSshUser -notmatch '^[A-Za-z_][A-Za-z0-9_.-]{0,31}$') {
    Write-Output 'KEY_MATCH=BLOCKED reason=invalid_ssh_user'
    exit 2
}

$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object System.Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Output 'KEY_MATCH=BLOCKED reason=Administrator_required'
    exit 2
}

$agentRoot = Join-Path ${env:ProgramFiles(x86)} 'ossec-agent'
$clientKeysPath = Join-Path $agentRoot 'client.keys'
try {
    $records = @([System.IO.File]::ReadAllLines($clientKeysPath) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
}
catch {
    Write-Output ('KEY_MATCH=BLOCKED reason=local_key_read_' + $_.Exception.GetType().Name)
    exit 3
}
if ($records.Count -ne 1) {
    Write-Output 'KEY_MATCH=BLOCKED reason=local_record_count'
    exit 3
}
$localParts = ([string]$records[0]).Trim() -split '\s+'
if ($localParts.Count -ne 4 -or $localParts[0] -ne $ManagerAgentId -or $localParts[1] -ne $AgentName -or
    [string]::IsNullOrWhiteSpace($localParts[3])) {
    Write-Output 'KEY_MATCH=BLOCKED reason=local_record_shape'
    exit 3
}

$nonce = New-Object byte[] 32
$random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $random.GetBytes($nonce)
}
finally {
    $random.Dispose()
}
$hmac = [System.Security.Cryptography.HMACSHA256]::new([System.Text.Encoding]::UTF8.GetBytes($localParts[3]))
try {
    $proof = $hmac.ComputeHash($nonce)
}
finally {
    $hmac.Dispose()
}
$nonceHex = [BitConverter]::ToString($nonce).Replace('-', '').ToLowerInvariant()
$proofHex = [BitConverter]::ToString($proof).Replace('-', '').ToLowerInvariant()

$sshPath = (Get-Command ssh.exe -ErrorAction Stop).Source
$sshKey = Join-Path $env:USERPROFILE '.ssh\cyberlab-wazuh-admin-ed25519'
$knownHosts = Join-Path $env:USERPROFILE '.ssh\known_hosts.cyberlab-wazuh'
if (-not (Test-Path -LiteralPath $sshKey -PathType Leaf) -or
    -not (Test-Path -LiteralPath $knownHosts -PathType Leaf)) {
    Write-Output 'KEY_MATCH=BLOCKED reason=pinned_ssh_identity_unavailable'
    exit 4
}

# This one-shot challenge-response passes only a random nonce and its HMAC
# verifier over pinned SSH. The manager returns PASS/FAIL only; neither key,
# key hash, nonce, nor verifier is printed by this script.
$remotePython = 'import sys,hmac,hashlib; from pathlib import Path; a=sys.argv[1:]; n=bytes.fromhex(a[0]); p=a[1]; aid=a[2]; name=a[3]; exec("try:\n lines=[x.strip().split() for x in Path(\"/var/ossec/etc/client.keys\").read_text(encoding=\"utf-8\").splitlines() if x.strip()]\n m=[x for x in lines if len(x)>0 and x[0]==aid]\n ok=len(m)==1 and len(m[0])==4 and m[0][1]==name and hmac.compare_digest(hmac.new(m[0][3].encode(\"utf-8\"),n,hashlib.sha256).hexdigest(),p)\n print(\"KEY_MATCH=PASS\" if ok else \"KEY_MATCH=FAIL\")\nexcept Exception:\n print(\"KEY_MATCH=BLOCKED reason=manager_key_read\")\n sys.exit(3)")'
$remoteCommand = "sudo /usr/bin/python3 -c '$remotePython' $nonceHex $proofHex $ManagerAgentId $AgentName"
$sshArgs = @(
    '-o', 'ConnectTimeout=8',
    '-o', 'IdentitiesOnly=yes',
    '-o', ('UserKnownHostsFile=' + $knownHosts),
    '-o', 'HostKeyAlias=cyberlab-wazuh',
    '-o', 'StrictHostKeyChecking=yes',
    '-i', $sshKey,
    '-tt',
    ($ManagerSshUser + '@' + $ManagerAddress),
    $remoteCommand
)
& $sshPath @sshArgs
exit $LASTEXITCODE
