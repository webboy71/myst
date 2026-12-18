# Myst — User Guide

**Myst** turns Open WebUI into a local-first, agentic long-form roleplay engine powered by OpenRouter (chat + TTS), local ComfyUI/A1111 (scene art), and an MCP filesystem server (`mcpo`) that lets the AI search lore books, maintain live character trackers, and archive scene memories on disk.

---

## 1. Starting & Stopping the Stack

1. **Start Local Image Backend (Optional):** Launch ComfyUI (`http://127.0.0.1:8188`) or Automatic1111 (`http://127.0.0.1:7860`) if you want inline scene images.
2. **Launch Myst:** In the repo folder, double-click **`start_myst_stack.cmd`** (or run `.\start_myst_stack.cmd`). It wraps the PowerShell launcher with `-ExecutionPolicy Bypass`, so it works even if your machine's execution policy is Restricted. To run the script directly, use `powershell -ExecutionPolicy Bypass -File .\start_myst_stack.ps1`.
   * Terminal 1 runs `mcpo` on `http://127.0.0.1:8000` (exposing the repo root as OpenAPI tools; the path is resolved dynamically from the script's own location, so it doesn't have to be `C:\myst`).
   * Terminal 2 runs Open WebUI on `http://0.0.0.0:8080`.
3. **Connect from Any Device:**
   * **On Windows 11:** Open `http://localhost:8080`
   * **On MacBook / Tablet (LAN or Tailscale):** Open `http://<windows-ip>:8080`
4. **Stop:** Press `Ctrl + C` in both PowerShell windows. All chats are stored in `C:\open-webui\data`, and all campaign files remain plain Markdown/text inside the repo folder.

> **API key:** For tools that call OpenRouter (e.g. Myst Voice Director), put your key in a gitignored `.env.local` file at the repo root:
> ```text
> OPENROUTER_API_KEY=sk-or-v1-...
> ```
> The launcher reads it and exposes it as an env var so tools can use it without any secret being committed.

---

## 2. Starting a New Session

1. Select your **Myst Game Master** model preset in Open WebUI:
   * **Myst Game Master (Dark Future)** — the cyberpunk campaign (New Babel / Neon Sprawl). Its GM prompt includes the grim "Dark Future Voice Kit" for gritty multi-voice scenes.
   * **Myst Game Master (Fantasy)** — a fresh fantasy campaign. On first use the GM runs a session-zero with you, then writes a world bible to `lore/fantasy/world_bible.md` and a live tracker to `state/tracker_fantasy.md`.
2. Confirm your **Filesystem (`mcpo`)** tool toggle is active in the chat input bar (`+` menu).
3. Send an opening prompt such as:
   > *"Read `state/tracker.md` and `INDEX.md` to get your bearings, then begin the scene at our current location."*

The model will read your current stats, inventory, and location from the relevant tracker before writing its first reply.

> **Multiple campaigns:** presets are genre shells — lore + a tracker file define the game. To start a brand-new genre, add lore files under `lore/` (e.g. `lore/your-world/`), and have the GM write a fresh tracker (`state/tracker_<name>.md`) in session-zero. The Dark Future and Fantasy presets show the pattern. Each preset's system prompt names its own lore folder and tracker file, so parallel campaigns don't bleed into each other.

### Starting completely fresh (one click)

The repo includes **`fresh_start.cmd`** — run it (double-click, or `.\fresh_start.cmd` in PowerShell) to reset everything for a brand-new campaign:

1. It asks **"Proceed? [y/N]"** — press `y`.
2. It resets `state/tracker.md` and `state/voice_casting.md` to blank templates (no campaign state is preserved — by design; if you want to keep a campaign, commit it first).
3. It **prints the URL and copies it to your clipboard** (it does not open a browser; the clipboard is shared with your MacBook over RDP, so just paste with Cmd+V): a pre-seeded chat with **Myst Game Master (Dark Future)**, dice + voice tools pre-enabled, and the session-zero prompt filled in.

**From your MacBook / other device:** paste the copied URL, then swap `127.0.0.1` for the Windows PC's LAN or Tailscale address (run `ipconfig` on the PC for its IPv4 Address, e.g. `192.168.88.190`).

> **Note:** the `tools=` URL parameter can only pre-tick **local** tools (dice + voice). The **Filesystem** tool is a server tool and must be ticked **once per new chat** via the `+` menu — that's a platform limitation, not a setup issue.

If you'd rather not keep any state at all: `fresh_start.cmd` deletes nothing — it just overwrites the two files to blank. Everything else (lore, scenes, transcripts) is untouched.

---

## 3. Daily Play & Commands

### Grounded Lore Lookups (Automatic)
Whenever you enter a new region, ask about an obscure historical event, or speak with a canonical faction, the model automatically runs `search_files` and `read_file` against the repo's `lore\` folder before replying—preventing hallucinated world details.
* **Adding Lore:** Drop any `.txt` or `.md` files (world bibles, character bios, faction guides, or full novels) into the repo's `lore\` folder. No re-indexing is required; `mcpo` searches them live.

### Live State Tracking (Automatic)
Whenever you gain/spend items, take injuries, change locations, or alter an NPC relationship, the model updates `state\tracker.md`. You can open `tracker.md` in any text editor mid-session to inspect or manually tweak values.

### `((Record this scene))` — Archiving Long-Term Memory
When a major scene or chapter finishes (or before starting a fresh chat thread to save context tokens), type:
```text
((Record this scene))
```
The model will:
1. Determine the next number by scanning `scenes/` for the highest existing `scene_XXX` number and `INDEX.md`, then write a structured TLDR **Scene Card** to `scenes/scene_XXX_<slug>.md` using the next sequential number.
2. Save the verbatim dialogue/narration log to `transcripts/transcript_XXX_<slug>.md`.
3. Add a searchable entry to `INDEX.md`.

