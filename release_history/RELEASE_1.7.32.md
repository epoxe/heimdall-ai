# W.R.A.I.T.H. 1.7.32 beta — Dynamic departure remarks

The official SDK actor-leave-seat event now triggers a short, fresh GPT-generated departure remark rather than "Seat vacated." The prompt favors witty invitations to get to work, tired questions about whether we are done, and darkly dry snark. It does not assume why the Captain stood up or whether the Captain left the ship. Existing model preference, account connection and anti-repetition history are used.

The remark waits for a quiet opportunity and an available background model slot, with bounded expiry. Duplicate leave events are suppressed until the next seat transition. Reseating, death, being downed, respawning or reconnecting invalidates stale remarks. Alerts, speech and combat take precedence. Professional mode, disabled Roast mode, unavailable GPT or invalid/duplicate responses use the neutral fallback "Ready when you are, Captain" when the event is still timely. Boarding remains "Welcome aboard, Captain!" All prior features including 80% relative radio ducking remain.

Verification: 430 automated tests passed, including eight new departure tests. Three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded. Live game and Windows playback remain untested.

Upgrade: close Wraith, extract the full archive over the source installation, preserve .venv, run Launch.bat or rebuild with Build_EXE.bat. No new dependencies.
