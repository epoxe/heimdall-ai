# HEIMDALL 1.8.0 beta — NorseLine Fleet Intelligence

A full rebrand of WRAITH 1.7.39 for Windows, not a separate reduced-function prototype.

## Upgrade (recommended)
1. Quit WRAITH, including any running compiled EXE.
2. Back up your existing installation folder and %LOCALAPPDATA%\EPOXE AI.
3. Extract this archive into the existing application folder (or a new one if preferred). Keep your existing .venv if upgrading in place.
4. Run Launch.bat. If you used a compiled EXE, run Build_EXE.bat to produce dist\HEIMDALL.exe. Do not use the old EXE.
5. Say “Heimdall, status report”, or hold your existing push-to-talk key (Left Alt by default), speak, and release.

For a fresh Windows installation: install Python 3.11 x64, extract, run Install.bat, then Launch.bat. Install_Radio.bat and the other optional voice installers are unchanged. Build_EXE.bat creates a one-file Windows executable; this archive contains source and build scripts, not a precompiled executable.

## What's new
- NorseLine blue, navy, icy cyan and silver visual system across the main window, settings, controls, database and Windows title bar.
- Actual NorseLine organization logo in the masthead and app icon, sourced from the RSI org page.
- Master portrait of Heimdall, 16 newly generated expression/gesture keyframes and 66 total atlas sprites. All 14 existing clips retained: idle, blink, port/starboard glance, curiosity, thinking, disappointment, exasperation, facepalm, drink, alert, speech, processing, listening.
- Audio-reactive speech and priority handling (critical alert, speaking, processing, listening, idle). Right-click the portrait for gesture previews. The included animated WebP is a simulated clip preview, not a video of the Windows application.
- Wake word Heimdall, with local-recognition spelling variants and Computer retained as fallback. Old Wraith/Wrath aliases are removed on first launch; other custom aliases are preserved. Say just “Heimdall” to open the ten-second command window or speak a command inline. The Vosk model may transcribe uncommon names differently; exact microphone results depend on hardware, pronunciation and the speech model.
- Updated assistant identity, prompts, logs, offline identity response and executable name.

## Existing features remain
Existing voice engines, PTT key and modes, deep voice settings, simulated corruption, CRT toggle, conversation/personality, ChatGPT integration, Captain database, telemetry auth and native ship controls, alarms, timers, flight/mission memory, HCN controls, now-playing music commentary and official RSI Comm-Link updates are retained.

The %LOCALAPPDATA%\EPOXE AI directory and legacy Windows Credential Manager target remain unchanged deliberately so existing memories, sign-in, settings, models and passphrase are not lost. Do not execute both versions simultaneously.

Historical release documentation (including previous setup details) is in release_history/. Its old WRAITH-specific filenames and instructions are retained as historical reference only.

## Notes
This release is a 2D sprite-based avatar, not a real-time 3D rig. The Windows executable must be built on Windows. Live microphone recognition, radio playback, Windows UI and game connectivity require a Windows/Star Citizen test.

## Automated verification
484 regression tests passed in the packaging workspace, including all animation clips and new wake migration tests. Windows hardware and EXE build remain unverified.