> **Scene numbering:** New scene cards/transcripts always use the next number after the highest existing `scenes/scene_XXX_*.md` file, so IDs never collide or depend on guessing.

Later—even 500 messages later in a brand-new chat—if you bring up a promise or event from that scene, the model checks `INDEX.md`, reads the Scene Card, and pulls the exact transcript if needed.

### `((REDO: <what to change>))` — Fixing a Turn + Rolling Back State
While Open WebUI lets you edit messages directly, using `((REDO: ...))` instructs the model to both rewrite its last response **and** revert any edits it just made during that turn — including `state/tracker.md` changes, and any scene cards, transcripts, or `INDEX.md` entries it may have archived for that turn:
```text
((REDO: Keep the guard suspicious, don't let him accept the bribe yet, and restore my 20 silver crowns in tracker.md))
```

---

## 4. Dice Rolling (Myst Dice Roller)

The GM is **required** to make every die roll through the **Myst Dice Roller** tool — it never improvises results. The `myst_dice_roller` tool is attached to the *Myst Game Master* preset, so just ask for a roll in chat and the GM will call it automatically.

**Notation the engine understands:**

| Example | Meaning |
| :--- | :--- |
| `1d20+5` | d20 check with a +5 modifier |
| `2d20kh1` | Advantage (keep highest) |
| `2d20kl1` | Disadvantage (keep lowest) |
| `4d6kh3` | Best 3 of 4 |
| `4d6dl1` | Drop lowest 1 |
| `3d6!` | Exploding dice |
| `4d6r1` | Reroll 1s |
| `5d10>=6` | Success pool (count dice ≥ 6) |
| `6d6<3` | Success pool (count dice < 3) |
| `4dF` | Fudge / Fate dice |
| `d%` | Percentile / d100 |

**Run it yourself from the command line** (the standalone engine in the repo):

```text
python dice.py '1d20+5'
python dice.py '2d20kh1+3'
python dice.py '4d6kh3'
python dice.py '5d10>=6'
```

---

## 5. Multi-Voice TTS (Myst Voice Director)

For dialogue scenes with two or more speakers (or narration + speech), the GM uses the **`voice_scene`** tool to render the scene as audio with **a distinct voice per speaker**. Two engines are supported, chosen by `VOICE_ENGINE` in `.env.local` (restart the stack to apply):

* **`kokoro`** (default) — **Kokoro 82M** via OpenRouter: open-weight, multi-voice, no reference clips, free.
* **`elevenlabs`** — **ElevenLabs Eleven v4 Turbo** via OpenRouter: premium voice quality; billed to your existing OpenRouter key at **$40/M characters** (~$0.08 per 2,000-char scene). Voice IDs are the 21 preset names `george sarah adam alice bella bill brian callum charlie chris daniel eric harry jessica laura liam lily matilda river roger will`.

**Script format (important — speaker tags map to voice slots):**
```text
<|speaker:0|>[low, gravelly, world-weary narrator] The rain fell across the Sump.
<|speaker:1|>[gruff male guard, suspicious] Halt. State your business.
<|speaker:2|>[young female netrunner, confident] I have a message for Mama Ozu.
```
* Each `<|speaker:N|>` tag maps to a voice slot; the `[direction]` labels the character (Kokoro's assigned voice does the acting).
* Keep each character on the **same** speaker tag throughout the scene.

The tool renders each speaker with its Kokoro voice and stitches the lines into one MP3 saved to `tmp/scene_<hash>.mp3` (gitignored).

**Voices:** configured in the gitignored `.env.local` — `KOKORO_VOICES=am_onyx,am_echo,am_fenrir,af_nova,am_adam` (Kokoro IDs; full 54-voice catalog at `https://openrouter.ai/api/v1/audio/speech/models/hexgrad/kokoro-82m`) or `ELEVENLABS_VOICES=<all 21 preset names>` (ElevenLabs). One voice per slot, narrator = first. Casting in `state/voice_casting.md` overrides the pool per character. Bracket directions are accepted but stripped — the assigned voice carries the tone.

> **Tone tip:** if a scene still sounds like one voice, it's because unrelated lines share the same speaker tag — each new character needs its own `<|speaker:N|>` number.

* **On-Demand TTS (single voice):** Click the **speaker icon** beneath any AI message to stream narration via OpenRouter (currently `google/gemini-2.5-flash-tts`).
* **Auto-Play TTS:** In your **Settings > Audio**, toggle **Auto-Play Response** ON so every turn plays aloud.
* **Scene Images:** Toggle **Image** ON in the composer's `+` menu (or ask the GM) to render an image via ComfyUI/A1111.

> **Note:** both engines render each speaker line separately (one voice per request) and the tool stitches them — so it works through the `voice_scene` tool effectively. The built-in speaker button uses Gemini TTS (`google/gemini-2.5-flash-tts`), which is separate from the multi-voice tool.
>
> **Voice model:** engine, model, and voice pool all come from `.env.local` — `VOICE_ENGINE` (`kokoro` / `elevenlabs`), `KOKORO_MODEL` / `ELEVENLABS_MODEL`, and `KOKORO_VOICES` / `ELEVENLABS_VOICES`. Restart the stack after changing them.

---

## 6. Git Workflow Tips (`webboy71/myst`)

* **Commit** your scripts (`start_myst_stack.ps1`), guides, system prompts, and curated `state/` or `scenes/` snapshots.
* **Keep large copyrighted books or massive raw transcripts out of public pushes** by adding rules like `lore/*.txt` or `transcripts/*.md` to `.gitignore` if your repo is public.
