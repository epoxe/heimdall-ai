# W.R.A.I.T.H. 1.7.28 beta — Dynamic cardio banter

- Replaces the repetitive elevated-pulse quip with a new GPT-generated, darkly sarcastic in-game fitness/cardio roast. The prompt uses actual game BPM, supports fictional waistline/Big Benny's noodles teasing, and does not infer real-world health or body size.
- The existing trigger remains 130 BPM or more sustained for eight seconds. Returning below 110 BPM rearms detection for a new episode.
- An independent 30-minute cooldown is reserved when a high-pulse response is dispatched, and extended from completed speech. It persists in the local application data directory across telemetry reconnects and application restarts. Requests that fail or are suppressed still consume the reserved slot, preventing repeated GPT requests from a single event. No new dependencies.
- The existing connected ChatGPT plan generates each joke in the background. Recent lines and close repeats are filtered. No canned roast if ChatGPT is unavailable. Professional mode or disabled Roast mode gives factual BPM commentary instead. Disable Elevated pulse / cardio commentary in Settings > Intelligence to silence this event.
- Stale, low-pulse, disconnected, combat/medical, busy or superseded comments are discarded or deferred within the short existing banter deadline. Existing priority speech, first-word padding, radio and mission features remain unchanged.

Verification: 410 automated tests passed, including nine new cardio/dispatch tests. Three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded. Windows, actual game telemetry and live ChatGPT output remain untested for this release.

Upgrade: close Wraith, extract this complete archive over the existing source installation (keep .venv), and use Launch.bat; rebuild compiled installs via Build_EXE.bat. No changes to current settings or credentials are required. This is a source/build archive rather than a precompiled executable.
