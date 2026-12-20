# W.R.A.I.T.H. 1.7.22 beta — Quiet operation and pronunciation

* Removed idle, combat, mission completion, simulated malfunction and all legacy beep/gong effects. There are no speech-opening, speech-closing or critical-alert tones. Spoken warnings and other mission/telemetry commentary continue.
* B3 Dark Computer command acknowledgment and the occasional R5 laugh after humor remain independently adjustable in Settings > Audio. No idle sounds are scheduled.
* Audio settings automatically discard obsolete effect preferences from prior installations, without modifying other preferences.
* Speech-only pronunciation handles Roman numeral numbering (NYX I becomes Nix one, Stanton IV becomes Stanton four, Chapter XII becomes Chapter twelve). Conversational I, identifiers such as XL-1, and original terminal text are preserved. Context-sensitive handling avoids interpreting common acronyms as numerals. The same normalization applies to priority warning speech and its Windows fallback.
* All prior radio, mission, lore, and telemetry features are retained; no new dependencies.

Upgrade: close W.R.A.I.T.H., extract the entire ZIP into a new directory or replace the existing source files together. Existing user settings are retained in the app's existing settings directory. Run Launch.bat, or Build_EXE.bat to regenerate the Windows executable from the updated source. The ZIP is a source distribution with Windows install/build scripts, not a precompiled executable.

Verification: 361 automated tests passed in the development environment. Three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded; live game and real Windows sound playback were not tested.
