# W.R.A.I.T.H. 1.7.19 beta — HCN Radio, boarding banter, sinister laugh

Upgrade the complete extracted source folder (close Wraith before replacing files). The
existing user profile, ChatGPT connection, telemetry credentials, memory, bindings and
flight records remain in their existing local application-data folder. Do not delete them.

## HCN Radio (optional)
1. Install **64-bit VLC Media Player** from https://www.videolan.org/vlc/.
2. Run Install.bat for a fresh installation, or Install_Radio.bat in the upgraded
   source folder if the existing Python 3.11 .venv is present. The latter only installs
   the python-vlc wrapper. VLC itself is not redistributed.
3. Launch.bat starts Wraith; Build_EXE.bat builds the Windows executable locally.
   The optional radio also requires VLC installed on the destination PC.
4. Hold Left Alt and say "play radio". Alternatively, type that command or click PLAY.
   "Next radio station" cycles through the following actual HCN public stream URLs
   and wraps to the first one. "Previous radio station" cycles backward.
   "Stop radio" turns it off; "play radio" resumes the last selection within the session.
   The radio starts OFF, never automatically plays when Wraith launches.
5. The HCN row above Communications includes station/status, PLAY/NEXT/STOP and its
   own 0–100 volume slider. Default 35%, saved independently of the voice volume.
   PTT (including raw Left Alt while the recognizer initializes), wake listening,
   Wraith speech, alerts, and sound effects lower the radio to 10% **of its selected
   level** (e.g. 50 becomes 5); restore after a short 350 ms hold to avoid pumping.
   Updated in 1.7.23: ducking now uses 50% of the selected level instead.
6. During operation, the independent radio worker handles the stream, playback,
   switching and volume changes. No ChatGPT calls, game input, recording or locally
   cached songs are involved. Any connection/VLC failure is reported in the log.

| Station | Frequency | Public live stream |
|---|---:|---|
| Radio One | 305.5 | https://hcnradio.ddns.me/stream/1/ |
| Radio Two | 315.0 | https://hcnradio.ddns.me/stream/2/ |
| Investigative | 319.7 | https://hcnradio.ddns.me/stream/3/ |
| Beats | 320.0 | https://hcnradio.ddns.me/stream/4/ |
| Classical | 317.9 | https://hcnradio.ddns.me/stream/5/ |

Source: https://www.hcnradio.com/ — each URL observed in the live official web
player on 2026-12-19. Roadhouse was off-air; excluded. HCN is a fan-made project.
Listen privately; broadcast music permissions are separate from playing the radio.
Actual Windows/libVLC playback and game audio mixing require a local test.

## Boarding reactions
The SDK VehicleState provides a display name, class_name and vehicle type, not
an official hull size or role. A local, editable ship_personality.py catalog groups
known models by Wraith's subjective prestige and role. Small fighters/starter ships
get roasted; medium and large craft get increasing respect; Perseus, Idris, Polaris,
Javelin and other elite vessels receive extra enthusiasm. Mining, salvage and
industrial ships receive working-for-a-living jokes; heavy industrial ships earn
respect as well. Unknown models get a generic line; confirmed ground vehicles
are ignored. Reactions use verified controlled-vehicle telemetry after a stable
model observation, not hangar proximity. A sustained pilot-only period allows
reboarding the same model. No extra ChatGPT requests. Professional or disabled
roast mode produces a neutral boarding line.

## Selected audio effects
B3 Dark Computer plays on normal command acknowledgment and successful game
controls; failures retain a spoken explanation. R5 Sinister Heavy Laugh is the
exact selected edited human recording, not synthesized laughter. Wraith has a
35% chance to play it after a recognized joke or roast, with at least 90 seconds
between laughs. No speech overlap; no laughs during critical alerts, combat,
medical emergency, or PTT. Settings > Audio has a separate R5 toggle and sound
preview. The selected clips and their credits are bundled in Sound_Previews.
The legacy ambient beep/gong and mission-completion cue remain independent.

## Verification
348 available automated tests passed, including ship classification, boarding
deferral, selected WAV fidelity, joke marker removal, laugh timing, radio command
parsing, station rotation, ducking, restoration, and missing-VLC behavior. Three
older SDK test modules could not import without grpc/protobuf in this environment.
Windows executable building and live in-game behavior have not been tested here.
