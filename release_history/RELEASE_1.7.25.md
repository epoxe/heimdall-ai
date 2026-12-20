# W.R.A.I.T.H. 1.7.25 beta — Mission victories and pronunciation

* Confirmed tracked-objective completion now produces an enthusiastic immediate spoken announcement naming the mission, followed, when connected, by a fresh ChatGPT-generated congratulatory line. No prerecorded victory jokes, gong, buzz or added sound effects.
* The AI receives the confirmed mission title and objective counts along with available whitelisted flight context. It is instructed to be genuinely proud and celebratory, not to mock the Captain or invent rewards, payouts, or success facts. The generated follow-up uses the existing excited neural voice and anti-repetition history.
* Mission celebration is governed by the mission commentary setting, independently of roast mode. Professional mode keeps the factual, positive announcement without optional AI banter. The immediate announcement is local and still works with ChatGPT disconnected.
* Background win follow-ups take precedence over pending idle, boarding, and high-G comments when possible. They wait for a safe voice window and expire rather than interrupting critical warnings or commands.
* SDK limitation: the supplied 5.0.4 schema reports tracked contract details and objective counts, but does not expose a separate explicit contract-completed or payout event. Celebration requires an observed increase to the full reported objective count. Untracking or disappearing contracts alone are not evidence of completion.
* Speech-only normalization was already present in 1.7.22; now Nyx I, Nyx 1, NYX_I, Nyx-I, lowercase Nyx i and Nix I all normalize to Nix one. Nyx II becomes Nix two. Conversational pronouns and original terminal text remain unchanged where identifiable.

No new dependencies. Close Wraith and extract the complete updated source package. Run Launch.bat or rebuild with Build_EXE.bat. Existing settings and local data are retained. This is a source/build ZIP, not a precompiled executable.

Verification: 380 automated tests passed; three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded. Live ChatGPT, Windows audio and Star Citizen telemetry have not been tested here.
