# Agentic Roleplay System Blueprint (Open WebUI + OpenRouter + Local ComfyUI)

## 1. System Architecture
A Docker-free, native Python (`uv`) deployment on Windows 11, bound to `0.0.0.0:8080` so it can be accessed seamlessly from any browser on your LAN or Tailscale network (including your 2017 MacBook).

* **Frontend & Orchestrator:** Open WebUI (`open-webui` via `uvx` on Python 3.12)
* **Chat Brain:** OpenRouter (`https://openrouter.ai/api/v1`)
* **Text-to-Speech (TTS):** OpenRouter Audio Endpoint (`https://openrouter.ai/api/v1` with MP3 response formatting, supporting both on-demand playback and auto-play)
* **Image Generation:** Local ComfyUI (`http://127.0.0.1:8188`) or Automatic1111 (`http://127.0.0.1:7860`)
* **Agentic File RAG & Memory:** Official `@modelcontextprotocol/server-filesystem` bridged to OpenAPI via `mcpo` (`http://127.0.0.1:8000`)

---

## 2. Workspace Directory Structure (`C:\Roleplay\`)
Create the following folder structure on your Windows 11 host:

```text
C:\Roleplay\
├── agentic_rp_system_plan.md
├── start_rp_stack.ps1
├── lore\                  # Plain-text (.txt) or Markdown (.md) source books & world lore
├── scenes\                # Compact TLDR "scene cards" created via ((Record this scene))
├── transcripts\           # Full raw scene logs referenced by scene cards
├── state\                 # Live character sheets, inventory, relationships, & trackers
│   └── tracker.md
└── INDEX.md               # Master index of all recorded scenes, keywords, & locations
```

---

## 3. Prerequisites (Windows 11)
Verify or install these three CLI tools before launching the stack:
1. **`uv` (Python package & environment runner):**
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm [https://astral.sh/uv/install.ps1](https://astral.sh/uv/install.ps1) | iex"
   ```
2. **Node.js / `npx` (Required to run `@modelcontextprotocol/server-filesystem`):**
   ```powershell
   winget install OpenJS.NodeJS.LTS
   ```
3. **`ffmpeg` (Required by Open WebUI for audio/TTS processing):**
   ```powershell
   winget install Gyan.FFmpeg
   ```

---

## 4. Launcher Script (`C:\Roleplay\start_rp_stack.ps1`)
Save this script to launch both the filesystem MCP bridge (`mcpo`) and Open WebUI natively without Docker:

```powershell
# Ensure persistent storage outside temporary uvx caches
$env:DATA_DIR = "C:\open-webui\data"
New-Item -ItemType Directory -Force -Path $env:DATA_DIR | Out-Null

# 1. Start the MCP Filesystem -> OpenAPI bridge in a background window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "uvx mcpo --host 127.0.0.1 --port 8000 -- npx -y @modelcontextprotocol/server-filesystem C:\Roleplay"

# Brief pause so mcpo binds port 8000 first
Start-Sleep -Seconds 3

# 2. Start Open WebUI bound to all interfaces (0.0.0.0) for LAN/Tailscale access
uvx --python 3.12 open-webui@latest serve --host 0.0.0.0 --port 8080
```

* **Verification Endpoints:**
  * MCP OpenAPI Docs: `http://127.0.0.1:8000/docs`
  * Open WebUI (Local): `http://localhost:8080`
  * Open WebUI (Remote / MacBook): `http://<windows-lan-or-tailscale-ip>:8080`

---

## 5. Open WebUI Configuration Checklist

### A. Connect OpenRouter for Chat
1. Go to **Admin Panel > Settings > Connections > Manage OpenAI API Connections**.
2. Click **+** and configure:
   * **URL:** `https://openrouter.ai/api/v1`
   * **Auth:** Bearer (`<YOUR_OPENROUTER_API_KEY>`)
3. Save and verify your preferred roleplay models appear in the model dropdown.

### B. Connect OpenRouter for TTS (Auto & On-Demand)
1. Go to **Admin Panel > Settings > Audio**.
2. Configure the **Text-to-Speech** section:
   * **Text-to-Speech Engine:** `OpenAI`
   * **API Base URL:** `https://openrouter.ai/api/v1`
   * **API Key:** `<YOUR_OPENROUTER_API_KEY>`
   * **TTS Model:** Enter a valid speech model slug from `https://openrouter.ai/api/v1/audio/speech/models`
   * **TTS Voice:** Enter a valid voice ID supported by that model
   * **Additional Parameters:** `{"response_format": "mp3"}` *(Critical: prevents raw PCM playback failure in browsers)*
3. *(Optional)* In your user **Settings > Audio**, toggle **Auto-Play Response** ON for hands-free voice narration.

### C. Connect Local Image
