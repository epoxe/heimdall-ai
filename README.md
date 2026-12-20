# HEIMDALL 1.8.7 beta — NorseLine Fleet Intelligence

A full rebrand of WRAITH 1.7.39 for Windows, not a separate reduced-function prototype.

## Upgrade (recommended)
1. Quit HEIMDALL (or WRAITH if still upgrading), including any running compiled EXE.
2. Back up your existing installation folder and %LOCALAPPDATA%\EPOXE AI.
3. Extract this archive into the existing application folder (or a new one if preferred). Keep your existing .venv if upgrading in place.
4. Run Launch.bat. If you used a compiled EXE, run Build_EXE.bat to produce dist\HEIMDALL.exe. Do not use the old EXE.
5. Say “Heimdall, status report”, or hold your existing push-to-talk key (Left Alt by default), speak, and release.

For a fresh Windows installation: install Python 3.11 x64, extract, run Install.bat, then Launch.bat. Install_Radio.bat and the other optional voice installers are unchanged. Build_EXE.bat creates a one-file Windows executable; this archive contains source and build scripts, not a precompiled executable.

## 1.8.7 — Expressive Heimdall and cockpit reactions
- Three new cinematic gestures: a laugh timed to the existing 2.63-second laugh effect, skeptical smirk and yawn. Smirk and yawn are random idle gestures; laugh plays with the existing humorous sound or can be previewed silently. All three are accessible from the portrait right-click menu. Independent rotating Bifröst and fixed character framing are preserved.
- Five new local telemetry reaction categories: landing gear fully deployed/retracted, touchdown/liftoff, coupled/decoupled IFCS, G-safe enabled/disabled, and NAV/SCM/Stealth master mode selection. They require actual observed, settled transitions in the bundled 5.0.4 SDK fields, an identified powered spaceship and pilot seat. No startup guesses, no repeated chatter, no game inputs, no extra requests to ChatGPT. Existing Flight banter toggle controls them; professional mode keeps them factual.
- A per-category 35-second cooldown and 12-second global spacing, short expiry, and combat/medical/alert suppression keep the commentary from crowding normal operations. No new runtime dependencies.

## 1.8.6 — Idle animation and coffee repair
Passive wake-word microphone monitoring no longer holds the portrait in LISTENING. Its existing randomized idle gestures and coffee breaks now run in wake-word and Both modes. Active push-to-talk, the wake-command window, processing, speech and alerts still take priority. Right-clicking the portrait can preview any gesture while passively monitoring. No changes to microphone capture, wake recognition, speech settings, or gesture timing.

## 1.8.5 — New-install audio defaults
Fresh settings files start with Kokoro / Lewis (UK), pace 0.90, bass resonance 0.38, Gaming profile, CPU processing and a 350 ms speech lead-in. Slider values are approximated from the requested screenshot. Existing settings and the separate World-Weary preset are not reset or changed.

## 1.8.4 — Natural speech
- Short multi-sentence responses are synthesized as one utterance, allowing the voice engine to handle punctuation and natural pauses without re-running synthesis, lip sync and audio startup between sentences.
- Longer responses are grouped into bounded sections, with the next section prepared during playback. One continuous audio output stream applies speaker-protection silence only at the beginning and end of the complete response. Slow synthesis may still cause an occasional wait between long sections.
- Voice settings, lip-sync analysis, volume, urgent interruptions, push-to-talk and other features remain unchanged. No new dependencies or settings.

## 1.8.3 — HCN Now Playing repair
The old build depended exclusively on VLC's ICY metadata, which may not be present. This release polls the same official public JSON endpoint as HCN's current web receiver every 15 seconds, starting immediately when the selected channel is on air. It also supports the public network-board feed and retains VLC metadata as a fallback. The worker is independent of playback/volume controls, and discards old station replies after channel switches or stops. The Beats station uses HCN's internal music ID. Artist and title are taken from structured fields, not guessed. Existing track commentary and cooldowns remain unchanged.

Live HTTP responses successfully resolved all five configured stations. No new packages or settings are required. Live Windows VLC playback is not tested in this environment.

