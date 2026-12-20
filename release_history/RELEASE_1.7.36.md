# W.R.A.I.T.H. 1.7.36 beta — Drake Photoreal Android

This update replaces the previous cartoon-style Drake portrait with an original fan-designed photographic industrial utility android. The full Drake-themed terminal, existing voices, settings, telemetry, radio, memory and controls remain intact.

## Avatar upgrade

- High-resolution original master artwork and photographic expression/coffee keyframe sheets. The runtime uses 416×416 source frames and antialiased scaling, not a pixel-art renderer.
- Randomized idle optics cycles, port/starboard scans, inquisitive tilt, thoughtful pause, extreme disappointment, exasperation, facepalm and a multi-stage coffee break. Movement uses motion-interpolated keyframes, brief transitional frames, and subtle simulated servo drift. Transitions may show some motion blur: this is a raster sprite animation, not a rigged 3D model.
- An actual coffee sequence lifts a dented mug, pauses for a sip, then lowers it. Coffee first becomes eligible after roughly 32–65 seconds of running idle time, with a 65–125 second cooldown afterward; other gestures and active speech can delay it. Disappointment and other emotional gestures are scheduled separately.
- Speech drives the robot's amber status optics with PCM amplitude; Windows/fallback speech uses an activity cycle. Processing and listening have separate states. Alerts, chirps and speech take priority and interrupt idle gestures instead of waiting for the coffee break to finish.
- Right-click the portrait while it is on standby to preview any idle gesture on demand. The status line shows the current gesture. The window adapts to compact display sizes as before. No new runtime dependencies.

## Upgrade on Windows

1. Close WRAITH. Extract this ZIP into a new folder, or copy its contents over your current WRAITH source folder. Keep your existing `.venv` folder and local data in `%LOCALAPPDATA%\EPOXE AI`. The old avatar files can be removed from `drake_assets` before upgrading; ensure the new folder is copied in full.
2. Run `Launch.bat`. A new source installation requires `Install.bat` first (Python 3.11 x64).
3. If you use the executable instead of the source, run `Build_EXE.bat` to rebuild `dist\WRAITH.exe`. The script bundles the new `drake_assets` and verifies important gesture assets are embedded.
4. Right-click the portrait on standby and select Preview Coffee break, Preview Disappointed, or any other expression. Ask Wraith a question to check speech, and use the alert test to verify preemption.

This package contains Windows source and build scripts, not a precompiled executable. Live Star Citizen connectivity and Windows-specific UI/audio behavior require a test on a Windows PC.

## Validation

- 22 targeted avatar/CRT tests passed. Full regression discovery: 457 tests passed; three SDK import errors resulted from missing grpc/protobuf in this Linux workspace.
- Verified the atlas-to-frame mapping, all 66 sprites, coffee and emotion timing, right-click gesture director, alert/speech preemption and bounded photo cache. Windows runtime and executable build still need local verification.
