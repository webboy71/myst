# Voice Cast — persistent character-to-voice assignments

THE GM MAINTAINS THIS FILE. It is the single source of truth that keeps a
character's voice consistent across every scene.

Rules for the GM:
- Before voicing a scene, read this file (via the filesystem) to map characters.
- When a NEW character appears in dialogue: AUTO-ASSIGN them the next unused
  Kokoro voice from the pool below, add them to this table (edit_file/write_file),
  and confirm the assignment to the player.
- A character always keeps the SAME voice across all scenes. Never change an
  existing row unless the player explicitly asks to re-cast.
- The player can override any row by saying e.g. "cast Juno differently".

## Voice pool (Kokoro 82M, US English unless noted)
am_onyx, am_echo, am_fenrir, af_nova, am_adam, am_puck, am_eric, am_liam,
am_michael, am_santa, af_kore, af_bella, af_heart, af_jessica, af_nicole,
af_sarah, af_river, af_sky, af_alloy, af_aoede, bf_emma, bm_daniel

## Cast table
| Character | Kokoro voice | Notes |
| :--- | :--- | :--- |
| Narrator | am_onyx | low, gravelly, world-weary noir narrator |
| Old Marrow | am_echo | wary, dry, older Sump dispatcher; clipped and tired |
| Tallow | am_fenrir | tense, breathless young courier; recorded and distorted |