@echo off
rem === Myst Fresh Start ==================================================
rem One-click: reset campaign state + voice cast to blank, then open Open WebUI
rem in a new chat with the Myst GM preset, local tools enabled, and the
rem session-zero prompt pre-filled.
rem
rem   What it can't do: the filesystem (mcpo) tool is a server tool and can't be
rem   pre-ticked via the URL `tools=` param (that only works for local workspace
rem   tools). Tick "Myst Filesystem" once per new chat in the "+" menu.
rem ========================================================================

setlocal
cd /d "%~dp0"

echo(
echo  Myst Fresh Start
echo  -----------------
echo  This will:
echo    1. Reset state\tracker.md to a blank template
echo    2. Reset state\voice_casting.md to the default Narrator row
echo    3. Open Open WebUI in a new chat with Myst Game Master (Dark Future),
echo       dice + voice tools enabled, and the session-zero prompt filled in.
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
    echo ## Voice pool ^(Kokoro 82M, US English^)
    echo am_onyx, am_echo, am_fenrir, af_nova, am_adam, am_puck, am_eric, am_liam,
    echo am_michael, am_santa, af_kore, af_bella, af_heart, af_jessica, af_nicole,
    echo af_sarah, af_river, af_sky, af_alloy, af_aoede, bf_emma, bm_daniel
    echo(
    echo ## Cast table
    echo     ^| Character ^| Kokoro voice ^| Notes ^|
    echo     ^| :--- ^| :--- ^| :--- ^|
    echo     ^| Narrator ^| am_onyx ^| low, gravelly, world-weary noir narrator ^|
)

echo  Campaign state and voice cast reset.

rem --- Show the pre-seeded URL (user opens it on their device) -------------
rem The prompt uses '+' for spaces to avoid cmd's '%20' -> '0' mangling.
set "PROMPT=Read+state/tracker.md,+state/voice_casting.md,+and+state/audio_settings.md,+then+run+a+session+zero+with+me+-+fresh+campaign,+auto-cast+voices+as+characters+appear."

echo(
echo  Fresh start ready. Open this URL in your browser to begin session zero:
echo(
echo  http://127.0.0.1:8080/?models=myst-gm^&tools=myst_dice_roller,myst_voice_director^&q=%PROMPT%
echo(
echo  (From another device, replace 127.0.0.1 with this PC's LAN/Tailscale address.)
echo  Tip: tick "Myst Filesystem" in the chat's "+" menu once (can't be pre-ticked via URL).
echo(
echo  Press any key to close this window.
pause >nul
endlocal
