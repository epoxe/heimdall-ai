# W.R.A.I.T.H. 1.7.35 beta — Drake Edition

An unofficial, Drake Interplanetary-inspired industrial retrofit of the entire Wraith terminal, based on the supplied Drake avatar artwork. No official CIG affiliation or endorsement is implied.

## What's new

- Original nine-frame Drake artwork and animation manifest are bundled unchanged in `drake_assets/`. The old reaper is replaced in the running program, not just on the welcome screen. The animation engine follows the pack's idle, blink, side-glance and alert timing. It drives three speech expressions with actual PCM loudness, with a timed speech loop for voice engines without PCM metering. Command acknowledgments and voice faults trigger subtle digital frame shifts. The engine caches sprites and reuses a single canvas image.
- Weathered olive / charcoal instrument panels, orange safety stripes, recessed instrument displays, subdued hardware details and cream labels; monospace data/log text, stronger typography hierarchy and a responsive portrait mount. Warning colors are distinct from ordinary status colors. Unavailable telemetry remains a dash; no data is fabricated.
- Matching settings navigation, input controls, command and API alias editors, memory database, microphone/speech display, radio controls, title-bar accents and executable icon. Standard Windows title-bar controls are retained. Windows system message boxes keep their native OS rendering.
- CRT effect remains an optional preference; disabled for a fresh configuration unless enabled explicitly, with previous preferences respected. Existing World-Weary Droid voice, telemetry, mission, memory, dynamic banter, HCN radio, command bindings and other functional behavior remain from 1.7.34. No new Python dependencies.

## Upgrade

1. Close Wraith and unpack this ZIP into a new folder. Keep the previous version until satisfied with the upgrade.
2. If using an existing source installation, copy the new files and `drake_assets` folder into it, or use the new folder and run `Install.bat` (requires Python 3.11 x64). If copying over an existing install, do not overwrite your local data; Wraith keeps its settings, memory, installed voice models and flight records in `%LOCALAPPDATA%\EPOXE AI`.
3. Run `Launch.bat`. If you prefer a standalone EXE, run `Build_EXE.bat` after installation and launch `dist\WRAITH.exe`. The build script includes the full sprite pack and checks the embedded runtime and important assets. This download is a source/build package, not a precompiled exe.
4. Check idle animations; hold Left Alt and submit a command; ask a question to check speaking animation; use Settings > Alerts > Test Alert. Try Settings > Audio, the control editor and the database. Resize the window and confirm communications and command entry remain accessible.

## Validation

450 available automated tests passed in the build environment, including all nine source sprites, animation timing, speech thresholds, state priority, caching, compact sizing, gauge colors, icon and build-script wiring. Three SDK-related test modules could not run because the Linux runner lacks grpc/protobuf. The Windows EXE build, native window rendering and live Star Citizen connection have not been tested in this environment; test them on Windows before treating this as a stable release.
