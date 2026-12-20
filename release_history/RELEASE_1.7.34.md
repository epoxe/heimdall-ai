# W.R.A.I.T.H. 1.7.34 beta — World-Weary Droid

New default voice preset, inspired by the general qualities of a weary British science-fiction robot rather than cloning any actor or film performance.

- Kokoro George (UK), Low baritone (-4 semitones), pace 1.03 (about 14% longer duration than the previous default 0.90, before individual synthesis variation), bass resonance 0.27.
- Subtle parallel ring modulation (6.5%), short hollow resonance (15 ms delay / 8.5% mix), 6% synthetic undertone. Combat modulation stays mild; no default fault stutter.
- Simulated voice faults are now rare, at roughly 25–50 seconds of actual voiced playback, with small 1–2 semitone deviations, 80–140 ms duration, and corruption-aware timing. Onset remains protected.
- Conversational writing emphasizes short, resigned sentences, deadpan understatement and natural punchline pauses. Kokoro's natural prosody is not directly controllable by text instructions; the preset adjusts pace/pitch/effects, not a guaranteed actor-like performance. No voice sample or cloning is used.
- Excited delivery and combat remain faster; the alert lane uses the same voice with faster pace (0.82/0.86/0.90 for urgent/important/normal alert ranks), no glitches and no stutter. Existing first-word padding, volume, radio ducking and speech protection remain.
- Fresh installs and a one-time migration of existing installs use the new preset. Only voice preset values are changed, not performance/device settings, volume, speech padding, bindings, account credentials or other features. Prior voice settings are saved and can be restored via Settings > Audio > Restore previous voice settings. Apply World-Weary Droid preset restores the new values at any time; all other voice engines and robot effect profiles remain selectable.
- No new dependencies or models; the existing Kokoro model is required. Piper and Windows fallback remain available (Windows SAPI cannot apply the neural DSP preset).

Verification: 444 automated tests passed, including six new preset tests for one-time migration, backup, pace/urgent alerts, mild effects and bounded glitches. Three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded. No listening evaluation using the user's actual Kokoro model, Windows audio device or live gameplay was possible in this environment; exact sound and perceived pacing should be auditioned with Test voice.

Upgrade: close Wraith, extract the complete archive over the source installation, keep .venv, launch with Launch.bat or rebuild via Build_EXE.bat. All v1.7.33 features retained.