## New cinematic avatar in 1.8.2
- Completely new full-character animation system. Nine phoneme-specific full portrait poses and 180 pre-rendered optical-flow transition frames, with separate transparent character and engraved Bifröst ring layers. The ring actually rotates continuously through 360 degrees every 24 seconds, behind the character and separate from all expressions.
- New generated idle expression and gesture assets, including blink, glances, thinking, facepalm and sipping. Existing randomized gesture director and right-click previews retained.
- Rhubarb Lip Sync v1.14.0 (bundled Windows executable, model resources, and license) analyzes the actual synthesized PCM before playback using its fast phonetic recognizer. Audio is never uploaded. Time-bound analysis (up to 3.2 seconds) falls back to text/energy alignment on failure or timeout. Critical warnings skip subprocess analysis, and priority interruptions cancel it. Windows SAPI uses estimated text cues because the existing SAPI path does not expose PCM.
- No live mouth-volume-based animation, no camera zoom or glitch. Pre-rendered optical-flow inbetweens are chosen with real cue timing and rendered at ~30 FPS.
- Included MP4 preview uses the actual clip player and offline phonetic cue extraction with a sample speech voice; it does NOT change or represent the installed HEIMDALL voice. The preview is an example of the new animation, not a recording of the Windows application.
- No new runtime Python dependencies. Existing voice models and settings remain unchanged. Build_EXE.bat now includes the extra Rhubarb resources; the compiled EXE is larger.
- This is pre-rendered 2D facial animation, not a true 3D rig or neural talking-head video generator. Lip motion is based on estimated phoneme cues and cannot be guaranteed to be perfect for all audio.

## Earlier 1.8.0 features
- NorseLine blue, navy, icy cyan and silver visual system across the main window, settings, controls, database and Windows title bar.
- Actual NorseLine organization logo in the masthead and app icon, sourced from the RSI org page.
- Master portrait of Heimdall, 16 newly generated expression/gesture keyframes and 66 total atlas sprites. All 14 existing clips retained: idle, blink, port/starboard glance, curiosity, thinking, disappointment, exasperation, facepalm, drink, alert, speech, processing, listening.
- Audio-reactive speech and priority handling (critical alert, speaking, processing, listening, idle). Right-click the portrait for gesture previews. The included MP4 is a compositor preview, not a live Windows capture.
- Wake word Heimdall, with local-recognition spelling variants and Computer retained as fallback. Old Wraith/Wrath aliases are removed on first launch; other custom aliases are preserved. Say just “Heimdall” to open the ten-second command window or speak a command inline. The Vosk model may transcribe uncommon names differently; exact microphone results depend on hardware, pronunciation and the speech model.
- Updated assistant identity, prompts, logs, offline identity response and executable name.

## Existing features remain
Existing voice engines, PTT key and modes, deep voice settings, simulated corruption, CRT toggle, conversation/personality, ChatGPT integration, Captain database, telemetry auth and native ship controls, alarms, timers, flight/mission memory, HCN controls, now-playing music commentary and official RSI Comm-Link updates are retained.

The %LOCALAPPDATA%\EPOXE AI directory and legacy Windows Credential Manager target remain unchanged deliberately so existing memories, sign-in, settings, models and passphrase are not lost. Do not execute both versions simultaneously.

Historical release documentation (including previous setup details) is in release_history/. Its old WRAITH-specific filenames and instructions are retained as historical reference only.

## Notes
This release is a 2D sprite-based avatar, not a real-time 3D rig. The Windows executable must be built on Windows. Live microphone recognition, radio playback, Windows UI and game connectivity require a Windows/Star Citizen test.

## Automated verification
500 regression tests passed in the packaging workspace, including pre-rendered clip availability, ring occlusion, phoneme-cue timing, CRT exclusion and earlier features. Windows hardware and EXE build remain unverified.

## Third-party engine
Rhubarb Lip Sync 1.14.0 is distributed under its included MIT and third-party notices in rhubarb/LICENSE.md. Upstream release: https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0. The source-compatible authoring scripts are included; OpenCV is only required to regenerate assets, not to run the application.
