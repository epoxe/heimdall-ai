# HEIMDALL 1.9.5 beta — NorseLine Fleet Intelligence

## Brash viking voice
Heimdall now defaults to a dick of a brash space-viking: an older-brother copilot who helps first, then jabs you with the truth. He answers first, says when a reading is missing, and can go longer when you ask for a plan or an explanation. Copilot, Maximum sarcasm, Dry wit, and Professional remain available under **Settings → General → Personality**. Roast mode stays a separate Intelligence toggle and is still suppressed in Professional mode, combat, and medical emergencies. Existing saved personality choices, including Professional and Copilot, and an existing roast-off setting are kept on upgrade. New installs start as Viking. Death and hull-zero events stay factual. Welcome briefings use real telemetry and may tell you to deal with a low reading.

Say **watch report** for location, ship, and current readings. Say **flying report**, **how's my flying**, or **rate my flying** for an observed session grade that does not invent mistakes. Say **landing report** or **how's my landing** for landed state, gear, hull, and shields without inventing landing quality. Say **orders**, **what are we doing**, or **crew briefing** for location, mode, quantum transit, and the tracked contract. There is no praise command. When roast is on, he occasionally jabs from real gameplay facts. Spoken lines name the reading, ship, place, or job when one is known, and unbreathable-air warnings stay serious. After a combat window ends and the cockpit is quiet, Heimdall can speak a factual combat debrief. Quantum transit completion now gets a short arrival notice from reported location. He can also start a short conversation from ten telemetry situations: unbreathable atmosphere, an open door in flight, thin hydrogen, thin quantum fuel, spent boost, empty decoys, stealth with lights on, combat systems in armistice, a contract clock, and a live CrimeStat. Ship boarding, G-load, credit, pulse, and seat-exit color can still play with roast off; teasing stays behind the roast toggle. Viking idle reflections stay on the watch instead of cosmic gloom.

## Photo portrait
The main-window portrait uses the approved Heimdall portrait frames: the same face, hair, lighting and framing as the original photos, including the cinematic viseme and gesture poses. Those frames are composited at their 416 px source size over an offline 3D Bifröst ring, starfield and prismatic rays, then scaled to the portrait canvas. Rhubarb A–H/X cues still drive the mouth, and the existing idle, listening, processing, alert and gesture names are unchanged. If the 3D renderer cannot start, HEIMDALL falls back to the previous 2D cinematic compositor. This is a photo portrait in a 3D scene, not a rigged photoreal 3D head. The portrait note is in `heimdall_assets/avatar3d/LICENSE.txt`. Install pulls `numpy` and `moderngl` from `requirements.txt`.

A full rebrand of WRAITH 1.7.39 for Windows, not a separate reduced-function prototype.

## Upgrade (recommended)
1. Quit HEIMDALL (or WRAITH if still upgrading), including any running compiled EXE.
2. Back up your existing installation folder and %LOCALAPPDATA%\EPOXE AI.
3. Extract this archive into the existing application folder (or a new one if preferred). Keep your existing .venv if upgrading in place.
4. Run Launch.bat. If you used a compiled EXE, run Build_EXE.bat to produce dist\HEIMDALL.exe. Do not use the old EXE.
5. Say “Heimdall, status report”, or hold your existing push-to-talk key (Left Alt by default), speak, and release.

For a fresh Windows installation: install Python 3.11 x64, extract, run Install.bat, then Launch.bat. Install_Radio.bat and the other optional voice installers are unchanged. Build_EXE.bat creates a one-file Windows executable; this archive contains source and build scripts, not a precompiled executable.

## 1.9.5 — Screen Analysis settings

In **Settings → General → Screen Analysis**, check **Enable on-demand screen analysis**. The switch applies immediately. With Star Citizen focused and ChatGPT connected, say **“Analyze screen”** or **“Analyze my screen and tell me what I'm doing.”** An ordinary question such as “What am I doing?” can use telemetry without requesting a screenshot. The existing capture sends the primary display, so use fullscreen or borderless Star Citizen on that display to keep other windows out of the shot. Captures are on demand.

## 1.9.4 — Microphone noise gate
In **Settings → Audio → Microphone Input**, use the live level meter to set **Mic Noise Gate**. Start with the gate Off and check the input level while silent. Raise the cutoff a few dB above that reading, then speak normally to check that your voice clears it. For example, a room level of −48 dBFS suggests trying −43 dBFS. Lower the cutoff if soft words are missed. Fully left turns the gate Off.

