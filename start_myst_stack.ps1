# Refresh PATH so newly installed tools (node, npx, ffmpeg) are available immediately
$env:PATH = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

# Ensure persistent Open WebUI storage outside temporary uvx caches and outside git tracking
$env:DATA_DIR = "C:\open-webui\data"
New-Item -ItemType Directory -Force -Path $env:DATA_DIR | Out-Null

# Resolve repository root dynamically (works in C:\myst-1 or C:\myst)
$RepoRoot = $PSScriptRoot

# 1. Start the MCP Filesystem -> OpenAPI bridge pointed at the myst workspace
Start-Process powershell -ArgumentList "-NoExit", "-Command", "uvx mcpo --host 127.0.0.1 --port 8000 -- npx -y @modelcontextprotocol/server-filesystem `"$RepoRoot`""

# Brief pause so mcpo binds port 8000 first
Start-Sleep -Seconds 3

# 2. Start Open WebUI bound to all interfaces (0.0.0.0) for LAN/Tailscale access
uvx --python 3.12 open-webui@latest serve --host 0.0.0.0 --port 8080
