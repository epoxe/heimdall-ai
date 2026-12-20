# W.R.A.I.T.H. 1.7.20 beta — Galactapedia History Archive

Upgrade from 1.7.19 by extracting the complete source package. No new dependencies
or installation changes: copy the upgraded source to your installation (close Wraith
first), and use Launch.bat or run Build_EXE.bat to rebuild the executable locally.
Existing captain data, telemetry credentials, settings, HCN radio and controls are
preserved in the existing local application-data folder.

## Voice and typed commands

- "Teach me something", "History lesson", "Give me a history lesson",
  "Tell me some lore", "Next history lesson": select a lesson from the archive.
- "History lesson about Levski", "History lesson about the Messer Era", etc.:
  select a known topic by name.
- "Repeat history lesson": replay the most recently selected lesson.
- "History topics": show the full archive list in Communications.

Twelve original in-universe narratives of roughly 200–245 words each cover:
the Messer Era; Anti-Messer Revolution; Battle of Idris IV; first contact with
the Banu; Levski; corporate ownership of Stanton; AI restrictions and the Artemis;
Fall of Virgil; the Lost Squad; Magnus Tobin and mobiGlas; Invictus; and Deacon Messer.

Sources are official Galactapedia history and related articles, with exact URLs
logged separately from narration. The archive is a curated starter collection,
not a live crawler or complete copy of the Galactapedia. Primary category:
https://robertsspaceindustries.com/galactapedia/category/history
See lore_archive.py for the source links attached to each specific lesson.
Narration is original, paraphrased and grounded in the referenced lore. Dark
humor is optional according to personality; serious stories avoid jokes.
No markdown, URLs or citations are read aloud. The regular short-response limit
remains unchanged for other commands, while lessons are narrated in full.
The existing interrupt/priority alert mechanisms and HCN radio ducking are
retained. Selection history is persisted in lore_history.json, separately from
the Captain's database; random choices do not repeat until the archive has
been exhausted. After an interrupted lesson, ask to repeat it.
The feature is local: no extra ChatGPT calls, internet requests, or API charges.

## Verification

354 available automated tests passed, including trigger recognition, named
selection, repeat, persistent shuffle without replacement, corrupt-history
recovery, full-length speech text and source separation. Three existing SDK
test modules remain unavailable here due to missing grpc/protobuf. Windows
EXE compilation, microphone recognition and actual in-game audio playback
require local testing.
