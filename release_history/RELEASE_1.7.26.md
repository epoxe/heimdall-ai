# W.R.A.I.T.H. 1.7.26 beta — Protected speech

Wraith now finishes his current utterance by default. A shared audio lane serializes ordinary speech, warning speech, command acknowledgment and laughter. Ordinary damage reports, shield loss, fuel and other noncritical warnings wait until the current speech finishes. A noncritical warning no longer cuts off another warning.

Only immediate priority-zero warnings (incoming missile, critical hull, critical pilot health or critical oxygen, and the existing severe proximity warning classification) may request preemption of ordinary or lower-priority alert speech. Equal-priority critical alerts wait their turn. This preserves the urgent warning path without overlapping audio. Routine queued notices expire after 40 seconds, elevated notices after 60 seconds, and urgent notices after 8 seconds; expired notices are not spoken later, but the original log entry remains.

Left Alt push-to-talk no longer cancels Wraith mid-sentence. Keep holding it while Wraith is busy, then speak when the status changes to Listening; releasing early does not submit a command. The microphone does not record Wraith's own speech. Typed questions remain queued in order. To deliberately stop the current speech, type "stop speaking" or "stop voice" (no new button); closing the app also stops audio.

All prior features are retained, including 50% radio ducking, dynamic roasts, high-G and mission celebrations, Roman numeral pronunciation and B3/R5 sounds. No new packages or configuration required.

Upgrade: close Wraith and extract the complete source folder. Run Launch.bat, or rebuild with Build_EXE.bat. Existing settings and data remain in the existing application-data folder. The archive is source plus Windows install/build scripts, not a precompiled executable.

Verification: 390 automated tests passed. Three SDK test modules needing unavailable gRPC/protobuf dependencies were excluded. Real-time Windows microphone, playback and live game behavior are not yet verified.
