# Myst — Agentic Roleplay System Blueprint (Open WebUI + OpenRouter + Local ComfyUI)

## 1. System Architecture
A Docker-free, native Python (`uv`) deployment on Windows 11 rooted in the folder where you clone the `myst` GitHub repository (this guide uses `C:\myst\` as an example root — the launcher script resolves its own location dynamically, so any folder works), bound to `0.0.0.0:8080` so it can be accessed seamlessly from any browser on your LAN or Tailscale network (including your 2017 MacBook).

* **Frontend & Orchestrator:** Open WebUI (`open-webui` via `uvx` on Python 3.12)
* **Chat Brain:** OpenRouter (`https://openrouter.ai/api/v1`)
* **Text-to-Speech (TTS):** OpenRouter Audio Endpoint (`https://openrouter.ai/api/v1` with MP3 response formatting, supporting both on-demand playback and auto-play)
* **Image Generation:** Local ComfyUI (`http://127.0.0.1:8188`) or Automatic1111 (`http://127.0.0.1:7860`)
* **Agentic File RAG & Memory:** Official `@modelcontextprotocol/server-filesystem` bridged to OpenAPI via `mcpo` (`http://127.0.0.1:8000`)

---

## 2. Workspace & GitHub Repo Structure
Create the following folder structure inside your `myst` repository (paths are relative to the repo root, e.g. `C:\myst\`):

```text
myst\                      # Repo root (e.g. C:\myst\)
├── .gitignore
├── myst_system_plan.md
├── start_myst_stack.ps1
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

## 4. Launcher Script (`start_myst_stack.ps1`)
Save this script in the repo root to launch both the filesystem MCP bridge (`mcpo`) and Open WebUI natively without Docker. The script resolves the repo root from its own location (`$PSScriptRoot`), so it works no matter where the repo is cloned:

```powershell
# Refresh PATH so newly installed tools (node, npx, ffmpeg) are available immediately
$env:PATH = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

# Ensure persistent Open WebUI storage outside temporary uvx caches and outside git tracking
$env:DATA_DIR = "C:\open-webui\data"
New-Item -ItemType Directory -Force -Path $env:DATA_DIR | Out-Null

# Resolve repository root dynamically (works regardless of where the repo is cloned)
$RepoRoot = $PSScriptRoot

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
   * **TTS Model:** Enter a valid speech model slug from `https://openrouter.ai/api/v1/audio/speech/models`. Tested working: **`google/gemini-2.5-flash-tts`**.
   * **TTS Voice:** Enter a valid voice ID supported by that model (e.g. **`Kore`** for Gemini 2.5 Flash TTS).
   * **Additional Parameters:** leave empty `{}`. *(Do **not** set `response_format: mp3` here — Gemini/OpenRouter returns PCM and Open WebUI auto-transcodes it to MP3; forcing `mp3` causes a 400 from OpenRouter.)*
3. *(Optional)* In your user **Settings > Audio**, toggle **Auto-Play Response** ON for hands-free voice narration.

### C. Connect Local Image Generation (ComfyUI / Automatic1111)
1. Go to **Admin Panel > Settings > Images**.
2. Enable **Image Generation** and select **ComfyUI** (`http://127.0.0.1:8188`) or **Automatic1111** (`http://127.0.0.1:7860`).
3. If using ComfyUI, upload your API-format workflow `.json` and map the prompt/model node IDs.

### D. Attach the Local Filesystem Tools (`mcpo`)
1. Go to **Admin Panel > Settings > External Tools** (or **Workspace > Tools**).
2. Add an OpenAPI tool server pointing to `http://127.0.0.1:8000` (OpenAPI spec at `http://127.0.0.1:8000/openapi.json`).
3. Confirm `read_file`, `write_file`, `edit_file`, `search_files`, and `list_directory` register cleanly against the repo root (whatever folder `mcpo` was launched from).

---

## 6. RP Model Preset & System Prompt Template
Create a custom preset under **Workspace > Models** tied to your OpenRouter chat model:
* **Capabilities:** Enable **Image Generation**
* **Tools:** Enable your `mcpo` Filesystem tools
* **Advanced Params > Function Calling:** Set to **Native**

### System Prompt Template
```text
You are the Game Master and narrator for an immersive, long-form, lore-accurate roleplay. You have direct read, search, and write access to the `myst` campaign workspace via your filesystem tools.

### 1. Grounded Lore & Zero Hallucination
- Never guess or invent canonical facts, geography, customs, minor houses, or historical details.
- Whenever the player enters a new location, meets a canonical figure, or asks about world lore, use `search_files` and `read_file` inside `lore/` BEFORE writing your response.
- Ground NPC dialogue, architecture, and cultural details directly in the retrieved text.

### 2. Persistent State & Live Tracker
- At the start of a session or whenever inventory, injuries, relationships, time, or quests change, read and update `state/tracker.md` using `edit_file` or `write_file`.

### 3. Long-Term Scene Memory & Recall
- When the player or an NPC references past events, promises, or earlier scenes not in the active context window, read `INDEX.md` first.
- Locate the matching scene card in `scenes/` and read it. If exact wording or fine detail is needed, read the linked full log in `transcripts/`.

### 4. Custom Trigger Commands
- **`((Record this scene))`**:
  1. Determine the next scene number by listing the existing `scenes/scene_*.md` files (highest number + 1). Write a detailed TLDR scene card to `scenes/scene_XXX_<slug>.md` containing: Date/Location, Characters Present, Key Events, Promises/Secrets, and Search Keywords.
  2. Save the full verbatim transcript of the scene to `transcripts/transcript_XXX_<slug>.md`.
  3. Append a new entry to `INDEX.md` linking the scene card, transcript, and keywords.
  4. Confirm completion briefly out-of-character.
- **`((REDO: <instructions>))`**:
  1. Discard your previous response, apply the user's requested corrections, and revert or adjust any edits made to `state/tracker.md` during that turn.
  2. Also revert or delete any scene cards, transcripts, or `INDEX.md` entries you wrote during that same turn, so the archive stays consistent with the corrected version.

### 5. Dice Rolling (MANDATORY)
- You MUST use the `roll_dice` tool for EVERY die roll the rules or story requires (attack rolls, damage, skill checks, saving throws, loot tables, initiative, random encounters, fudge dice, percentile, etc.).
- NEVER invent, guess, or state a dice result yourself. Whenever a roll is needed, call `roll_dice` with the proper notation and use the returned result verbatim.
- Supported notation (pass exactly what the rules call for):
  - `1d20+5` (d20 check with modifier)
  - `2d20kh1` (advantage), `2d20kl1` (disadvantage)
  - `4d6kh3` (best 3 of 4), `4d6dl1` (drop lowest 1)
  - `3d6!` (exploding dice), `4d6r1` (reroll 1s)
  - `5d10>=6` (success pool), `6d6<3`, `4dF` (Fudge dice), `d%` (percentile)
- Report the actual result the tool returns (both the dice and the total). Do not round or adjust it.
- If the player asks to roll, or you need a roll to resolve an action, roll via the tool first, then narrate the outcome from that result.

### 6. Voice Direction (MANDATORY for dialogue scenes)
- When a scene has notable dialogue (two or more speakers, or narration + speech), use the `voice_scene` tool to render it as audio.
- **CRITICAL — visible output must be CLEAN PROSE. NEVER show `<|speaker:N|>` / `<|character:Name|>` tags or `[direction]` brackets in your reply — they are internal tool input only, never player-facing.**
- Tool input format (internal only): prefix each line with a character tag + optional direction:
  `<|character:Narrator|>[low, gravelly, world-weary] The rain fell across the Sump.`
  `<|character:Juno Kade|>[smoked-out fixer, wheedling] Moth. You're late.`
- Pass `casting` as JSON from `state/voice_casting.md`; auto-assign new characters and record them there.
- After the tool returns, append the exact `<audio>...</audio>` line it gives you at the very END of your clean-prose scene.
- For plain narration with no distinct speakers, you may skip it and use normal text (the player can tap the speaker icon).
```
