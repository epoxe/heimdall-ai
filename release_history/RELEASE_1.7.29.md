# W.R.A.I.T.H. 1.7.29 beta — Boarding greeting

The SDK seat-entry event now announces "Welcome aboard, Captain!" instead of "Seat occupied." This applies in all personalities. Seat exit, ship-specific commentary, pulse roasts, cooldowns and existing audio behavior are unchanged.

412 automated tests passed, including two new greeting/queue tests. Three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded. Live Windows/game testing remains outstanding.

Upgrade: close Wraith, extract the full archive over your existing source installation, keep .venv, and run Launch.bat or rebuild with Build_EXE.bat. No new dependencies. Source and build archive, not precompiled EXE.
