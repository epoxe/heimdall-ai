# HEIMDALL 1.8.1 beta — NorseLine Fleet Intelligence

A full rebrand of WRAITH 1.7.39 for Windows, not a separate reduced-function prototype.

## Upgrade (recommended)
1. Quit HEIMDALL (or WRAITH if still upgrading), including any running compiled EXE.
2. Back up your existing installation folder and %LOCALAPPDATA%\EPOXE AI.
3. Extract this archive into the existing application folder (or a new one if preferred). Keep your existing .venv if upgrading in place.
4. Run Launch.bat. If you used a compiled EXE, run Build_EXE.bat to produce dist\HEIMDALL.exe. Do not use the old EXE.
5. Say “Heimdall, status report”, or hold your existing push-to-talk key (Left Alt by default), speak, and release.

For a fresh Windows installation: install Python 3.11 x64, extract, run Install.bat, then Launch.bat. Install_Radio.bat and the other optional voice installers are unchanged. Build_EXE.bat creates a one-file Windows executable; this archive contains source and build scripts, not a precompiled executable.

## What's new in 1.8.1
- Camera-locked portrait: breathing zoom, servo drift, speech-frame camera changes and horizontal tearing removed.
- All speech uses the approved idle portrait. Only the aligned mouth/nearby beard changes; 33 interpolated mouth opening levels and time-based attack/release smoothing follow the PCM envelope. Windows voice fallback has a smooth procedural syllabic envelope.
- The original golden ring now has 240 lighting phases, with two orbiting highlights and a slow 9.6-second cycle. The ring moves independently of speech, listening and idle gestures. No halo overlays cross the face.
- Listening no longer animates the mouth. Ordinary eye expressions are localized; larger deliberate facepalm/coffee gestures retain their own movement inside a fixed background.
- Simulated voice corruption and CRT effects remain available for the interface, but do not distort the portrait.
- Preview uses the actual compositor with synthetic audio activity, 12 seconds at 25 refreshes/sec. This is not a recorded live voice sample.

## Earlier 1.8.0 features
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
489 regression tests passed in the packaging workspace, including fixed-camera pixel checks, ring animation, PCM smoothing, CRT exclusion and earlier features. Windows hardware and EXE build remain unverified.