The gate works locally for all activation modes and applies immediately. A short lead-in preserves quieter word starts, and a short hold keeps it from closing between syllables. The recognizer still receives silence during gated periods so phrases can finish normally. An amplitude gate reduces quiet background sounds and cannot separate another voice or loud game audio from your speech.

## 1.9.3 — Open Mic
Select **Settings → General → Voice Activation → Open Mic** and speak normally. A completed phrase is submitted after a brief pause, without the wake word or a key. Existing activation settings remain selected until you change them.

Open Mic pauses microphone processing while Heimdall is busy, while its voice, alerts or sound effects play, and briefly afterward. A headset reduces pickup from game audio and other voices. Speech recognition runs locally, and recognized questions still follow the app’s regular routing to ChatGPT when applicable. Click Mute or say “mute microphone” while Open Mic is listening. Click the microphone button to resume.

Game bindings from Open Mic are off by default. To use them, turn on **Allow armed game controls in Open Mic** in General and keep the existing Controls switch armed. Wake word and push-to-talk inputs retain their normal control behavior.

## 1.9.2 — Heimdall’s voice, commentary and Bifröst
- Direct answers and generated commentary share a helpful copilot voice, with optional dry wit. Teasing is optional and grounded in the situation. Professional mode stays factual. Maximum sarcasm remains an optional personality.
- Optional lines can be skipped. Song reactions use metadata only. Pulse commentary concerns the game character, and G-load remarks describe the measured maneuver. Numerical contradictions and several common stock replies are filtered before speech.
- With Plan Model set to Auto, creative background cues prefer an eligible model labelled Thinking or Reasoning. When the account offers no match they use the regular automatic model. Explicit model preferences are kept for these cues. Late commentary is discarded.
- Automatic laughter is reserved for clearer comedy situations. Startup, recovery and generated reflections use the revised tone. Alert priority and command handling retain their existing behavior.

- The Bifröst periodically emits a short fan of prismatic rays, with different directions across four volleys. Rays fade smoothly behind the existing ring and portrait. Portrait, speech and idle sprite assets are unchanged.

## 1.9.1 — Economy planner
Open **Advisors → Economy planner** to enter routes, refinery methods, rock and salvage estimates, cargo lines, or terminal quotes. Heimdall displays full calculations in the terminal.

- Trade results show the quoted age at both stops, estimated net margin, return on invested credits and an hourly projection if you provide trip duration. Trip expenses count against your budget. Optional box sizes must be reported compatible at both terminals. Select **Require reported stock and demand** to omit routes with missing quantity data.
- Refinery comparison ranks up to eight entered methods by net proceeds. When you supply a raw sale price, it also shows the opportunity cost of refining, the break-even refined price and the highest added value per processing hour. Enter 0 for an unknown raw price.
- Cargo valuation fills known sale demand first, lists any volume it could not price and labels proceeds that depend on unverified demand. A terminal filter limits the valuation to matching terminals.
- Salvage estimates accept run costs and time to show projected net aUEC per hour. A local quote book saves one user-entered sale price per commodity. Use **saved** as the terminal in estimates to reuse a quote for up to seven days, or enter **price 12000** for a one-time quote. This works offline.
- UEX prices and inventory are community reports. Confirm quoted prices, available quantity and box compatibility in-game. Travel times and fees are user inputs, and projected hourly rates are estimates.

## 1.9.0 — Crew relationship, co-pilot and economy
Use **ADVISORS** beside the command box. Shared history, tactical advice, fuel range, combat debrief, economy report and cargo manifest also work as local voice commands. For market lookups say **market price for Gold** or type the structured commands below. The terminal shows the full results.

**Shared history.** Stores observed gameplay time, ship preferences, recurring sustained high-G entries, reported deaths, zero-hull transitions, large balance decreases and completed tracked objectives per pilot across launches. A return to a familiar ship can trigger a short recollection tied to that ship model. Relationship callbacks have a 30-minute gap and wait for quiet flight. Pilot names and history stay in a local file in the existing app data folder. The Settings > Intelligence switch pauses this feature.

**Co-pilot.** Sustained same-ship telemetry drives hydrogen endurance and distance estimates, and quantum range appears when a continuous jump exposes useful fuel and distance samples. Recent shield and hull loss inform withdrawal advice. The combat debrief records observed protection lows, drops, speed and G load across the last threat window. No estimate is shown where readings are missing or reset. Existing ship alerts continue to take priority. Proactive co-pilot recommendations have their own Intelligence switch.

