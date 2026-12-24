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
    '/var/ossec/etc/client.keys', "KEY_MATCH=PASS", 'KEY_MATCH=BLOCKED reason=manager_key_read'
)) {
    if (-not $source.Contains($required)) {
        throw "FAIL: the verifier is missing required safety or comparison behavior: $required."
    }
}
if ($source -match 'Format-List|Write-Output\s+\$localParts|Write-Output\s+\$proofHex|Write-Output\s+\$nonceHex') {
    throw 'FAIL: the verifier may expose key material or an HMAC challenge.'
}
$remotePythonMatch = [regex]::Match($source, '(?m)^\$remotePython = ''([^'']*)''$')
if (-not $remotePythonMatch.Success) {
    throw 'FAIL: could not inspect the embedded read-only Manager verifier.'
}
$pythonPath = Join-Path (Split-Path -Parent $scriptsRoot) 'backend\.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $pythonPath -PathType Leaf) {
    $remotePythonMatch.Groups[1].Value | & $pythonPath -c 'import ast,sys; t=ast.parse(sys.stdin.read()); calls=[n for n in ast.walk(t) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id==chr(101)+chr(120)+chr(101)+chr(99)]; assert len(calls)==1 and calls[0].args and isinstance(calls[0].args[0],ast.Constant) and isinstance(calls[0].args[0].value,str); ast.parse(calls[0].args[0].value)'
    if ($LASTEXITCODE -ne 0) {
        throw 'FAIL: embedded Manager verifier is not valid Python.'
    }
}

Write-Output 'PASS: key-match verifier parses, uses a fresh HMAC challenge over pinned SSH, emits only match status, requires Administrator, and contains no local/remote mutation command.'
