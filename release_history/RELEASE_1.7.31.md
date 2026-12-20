# W.R.A.I.T.H. 1.7.31 beta — Radio ducking at 80%

HCN radio now retains 80 percent of its current slider setting during push-to-talk, wake-command activation, speech, alerts and sound effects. Examples: 100 becomes 80, 50 becomes 40, and the default 35 becomes 28. VLC volume is rounded to the nearest integer, and zero stays zero. The slider itself is unchanged. The existing 350 ms release hold, live slider adjustments, and TTS volume are unchanged.

422 automated tests passed, including updated radio volume and playback-thread tests. Three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded. Live Windows/VLC playback remains untested.

Upgrade: close Wraith, extract the complete source archive over the existing installation, preserve .venv, run Launch.bat or rebuild via Build_EXE.bat. No new dependencies. All v1.7.30 features retained.
