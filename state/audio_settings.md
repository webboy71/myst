# Audio Settings for Myst Game Master

Player preference toggle. Read this file at the start of every session and whenever
the player changes the setting. Values: `on` or `off`.

AUTO_AUDIO: off

What each value means:
- `on`  -> After finishing a dialogue scene with distinct speakers, ALWAYS call
          voice_scene to render it and attach the playable audio to the chat.
- `off` -> Do NOT auto-render. Write the scene as normal text, and ALWAYS end
          your reply with one short out-of-character line offering audio:
          "(( OOC: Reply 'render audio' and I'll voice this scene. ))"

Notes for the GM:
- The player can flip this anytime by saying "(( audio on ))" or "(( audio off ))" —
  update THIS file with edit_file/write_file and confirm the change.
- Whether on or off, the player can always ask "render that as audio" / "voice that
  scene" and you should call voice_scene for the requested section.