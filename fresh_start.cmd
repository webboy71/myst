@echo off
rem === Myst Fresh Start ==================================================
rem One-click: reset campaign state + voice cast to blank, then print and copy
rem to the clipboard the pre-seeded Open WebUI URL (Myst GM preset, local tools
rem enabled, session-zero prompt pre-filled) - just paste it in your browser.
rem
rem   What it can't do: the filesystem (mcpo) tool is a server tool and can't be
rem   pre-ticked via the URL `tools=` param (that only works for local workspace
rem   tools). Tick "Myst Filesystem" once per new chat in the "+" menu.
rem ========================================================================

setlocal enabledelayedexpansion
cd /d "%~dp0"

echo(
echo  Myst Fresh Start
echo  -----------------
echo  This will:
echo    1. Reset state\tracker.md to a blank template
echo    2. Reset state\voice_casting.md to the default Narrator row
echo    3. Copy the pre-seeded Open WebUI URL to the clipboard - a new chat with
echo       Myst Game Master (Dark Future), dice + voice tools enabled, and the
echo       session-zero prompt filled in. You just paste it into your browser.
echo       (Tick "Myst Filesystem" in the chat's + menu once.)
echo(
set /p CONFIRM=Proceed? Press Y then Enter for yes, or just Enter to cancel: 
if /I not "%CONFIRM%"=="y" (
    echo  Cancelled. Nothing was changed.
    exit /b 0
)

rem --- Reset files -------------------------------------------------------
copy /y "tools\template\tracker_template.md" "state\tracker.md" >nul 2>nul
if not exist "state\tracker.md" (
    echo  WARNING: template not found; creating blank tracker...
    > "state\tracker.md" (
        echo # Campaign State ^& Live Tracker
        echo(
        echo ## Active Session
        echo - **Current Date / Time:** -
        echo - **Current Location:** -
        echo - **Active Quests / Objectives:** -
        echo(
        echo ## Player Character
        echo - **Name:** -
        echo - **Status / Conditions:** Healthy
        echo - **Inventory:** -
        echo(
        echo ## Key NPCs ^& Relationships
        echo     ^| Name ^| Location ^| Disposition ^| Notes ^|
        echo     ^| :--- ^| :--- ^| :--- ^| :--- ^|
        echo     ^| - ^| - ^| - ^| - ^|
    )
)

rem Reset voice_cast to a single Narrator row (keep the pool intact).
rem Pool is the ElevenLabs v4 Turbo presets (see .env.local VOICE_ENGINE=elevenlabs).
> "state\voice_casting.md" (
    echo # Voice Cast - persistent character-to-voice assignments
    echo(
    echo THE GM MAINTAINS THIS FILE. It is the single source of truth that keeps
    echo a character's voice consistent across every scene.
    echo(
    echo Rules for the GM:
    echo - Before voicing a scene, read this file ^(via the filesystem^).
    echo - When a NEW character appears: auto-assign the next unused voice, add
    echo   them here, and confirm to the player.
    echo - A character always keeps the SAME voice across all scenes.
    echo(
    echo ## Voice pool ^(ElevenLabs Eleven v4 Turbo - US English, via OpenRouter^)
    echo george, sarah, adam, alice, bella, bill, brian, callum, charlie, chris,
    echo daniel, eric, harry, jessica, laura, liam, lily, matilda, river, roger, will
    echo(
    echo ## Cast table
    echo     ^| Character ^| ElevenLabs voice ^| Notes ^|
    echo     ^| :--- ^| :--- ^| :--- ^|
    echo     ^| Narrator ^| george ^| low, gravelly, world-weary noir narrator ^|
)

echo  Campaign state and voice cast reset.

rem --- Build and copy the pre-seeded URL -------------------------------
rem The prompt uses '+' for spaces to avoid cmd's '%20' -> '0' mangling.
rem The '&' chars are safe bare inside the quoted set form: NO caret escaping,
rem or cmd stores '^&' in the variable (echo hides it, the clipboard does not).
set "PROMPT=Read+state/tracker.md,+state/voice_casting.md,+and+state/audio_settings.md,+then+run+a+session+zero+with+me+-+fresh+campaign,+auto-cast+voices+as+characters+appear."
set "BASEURL=http://127.0.0.1:8080/?models=myst-gm&tools=myst_dice_roller,myst_voice_director&q=%PROMPT%"

rem Copy the URL to the Windows clipboard (shared with your MacBook via RDP).
rem Pass it via $env:BASEURL instead of expanding it in the command line:
rem cmd would re-insert caret escapes (^&) around the & in the expanded text,
rem corrupting the URL before it reaches PowerShell.
powershell -NoProfile -Command "Set-Clipboard -Value $env:BASEURL"

echo(
echo  Fresh start ready.
echo(
echo  The URL to begin session zero has been copied to your clipboard.
echo(
echo  !BASEURL!
echo(
echo  From another device, replace 127.0.0.1 with this PC^'s LAN IP
echo  ^(run `ipconfig` here, copy the IPv4 Address - e.g. 192.168.x.x^):
echo(
echo  Tip: tick "Myst Filesystem" in the chat's "+" menu once (can't be pre-ticked via URL).
echo(
echo  Just paste the URL into your browser (Cmd+V on the MacBook).
echo  Press any key to close this window.
pause >nul
endlocal
