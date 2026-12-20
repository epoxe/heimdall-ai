# W.R.A.I.T.H. 1.7.23 beta — Radio ducking

HCN radio ducks to half its current selected volume, rather than one tenth. For example, 80% becomes 40%, 50% becomes 25%, and 20% becomes 10%. Odd percentages round to the nearest integer, with ties rounded up (35% becomes 18%). A muted radio stays muted. The selected slider value is unchanged. During ducking, slider adjustments take effect immediately; after PTT, speech, alerts or sound effects finish, the previous 350 ms release hold restores the current slider level.

All other 1.7.22 behavior is retained. No new dependencies. Close Wraith and extract the complete source update; run Launch.bat or rebuild using Build_EXE.bat. Existing user settings are retained. This is a Windows source/build package, not a precompiled EXE.
