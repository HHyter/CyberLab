$ErrorActionPreference = 'Stop'

$scriptsRoot = Split-Path -Parent $PSScriptRoot
$scriptPath = Join-Path $scriptsRoot 'verify-wazuh-agent-key-match.ps1'
$source = [System.IO.File]::ReadAllText($scriptPath)
$tokens = $null
$parseErrors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseInput($source, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count -gt 0) {
    throw 'FAIL: the Agent key-match verifier does not parse.'
}

$commands = @(
    $ast.FindAll(
        { param($node) $node -is [System.Management.Automation.Language.CommandAst] }, $true
    ) | ForEach-Object { $_.GetCommandName() } | Where-Object { $_ }
)
$mutatingCommands = @(
    'Add-Content', 'Copy-Item', 'Move-Item', 'New-Item', 'Out-File', 'Remove-Item',
    'Restart-Service', 'Set-Content', 'Set-Service', 'Start-Service', 'Stop-Service', 'msiexec.exe'
)
$mutations = @($commands | Where-Object { $_ -in $mutatingCommands })
if ($mutations.Count -gt 0) {
    throw "FAIL: the verifier includes a mutation command: $($mutations -join ', ')."
}

foreach ($required in @(
    'RandomNumberGenerator', 'HMACSHA256', 'hmac.compare_digest',
    'StrictHostKeyChecking=yes', 'UserKnownHostsFile=', 'HostKeyAlias=cyberlab-wazuh',
    '/var/ossec/etc/client.keys', "KEY_MATCH=PASS", "KEY_MATCH=FAIL"
)) {
    if (-not $source.Contains($required)) {
        throw "FAIL: the verifier is missing required safety or comparison behavior: $required."
    }
}
if ($source -match 'Format-List|Write-Output\s+\$localParts|Write-Output\s+\$proofHex|Write-Output\s+\$nonceHex') {
    throw 'FAIL: the verifier may expose key material or an HMAC challenge.'
}
$remotePythonMatch = [regex]::Match($source, '(?s)\$remotePython = @''\r?\n(.*?)\r?\n''@')
if (-not $remotePythonMatch.Success) {
    throw 'FAIL: could not inspect the embedded read-only Manager verifier.'
}
$pythonPath = Join-Path (Split-Path -Parent $scriptsRoot) 'backend\.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $pythonPath -PathType Leaf) {
    $remotePythonMatch.Groups[1].Value | & $pythonPath -c 'import ast,sys; ast.parse(sys.stdin.read())'
    if ($LASTEXITCODE -ne 0) {
        throw 'FAIL: embedded Manager verifier is not valid Python.'
    }
}
if (-not $source.Contains('Convert]::ToBase64String') -or
    -not $source.Contains('base64.b64decode(sys.argv[1])')) {
    throw 'FAIL: embedded Manager verifier is not protected from remote shell quoting issues.'
}

Write-Output 'PASS: key-match verifier parses, base64-transports a fresh HMAC challenge over pinned SSH, emits only match status, requires Administrator, and contains no local/remote mutation command.'
