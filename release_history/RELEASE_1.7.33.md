# W.R.A.I.T.H. 1.7.33 beta — Credit reaction reliability

In prior builds a credit amount without a joke could result from an account that does not advertise a model explicitly labelled Instant, an unavailable model, a short/invalid/repeated GPT response, Roast mode being disabled, or Professional mode. The exact cause cannot be inferred from the spoken credit amount alone.

- Credit reactions still prefer the account's advertised Instant model. If the request fails, one bounded second attempt uses the normal configured model (or automatic model selection when that preference is Instant). This deliberately supersedes the strict Instant-only behavior.
- Accept short, conversational credit quips from three to 32 words rather than requiring at least eight words. If a response is rejected because it is invalid or repeats recent material, make one fresh attempt on the same model, within the existing event deadline. Correct monetary amounts are still spoken locally and generated numerical figures are rejected.
- If no valid timely joke is available, speak the verified amount only and show a nonspoken diagnostic in Communications explaining why the credit reaction was not queued or generated. No prewritten joke fallback. GPT sign-in, usage availability, Roast mode ON and a non-Professional personality are required for the jokes.
- All previous features remain. No new dependencies. The request still runs in the background; a slow/stale remark may be discarded rather than interrupting the pilot.

Verification: 438 automated tests passed, including eight new tests covering model fallback, short quips, repeat/invalid-response retries, failure bounds and diagnostics. Three SDK test modules requiring unavailable gRPC/protobuf dependencies were excluded. Live account model availability, Windows and Star Citizen remain untested.

Upgrade: close Wraith, extract the complete source/build archive over the existing installation, keep .venv, and run Launch.bat or rebuild Build_EXE.bat.
