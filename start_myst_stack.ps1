# Refresh PATH so newly installed tools (node, npx, ffmpeg) are available immediately
$env:PATH = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

# Ensure persistent Open WebUI storage outside temporary uvx caches and outside git tracking
$env:DATA_DIR = "C:\open-webui\data"
New-Item -ItemType Directory -Force -Path $env:DATA_DIR | Out-Null

# Resolve repository root dynamically (works regardless of where the repo is cloned)
$RepoRoot = $PSScriptRoot

# Load an optional local secrets file (gitignored) so tools like Myst Voice Director
# can read OPENROUTER_API_KEY from the environment without it ever being committed.
$envFile = Join-Path $RepoRoot ".env.local"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        if ($_ -match '^\s*([^#=][^=]*)=(.*)$') {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            [System.Environment]::SetEnvironmentVariable($name, $value)
            Set-Item -Path "Env:$name" -Value $value
        }
    }
}

function Test-PortInUse {
    param([int]$Port)
    return [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

# 1. Start the MCP Filesystem -> OpenAPI bridge (mcpo) pointed at the repo root
if (Test-PortInUse 8000) {
    Write-Host "[myst] Port 8000 already has a listener - assuming mcpo is running and reusing it. (If the tools do not appear, check what is actually listening on port 8000.)" -ForegroundColor Yellow
} else {
    # Start in its own console window. "." is passed instead of an absolute path and the
    # child's working directory is set to $RepoRoot, which avoids Start-Process quoting
    # pitfalls when the repo path contains spaces.
    Start-Process powershell -WorkingDirectory $RepoRoot -ArgumentList "-NoProfile", "-ExecutionPolicy", "Bypass", "-NoExit", "-Command", "uvx mcpo --host 127.0.0.1 --port 8000 -- npx -y @modelcontextprotocol/server-filesystem ."
}

# Wait until mcpo's OpenAPI endpoint responds (poll instead of a blind sleep)
$deadline = (Get-Date).AddSeconds(30)
$mcpoReady = $false
do {
    Start-Sleep -Milliseconds 500
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/openapi.json" -UseBasicParsing -TimeoutSec 2
        $mcpoReady = ($response.StatusCode -eq 200)
    } catch {
        $mcpoReady = $false
    }
} until ($mcpoReady -or (Get-Date) -gt $deadline)

if (-not $mcpoReady) {
    Write-Warning "[myst] mcpo did not become ready on port 8000. Check the mcpo console window for errors."
} else {
    Write-Host "[myst] mcpo ready: http://127.0.0.1:8000/docs" -ForegroundColor Green
}

# 2. Start Open WebUI bound to all interfaces (0.0.0.0) for LAN/Tailscale access
if (Test-PortInUse 8080) {
    Write-Warning "[myst] Port 8080 already has a listener - Open WebUI appears to be running, so no second instance was started. Stopping here."
    exit 0
}

uvx --python 3.12 open-webui@latest serve --host 0.0.0.0 --port 8080