**Economy.** Read-only UEX market lookups use cached community data with quote-age limits. Routes rank by gross margin within cargo capacity, budget and reported quantities where usable. The manually maintained manifest supplies actual cargo amounts and unit cost. Refinery estimates use your entered yield and fee. Enter a manual price where the terminal goes, such as `price 12000`, when you have a newer quote or UEX coverage is missing. Session comparisons group observed balance changes by player, ship and activity with unattributed transitions kept separate. Balance events lack transaction metadata, so payouts can appear during a different activity. For UEX schemas see https://uexcorp.space/api/documentation/.

| Example to type | Result |
| --- | --- |
| `market price for gold at Lorville` | Recent terminal quotes |
| `trade routes \| Shubin SCD-1 \| 32 \| 900000` | Up to five estimated routes from that terminal |
| `cargo set \| Gold \| 10 \| 24500` | Store 10 SCU with a 24,500 aUEC/SCU basis |
| `cargo value \| TDD Area 18` | Quote the current manifest at Area18 |
| `mining estimate \| Quantanium \| 4` | Estimate raw ore sale revenue |
| `mining rock \| Quantanium \| 20 \| 40 \| 70` | Price estimated recovery from a 20-SCU-equivalent rock |
| `refinery estimate \| Gold \| 10 \| 80 \| 1200` | Price the 8 SCU output less the fee |
| `salvage estimate \| Recycled Material Composite \| 24` | Estimate gross sale proceeds |
| `economy help` | Full command formats |

## 1.8.10 — Rare Idiocracy comedy performances
- A separate local randomized timer waits 45–75 minutes of in-game time for the first performance, then 60–120 minutes between performances. Offline time pauses it. A busy or unsafe cockpit defers it; dropped performances do not accumulate or retry.
- Six short movie quotations framed with original Heimdall commentary, shuffled without adjacent repeats; normal speech/lip sync followed by the existing laugh animation and sound when safe and enabled. No movie audio or network requests. Quote reference: https://www.imdb.com/title/tt0387808/quotes/ and https://www.stockq.org/moviescript/I/idiocracy.php.
- Enabled by default in Settings > Intelligence > Rare Idiocracy comedy performances. Professional mode disables it. The timer does not change other commentary or alerts.

## 1.8.9 — More idle gestures and quieter location commentary
- Four additional randomized pre-rendered portrait clips: instrument check (looks down at instruments), eye roll, weary sigh and playful wink. Preview them from the portrait's right-click menu. They preserve the stationary portrait, independent rotating Bifröst and existing speech priority.
- Armistice entry, exit and jurisdiction changes share one 120-second notification cooldown. Removed the duplicate armistice announcer; simultaneous changes combine into one message, and suppressed transitions do not replay later. Cooldown survives telemetry reconnects. Current location is still tracked and available on demand; critical warnings, crime status, mission and quantum travel notices are unaffected.

## 1.8.8 — Session summary
Click SESSION beside the command field or say "Heimdall, session summary" for a live report in the terminal and a spoken recap. From the current application launch it tracks observed time in game (not menus/loading/disconnects), distinct ship models/names actually piloted in flight, tracked missions whose visible objectives reach completion, observed gross credits gained/spent and net, plus starting/latest balance. Every fresh telemetry frame is processed, independent of commentary settings, so rapid balance and mission changes between screen refreshes are retained. Session counters restart with Heimdall; reconnects preserve totals without inventing offline transactions. The SDK cannot identify individual unnamed hulls or confirm server-side contract payout. No new dependencies or cloud requests.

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
The preferred portrait is the approved photo portrait in a 3D Bifröst scene, with the 2D cinematic compositor kept as a fallback. The Windows executable must be built on Windows. Live microphone recognition, radio playback, Windows UI and game connectivity require a Windows/Star Citizen test.

## Automated verification
500 regression tests passed in the packaging workspace, including pre-rendered clip availability, ring occlusion, phoneme-cue timing, CRT exclusion and earlier features. Windows hardware and EXE build remain unverified.

## Third-party engine
Rhubarb Lip Sync 1.14.0 is distributed under its included MIT and third-party notices in rhubarb/LICENSE.md. Upstream release: https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0. The source-compatible authoring scripts are included; OpenCV is only required to regenerate assets, not to run the application.
