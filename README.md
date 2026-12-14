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

---

## 2. Starting a New Session

1. Select your **Myst Game Master** model preset in Open WebUI.
2. Confirm your **Filesystem (`mcpo`)** tool toggle is active in the chat input bar (`+` menu).
3. Send an opening prompt such as:
   > *"Read `state/tracker.md` and `INDEX.md` to get your bearings, then begin the scene at our current location."*

The model will read your current stats, inventory, and location from `state/tracker.md` before writing its first reply.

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

## 5. Multimedia Controls (TTS & Scene Images)

* **On-Demand TTS:** Click the **speaker icon** beneath any AI message to stream MP3 narration via OpenRouter.
* **Auto-Play TTS:** Open your personal **Settings > Audio** in Open WebUI and toggle **Auto-Play Response** ON so every turn plays aloud automatically.
* **Scene Images:** Toggle **Image** ON in the chat composer's `+` menu (or ask the GM to generate a scene visual) to render an image via your local ComfyUI/A1111 backend directly in the chat stream.

---

## 6. Git Workflow Tips (`webboy71/myst`)

* **Commit** your scripts (`start_myst_stack.ps1`), guides, system prompts, and curated `state/` or `scenes/` snapshots.
* **Keep large copyrighted books or massive raw transcripts out of public pushes** by adding rules like `lore/*.txt` or `transcripts/*.md` to `.gitignore` if your repo is public.
