# W.R.A.I.T.H. 1.7.27 beta — Speech onset protection

The previous neural playback path opened a new output stream for each synthesized sentence and immediately sent its first speech samples while performing voice effects. Some devices and playback workloads can lose the onset of an utterance. This update mitigates that problem without adding a beep or noise:

- Default 350 ms of digital silence before speech on every neural sentence stream; 120 ms of silence afterward to allow the tail to drain.
- Pitch/resonance/robot DSP is rendered before opening the stream. A more generous playback buffer reduces the chance of processing-related underruns; volume changes remain live.
- Simulated pitch faults and fault stutters are kept away from the first 450 ms of each sentence, so they cannot swallow the initial syllables.
- Windows SAPI fallback uses escaped SAPI XML silence padding, including the dedicated alert voice. See Microsoft's documented SAPI XML Silence tag and SpeechVoiceSpeakFlags.
- Settings > Audio > Speech lead-in (milliseconds) offers 150, 350 (default), 600 and 900 ms. If onset clipping continues, increase to 600, then 900. Changes apply on the next sentence without a restart. More lead-in adds a brief delay before speech. The existing explicit stop and urgent alert cancellation remain responsive.
- B3/R5 sound effects, HCN radio, speech arbitration, all mission and telemetry features remain unchanged. No new dependencies.

Verification: 401 automated tests passed, including exact PCM first/last sample preservation, zero-valued padding, cancellation during lead-in, each sentence's padding, the protected opening glitch interval and mocked Windows SAPI playback. Three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded. Real Windows playback and the user's particular output device remain untested. Audio device startup is a likely cause, not a confirmed diagnosis; a model that emits clipped source audio or an endpoint that ignores silent frames may still need further troubleshooting.

Upgrade: close Wraith, extract the complete source package, and use Launch.bat or rebuild with Build_EXE.bat. Existing settings and local data remain in place. Source/build archive, not a precompiled executable.
