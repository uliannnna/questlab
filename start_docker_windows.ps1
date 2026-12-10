[CmdletBinding()]
param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function Test-DockerReady {
    $before = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $script:DockerExe info --format '{{.ServerVersion}}' 2>&1 | Out-Null
        return ($LASTEXITCODE -eq 0)
    } finally { $ErrorActionPreference = $before }
}
function Invoke-Compose {
    param([string[]]$ComposeArguments)
    & $script:DockerExe compose @ComposeArguments
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose failed. See the output above.' }
}

try {
    $dockerCommand = Get-Command docker -ErrorAction SilentlyContinue
    if ($dockerCommand) { $script:DockerExe = $dockerCommand.Source }
    else {
        $fallback = Join-Path $env:ProgramFiles 'Docker\Docker\resources\bin\docker.exe'
        if (-not (Test-Path -LiteralPath $fallback)) {
            throw 'Docker Desktop is not installed. Install it from https://docs.docker.com/desktop/setup/install/windows-install/ and run this file again.'
        }
        $script:DockerExe = $fallback
    }

    if (-not (Test-DockerReady)) {
        $desktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
        if (Test-Path -LiteralPath $desktop) { Start-Process -FilePath $desktop }
        Write-Host 'Waiting for Docker Desktop (up to 3 minutes)...'
        $deadline = (Get-Date).AddSeconds(180)
        while (-not (Test-DockerReady)) {
            if ((Get-Date) -ge $deadline) {
                throw 'Docker Engine is not ready. Complete any Docker Desktop setup or required restart, then run this file again.'
            }
            Start-Sleep -Seconds 3
        }
    }
    Invoke-Compose -ComposeArguments @('version')

    $envFile = Join-Path $PSScriptRoot '.env'
    if (-not (Test-Path -LiteralPath $envFile)) {
        $bytes = New-Object byte[] 32
        $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
        try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
        $password = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+','-').Replace('/','_')
        $template = [System.IO.File]::ReadAllText((Join-Path $PSScriptRoot '.env.example'))
        $template = $template.Replace('replace_with_random_32_characters', $password)
        [System.IO.File]::WriteAllText($envFile, $template, (New-Object System.Text.UTF8Encoding($false)))
        Write-Host 'Created local .env. The database password is not printed.'
    }

    # These are process-only overrides for the local demo, not OS settings.
    $env:APP_BIND = '127.0.0.1'
    if (-not $env:APP_PORT) { $env:APP_PORT = '8000' }
    $port = 0
    if (-not [int]::TryParse($env:APP_PORT, [ref]$port) -or $port -lt 1024 -or $port -gt 65535) {
        throw 'APP_PORT must be a number from 1024 to 65535.'
    }
    $env:SEED_DEMO = 'true'
    $env:COOKIE_SECURE = 'false'
    Invoke-Compose -ComposeArguments @('config', '--quiet')
    Write-Host 'Building and starting QuestLab + PostgreSQL. First start needs internet.'
    Invoke-Compose -ComposeArguments @('up', '-d', '--build')

    $baseUrl = 'http://127.0.0.1:' + $port
    $deadline = (Get-Date).AddSeconds(180)
    $health = $null
    while ((Get-Date) -lt $deadline) {
        try {
            $candidate = Invoke-RestMethod -Uri ($baseUrl + '/api/health') -TimeoutSec 5
            if ($candidate.status -eq 'ok' -and $candidate.database -eq 'postgresql') {
                $health = $candidate
                break
            }
        } catch { }
        Start-Sleep -Seconds 3
    }
    if (-not $health) {
        Invoke-Compose -ComposeArguments @('logs', '--tail=60', 'app')
        throw 'QuestLab did not become ready with PostgreSQL. No success is recorded.'
    }
    Invoke-Compose -ComposeArguments @('ps')
    $evidencePath = Join-Path $PSScriptRoot 'docs\evidence\local-docker-start.json'
    $evidence = [ordered]@{
        checked_at = (Get-Date).ToUniversalTime().ToString('o')
        base_url = $baseUrl
        health = $health
        note = 'Confirms this startup and health only; not full API tests or live GigaChat.'
    }
    [System.IO.File]::WriteAllText($evidencePath, ($evidence | ConvertTo-Json -Depth 6), (New-Object System.Text.UTF8Encoding($false)))
    Write-Host ('READY: ' + $baseUrl + '/#ai') -ForegroundColor Green
    Write-Host 'Sign in as the demo author, open AI coauthor and enter your GigaChat Authorization Key.'
    Write-Host 'Do not paste the key into chat. It is entered only in the password field of the app.'
    if (-not $NoBrowser) { Start-Process ($baseUrl + '/#ai') }
    exit 0
} catch {
    Write-Host ('STARTUP FAILED: ' + $_.Exception.Message) -ForegroundColor Red
    exit 1
}
