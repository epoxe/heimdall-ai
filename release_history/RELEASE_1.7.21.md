# W.R.A.I.T.H. 1.7.21 beta — Radio channel recognition

"Next channel" now advances the HCN radio to the next live station. "Previous
channel" goes back. Other new aliases include "change channel", "switch channel",
"skip channel", and "go to the next channel", including polite prefixes and suffixes.
Existing radio station commands still work.

The radio router processes these explicit phrases before the game-control router
or ChatGPT regardless of whether controls are armed or the game is focused.
Radio tuning/status is written to Communications; successful local requests
retain the B3 command acknowledgment without a spoken response.
The existing 5-station wraparound is unchanged.

No new dependencies. Close Wraith, extract the updated source package and use
Launch.bat, or rebuild the executable with Build_EXE.bat. Existing local
settings and memories are unchanged. The 64-bit VLC requirement remains.

357 available automated tests passed; three SDK test modules still require
grpc/protobuf in this execution environment. Actual Windows and live playback
remain to be tested on the user's PC.
